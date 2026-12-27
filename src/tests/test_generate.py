# src/tests/test_generate.py
from src.generate import resolve_citations, build_prompt, Answer, Citation
import pytest
from pydantic import ValidationError


def make_chunks():
    return [
        {"id": "chunk_0001", "page_number": 1, "text": "The mitochondria is the powerhouse of the cell."},
        {"id": "chunk_0002", "page_number": 2, "text": "Photosynthesis occurs in the chloroplast."},
    ]


def test_resolves_valid_citation_to_verbatim_text():
    parsed = Answer(
        answer_text="Mitochondria produce energy.",
        citations=[Citation(claim="Mitochondria produce energy", chunk_id="chunk_0001")],
    )
    result = resolve_citations(parsed, make_chunks())

    assert result["citations"][0]["quote"] == "The mitochondria is the powerhouse of the cell."
    assert result["citations"][0]["page_number"] == 1
    assert result["unverified_claims"] == []


def test_flags_hallucinated_chunk_id():
    parsed = Answer(
        answer_text="Some claim.",
        citations=[Citation(claim="Some unsupported claim", chunk_id="chunk_9999")],
    )
    result = resolve_citations(parsed, make_chunks())

    assert result["citations"] == []
    assert len(result["unverified_claims"]) == 1
    assert result["unverified_claims"][0]["chunk_id"] == "chunk_9999"


def test_mix_of_valid_and_hallucinated_citations():
    parsed = Answer(
        answer_text="Two claims.",
        citations=[
            Citation(claim="Real claim", chunk_id="chunk_0002"),
            Citation(claim="Fake claim", chunk_id="chunk_9999"),
        ],
    )
    result = resolve_citations(parsed, make_chunks())

    assert len(result["citations"]) == 1
    assert len(result["unverified_claims"]) == 1
    assert result["citations"][0]["chunk_id"] == "chunk_0002"


def test_quote_is_never_taken_from_the_model_itself():
    """The core guarantee: even if the model's 'claim' text looks like a quote,
    the actual 'quote' field must come from our own chunk storage, not from parsed.citations."""
    parsed = Answer(
        answer_text="...",
        citations=[Citation(claim="totally different fabricated wording", chunk_id="chunk_0001")],
    )
    result = resolve_citations(parsed, make_chunks())

    assert result["citations"][0]["quote"] == "The mitochondria is the powerhouse of the cell."
    assert result["citations"][0]["quote"] != "totally different fabricated wording"




def test_citation_rejects_wrong_types():
    with pytest.raises(ValidationError):
        Citation(claim=123, chunk_id="chunk_0001")   # claim should be str, not int


def test_answer_requires_citations_list():
    with pytest.raises(ValidationError):
        Answer(answer_text="text only")   # missing required 'citations' field

def test_prompt_includes_question_and_chunk_ids():
    chunks = [{"id": "chunk_0001", "page_number": 3, "text": "Some text here."}]
    prompt = build_prompt("What is X?", chunks)

    assert "What is X?" in prompt
    assert "chunk_0001" in prompt
    assert "Some text here." in prompt

def test_generate_answer_resolves_provider_output(monkeypatch):
    from types import SimpleNamespace
    from unittest.mock import Mock

    from src import generate

    parsed = Answer(
        answer_text="Energy",
        citations=[Citation(claim="Energy", chunk_id="chunk_0001")],
    )
    provider = Mock(return_value=SimpleNamespace(parsed=parsed))
    monkeypatch.setattr(generate, "client", SimpleNamespace(
        models=SimpleNamespace(generate_content=provider)
    ))
    result = generate.generate_answer("How?", make_chunks())
    assert provider.call_args.kwargs["contents"] == build_prompt("How?", make_chunks())
    assert result["citations"][0]["quote"] == make_chunks()[0]["text"]
