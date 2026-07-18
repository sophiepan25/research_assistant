import fitz
import json
import re
import hashlib
from pathlib import Path

RAW_DIR = Path("data/raw")
PAPERS_JSON = Path("data/papers.json")
CHUNKS_JSON = Path("data/chunks.json")


def hash_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]

def chunk_by_paragraph(page_text: str, min_len: int = 200):
    chunks = []
    raw_paragraphs = re.split(r'\n\s*\n', page_text)

    cursor = 0
    buffer = ""
    buffer_start = 0

    for par in raw_paragraphs:
        par_clean = par.strip()
        if not par_clean:
            cursor += len(par) + 2
            continue
            
        start = page_text.find(par_clean, cursor)
        if start == -1:
            start = cursor
        end = start + len(par_clean)

        if not buffer:
            buffer_start = start
        buffer += (" " if buffer else "") + par_clean

        if len(buffer) >= min_len:
            chunks.append((buffer, buffer_start, buffer_start + len(buffer)))
            buffer = ""
        
        cursor = end

    if buffer:
        chunks.append((buffer, buffer_start, buffer_start + len(buffer)))
    return chunks

def ingest_pdf(pdf_path: Path):
    paper_id = f"paper_{hash_file(pdf_path)}"
    doc = fitz.open(pdf_path)

    papers = []
    if PAPERS_JSON.exists():
        papers = json.loads(PAPERS_JSON.read_text())

    if any(p["id"] == paper_id for p in papers):
        print(f"Already ingested {pdf_path.name}")
        return
    
    papers.append({
        "id": paper_id,
        "title": pdf_path.stem, 
        "filename": pdf_path.name,
        "content_hash": paper_id,
        "num_pages": len(doc)
    })
    PAPERS_JSON.write_text(json.dumps(papers, indent= 2))

    chunks = []
    if CHUNKS_JSON.exists():
        chunks = json.loads(CHUNKS_JSON.read_text)

    chunk_counter = len(chunks)
    for page_num, page in enumerate(doc, start= 1):
        page_text = page.get_text()
        page_chunks = chunk_by_paragraph(page_text)

        for text, start, end in page_chunks:
            chunk_counter += 1
            chunks.append({
                "id": f"chunk_{chunk_counter:04d}",
                "paper_id": paper_id,
                "page_num": page_num,
                "char_start": start,
                "char_end": end,
                "text": text
            })
    
    CHUNKS_JSON.write_text(json.dumps(chunks, indent = 2))
    print(f"Ingested {pdf_path.name}: {len(doc)} pages, {(2*chunk_counter) - len(chunks)} new chunks")
    return

if __name__ == "__main__":
    for pdf_file in RAW_DIR.glob("*.pdf"):
        ingest_pdf(pdf_file)
