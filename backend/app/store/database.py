"""One small interface over SQLite (local) and Postgres (hosted, survives redeploys).

SQL is written with `?` placeholders and only uses syntax both understand.
"""

import logging
import sqlite3
import threading
from contextlib import contextmanager
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

log = logging.getLogger("app.database")


@dataclass
class Result:
    rows: list
    rowcount: int

    def one(self):
        return self.rows[0] if self.rows else None


def is_postgres(url: str) -> bool:
    return url.startswith(("postgres://", "postgresql://"))


class Database:
    def __init__(self, url: str):
        self.postgres = is_postgres(url)
        self._url = url
        self._lock = threading.RLock()
        self._in_transaction = False
        if not self.postgres and url != ":memory:":
            Path(url).parent.mkdir(parents=True, exist_ok=True)
        self._conn = self._connect()

    def _connect(self):
        if self.postgres:
            import psycopg
            from psycopg.rows import dict_row

            # prepare_threshold=None keeps connection poolers (such as Neon's) happy.
            return psycopg.connect(self._url, autocommit=True, row_factory=dict_row, prepare_threshold=None)
        conn = sqlite3.connect(self._url, check_same_thread=False, isolation_level=None)
        conn.row_factory = sqlite3.Row
        return conn

    def _run(self, sql: str, params: tuple) -> Result:
        cursor = self._conn.execute(sql.replace("?", "%s") if self.postgres else sql, params)
        rows = cursor.fetchall() if cursor.description else []
        return Result(rows, cursor.rowcount)

    def execute(self, sql: str, params: tuple = ()) -> Result:
        with self._lock:
            try:
                return self._run(sql, params)
            except Exception:
                # Hosted databases close idle connections: reconnect once.
                if not (self.postgres and self._conn.closed) or self._in_transaction:
                    raise
                log.warning("Database connection lost; reconnecting")
                self._conn = self._connect()
                return self._run(sql, params)

    @contextmanager
    def transaction(self):
        with self._lock:
            self.execute("BEGIN")
            self._in_transaction = True
            try:
                yield self
                self._run("COMMIT", ())
            except BaseException:
                if not (self.postgres and self._conn.closed):
                    self._run("ROLLBACK", ())
                raise
            finally:
                self._in_transaction = False


@lru_cache
def shared_database(url: str) -> Database:
    """One connection per database, shared by every store."""
    return Database(url)
