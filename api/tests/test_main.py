from fastapi.testclient import TestClient

from api.main import app


client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_question_endpoint_returns_generated_answer(monkeypatch):
    monkeypatch.setattr(
        "api.main.search",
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
        "api.main.generate_answer",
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


def test_question_endpoint_validates_request():
    response = client.post("/questions", json={"question": "", "top_k": 0})

    assert response.status_code == 422


def test_question_endpoint_returns_404_when_retrieval_is_empty(monkeypatch):
    monkeypatch.setattr("api.main.search", lambda question, top_k, paper_id: [])

    response = client.post("/questions", json={"question": "Unknown?"})

    assert response.status_code == 404
    assert response.json()["detail"] == "No relevant chunks found."
