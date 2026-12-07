import sys
from pathlib import Path

import pytest

# Make "app" and "evaluation" importable when pytest runs from backend/.
BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from fastapi.testclient import TestClient  # noqa: E402

from app import db  # noqa: E402
from app.main import app  # noqa: E402
from app.seed import DEMO_PASSWORD  # noqa: E402

SAMPLE_RESUME = (
    "Backend developer building REST APIs with Python and FastAPI. "
    "Designed PostgreSQL databases with SQL and used Git and Docker. "
    "Wrote unit tests with pytest."
).encode("utf-8")


@pytest.fixture
def temp_db(tmp_path, monkeypatch):
    """A fresh SQLite file per test, so the real app.db is never touched."""
    monkeypatch.setattr(db, "DATABASE_PATH", tmp_path / "test.db")
    db.init_db()
    return db


@pytest.fixture
def client(temp_db):
    # Entering the client runs the startup code, which seeds demo data.
    with TestClient(app) as test_client:
        yield test_client


def auth_headers(token):
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def signup(client):
    """Create a user and return their auth headers."""
    counter = {"n": 0}

    def _signup(role="candidate", name="Test User"):
        counter["n"] += 1
        response = client.post(
            "/api/auth/signup",
            json={
                "full_name": name,
                "email": f"{role}{counter['n']}@test.lk",
                "password": "secret123",
                "role": role,
                "agree_terms": True,
            },
        )
        assert response.status_code == 201, response.text
        return auth_headers(response.json()["token"])

    return _signup


@pytest.fixture
def candidate(signup):
    return signup("candidate", "Test Candidate")


@pytest.fixture
def recruiter(client):
    """The seeded demo recruiter, who owns all sample jobs."""
    response = client.post(
        "/api/auth/login",
        json={"email": "recruiter@careermatch.demo", "password": DEMO_PASSWORD},
    )
    return auth_headers(response.json()["token"])


@pytest.fixture
def upload_resume(client):
    def _upload(headers, content=SAMPLE_RESUME, filename="resume.txt"):
        response = client.post(
            "/api/resumes",
            headers=headers,
            files={"file": (filename, content, "text/plain")},
        )
        assert response.status_code == 200, response.text
        return response.json()

    return _upload
