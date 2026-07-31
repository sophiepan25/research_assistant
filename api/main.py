import json

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from src.config import DEFAULT_TOP_K, PAPERS_JSON
from src.generate import generate_answer
from src.retrieve import search


app = FastAPI(
    title="Research Assistant API",
    description="Ask questions about ingested research papers.",
    version="0.1.0",
)


class HealthResponse(BaseModel):
    status: str


class QuestionRequest(BaseModel):
    question: str = Field(min_length=1)
    top_k: int = Field(default=DEFAULT_TOP_K, ge=1, le=50)
    paper_id: str | None = None


class CitationResponse(BaseModel):
    claim: str
    chunk_id: str
    page_number: int
    quote: str


class UnverifiedClaimResponse(BaseModel):
    claim: str
    chunk_id: str


class AnswerResponse(BaseModel):
    answer_text: str
    citations: list[CitationResponse]
    unverified_claims: list[UnverifiedClaimResponse]


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    """Return a simple response confirming that the API process is running."""
    return HealthResponse(status="ok")


@app.post("/questions", response_model=AnswerResponse)
def ask_question(request: QuestionRequest) -> AnswerResponse:
    """Retrieve relevant chunks and generate a cited answer."""
    chunks = search(
        request.question,
        top_k=request.top_k,
        paper_id=request.paper_id,
    )

    if not chunks:
        raise HTTPException(
            status_code=404,
            detail="No relevant chunks found.",
        )

    return generate_answer(request.question, chunks)


@app.get("/papers", response_model=list[dict])
def list_papers() -> list[dict]:
    """List ingested paper metadata."""
    if not PAPERS_JSON.exists():
        return []
    return json.loads(PAPERS_JSON.read_text())
