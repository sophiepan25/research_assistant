import json
import numpy as np
from pathlib import Path
from unittest.mock import patch

from src.embed import embed_all_chunks


def make_fake_chunks(n):
    return [{"id": f"chunk_{i:04d}", "text": f"Sample text {i}"} for i in range(n)]


def test_skips_already_embedded_chunks(tmp_path, monkeypatch):
    # point the module at a temp directory instead of the real data/ folder
    monkeypatch.chdir(tmp_path)
    Path("data").mkdir()
    Path("data/chunks.json").write_text(json.dumps(make_fake_chunks(3)))
    Path("data/chunk_embedding_ids.json").write_text(json.dumps(["chunk_0000", "chunk_0001"]))
    np.save("data/chunk_embeddings.npy", np.zeros((2, 8)))

    with patch("src.embed.embed_texts", return_value=[[0.1] * 8]) as mock_embed:
        embed_all_chunks(batch_size=10)
        # only the ONE new chunk (chunk_0002) should have been sent to the API
        mock_embed.assert_called_once()
        called_texts = mock_embed.call_args[0][0]
        assert len(called_texts) == 1


def test_no_api_call_when_nothing_new(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path("data").mkdir()
    chunks = make_fake_chunks(2)
    Path("data/chunks.json").write_text(json.dumps(chunks))
    Path("data/chunk_embedding_ids.json").write_text(json.dumps(["chunk_0000", "chunk_0001"]))
    np.save("data/chunk_embeddings.npy", np.zeros((2, 8)))

    with patch("src.embed.embed_texts") as mock_embed:
        embed_all_chunks()
        mock_embed.assert_not_called()  # nothing new, should skip the API entirely


def test_ids_and_vectors_stay_aligned(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path("data").mkdir()
    Path("data/chunks.json").write_text(json.dumps(make_fake_chunks(3)))

    with patch("src.embed.embed_texts", return_value=[[0.1]*4, [0.2]*4, [0.3]*4]):
        embed_all_chunks(batch_size=10)

    ids = json.loads(Path("data/chunk_embedding_ids.json").read_text())
    vectors = np.load("data/chunk_embeddings.npy")
    assert len(ids) == vectors.shape[0]  # every id has a matching row
