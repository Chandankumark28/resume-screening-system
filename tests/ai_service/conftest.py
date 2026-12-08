import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
os.environ["AI_SERVICE_API_KEY"] = "test-key"  # enable the API-key check for every test

SAMPLES = ROOT / "data" / "sample"
HEADERS = {"X-API-Key": "test-key"}


@pytest.fixture(scope="session")
def client():
    from fastapi.testclient import TestClient

    from ai_service.main import app

    return TestClient(app)


@pytest.fixture
def sample_resume_bytes():
    return (SAMPLES / "resumes" / "ananya_iyer.pdf").read_bytes()
