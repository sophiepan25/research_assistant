import json

import fitz
import pytest

from src.config import CHUNKS_JSON, DATA_DIR, PAPERS_JSON

@pytest.mark.skipif(
    not CHUNKS_JSON.exists() or not PAPERS_JSON.exists(),
    reason="requires ingested papers in data/",
)
def test_chunk_offsets_match_source_text():
    chunks = json.loads(CHUNKS_JSON.read_text())
    papers = {
        paper["id"]: paper
        for paper in json.loads(PAPERS_JSON.read_text())
    }

    assert chunks, "data/chunks.json contains no chunks"

    for chunk in chunks:
        paper = papers[chunk["paper_id"]]
        pdf_path = DATA_DIR / "raw" / paper["filename"]

        with fitz.open(pdf_path) as document:
            page_text = document[chunk["page_number"] - 1].get_text()

        actual = page_text[chunk["char_start"]:chunk["char_end"]]
        expected = chunk["text"]

        assert actual.strip() == expected.strip(), (
            f"Offset mismatch for {chunk['id']} "
            f"on page {chunk['page_number']}"
        )
