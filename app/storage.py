from __future__ import annotations

import sqlite3
from pathlib import Path

from app.models import CheckResult
from app.scoring import score_username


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
        columns = {row["name"] for row in self.connection.execute("PRAGMA table_info(checks)")}
        additions = {
            "rarity": "INTEGER",
            "dictionary_value": "INTEGER",
            "brevity": "INTEGER",
            "memorability": "INTEGER",
            "commercial": "INTEGER",
            "visual": "INTEGER",
            "source": "TEXT NOT NULL DEFAULT 'manual'",
        }
        for name, definition in additions.items():
            if name not in columns:
                self.connection.execute(f"ALTER TABLE checks ADD COLUMN {name} {definition}")
        old_rows = self.connection.execute(
            "SELECT id, username FROM checks WHERE rarity IS NULL"
        ).fetchall()
        for row in old_rows:
            score = score_username(row["username"])
            self.connection.execute(
                """
                UPDATE checks SET rarity=?, dictionary_value=?, brevity=?, memorability=?,
                    commercial=?, visual=? WHERE id=?
                """,
                (score.rarity, score.dictionary_value, score.brevity, score.memorability,
                 score.commercial, score.visual, row["id"]),
            )
        self.connection.commit()

    def save(self, result: CheckResult, source: str = "manual") -> None:
        self.connection.execute(
            """
            INSERT INTO checks(
                username, status, score, category, rarity, dictionary_value,
                brevity, memorability, commercial, visual, source
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (result.username, result.availability.value, result.score.total, result.score.category,
             result.score.rarity, result.score.dictionary_value, result.score.brevity,
             result.score.memorability, result.score.commercial, result.score.visual, source),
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

    def available_history(self, limit: int = 20, offset: int = 0) -> list[sqlite3.Row]:
        return self.connection.execute(
            """
            SELECT username, MAX(score) AS score, category, MAX(checked_at) AS checked_at,
                   MAX(source) AS source
            FROM checks WHERE status = 'available'
            GROUP BY username, category
            ORDER BY checked_at DESC, score DESC LIMIT ? OFFSET ?
            """,
            (limit, offset),
        ).fetchall()

    def available_count(self) -> int:
        row = self.connection.execute(
            "SELECT COUNT(DISTINCT username) AS count FROM checks WHERE status='available'"
        ).fetchone()
        return int(row["count"])

    def summary(self) -> dict[str, object]:
        totals = self.connection.execute(
            """
            SELECT COUNT(*) AS checks,
                   COUNT(DISTINCT CASE WHEN status='available' THEN username END) AS available,
                   COUNT(DISTINCT CASE WHEN status='collectible' THEN username END) AS collectible,
                   ROUND(AVG(CASE WHEN status='available' THEN score END), 1) AS average_score
            FROM checks
            """
        ).fetchone()
        categories = self.connection.execute(
            """
            SELECT category, COUNT(DISTINCT username) AS count, ROUND(AVG(score), 1) AS average
            FROM checks WHERE status='available'
            GROUP BY category ORDER BY count DESC, average DESC
            """
        ).fetchall()
        leaders: dict[str, sqlite3.Row | None] = {}
        for metric in ("score", "rarity", "brevity", "memorability", "commercial", "visual"):
            leaders[metric] = self.connection.execute(
                f"""
                SELECT username, MAX({metric}) AS value FROM checks
                WHERE status='available' GROUP BY username ORDER BY value DESC LIMIT 1
                """
            ).fetchone()
        return {"totals": totals, "categories": categories, "leaders": leaders}

    def has_checked(self, username: str) -> bool:
        return self.connection.execute(
            "SELECT 1 FROM checks WHERE username=? LIMIT 1", (username,)
        ).fetchone() is not None

    def passive_checks_today(self) -> int:
        row = self.connection.execute(
            """
            SELECT COUNT(*) AS count FROM checks
            WHERE source='passive' AND checked_at >= datetime('now', 'start of day')
            """
        ).fetchone()
        return int(row["count"])

    def close(self) -> None:
        self.connection.close()
