from __future__ import annotations

import sqlite3
from pathlib import Path

from app.models import CheckResult


class Storage:
    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(path)
        self.connection.row_factory = sqlite3.Row

    def initialize(self) -> None:
        self.connection.execute(
            """
            CREATE TABLE IF NOT EXISTS checks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                status TEXT NOT NULL,
                score INTEGER NOT NULL,
                category TEXT NOT NULL,
                checked_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        self.connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_checks_status_score ON checks(status, score DESC)"
        )
        self.connection.commit()

    def save(self, result: CheckResult) -> None:
        self.connection.execute(
            "INSERT INTO checks(username, status, score, category) VALUES (?, ?, ?, ?)",
            (result.username, result.availability.value, result.score.total, result.score.category),
        )
        self.connection.commit()

    def top_available(self, limit: int = 10) -> list[sqlite3.Row]:
        return self.connection.execute(
            """
            SELECT username, MAX(score) AS score, category, MAX(checked_at) AS checked_at
            FROM checks
            WHERE status = 'available'
            GROUP BY username, category
            ORDER BY score DESC, checked_at DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

    def close(self) -> None:
        self.connection.close()
