import os
from pathlib import Path

from dotenv import load_dotenv


load_dotenv()

DATA_DIR = Path(os.getenv("DATA_DIR", "data"))
RAW_DIR = DATA_DIR / "raw"
PAPERS_JSON = DATA_DIR / "papers.json"
CHUNKS_JSON = DATA_DIR / "chunks.json"

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

QDRANT_HOST = os.getenv("QDRANT_HOST", "localhost")
QDRANT_PORT = int(os.getenv("QDRANT_PORT", "6333"))
QDRANT_COLLECTION = os.getenv("QDRANT_COLLECTION", "chunks")

EMBEDDING_MODEL = "gemini-embedding-001"
EMBEDDING_DIMENSION = 3072
GENERATION_MODEL = "gemini-3.5-flash"
EMBEDDING_BATCH_SIZE = 20
EMBEDDING_RATE_LIMIT_DELAY = 2
QDRANT_SCROLL_PAGE_SIZE = 100
DEFAULT_TOP_K = 5
