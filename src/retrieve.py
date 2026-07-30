from google import genai
from google.genai import types
from qdrant_client import QdrantClient
from qdrant_client.models import Filter, FieldCondition, MatchValue

from src.config import (
    EMBEDDING_MODEL,
    GEMINI_API_KEY,
    QDRANT_COLLECTION,
    QDRANT_HOST,
    QDRANT_PORT,
    DEFAULT_TOP_K,
)

client = genai.Client(api_key=GEMINI_API_KEY)
qdrant = QdrantClient(host=QDRANT_HOST, port=QDRANT_PORT)


def embed_query(question: str):
    result = client.models.embed_content(
        model=EMBEDDING_MODEL,
        contents=question,
        config=types.EmbedContentConfig(task_type="RETRIEVAL_QUERY"),
    )
    return result.embeddings[0].values


def search(
    question: str,
    top_k: int = DEFAULT_TOP_K,
    paper_id: str | None = None,
) -> list[dict]:
    query_vec = embed_query(question)
    
    query_filter = None
    if paper_id:
        query_filter = Filter(
            must= [FieldCondition(key= "paper_id", match= MatchValue(value= paper_id))]
        )

    results = qdrant.query_points(
        collection_name=QDRANT_COLLECTION,
        query= query_vec,
        limit= top_k,
        query_filter= query_filter
    ).points

    return [
        {
            "id": r.payload["chunk_id"],
            "paper_id": r.payload["paper_id"],
            "page_number": r.payload["page_number"],
            "text": r.payload["text"],
            "score": r.score,
        }
        for r in results
        ]


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Search chunks")
    parser.add_argument("--paper-id", type=str, default=None, help="Restrict search to a single paper")
    parser.add_argument("--top-k", type=int, default=DEFAULT_TOP_K)
    args = parser.parse_args()

    question = input("Ask a question: ")
    results = search(question, top_k=args.top_k, paper_id=args.paper_id)
    for r in results:
        print(f"\n[{r['score']:.3f}] {r['id']} (page {r['page_number']})")
        print(r["text"][:200])
