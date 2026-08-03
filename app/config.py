"""Application configuration: env loading and paths."""

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

VAULT_PATH = BASE_DIR / "truth_vault.json"
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
MAX_ARTICLE_CHARS = int(os.getenv("MAX_ARTICLE_CHARS", "2500"))
FAISS_L2_THRESHOLD = float(os.getenv("FAISS_L2_THRESHOLD", "1.2"))
VAULT_TOP_K = int(os.getenv("VAULT_TOP_K", "1"))
