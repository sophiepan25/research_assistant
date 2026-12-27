from unittest.mock import Mock, patch

from src import main


def test_scan_only_pdfs_then_embed(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "RAW_DIR", tmp_path)
    with patch.object(main, "ingest_pdf") as ingest, patch.object(main, "embed_all_chunks") as embed:
        (tmp_path / "notes.txt").touch()
        main.ingest_and_embed_all()
        embed.assert_not_called()
        paper = tmp_path / "study.pdf"
        paper.touch()
        main.ingest_and_embed_all()
        ingest.assert_called_once_with(paper)
        embed.assert_called_once_with()


def test_question_loop(monkeypatch, capsys):
    chunks = [{"id": "chunk_1"}]
    search = Mock(side_effect=[[], chunks])
    generate = Mock(return_value={
        "answer_text": "Findings",
        "citations": [{"claim": "Result", "page_number": 3, "chunk_id": "chunk_1", "quote": "Evidence"}],
        "unverified_claims": [{"claim": "Other", "chunk_id": "missing"}],
    })
    monkeypatch.setattr(main, "search", search)
    monkeypatch.setattr(main, "generate_answer", generate)
    with patch("builtins.input", side_effect=[" ", "missing", " question ", "QUIT"]):
        main.ask_loop(top_k=2, paper_id="paper")
    search.assert_called_with("question", top_k=2, paper_id="paper")
    generate.assert_called_once_with("question", chunks)
    output = capsys.readouterr().out
    for expected in ("No relevant chunks", "Findings", "page 3", "Evidence", "Other"):
        assert expected in output
