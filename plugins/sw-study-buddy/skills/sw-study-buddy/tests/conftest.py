# tests/conftest.py
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))


@pytest.fixture
def tema(tmp_path):
    """Tema fictício: 2 módulos, 3 tópicos, o 1º feito e o 2º atual."""
    meta = {
        "title": "Rust do zero", "level": "Iniciante", "known": "Python", "accent": "#2f6bf0",
        "modules": [
            {"n": 1, "title": "Fundamentos", "topics": [
                {"title": "Ownership", "status": "done"},
                {"title": "Borrowing", "status": "current"}]},
            {"n": 2, "title": "Tipos", "topics": [{"title": "Enums", "status": "pending"}]},
        ],
        "reviews": [{"concept": "ownership", "topic": 1, "due": "2026-03-02", "interval": 1, "strength": 0}],
        "streak": {"count": 1, "best": 1, "last": "2026-03-01"},
        "xp": 10,
    }
    (tmp_path / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    return tmp_path
