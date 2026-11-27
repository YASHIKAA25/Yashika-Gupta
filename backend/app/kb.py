import json
from pathlib import Path

_PATH = Path(__file__).parent / "data" / "profile.json"


def load_kb() -> dict:
    """Single source of truth for /profile, /projects and the RAG corpus."""
    return json.loads(_PATH.read_text(encoding="utf-8"))
