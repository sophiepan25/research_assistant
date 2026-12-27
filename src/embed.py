import json
from google import genai
from google.genai import types
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
import time

from src.config import (
    CHUNKS_JSON,
    EMBEDDING_BATCH_SIZE,
    EMBEDDING_DIMENSION,
    EMBEDDING_MODEL,
    EMBEDDING_RATE_LIMIT_DELAY,
    GEMINI_API_KEY,
    QDRANT_COLLECTION,
    QDRANT_HOST,
    QDRANT_PORT,
    QDRANT_SCROLL_PAGE_SIZE,
)

client = genai.Client(api_key=GEMINI_API_KEY)
qdrant = QdrantClient(host=QDRANT_HOST, port=QDRANT_PORT)

def ensure_collection():
    if not qdrant.collection_exists(QDRANT_COLLECTION):
        qdrant.create_collection(
            collection_name=QDRANT_COLLECTION,
            vectors_config=VectorParams(
                size=EMBEDDING_DIMENSION,
                distance=Distance.COSINE,
            ),
        )

def embed_texts(texts: list[str]) -> list[list[float]]:
    result = client.models.embed_content(
        model=EMBEDDING_MODEL,
        contents = texts,
        config = types.EmbedContentConfig(task_type = "RETRIEVAL_DOCUMENT")
    )
    return [e.values for e in result.embeddings]

def get_already_embedded_ids() -> set[str]:
    """Return the chunk IDs already stored in the Qdrant collection."""
    embedded_ids: set[str] = set()
    offset = None

    while True:
        points, offset = qdrant.scroll(
            collection_name=QDRANT_COLLECTION,
            limit=QDRANT_SCROLL_PAGE_SIZE,
            offset=offset,
            with_payload=["chunk_id"],
            with_vectors=False,
        )

        for point in points:
            chunk_id = (point.payload or {}).get("chunk_id")
            if chunk_id is not None:
                embedded_ids.add(chunk_id)

        if offset is None:
            break

    return embedded_ids

def embed_all_chunks(batch_size: int = EMBEDDING_BATCH_SIZE, *, paper_id: str | None = None):
    ensure_collection()
    chunks = json.loads(CHUNKS_JSON.read_text())

    if paper_id is not None:
        chunks = [c for c in chunks if c["paper_id"] == paper_id]

    already_embedded_ids = get_already_embedded_ids()

    chunks_to_embed = [c for c in chunks if c["id"] not in already_embedded_ids]

    if not chunks_to_embed:
        print("All chunks already embedded.")
        return
    
    print(f"Embedding {len(chunks_to_embed)} new chunks...")


    for i in range(0, len(chunks_to_embed), batch_size):
        batch = chunks_to_embed[i:i+batch_size]
        texts = [c["text"] for c in batch]
        vectors = embed_texts(texts)

        points = [
            PointStruct(
                id=int(c["id"].removeprefix("chunk_")),
                vector = vec,
                payload = {
                    "chunk_id": c["id"],
                    "paper_id": c["paper_id"],
                    "page_number": c["page_number"],
                    "text": c["text"]
                },
            )
            for c, vec in zip(batch, vectors, strict=True)
        ]
        qdrant.upsert(collection_name=QDRANT_COLLECTION, points=points)

        print(f"  embedded {i + len(batch)}/{len(chunks_to_embed)}")
        if i + len(batch) < len(chunks_to_embed):
            time.sleep(EMBEDDING_RATE_LIMIT_DELAY)

    print(
        f"Done. Collection now has "
        f"{qdrant.count(QDRANT_COLLECTION).count} chunks."
    )


if __name__ == "__main__":
    embed_all_chunks()
