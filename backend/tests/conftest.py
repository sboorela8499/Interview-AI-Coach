import itertools
import json

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_service
from app.core.config import Settings, get_settings
from app.main import app
from app.services.interview_service import InterviewService
from app.store.sqlite_store import SessionStore


CLIENT_ID = "11111111-1111-1111-1111-111111111111"


CODE = {"code": "def solve(): return 1", "language": "python"}


_numbers = itertools.count()


def mcq_json(count: int = 6) -> str:
    items = []
    for _ in range(count):
        n = next(_numbers)
        items.append(
            {"question": f"Question {n}?", "correct_answer": f"right {n}",
             "wrong_answers": [f"a {n}", f"b {n}", f"c {n}"],
             "concept": f"Concept {n}", "explanation": "Because."}
        )
    return json.dumps({"questions": items})


def coding_json(count: int = 6) -> str:
    items = []
    for _ in range(count):
        n = next(_numbers)
        items.append(
            {"question": f"Problem {n}\nReturn the sum.", "function_name": "addAll",
             "parameters": ["inputNums"], "java_signature": "int addAll(int[] inputNums)"}
        )
    return json.dumps({"questions": items})


class FakeGroq:
    """Writes questions on demand. Reports come from `replies`; exceptions there are raised.

    Put something in `question_replies` to override the next generated set.
    """

    def __init__(self):
        self.replies: list = []
        self.question_replies: list = []
        self.question_prompts: list[str] = []
        self.calls = 0  # scoring calls only

    async def complete(self, system: str, user: str, temperature: float = 0.2) -> str:
        if system.startswith("You write technical interview questions"):
            self.question_prompts.append(user)
            if self.question_replies:
                item = self.question_replies.pop(0)
            else:
                item = coding_json() if "coding problem" in system else mcq_json()
        else:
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
    settings = Settings(groq_api_key="test", database_path=":memory:", auth_enabled=False, postgres_enabled=False)
    svc = InterviewService(settings, SessionStore(":memory:"), groq)
    app.dependency_overrides[get_service] = lambda: svc
    app.dependency_overrides[get_settings] = lambda: settings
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
