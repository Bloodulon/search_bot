from pathlib import Path

from app.models import Availability, CheckResult
from app.scoring import score_username
from app.storage import Storage


def test_history_and_summary(tmp_path: Path) -> None:
    storage = Storage(tmp_path / "test.db")
    storage.initialize()
    storage.save(CheckResult("velora", Availability.AVAILABLE, score_username("velora")))
    storage.save(
        CheckResult("zenaex", Availability.AVAILABLE, score_username("zenaex")),
        source="passive",
    )

    assert storage.available_count() == 2
    assert len(storage.available_history()) == 2
    assert storage.passive_checks_today() == 1
    assert storage.summary()["totals"]["available"] == 2
    storage.close()


def test_existing_minimal_schema_is_migrated(tmp_path: Path) -> None:
    storage = Storage(tmp_path / "old.db")
    storage.connection.execute(
        """
        CREATE TABLE checks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            status TEXT NOT NULL,
            score INTEGER NOT NULL,
            category TEXT NOT NULL,
            checked_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    storage.connection.execute(
        "INSERT INTO checks(username, status, score, category) VALUES ('velora', 'available', 55, 'brandable')"
    )
    storage.connection.commit()

    storage.initialize()

    row = storage.connection.execute("SELECT rarity, source FROM checks").fetchone()
    assert row["rarity"] is not None
    assert row["source"] == "manual"
    storage.close()
