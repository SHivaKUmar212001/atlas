from __future__ import annotations

import hashlib
import json
import logging
import sqlite3
import time
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


class AuditLog:
    def __init__(self, db_path: str | Path):
        self._db_path = Path(db_path)
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self._db_path))
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("""
            CREATE TABLE IF NOT EXISTS audit (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts REAL NOT NULL,
                action TEXT NOT NULL,
                params TEXT,
                result_summary TEXT,
                prev_hash TEXT,
                row_hash TEXT NOT NULL
            )
        """)
        self._conn.commit()
        self._last_hash = self._get_last_hash()

    def _get_last_hash(self) -> str:
        row = self._conn.execute(
            "SELECT row_hash FROM audit ORDER BY id DESC LIMIT 1"
        ).fetchone()
        return row[0] if row else "genesis"

    def _compute_hash(self, ts: float, action: str, params: str, prev_hash: str) -> str:
        payload = f"{ts}|{action}|{params}|{prev_hash}"
        return hashlib.sha256(payload.encode()).hexdigest()[:32]

    def log(self, action: str, params: dict[str, Any] | None = None, result_summary: str = ""):
        ts = time.time()
        params_json = json.dumps(params or {}, default=str)
        row_hash = self._compute_hash(ts, action, params_json, self._last_hash)
        self._conn.execute(
            "INSERT INTO audit (ts, action, params, result_summary, prev_hash, row_hash) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (ts, action, params_json, result_summary[:500], self._last_hash, row_hash),
        )
        self._conn.commit()
        self._last_hash = row_hash
        logger.debug("audit: %s %s -> %s", action, params_json[:80], row_hash[:8])

    def close(self):
        self._conn.close()
