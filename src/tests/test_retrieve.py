from types import SimpleNamespace
from unittest.mock import patch

from src import retrieve


def test_search_returns_top_k_qdrant_payloads():
    points = [
        SimpleNamespace(
            payload={
                "chunk_id": "chunk_0001",
                "paper_id": "paper_1",
                "page_number": 2,
                "text": "Relevant text",
            },
            score=0.97,
        ),
        SimpleNamespace(
            payload={
                "chunk_id": "chunk_0002",
                "paper_id": "paper_1",
                "page_number": 4,
                "text": "Another relevant text",
            },
            score=0.91,
        ),
    ]
    qdrant = SimpleNamespace(
        query_points=lambda **kwargs: SimpleNamespace(points=points)
    )

    with patch.object(retrieve, "qdrant", qdrant):
        with patch.object(retrieve, "embed_query", return_value=[0.1, 0.2, 0.3]):
            results = retrieve.search("question", top_k=2)

    assert len(results) == 2
    assert results[0]["id"] == "chunk_0001"
    assert results[0]["page_number"] == 2
    assert results[0]["text"] == "Relevant text"
    assert results[0]["score"] == 0.97


def test_search_passes_query_vector_top_k_and_paper_filter_to_qdrant():
    captured = {}

    def query_points(**kwargs):
        captured.update(kwargs)
        return SimpleNamespace(points=[])

    qdrant = SimpleNamespace(query_points=query_points)

    with patch.object(retrieve, "qdrant", qdrant):
        with patch.object(retrieve, "embed_query", return_value=[1.0, 2.0]):
            results = retrieve.search("question", top_k=7, paper_id="paper_9")

    assert results == []
    assert captured["query"] == [1.0, 2.0]
    assert captured["limit"] == 7
    assert captured["query_filter"].must[0].key == "paper_id"
    assert captured["query_filter"].must[0].match.value == "paper_9"


def test_search_without_paper_id_uses_no_filter():
    captured = {}

    def query_points(**kwargs):
        captured.update(kwargs)
        return SimpleNamespace(points=[])

    with patch.object(retrieve, "qdrant", SimpleNamespace(query_points=query_points)):
        with patch.object(retrieve, "embed_query", return_value=[1.0]):
            retrieve.search("question", top_k=1)

    assert captured["query_filter"] is None
