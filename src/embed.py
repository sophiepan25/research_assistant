import json
import os
import numpy as np
from pathlib import Path
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
client = genai.Client(api_key = os.getenv("GEMINI_API_KEY"))

CHUNKS_JSON = Path("data/chunks.json")
EMBEDDINGS_NPY = Path("data/chunk_embeddings.npy")
EMBEDDINGS_IDS_JSON = Path("data/chunk_embedding_ids.json")

MODEL = "gemini-embedding-001"

def embed_texts(texts: list[str]) -> list[list[float]]:
    result = client.models.embed_content(
        model = MODEL,
        contents = texts,
        config = types.EmbedContentConfig(task_type = "RETRIEVAL_DOCUMENT")
    )

    return [e.values for e in result.embeddings]

def embed_all_chunks(batch_size: int = 20):
    chunks = json.loads(CHUNKS_JSON.read_text())

    already_embedded_ids = set()
    if EMBEDDINGS_IDS_JSON.exists():
        already_embedded_ids = set(json.loads(EMBEDDINGS_IDS_JSON.read_text()))

    chunks_to_embed = [c for c in chunks if c["id"] not in already_embedded_ids]

    if not chunks_to_embed:
        print("All chunks already embedded.")
        return
    
    print(f"Embedding {len(chunks_to_embed)} new chunks")

    new_vectors = []
    new_ids = []

    for i in range(0, len(chunks_to_embed), batch_size):
        batch = chunks_to_embed[i:i+batch_size]
        texts = [c["text"] for c in batch]
        vectors = embed_texts(texts)

        new_vectors.extend(vectors)
        new_ids.extend([c["id"] for c in batch])
        print(f" embedded {i + len(batch)}/{len(chunks_to_embed)}")

    #merge new data with existing if it exists
    if EMBEDDINGS_NPY.exists():
        existing_vectors = np.load(EMBEDDINGS_NPY)
        existing_ids  = json.loads(EMBEDDINGS_IDS_JSON.read_text())
        all_vectors = np.vstack([existing_vectors, np.array(new_vectors)])
        all_ids = existing_ids + new_ids

    else:
        all_vectors = np.array(new_vectors)
        all_ids = new_ids

    np.save(EMBEDDINGS_NPY, all_vectors)
    EMBEDDINGS_IDS_JSON.write_text(json.dumps(all_ids, indent = 2))
    
    print(f"Saved {len(all_ids)} total embeddings.")
    return

if __name__ == "__main__":
    embed_all_chunks()