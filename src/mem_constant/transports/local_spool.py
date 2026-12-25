"""Offline SQLite outbox with idempotent (id, revision) replay."""

from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path
from typing import Any, Optional


def default_spool_path() -> Path:
    override = os.environ.get("MEMCONST_SPOOL_PATH")
    if override:
        return Path(override)
    if os.name == "nt":
        return Path.home() / "memconst" / "spool" / "outbox.sqlite3"
    return Path.home() / ".local" / "share" / "memconst" / "spool.sqlite3"


class LocalSpoolTransport:
    """Local durable queue used when the spine is unreachable."""

    def __init__(self, path: Path | None = None) -> None:
        self._path = Path(path) if path is not None else default_spool_path()
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self._path))
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS spool (
                id TEXT NOT NULL,
                revision INTEGER NOT NULL,
                payload TEXT NOT NULL,
                PRIMARY KEY (id, revision)
            )
            """
        )
        self._conn.commit()

    @property
    def name(self) -> str:
        return "local_spool"

    def health(self) -> dict[str, Any]:
        n = self._conn.execute("SELECT COUNT(*) FROM spool").fetchone()[0]
        return {"ok": True, "transport": self.name, "entries": int(n), "path": str(self._path)}

    def put(self, key: str, value: Any) -> None:
        revision = 1
        if isinstance(value, dict) and "revision" in value:
            revision = int(value["revision"])
        payload = json.dumps(value, ensure_ascii=False)
        self._conn.execute(
            "INSERT OR REPLACE INTO spool (id, revision, payload) VALUES (?, ?, ?)",
            (key, revision, payload),
        )
        self._conn.commit()

    def get(self, key: str) -> Optional[Any]:
        row = self._conn.execute(
            "SELECT payload FROM spool WHERE id = ? ORDER BY revision DESC LIMIT 1",
            (key,),
        ).fetchone()
        if row is None:
            return None
        return json.loads(row[0])

    def pending(self) -> list[tuple[str, int, Any]]:
        rows = self._conn.execute(
            "SELECT id, revision, payload FROM spool ORDER BY id, revision"
        ).fetchall()
        return [(str(i), int(r), json.loads(p)) for i, r, p in rows]

    def close(self) -> None:
        self._conn.close()
