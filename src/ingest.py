import fitz
import json
import re
import hashlib
from pathlib import Path

from src.config import CHUNKS_JSON, PAPERS_JSON, RAW_DIR


def hash_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]

def chunk_by_paragraph(page_text: str, min_len: int = 200):
    chunks = []
    start = None
    end = 0
    for paragraph in re.split(r"\n\s*\n", page_text):
        text = paragraph.strip()
        if not text:
            continue
        position = page_text.index(text, end)
        end = position + len(text)
        if start is None:
            start = position
        if end - start >= min_len:
            chunks.append((page_text[start:end], start, end))
            start = None

    if start is not None:
        chunks.append((page_text[start:end], start, end))
    return chunks


class InvalidPDF(ValueError):
    pass


def _write_json(path: Path, records: list[dict]):
    staging = path.with_suffix(".json.tmp")
    staging.write_text(json.dumps(records, indent=2))
    staging.replace(path)


def ingest_pdf(pdf_path: Path, *, upload_title: str | None = None) -> str:
    paper_id = f"paper_{hash_file(pdf_path)}"
    papers = json.loads(PAPERS_JSON.read_text()) if PAPERS_JSON.exists() else []
    if any(p["id"] == paper_id for p in papers):
        return paper_id

    chunks = json.loads(CHUNKS_JSON.read_text()) if CHUNKS_JSON.exists() else []
    # Recover if a previous run stopped between the two JSON writes.
    chunks = [c for c in chunks if c["paper_id"] != paper_id]
    counter = max((int(c["id"].removeprefix("chunk_")) for c in chunks), default=0)
    new_chunks = []
    try:
        with fitz.open(pdf_path) as doc:
            if not doc.is_pdf or doc.needs_pass:
                raise InvalidPDF("Choose an unlocked PDF.")
            pages = len(doc)
            for number, page in enumerate(doc, start=1):
                for text, start, end in chunk_by_paragraph(page.get_text()):
                    counter += 1
                    new_chunks.append({
                        "id": f"chunk_{counter:04d}",
                        "paper_id": paper_id,
                        "page_number": number,
                        "char_start": start,
                        "char_end": end,
                        "text": text,
                    })
    except (fitz.FileDataError, RuntimeError) as exc:
        raise InvalidPDF("Could not read this PDF.") from exc

    if not new_chunks:
        raise InvalidPDF("PDF has no extractable text. Try a PDF with selectable text.")

    filename = pdf_path.name
    if upload_title is not None:
        RAW_DIR.mkdir(parents=True, exist_ok=True)
        filename = f"{paper_id}.pdf"
        pdf_path.replace(RAW_DIR / filename)

    papers.append({
        "id": paper_id,
        "title": upload_title or pdf_path.stem,
        "filename": filename,
        "content_hash": paper_id,
        "num_pages": pages,
    })
    _write_json(CHUNKS_JSON, chunks + new_chunks)
    _write_json(PAPERS_JSON, papers)
    return paper_id


if __name__ == "__main__":
    for pdf_file in RAW_DIR.glob("*.pdf"):
        ingest_pdf(pdf_file)
