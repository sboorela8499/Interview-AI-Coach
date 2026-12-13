import json
import sqlite3
from datetime import date

from app.services.stats_service import streak
from app.store.sqlite_store import SessionStore

OTHER = {"X-Client-Id": "22222222-2222-2222-2222-222222222222"}
REPORT = json.dumps(
    {"score": 80, "strengths": [], "improvements": [], "revise_topics": ["Closures"]}
)


def test_sessions_and_stats(client, groq, finished_session):
    assert client.get("/api/v1/sessions").json()[0]["status"] == "awaiting_report"
    groq.replies = [REPORT]
    client.post(f"/api/v1/interviews/{finished_session}/report")
    row = client.get("/api/v1/sessions").json()[0]
    assert (row["status"], row["score"], row["answered"]) == ("completed", 80, 6)
    stats = client.get("/api/v1/stats").json()
    assert stats["average_score"] == 80 and stats["pass_rate"] == 100
    assert stats["streak_days"] == 1 and stats["revise_topics"] == ["Closures"]
    assert stats["by_topic"] == [{"name": "DSA", "average": 80, "count": 1}]
    state = client.get(f"/api/v1/interviews/{finished_session}").json()
    assert state["report"]["score"] == 80 and len(state["questions"]) == 6


def test_empty_stats(client):
    stats = client.get("/api/v1/stats").json()
    assert stats["average_score"] is None and stats["trend"] == []


def test_other_client_cannot_see_or_delete(client, finished_session):
    assert client.get("/api/v1/sessions", headers=OTHER).json() == []
    url = f"/api/v1/interviews/{finished_session}"
    assert client.get(url, headers=OTHER).status_code == 404
    assert client.delete(url, headers=OTHER).status_code == 404
    assert client.delete(url).status_code == 204
    assert client.get(url).status_code == 404


def test_client_id_required(client):
    assert client.get("/api/v1/sessions", headers={"X-Client-Id": "abc"}).status_code == 422


def test_bookmarks(client):
    assert client.get("/api/v1/questions").json() == []
    client.post("/api/v1/interviews", json={"topic": "SQL", "difficulty": "Easy"})
    q = client.get("/api/v1/questions").json()
    assert len(q) == 6 and client.get("/api/v1/questions", headers=OTHER).json() == []
    first = client.post("/api/v1/bookmarks", json=q[0])
    assert first.status_code == 201
    assert client.post("/api/v1/bookmarks", json=q[0]).json()["id"] == first.json()["id"]
    assert len(client.get("/api/v1/bookmarks").json()) == 1
    assert client.get("/api/v1/bookmarks", headers=OTHER).json() == []
    assert client.post("/api/v1/bookmarks", json=q[0], headers=OTHER).status_code == 422
    bad = {**q[0], "question": "made up"}
    assert client.post("/api/v1/bookmarks", json=bad).status_code == 422
    assert client.delete(f"/api/v1/bookmarks/{first.json()['id']}").status_code == 204
    assert client.get("/api/v1/bookmarks").json() == []


def test_streak():
    today = date(2026, 12, 13)
    assert streak(set(), today) == 0
    assert streak({date(2026, 12, 12), date(2026, 12, 11)}, today) == 2
    assert streak({date(2026, 12, 10)}, today) == 0


def test_old_database_is_migrated(tmp_path):
    path = str(tmp_path / "old.db")
    with sqlite3.connect(path) as db:
        db.execute(
            "CREATE TABLE sessions (id TEXT PRIMARY KEY, topic TEXT, difficulty TEXT,"
            " questions TEXT, answers TEXT, report TEXT, created_at TEXT, updated_at TEXT)"
        )
    store = SessionStore(path)
    store.create("s", "c", "Python", "Easy", [{"type": "mcq", "text": "q"}])
    assert store.get("s", "c")["topic"] == "Python"
