import argparse
from pathlib import Path

from src.ingest import ingest_pdf
from src.embed import embed_all_chunks
from src.retrieve import search
from src.generate import generate_answer

RAW_DIR = Path("data/raw")

def ingest_and_embed_all():
    """Ingest any new PDFs in data/raw/, then embed any new chunks."""
    pdfs = list(RAW_DIR.glob("*.pdf"))
    if not pdfs:
        print(f"No PDFs found in {RAW_DIR}/ — add one and re-run.")
        return

    for pdf_file in pdfs:
        ingest_pdf(pdf_file)

    embed_all_chunks()

def ask_loop(top_k: int = 5):
    print("\nResearch assistant ready. Type a question, or 'quit' to exit.\n")
    while True:
        question = input("> ").strip()
        if question.lower() in ("quit", "exit", "q"):
            break
        if not question:
            continue

        chunks = search(question, top_k=top_k)
        if not chunks:
            print("No relevant chunks found — have you ingested any papers yet?")
            continue

        result = generate_answer(question, chunks)

        print(f"\nAnswer: {result['answer_text']}\n")
        print("Sources:")
        for c in result["citations"]:
            print(f"\n  Claim: {c['claim']}")
            print(f"\n  [page {c['page_num']}] (chunk {c['chunk_id']})")
            print(f'    "{c["quote"][:500]}"')

        if result["unverified_claims"]:
            print("\n⚠️  Unverified claims (no matching source found):")
            for uc in result["unverified_claims"]:
                print(f'  - "{uc["claim"]}" (cited chunk_id: {uc["chunk_id"]})')

        print()


def main():
    parser = argparse.ArgumentParser(description="Research assistant CLI")
    parser.add_argument("--skip-ingest", action= "store_true", help= "Skip re-checking data/raw/ for new PDFs")
    parser.add_argument("--top-k", type= int, default= 5, help= "Number of chunks to retrieve per question")
    args = parser.parse_args()

    if not args.skip_ingest:
        ingest_and_embed_all()

    ask_loop(top_k=args.top_k)

if __name__ == "__main__":
    main()