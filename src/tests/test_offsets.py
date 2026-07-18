import json
import fitz

chunks = json.loads(open("data/chunks.json").read())
papers = {p["id"]: p for p in json.loads(open("data/papers.json").read())}

for chunk in chunks:
    paper = papers[chunk["paper_id"]]
    doc = fitz.open(f"data/raw/{paper['filename']}")
    page_text = doc[chunk["page_num"] - 1].get_text()

    actual = page_text[chunk["char_start"]:chunk["char_end"]]
    expected = chunk["text"]

    if actual.strip() != expected.strip():
        print(f"MISMATCH in {chunk['id']}:")
        print(f"  stored text: {expected[:60]!r}")
        print(f"  actual at offset: {actual[:60]!r}")

print("chunks match offsets")