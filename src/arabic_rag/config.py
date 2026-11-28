"""Runtime configuration, read from environment with safe defaults."""
from __future__ import annotations

import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DOCS_DIR = Path(os.environ.get("ARAG_DOCS_DIR", REPO_ROOT / "data" / "docs"))
QDRANT_PATH = os.environ.get("ARAG_QDRANT_PATH", str(REPO_ROOT / ".qdrant"))
COLLECTION = os.environ.get("ARAG_COLLECTION", "docs_active")
EMBEDDING_MODEL = os.environ.get("ARAG_EMBEDDING_MODEL", "intfloat/multilingual-e5-small")

EMBEDDING_REVISION = os.environ.get(
    "ARAG_EMBEDDING_REVISION",
    "614241f622f53c4eeff9890bdc4f31cfecc418b3"
    if EMBEDDING_MODEL == "intfloat/multilingual-e5-small" else "",
)

# LLM provider: "echo" (offline, for CI/tests), "groq" or "ollama"
LLM_PROVIDER = os.environ.get("ARAG_LLM_PROVIDER", "extractive")
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
GROQ_MODEL = os.environ.get("ARAG_GROQ_MODEL", "llama-3.3-70b-versatile")
OLLAMA_MODEL = os.environ.get("ARAG_OLLAMA_MODEL", "qwen2.5:3b")
OLLAMA_BASE_URL = os.environ.get("ARAG_OLLAMA_BASE_URL", "http://localhost:11434")

CHUNK_SIZE = int(os.environ.get("ARAG_CHUNK_SIZE", "400"))
CHUNK_OVERLAP = int(os.environ.get("ARAG_CHUNK_OVERLAP", "80"))
TOP_K = int(os.environ.get("ARAG_TOP_K", "5"))
