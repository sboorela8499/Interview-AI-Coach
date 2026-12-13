import sqlite3
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app.negotiation.schemas import Negotiation

_SCHEMA = """
CREATE TABLE IF NOT EXISTS negotiations (
    id TEXT PRIMARY KEY,
    client_id TEXT NOT NULL,
    data TEXT NOT NULL,
    updated_at TEXT NOT NULL
)
"""


class NegotiationRepository:
    def __init__(self, path: str):
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._lock = threading.Lock()
        with self._lock, self._conn:
            self._conn.execute(_SCHEMA)

    def save(self, client_id: str, n: Negotiation) -> None:
        with self._lock, self._conn:
            self._conn.execute(
                "INSERT INTO negotiations (id, client_id, data, updated_at) VALUES (?, ?, ?, ?) "
                "ON CONFLICT(id) DO UPDATE SET data = excluded.data, updated_at = excluded.updated_at",
                (n.id, client_id, n.model_dump_json(), datetime.now(timezone.utc).isoformat()),
            )

    def get(self, client_id: str, negotiation_id: str) -> Negotiation | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT data FROM negotiations WHERE id = ? AND client_id = ?",
                (negotiation_id, client_id),
            ).fetchone()
        return Negotiation.model_validate_json(row[0]) if row else None

    def purge_older_than(self, days: int) -> None:
        cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
        with self._lock, self._conn:
            self._conn.execute("DELETE FROM negotiations WHERE updated_at < ?", (cutoff,))
