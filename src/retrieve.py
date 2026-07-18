import json
import os
import numpy as np
from pathlib import Path
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

CHUNKS_JSON = Path("data/chunks.json")
EMBEDDINGS_NPY = Path("data/chunk_embeddings.npy")
EMBEDDING_IDS_JSON = Path("data/chunk_embedding_ids.json")

MODEL = "gemini-embedding-001"


def embed_query(question: str):
    result = client.models.embed_content(
        model=MODEL,
        contents=question,
        config=types.EmbedContentConfig(task_type="RETRIEVAL_QUERY"),
    )
    return np.array(result.embeddings[0].values)

def cosine_similarity(query_vec: np.ndarray, chunk_vecs: np.ndarray) -> np.ndarray:
    query_norm = query_vec/np.linalg.norm(query_vec)
    chunk_norms = chunk_vecs/np.linalg.norm(chunk_vecs, axis = 1, keepdims = True)
    return chunk_norms @ query_norm

def search(question: str, top_k: int = 5) -> list[dict]:
    chunk_vecs = np.load(EMBEDDINGS_NPY)
    chunk_ids = json.loads(EMBEDDING_IDS_JSON.read_text())
    all_chunks = {c['id']: c for c in json.loads(CHUNKS_JSON.read_text())}

    query_vec = embed_query(question)
    scores = cosine_similarity(query_vec, chunk_vecs)

    top_indices = np.argsort(scores)[::-1][:top_k]

    results = []
    for idx in top_indices:
        chunk_id = chunk_ids[idx]
        chunk = all_chunks[chunk_id]
        results.append({**chunk, "score": float(scores[idx])})

    return results


if __name__ == "__main__":
    question = input("Ask a question: ")
    results = search(question)
    for r in results:
        print(f"\n[{r['score']:.3f}] {r['id']} (page {r['page_number']})")
        print(r["text"][:200])