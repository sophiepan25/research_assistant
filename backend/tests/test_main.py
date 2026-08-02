from fastapi.testclient import TestClient
from google.genai.errors import APIError

from backend.main import app


client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_question_endpoint_returns_generated_answer(monkeypatch):
    monkeypatch.setattr(
        "backend.main.search",
        lambda question, top_k, paper_id: [
            {
                "id": "chunk_0001",
                "paper_id": "paper_1",
                "page_number": 2,
                "text": "Relevant source text.",
                "score": 0.9,
            }
        ],
    )
    monkeypatch.setattr(
        "backend.main.generate_answer",
        lambda question, chunks: {
            "answer_text": "An answer.",
            "citations": [
                {
                    "claim": "A claim.",
                    "chunk_id": "chunk_0001",
                    "page_number": 2,
                    "quote": "Relevant source text.",
                }
            ],
            "unverified_claims": [],
        },
    )

    response = client.post(
        "/questions",
        json={"question": "What happened?", "top_k": 3},
    )

    assert response.status_code == 200
    assert response.json()["answer_text"] == "An answer."
    assert response.json()["citations"][0]["page_number"] == 2


def test_question_endpoint_wires_request_values_to_search_and_generation(
    monkeypatch,
):
    captured = {}
    chunks = [
        {
            "id": "chunk_0001",
            "paper_id": "paper_7",
            "page_number": 1,
            "text": "Source text.",
            "score": 0.8,
        }
    ]

    def fake_search(question, top_k, paper_id):
        captured["search"] = (question, top_k, paper_id)
        return chunks

    def fake_generate(question, received_chunks):
        captured["generate"] = (question, received_chunks)
        return {
            "answer_text": "Answer.",
            "citations": [],
            "unverified_claims": [],
        }

    monkeypatch.setattr("backend.main.search", fake_search)
    monkeypatch.setattr("backend.main.generate_answer", fake_generate)

    response = client.post(
        "/questions",
        json={
            "question": "What happened?",
            "top_k": 7,
            "paper_id": "paper_7",
        },
    )

    assert response.status_code == 200
    assert captured["search"] == ("What happened?", 7, "paper_7")
    assert captured["generate"] == ("What happened?", chunks)


def test_question_endpoint_validates_request():
    response = client.post("/questions", json={"question": "", "top_k": 0})

    assert response.status_code == 422


def test_question_endpoint_returns_404_when_retrieval_is_empty(monkeypatch):
    monkeypatch.setattr("backend.main.search", lambda question, top_k, paper_id: [])

    response = client.post("/questions", json={"question": "Unknown?"})

    assert response.status_code == 404
    assert response.json()["detail"] == "No relevant chunks found."


def test_question_endpoint_returns_503_when_retrieval_fails(monkeypatch):
    def fail_search(question, top_k, paper_id):
        raise RuntimeError("Qdrant connection details should not leak")

    monkeypatch.setattr("backend.main.search", fail_search)
    api_client = TestClient(app, raise_server_exceptions=False)

    response = api_client.post("/questions", json={"question": "Question?"})

    assert response.status_code == 503
    assert response.json() == {
        "detail": "The retrieval service is temporarily unavailable."
    }
    assert "Qdrant connection details" not in response.text


def test_question_endpoint_returns_503_when_generation_fails(monkeypatch):
    monkeypatch.setattr(
        "backend.main.search",
        lambda question, top_k, paper_id: [
            {
                "id": "chunk_0001",
                "paper_id": "paper_1",
                "page_number": 1,
                "text": "Source text.",
                "score": 0.8,
            }
        ],
    )
    monkeypatch.setattr(
        "backend.main.generate_answer",
        lambda question, chunks: (_ for _ in ()).throw(
            RuntimeError("Gemini details should not leak")
        ),
    )
    api_client = TestClient(app, raise_server_exceptions=False)

    response = api_client.post("/questions", json={"question": "Question?"})

    assert response.status_code == 503
    assert response.json() == {
        "detail": "The answer generation service is temporarily unavailable."
    }
    assert "Gemini details" not in response.text


def test_question_endpoint_explains_gemini_rate_limit(monkeypatch):
    gemini_error = APIError(
        429,
        {"error": {"status": "RESOURCE_EXHAUSTED", "message": "quota"}},
    )
    monkeypatch.setattr(
        "backend.main.search",
        lambda question, top_k, paper_id: (_ for _ in ()).throw(gemini_error),
    )

    response = client.post("/questions", json={"question": "Question?"})

    assert response.status_code == 429
    assert response.json()["detail"] == {
        "code": "gemini_rate_or_quota_limit",
        "message": (
            "Gemini rejected the request because of a rate limit or quota limit. "
            "This can happen after too many requests or when the project quota "
            "is exhausted."
        ),
        "retryable": True,
        "provider_status": "RESOURCE_EXHAUSTED",
    }


def test_question_endpoint_explains_gemini_temporary_unavailability(monkeypatch):
    gemini_error = APIError(
        503,
        {"error": {"status": "UNAVAILABLE", "message": "busy"}},
    )
    monkeypatch.setattr(
        "backend.main.generate_answer",
        lambda question, chunks: (_ for _ in ()).throw(gemini_error),
    )
    monkeypatch.setattr(
        "backend.main.search",
        lambda question, top_k, paper_id: [
            {
                "id": "chunk_0001",
                "paper_id": "paper_1",
                "page_number": 1,
                "text": "Source text.",
                "score": 0.8,
            }
        ],
    )

    response = client.post("/questions", json={"question": "Question?"})

    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "gemini_temporarily_unavailable"
    assert response.json()["detail"]["retryable"] is True


def test_papers_endpoint_returns_empty_list_when_metadata_is_missing(
    monkeypatch,
    tmp_path,
):
    monkeypatch.setattr("backend.main.PAPERS_JSON", tmp_path / "missing-papers.json")

    response = client.get("/papers")

    assert response.status_code == 200
    assert response.json() == []


def test_papers_endpoint_returns_metadata(monkeypatch, tmp_path):
    papers_path = tmp_path / "papers.json"
    papers_path.write_text(
        '[{"id":"paper_1","title":"Example","filename":"example.pdf"}]'
    )
    monkeypatch.setattr("backend.main.PAPERS_JSON", papers_path)

    response = client.get("/papers")

    assert response.status_code == 200
    assert response.json() == [
        {"id": "paper_1", "title": "Example", "filename": "example.pdf"}
    ]
