"""SQLite storage for short links. One file, no separate database server."""

import sqlite3
import threading
from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass
class Link:
    code: str
    url: str
    hits: int
    created_at: str


class CodeTakenError(Exception):
    pass


class LinkStore:
    def __init__(self, path: str) -> None:
        self._lock = threading.Lock()
        self._db = sqlite3.connect(path, check_same_thread=False)
        self._db.execute(
            """CREATE TABLE IF NOT EXISTS links (
                   code TEXT PRIMARY KEY,
                   url TEXT NOT NULL,
                   hits INTEGER NOT NULL DEFAULT 0,
                   created_at TEXT NOT NULL
               )"""
        )
        self._db.commit()

    def create(self, code: str, url: str) -> Link:
        created_at = datetime.now(timezone.utc).isoformat()
        with self._lock:
            try:
                self._db.execute(
                    "INSERT INTO links (code, url, hits, created_at) VALUES (?, ?, 0, ?)",
                    (code, url, created_at),
                )
                self._db.commit()
            except sqlite3.IntegrityError as exc:
                raise CodeTakenError(code) from exc
        return Link(code=code, url=url, hits=0, created_at=created_at)

    def get(self, code: str) -> Link | None:
        with self._lock:
            row = self._db.execute(
                "SELECT code, url, hits, created_at FROM links WHERE code = ?", (code,)
            ).fetchone()
        return Link(*row) if row else None

    def register_hit(self, code: str) -> Link | None:
        with self._lock:
            self._db.execute("UPDATE links SET hits = hits + 1 WHERE code = ?", (code,))
            self._db.commit()
        return self.get(code)

    def count(self) -> int:
        with self._lock:
            return self._db.execute("SELECT COUNT(*) FROM links").fetchone()[0]

    def ping(self) -> bool:
        try:
            with self._lock:
                self._db.execute("SELECT 1").fetchone()
            return True
        except sqlite3.Error:
            return False
