import os
from pathlib import Path
from dotenv import load_dotenv



ROOT_DIR = Path(__file__).resolve().parent.parent

load_dotenv(ROOT_DIR / ".env")

CANVAS_BASE_URL = os.getenv("CANVAS_BASE_URL", "").strip().rstrip("/")
CANVAS_TOKEN = os.getenv("CANVAS_TOKEN", "").strip()

# # --- Ollama (optional; sensible defaults) ---
# OLLAMA_URL = ...        # default "http://localhost:11434"
# CHAT_MODEL = ...        # default "llama3.1:8b"
# EMBED_MODEL = ...       # default "nomic-embed-text"


# # --- Paths (define only; don't create folders here) ---
# DATA_DIR = ...          # BASE_DIR / "data"
# RAW_DIR = ...           # inside DATA_DIR
# TEXT_DIR = ...          # inside DATA_DIR
# INDEX_DIR = ...         # inside DATA_DIR
# REPORTS_DIR = ...       # BASE_DIR / "reports"