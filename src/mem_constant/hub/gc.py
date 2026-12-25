"""Small deterministic GC stub: drop expired claims."""

from __future__ import annotations

import sqlite3
import time


def collect(conn: sqlite3.Connection, now: float | None = None) -> int:
    now = time.time() if now is None else now
    cur = conn.execute("DELETE FROM claims WHERE expires_at <= ?", (now,))
    conn.commit()
    return int(cur.rowcount or 0)
