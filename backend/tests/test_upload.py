import json
from unittest.mock import Mock, call

import fitz
import pytest
from fastapi.testclient import TestClient

from backend import main
from qdrant_client import QdrantClient

from src import embed, ingest, retrieve

client = TestClient(main.app)


def pdf(text="Research findings"):
    with fitz.open() as document:
        page = document.new_page()
        if text:
            page.insert_text((50, 50), text)
        return document.tobytes()


@pytest.fixture
def library(tmp_path, monkeypatch):
    for module in (main, ingest):
        monkeypatch.setattr(module, "RAW_DIR", tmp_path / "raw")
        monkeypatch.setattr(module, "PAPERS_JSON", tmp_path / "papers.json")
    monkeypatch.setattr(ingest, "CHUNKS_JSON", tmp_path / "chunks.json")
    monkeypatch.setattr(embed, "CHUNKS_JSON", ingest.CHUNKS_JSON)


@pytest.fixture
def index(library, monkeypatch):
    mock = Mock()
    monkeypatch.setattr(main, "embed_all_chunks", mock)
    return mock


def upload(data, name="paper.pdf"):
    return client.post("/papers", files={"file": (name, data, "application/pdf")})


def test_upload_preserves_same_named_files_and_indexes_each(index):
    for text in ("First", "Second"):
        data = pdf(text)
        response = upload(data, "../study.PDF")
        assert response.status_code == 200
        paper_id = response.json()["paper_id"]
        index.assert_called_with(paper_id=paper_id)
        paper = client.get("/papers").json()[-1]
        assert paper["title"] == "study"
        assert paper["filename"] == f"{paper_id}.pdf"
        assert (main.RAW_DIR / paper["filename"]).read_bytes() == data
    chunks = json.loads(ingest.CHUNKS_JSON.read_text())
    assert [c["text"] for c in chunks] == ["First", "Second"]
    assert [c["id"] for c in chunks] == ["chunk_0001", "chunk_0002"]


def test_retry_after_index_failure_does_not_duplicate(index):
    index.side_effect = [RuntimeError("private"), None]
    data = pdf()
    failure = upload(data)
    assert failure.status_code == 503
    assert "private" not in failure.text
    paper_id = upload(data, "copy.pdf").json()["paper_id"]
    assert index.call_args_list == [call(paper_id=paper_id)] * 2
    assert len(client.get("/papers").json()) == 1
    assert len(json.loads(ingest.CHUNKS_JSON.read_text())) == 1


def test_reject_bad_documents_before_saving(index):
    for data in (b"", b"fake", b"%PDF-broken", pdf("")):
        assert upload(data).status_code == 400
    assert upload(pdf(), "report.txt").status_code == 400
    assert not main.PAPERS_JSON.exists()
    assert not ingest.CHUNKS_JSON.exists()
    assert not list(main.RAW_DIR.iterdir())
    index.assert_not_called()


def test_reject_oversize(index, monkeypatch):
    monkeypatch.setattr(main, "MAX_PDF_BYTES", 10)
    assert upload(pdf()).status_code == 413
    index.assert_not_called()


def test_uploaded_passage_is_searchable(library, monkeypatch):
    database = QdrantClient(":memory:")
    for module in (embed, retrieve):
        monkeypatch.setattr(module, "qdrant", database)
    vector = [0.5] * embed.EMBEDDING_DIMENSION
    monkeypatch.setattr(embed, "embed_texts", lambda texts: [vector for _ in texts])
    monkeypatch.setattr(retrieve, "embed_query", lambda question: vector)

    paper_id = upload(pdf()).json()["paper_id"]
    results = retrieve.search("What did they find?", paper_id=paper_id)
    assert len(results) == 1
    assert results[0]["text"] == "Research findings"
    assert results[0]["page_number"] == 1
    database.close()
