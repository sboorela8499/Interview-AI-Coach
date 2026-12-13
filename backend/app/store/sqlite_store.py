import json
from datetime import datetime, timedelta, timezone

from app.schemas.report import Report
from app.store.database import Database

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
    def __init__(self, database: Database | str):
        self._db = Database(database) if isinstance(database, str) else database
        self._db.execute(_SCHEMA)
        self._db.execute(_BOOKMARKS)
        if not self._db.postgres:
            columns = {r["name"] for r in self._db.execute("PRAGMA table_info(sessions)").rows}
            if "client_id" not in columns:  # database created before client ids
                self._db.execute("ALTER TABLE sessions ADD COLUMN client_id TEXT NOT NULL DEFAULT ''")

    def reassign(self, old_owner: str, new_owner: str) -> None:
        """Move everything one owner saved to another."""
        with self._db.transaction():
            self._db.execute(
                "UPDATE sessions SET client_id = ? WHERE client_id = ?", (new_owner, old_owner)
            )
            self._db.execute(  # a question bookmarked by both stays with the new owner
                "UPDATE bookmarks SET client_id = ? WHERE client_id = ? AND question NOT IN "
                "(SELECT question FROM bookmarks WHERE client_id = ?)",
                (new_owner, old_owner, new_owner),
            )

    def purge_older_than(self, days: int) -> None:
        cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
        self._db.execute("DELETE FROM sessions WHERE updated_at < ?", (cutoff,))

    def create(
        self, session_id: str, client_id: str, topic: str, difficulty: str, questions: list[dict]
    ) -> None:
        now = _now()
        self._db.execute(
            "INSERT INTO sessions (id, topic, difficulty, questions, answers, report,"
            " created_at, updated_at, client_id) VALUES (?, ?, ?, ?, '[]', NULL, ?, ?, ?)",
            (session_id, topic, difficulty, json.dumps(questions), now, now, client_id),
        )

    @staticmethod
    def _to_session(row) -> dict:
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
        row = self._db.execute(
            "SELECT * FROM sessions WHERE id = ? AND client_id = ?", (session_id, client_id)
        ).one()
        return self._to_session(row) if row else None

    def list_sessions(self, client_id: str) -> list[dict]:
        """Newest first."""
        rows = self._db.execute(
            "SELECT * FROM sessions WHERE client_id = ? ORDER BY created_at DESC", (client_id,)
        ).rows
        return [self._to_session(r) for r in rows]

    def delete(self, session_id: str, client_id: str) -> bool:
        return self._db.execute(
            "DELETE FROM sessions WHERE id = ? AND client_id = ?", (session_id, client_id)
        ).rowcount > 0

    def add_bookmark(
        self, bookmark_id: str, client_id: str, topic: str, difficulty: str, question: str
    ) -> dict:
        """Idempotent: bookmarking a question twice returns the existing row."""
        self._db.execute(
            "INSERT INTO bookmarks (id, client_id, topic, difficulty, question, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT (client_id, question) DO NOTHING",
            (bookmark_id, client_id, topic, difficulty, question, _now()),
        )
        return dict(
            self._db.execute(
                "SELECT * FROM bookmarks WHERE client_id = ? AND question = ?", (client_id, question)
            ).one()
        )

    def list_bookmarks(self, client_id: str) -> list[dict]:
        rows = self._db.execute(
            "SELECT * FROM bookmarks WHERE client_id = ? ORDER BY created_at DESC", (client_id,)
        ).rows
        return [dict(r) for r in rows]

    def delete_bookmark(self, bookmark_id: str, client_id: str) -> bool:
        return self._db.execute(
            "DELETE FROM bookmarks WHERE id = ? AND client_id = ?", (bookmark_id, client_id)
        ).rowcount > 0

    def add_answer(self, session_id: str, expected_count: int, answer: dict) -> bool:
        """Append an answer only if exactly `expected_count` answers exist (guards races)."""
        row = self._db.execute("SELECT answers FROM sessions WHERE id = ?", (session_id,)).one()
        if row is None:
            return False
        answers = json.loads(row["answers"])
        if len(answers) != expected_count:
            return False
        answers.append(answer)
        # Compare-and-set: writes nothing if another request got there first.
        return self._db.execute(
            "UPDATE sessions SET answers = ?, updated_at = ? WHERE id = ? AND answers = ?",
            (json.dumps(answers), _now(), session_id, row["answers"]),
        ).rowcount > 0

    def save_report(self, session_id: str, report: Report) -> None:
        self._db.execute(
            "UPDATE sessions SET report = ?, updated_at = ? WHERE id = ?",
            (report.model_dump_json(), _now(), session_id),
        )
