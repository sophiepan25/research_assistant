import json
from types import SimpleNamespace
from unittest.mock import patch

from src import embed
from src.config import QDRANT_COLLECTION


class FakeQdrant:
    def __init__(self, pages):
        self.pages = iter(pages)
        self.upserted = []

    def collection_exists(self, collection_name):
        return True

    def scroll(self, **kwargs):
        return next(self.pages)

    def upsert(self, collection_name, points):
        assert collection_name == QDRANT_COLLECTION
        self.upserted.extend(points)

    def count(self, collection_name):
        return SimpleNamespace(count=len(self.upserted))


def make_chunks(n):
    return [
        {
            "id": f"chunk_{i:04d}",
            "paper_id": "paper_1",
            "page_number": i + 1,
            "text": f"Sample text {i}",
        }
        for i in range(n)
    ]


def test_get_already_embedded_ids_reads_all_scroll_pages(monkeypatch):
    qdrant = FakeQdrant(
        [
            (
                [
                    SimpleNamespace(payload={"chunk_id": "chunk_0001"}),
                    SimpleNamespace(payload={"chunk_id": "chunk_0002"}),
                ],
                "next-page",
            ),
            (
                [SimpleNamespace(payload={"chunk_id": "chunk_0003"})],
                None,
            ),
        ]
    )
    monkeypatch.setattr(embed, "qdrant", qdrant)

    assert embed.get_already_embedded_ids() == {
        "chunk_0001",
        "chunk_0002",
        "chunk_0003",
    }


def test_embed_all_chunks_only_upserts_new_chunks(tmp_path, monkeypatch):
    monkeypatch.setattr(embed, "CHUNKS_JSON", tmp_path / "chunks.json")
    embed.CHUNKS_JSON.write_text(json.dumps(make_chunks(3)))

    qdrant = FakeQdrant(
        [
            (
                [SimpleNamespace(payload={"chunk_id": "chunk_0001"})],
                None,
            )
        ]
    )
    monkeypatch.setattr(embed, "qdrant", qdrant)

    with patch("src.embed.embed_texts", return_value=[[0.1] * 4, [0.2] * 4]):
        with patch("src.embed.time.sleep"):
            embed.embed_all_chunks(batch_size=10)

    assert len(qdrant.upserted) == 2
    assert [point.id for point in qdrant.upserted] == [0, 2]
    assert [point.payload["chunk_id"] for point in qdrant.upserted] == [
        "chunk_0000",
        "chunk_0002",
    ]
    assert all(isinstance(point.id, int) for point in qdrant.upserted)
    assert qdrant.upserted[0].payload["page_number"] == 1


def test_embed_all_chunks_makes_no_embedding_call_when_all_ids_exist(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(embed, "CHUNKS_JSON", tmp_path / "chunks.json")
    embed.CHUNKS_JSON.write_text(json.dumps(make_chunks(2)))

    qdrant = FakeQdrant(
        [
            (
                [
                    SimpleNamespace(payload={"chunk_id": "chunk_0000"}),
                    SimpleNamespace(payload={"chunk_id": "chunk_0001"}),
                ],
                None,
            )
        ]
    )
    monkeypatch.setattr(embed, "qdrant", qdrant)

    with patch("src.embed.embed_texts") as mock_embed:
        embed.embed_all_chunks()

    mock_embed.assert_not_called()
    assert qdrant.upserted == []


def test_upload_indexes_only_the_requested_paper(tmp_path, monkeypatch):
    path = tmp_path / "chunks.json"
    chunks = make_chunks(2)
    chunks[0]["paper_id"] = "other"
    path.write_text(json.dumps(chunks))
    monkeypatch.setattr(embed, "CHUNKS_JSON", path)
    qdrant = FakeQdrant([([], None)])
    monkeypatch.setattr(embed, "qdrant", qdrant)
    with patch.object(embed, "embed_texts", return_value=[[0.1]]) as vectors:
        embed.embed_all_chunks(paper_id="paper_1")
    vectors.assert_called_once_with(["Sample text 1"])
    assert [p.id for p in qdrant.upserted] == [1]
