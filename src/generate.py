import json
import os
from pathlib import Path
from dotenv import load_dotenv
from pydantic import BaseModel
from google import genai
from google.genai import types

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

CHUNKS_JSON = Path("data/chunks.json")
MODEL = "gemini-3.5-flash"

class Citation(BaseModel):
    claim: str
    chunk_id: str

class Answer(BaseModel):
    answer_text: str
    citations: list[Citation]

def build_prompt(question: str, chunks: list[dict]) -> str:
    context_blocks = []
    for c in chunks:
        context_blocks.append(f"[chunk_id {c['id']}] (page {c['page_num']})\n{c['text']}")
    context = "\n\n---\n\n".join(context_blocks)
    return f"""You are a research assistant. Answer the question using ONLY the context below.
For every factual claim, cite the chunk_id it came from.

Context:
{context}

Question: {question}

Respond with a summary answer, and a list of citations, each with the specific claim
and the chunk_id it's drawn from. Do not quote the source text directly — just reference
the chunk_id."""


def resolve_citations(parsed: Answer, chunks: list[dict]) -> dict:
    chunk_lookup = {c["id"]: c for c in chunks}

    resolved_citations = []
    unverified_claims = []

    for citation in parsed.citations:
        chunk = chunk_lookup.get(citation.chunk_id)
        if chunk is None:
            unverified_claims.append({
                "claim": citation.claim,
                "chunk_id": citation.chunk_id,
            })
            continue
        resolved_citations.append({
            "claim": citation.claim,
            "chunk_id": citation.chunk_id,
            "page_num": chunk["page_num"],
            "quote": chunk["text"],
        })

    return {
        "answer_text": parsed.answer_text,
        "citations": resolved_citations,
        "unverified_claims": unverified_claims,  # <- surfaced, not hidden
    }

def generate_answer(question: str, chunks: list[dict]) -> dict:
    prompt = build_prompt(question, chunks)

    response = client.models.generate_content(
        model=MODEL,
        contents = prompt,
        config = types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema = Answer,
        ),
    )

    parsed: Answer = response.parsed
    return resolve_citations(parsed, chunks)

if __name__ == "__main__":
    from src.retrieve import search

    question = input("Ask a question: ")
    top_chunks = search(question)
    result = generate_answer(question, top_chunks)

    print(f"\nAnswer: {result['answer_text']}\n")
    print("Sources:")
    for c in result["citations"]:   
        print(f"\n[page {c['page_num']}] (chunk {c['chunk_id']})")
        print(f'  "{c["quote"]}"')

    if result["unverified_claims"]:
        print("\n⚠️  Warning: the following claims could not be verified against source chunks:")
        for uc in result["unverified_claims"]:
            print(f'  - "{uc["claim"]}" (cited chunk_id: {uc["chunk_id"]}, not found)')