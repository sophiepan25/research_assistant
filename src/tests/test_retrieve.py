# src/tests/test_retrieve.py
import numpy as np
from src.retrieve import cosine_similarity, search
from unittest.mock import patch
import json
from pathlib import Path


def test_identical_vectors_score_one():
    query = np.array([1.0, 0.0])
    chunks = np.array([[1.0, 0.0]])
    scores = cosine_similarity(query, chunks)
    assert np.isclose(scores[0], 1.0)


def test_perpendicular_vectors_score_zero():
    query = np.array([1.0, 0.0])
    chunks = np.array([[0.0, 1.0]])
    scores = cosine_similarity(query, chunks)
    assert np.isclose(scores[0], 0.0)


def test_opposite_vectors_score_negative_one():
    query = np.array([1.0, 0.0])
    chunks = np.array([[-1.0, 0.0]])
    scores = cosine_similarity(query, chunks)
    assert np.isclose(scores[0], -1.0)


def test_magnitude_does_not_affect_score():
    # cosine similarity should ignore vector length, only care about direction
    query = np.array([1.0, 0.0])
    chunks = np.array([[5.0, 0.0]])   # same direction, much bigger magnitude
    scores = cosine_similarity(query, chunks)
    assert np.isclose(scores[0], 1.0)


def test_ranks_multiple_chunks_correctly():
    query = np.array([1.0, 0.0])
    chunks = np.array([
        [0.0, 1.0],    # perpendicular -> ~0
        [1.0, 0.0],    # identical -> ~1
        [-1.0, 0.0],   # opposite -> ~-1
    ])
    scores = cosine_similarity(query, chunks)
    ranked = np.argsort(scores)[::-1]
    assert ranked[0] == 1   # the identical vector should rank first
    assert ranked[-1] == 2  # the opposite vector should rank last




def make_fake_data(tmp_path):
    Path("data").mkdir()
    chunks = [
        {"id": "chunk_0000", "paper_id": "p1", "page_number": 1, "text": "about cats"},
        {"id": "chunk_0001", "paper_id": "p1", "page_number": 2, "text": "about dogs"},
        {"id": "chunk_0002", "paper_id": "p1", "page_number": 3, "text": "about birds"},
    ]
    Path("data/chunks.json").write_text(json.dumps(chunks))
    Path("data/chunk_embedding_ids.json").write_text(json.dumps(["chunk_0000", "chunk_0001", "chunk_0002"]))

    # hand-crafted so we KNOW which chunk should win
    vectors = np.array([
        [1.0, 0.0, 0.0],   # chunk_0000 ("cats")
        [0.0, 1.0, 0.0],   # chunk_0001 ("dogs")
        [0.0, 0.0, 1.0],   # chunk_0002 ("birds")
    ])
    np.save("data/chunk_embeddings.npy", vectors)


def test_search_returns_correct_top_chunk(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    make_fake_data(tmp_path)

    fake_query_vector = np.array([1.0, 0.0, 0.0])  # deliberately matches chunk_0000 exactly

    with patch("src.retrieve.embed_query", return_value=fake_query_vector):
        results = search("anything", top_k=1)

    assert results[0]["id"] == "chunk_0000"
    assert results[0]["score"] > 0.99


def test_search_respects_top_k(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    make_fake_data(tmp_path)

    with patch("src.retrieve.embed_query", return_value=np.array([1.0, 0.0, 0.0])):
        results = search("anything", top_k=2)

    assert len(results) == 2


def test_search_includes_full_chunk_data(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    make_fake_data(tmp_path)

    with patch("src.retrieve.embed_query", return_value=np.array([1.0, 0.0, 0.0])):
        results = search("anything", top_k=1)

    # confirm the {**chunk, "score": ...} merge actually preserved original fields
    assert "text" in results[0]
    assert "page_number" in results[0]
    assert "score" in results[0]