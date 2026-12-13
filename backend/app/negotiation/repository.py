from datetime import datetime, timedelta, timezone

from app.negotiation.schemas import Negotiation
from app.store.database import Database

_SCHEMA = """
CREATE TABLE IF NOT EXISTS negotiations (
    id TEXT PRIMARY KEY,
    client_id TEXT NOT NULL,
    data TEXT NOT NULL,
    updated_at TEXT NOT NULL
)
"""


class NegotiationRepository:
    def __init__(self, database: Database | str):
        self._db = Database(database) if isinstance(database, str) else database
        self._db.execute(_SCHEMA)

    def save(self, client_id: str, n: Negotiation) -> None:
        self._db.execute(
            "INSERT INTO negotiations (id, client_id, data, updated_at) VALUES (?, ?, ?, ?) "
            "ON CONFLICT (id) DO UPDATE SET data = excluded.data, updated_at = excluded.updated_at",
            (n.id, client_id, n.model_dump_json(), datetime.now(timezone.utc).isoformat()),
        )

    def get(self, client_id: str, negotiation_id: str) -> Negotiation | None:
        row = self._db.execute(
            "SELECT data FROM negotiations WHERE id = ? AND client_id = ?", (negotiation_id, client_id)
        ).one()
        return Negotiation.model_validate_json(row["data"]) if row else None

    def reassign(self, old_owner: str, new_owner: str) -> None:
        self._db.execute(
            "UPDATE negotiations SET client_id = ? WHERE client_id = ?", (new_owner, old_owner)
        )

    def purge_older_than(self, days: int) -> None:
        cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
        self._db.execute("DELETE FROM negotiations WHERE updated_at < ?", (cutoff,))
