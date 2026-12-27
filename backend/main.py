import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock

import httpx
from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from google.genai import errors as gemini_errors
from pydantic import BaseModel, Field

from src.config import DEFAULT_TOP_K, PAPERS_JSON, RAW_DIR
from src.embed import embed_all_chunks
from src.ingest import InvalidPDF, ingest_pdf
from src.generate import generate_answer
from src.retrieve import search


app = FastAPI(
    title="Research Assistant API",
    description="Ask questions about ingested research papers.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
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


def gemini_http_exception(exc: gemini_errors.APIError) -> HTTPException:
    """Convert a Gemini API error into a safe, actionable HTTP response."""
    status_code = exc.code or 500
    provider_status = exc.status

    if status_code == 429:
        return HTTPException(
            status_code=429,
            detail={
                "code": "gemini_rate_or_quota_limit",
                "message": (
                    "Gemini rejected the request because of a rate limit or "
                    "quota limit. This can happen after too many requests or "
                    "when the project quota is exhausted."
                ),
                "retryable": True,
                "provider_status": provider_status,
            },
        )

    if status_code in {408, 500, 502, 503, 504}:
        return HTTPException(
            status_code=503,
            detail={
                "code": "gemini_temporarily_unavailable",
                "message": (
                    "Gemini is temporarily unavailable, possibly because of "
                    "high demand. Please try again shortly."
                ),
                "retryable": True,
                "provider_status": provider_status,
            },
        )

    if status_code in {401, 403}:
        return HTTPException(
            status_code=502,
            detail={
                "code": "gemini_authentication_or_permission_error",
                "message": (
                    "Gemini rejected the API credentials or the project does "
                    "not have access to this model. Check GEMINI_API_KEY and "
                    "project permissions."
                ),
                "retryable": False,
                "provider_status": provider_status,
            },
        )

    if status_code == 404:
        return HTTPException(
            status_code=502,
            detail={
                "code": "gemini_model_not_found",
                "message": "The configured Gemini model could not be found.",
                "retryable": False,
                "provider_status": provider_status,
            },
        )

    if status_code == 413:
        return HTTPException(
            status_code=413,
            detail={
                "code": "gemini_request_too_large",
                "message": "The request sent to Gemini was too large.",
                "retryable": False,
                "provider_status": provider_status,
            },
        )

    return HTTPException(
        status_code=502,
        detail={
            "code": "gemini_api_error",
            "message": "Gemini rejected the request. Check the request configuration.",
            "retryable": False,
            "provider_status": provider_status,
        },
    )


def network_http_exception() -> HTTPException:
    return HTTPException(
        status_code=503,
        detail={
            "code": "gemini_network_error",
            "message": "The backend could not connect to Gemini. Try again shortly.",
            "retryable": True,
        },
    )


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    """Return a simple response confirming that the API process is running."""
    return HealthResponse(status="ok")


@app.post("/questions", response_model=AnswerResponse)
def ask_question(request: QuestionRequest) -> AnswerResponse:
    """Retrieve relevant chunks and generate a cited answer."""
    try:
        chunks = search(
            request.question,
            top_k=request.top_k,
            paper_id=request.paper_id,
        )
    except gemini_errors.APIError as exc:
        raise gemini_http_exception(exc) from exc
    except (httpx.TimeoutException, httpx.ConnectError) as exc:
        raise network_http_exception() from exc
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="The retrieval service is temporarily unavailable.",
        ) from exc

    if not chunks:
        raise HTTPException(
            status_code=404,
            detail="No relevant chunks found.",
        )

    try:
        return generate_answer(request.question, chunks)
    except gemini_errors.APIError as exc:
        raise gemini_http_exception(exc) from exc
    except (httpx.TimeoutException, httpx.ConnectError) as exc:
        raise network_http_exception() from exc
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="The answer generation service is temporarily unavailable.",
        ) from exc


@app.get("/papers", response_model=list[dict])
def list_papers() -> list[dict]:
    """List ingested paper metadata."""
    if not PAPERS_JSON.exists():
        return []
    return json.loads(PAPERS_JSON.read_text())


MAX_PDF_BYTES = 20 * 1024 * 1024
upload_lock = Lock()


@app.post("/papers")
def upload_paper(file: UploadFile) -> dict[str, str]:
    name = Path((file.filename or "").replace("\\", "/")).name
    if not name.lower().endswith(".pdf") or file.file.read(5) != b"%PDF-":
        raise HTTPException(400, "Choose a valid PDF file.")
    if file.size is None or file.size > MAX_PDF_BYTES:
        raise HTTPException(413, "PDF must be 20 MiB or smaller.")

    # Serialize updates to the local JSON files and access to PyMuPDF.
    with upload_lock:
        RAW_DIR.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=RAW_DIR) as directory:
            path = Path(directory) / "upload.pdf"
            file.file.seek(0)
            path.write_bytes(file.file.read())
            try:
                paper_id = ingest_pdf(path, upload_title=Path(name).stem)
            except InvalidPDF as exc:
                raise HTTPException(400, str(exc)) from exc

        try:
            embed_all_chunks(paper_id=paper_id)
        except gemini_errors.APIError as exc:
            raise gemini_http_exception(exc) from exc
        except Exception as exc:
            raise HTTPException(
                503, "PDF saved, but indexing failed. Upload it again to retry."
            ) from exc
    return {"paper_id": paper_id}
