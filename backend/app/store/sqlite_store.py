import json
import sqlite3
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app.schemas.report import Report

_SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY,
    topic TEXT NOT NULL,
    difficulty TEXT NOT NULL,
    questions TEXT NOT NULL,
    answers TEXT NOT NULL,
    report TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    client_id TEXT NOT NULL DEFAULT ''
)
"""

_BOOKMARKS = """
CREATE TABLE IF NOT EXISTS bookmarks (
    id TEXT PRIMARY KEY,
    client_id TEXT NOT NULL,
    topic TEXT NOT NULL,
    difficulty TEXT NOT NULL,
    question TEXT NOT NULL,
    created_at TEXT NOT NULL,
    UNIQUE (client_id, question)
)
"""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class SessionStore:
    def __init__(self, path: str):
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._lock = threading.Lock()
        with self._lock:
            self._conn.execute(_SCHEMA)
            self._conn.execute(_BOOKMARKS)
            columns = {r["name"] for r in self._conn.execute("PRAGMA table_info(sessions)")}
            if "client_id" not in columns:  # database created before client ids
                self._conn.execute(
                    "ALTER TABLE sessions ADD COLUMN client_id TEXT NOT NULL DEFAULT ''"
                )
            self._conn.commit()

    def purge_older_than(self, days: int) -> None:
        cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
        with self._lock:
            self._conn.execute("DELETE FROM sessions WHERE updated_at < ?", (cutoff,))
            self._conn.commit()

    def create(
        self, session_id: str, client_id: str, topic: str, difficulty: str, questions: list[dict]
    ) -> None:
        now = _now()
        with self._lock:
            self._conn.execute(
                "INSERT INTO sessions (id, topic, difficulty, questions, answers, report,"
                " created_at, updated_at, client_id) VALUES (?, ?, ?, ?, '[]', NULL, ?, ?, ?)",
                (session_id, topic, difficulty, json.dumps(questions), now, now, client_id),
            )
            self._conn.commit()

    @staticmethod
    def _to_session(row: sqlite3.Row) -> dict:
        return {
            "id": row["id"],
            "topic": row["topic"],
            "difficulty": row["difficulty"],
            "questions": json.loads(row["questions"]),
            "answers": json.loads(row["answers"]),
            "report": Report(**json.loads(row["report"])) if row["report"] else None,
            "created_at": row["created_at"],
        }

    def get(self, session_id: str, client_id: str) -> dict | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM sessions WHERE id = ? AND client_id = ?", (session_id, client_id)
            ).fetchone()
        return self._to_session(row) if row else None

    def list_sessions(self, client_id: str) -> list[dict]:
        """Newest first."""
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM sessions WHERE client_id = ? ORDER BY created_at DESC", (client_id,)
            ).fetchall()
        return [self._to_session(r) for r in rows]

    def delete(self, session_id: str, client_id: str) -> bool:
        with self._lock:
            cur = self._conn.execute(
                "DELETE FROM sessions WHERE id = ? AND client_id = ?", (session_id, client_id)
            )
            self._conn.commit()
        return cur.rowcount > 0

    def add_bookmark(
        self, bookmark_id: str, client_id: str, topic: str, difficulty: str, question: str
    ) -> dict:
        """Idempotent: bookmarking a question twice returns the existing row."""
        with self._lock:
            self._conn.execute(
                "INSERT OR IGNORE INTO bookmarks VALUES (?, ?, ?, ?, ?, ?)",
                (bookmark_id, client_id, topic, difficulty, question, _now()),
            )
            self._conn.commit()
            row = self._conn.execute(
                "SELECT * FROM bookmarks WHERE client_id = ? AND question = ?",
                (client_id, question),
            ).fetchone()
        return dict(row)

    def list_bookmarks(self, client_id: str) -> list[dict]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM bookmarks WHERE client_id = ? ORDER BY created_at DESC", (client_id,)
            ).fetchall()
        return [dict(r) for r in rows]

    def delete_bookmark(self, bookmark_id: str, client_id: str) -> bool:
        with self._lock:
            cur = self._conn.execute(
                "DELETE FROM bookmarks WHERE id = ? AND client_id = ?", (bookmark_id, client_id)
            )
            self._conn.commit()
        return cur.rowcount > 0

    def add_answer(self, session_id: str, expected_count: int, answer: dict) -> bool:
        """Append an answer only if exactly `expected_count` answers exist (guards races)."""
        with self._lock:
            row = self._conn.execute(
                "SELECT answers FROM sessions WHERE id = ?", (session_id,)
            ).fetchone()
            if row is None:
                return False
            answers = json.loads(row["answers"])
            if len(answers) != expected_count:
                return False
            answers.append(answer)
            self._conn.execute(
                "UPDATE sessions SET answers = ?, updated_at = ? WHERE id = ?",
                (json.dumps(answers), _now(), session_id),
            )
            self._conn.commit()
            return True

    def save_report(self, session_id: str, report: Report) -> None:
        with self._lock:
            self._conn.execute(
                "UPDATE sessions SET report = ?, updated_at = ? WHERE id = ?",
                (report.model_dump_json(), _now(), session_id),
            )
            self._conn.commit()
