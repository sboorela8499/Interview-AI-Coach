import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_service
from app.core.config import Settings
from app.main import app
from app.services.interview_service import InterviewService
from app.services.question_bank import StaticQuestionBank
from app.store.sqlite_store import SessionStore


CLIENT_ID = "11111111-1111-1111-1111-111111111111"


CODE = {"code": "def solve(): return 1", "language": "python"}


class FakeGroq:
    """Returns queued replies. An Exception in the queue is raised instead."""

    def __init__(self):
        self.replies: list = []
        self.calls = 0

    async def complete(self, system: str, user: str) -> str:
        self.calls += 1
        item = self.replies.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


@pytest.fixture
def groq():
    return FakeGroq()


@pytest.fixture
def client(groq):
    settings = Settings(groq_api_key="test", database_path=":memory:")
    svc = InterviewService(settings, StaticQuestionBank(), SessionStore(":memory:"), groq)
    app.dependency_overrides[get_service] = lambda: svc
    yield TestClient(app, raise_server_exceptions=False, headers={"X-Client-Id": CLIENT_ID})
    app.dependency_overrides.clear()


@pytest.fixture
def finished_session(client):
    """A finished coding interview, which is the kind scored by the model."""
    sid = client.post("/api/v1/interviews", json={"topic": "DSA", "difficulty": "Easy"}).json()[
        "session_id"
    ]
    for _ in range(6):
        client.post(f"/api/v1/interviews/{sid}/answers", json=CODE)
    return sid
