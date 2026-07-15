"""EvoGym configuration — env vars and paths."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

# Load .env from project root (if present)
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(_PROJECT_ROOT / ".env")

# ── Paths ────────────────────────────────────────────────────────────────
DATA_DIR = _PROJECT_ROOT / "data"
SKILLS_DIR = _PROJECT_ROOT / "skills"
SKILLS_GENERATED_DIR = SKILLS_DIR / "generated"
CURRICULA_DIR = _PROJECT_ROOT / "curricula"
CURRICULA_GENERATED_DIR = CURRICULA_DIR / "generated"
RUNS_DIR = _PROJECT_ROOT / "runs"
REPORTS_DIR = _PROJECT_ROOT / "reports"
WEB_DIR = _PROJECT_ROOT / "web"

# ── LLM settings ────────────────────────────────────────────────────────
GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-3.5-flash")

OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "qwen2.5-coder:7b")
OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

EVOGYM_MODE: str = os.getenv("EVOGYM_MODE", "mock")  # mock | gemini | ollama | auto


def resolve_mode(requested: str | None = None) -> str:
    """Return the effective mode: gemini → ollama → mock."""
    mode = (requested or EVOGYM_MODE).lower()
    if mode == "auto":
        if GEMINI_API_KEY:
            return "gemini"
        if _ollama_available():
            return "ollama"
        return "mock"
    return mode


def _ollama_available() -> bool:
    """Quick check whether Ollama is reachable."""
    import urllib.request
    try:
        req = urllib.request.Request(f"{OLLAMA_BASE_URL}/api/tags", method="GET")
        with urllib.request.urlopen(req, timeout=2):
            return True
    except Exception:
        return False
