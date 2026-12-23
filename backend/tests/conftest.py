"""Point the app at a throwaway SQLite file BEFORE backend.app.main is imported (it reads DATABASE_PATH at import)."""
import os
import tempfile
from pathlib import Path

import pytest

_TMP = Path(tempfile.mkdtemp(prefix="copilot-test-"))
os.environ["DATABASE_PATH"] = str(_TMP / "test.db")
# Deterministic, offline tests: no Groq/Jina calls (load_dotenv never overrides an existing variable).
# Set RUN_LIVE_LLM=1 to keep real keys from .env for a manual live check.
if os.getenv("RUN_LIVE_LLM") != "1":
    os.environ["GROQ_API_KEY"] = ""
    os.environ["JINA_API_KEY"] = ""


@pytest.fixture(scope="module")
def client():
    from fastapi.testclient import TestClient

    from backend.app.main import app

    with TestClient(app) as c:
        yield c
