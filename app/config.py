from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    bot_token: str
    api_id: int
    api_hash: str
    phone: str | None
    session: str
    database_path: Path
    check_delay_seconds: float
    max_hunt_count: int
    allowed_user_ids: frozenset[int]


def load_settings() -> Settings:
    load_dotenv()

    missing = [
        name
        for name in ("BOT_TOKEN", "TELEGRAM_API_ID", "TELEGRAM_API_HASH")
        if not os.getenv(name)
    ]
    if missing:
        raise RuntimeError(f"Missing environment variables: {', '.join(missing)}")

    allowed_user_ids = frozenset(
        int(value.strip())
        for value in os.getenv("ALLOWED_USER_IDS", "").split(",")
        if value.strip()
    )

    return Settings(
        bot_token=os.environ["BOT_TOKEN"],
        api_id=int(os.environ["TELEGRAM_API_ID"]),
        api_hash=os.environ["TELEGRAM_API_HASH"],
        phone=os.getenv("TELEGRAM_PHONE") or None,
        session=os.getenv("TELEGRAM_SESSION", "username_hunter"),
        database_path=Path(os.getenv("DATABASE_PATH", "data/username_hunter.db")),
        check_delay_seconds=max(0.5, float(os.getenv("CHECK_DELAY_SECONDS", "1.5"))),
        max_hunt_count=max(1, min(100, int(os.getenv("MAX_HUNT_COUNT", "20")))),
        allowed_user_ids=allowed_user_ids,
    )
