from __future__ import annotations

import asyncio
import contextlib
import logging
import sys

from aiogram import Bot
from telethon import TelegramClient

from app.bot import build_dispatcher, run_bot
from app.checker import UsernameChecker
from app.config import load_settings
from app.generator import UsernameGenerator
from app.passive import PassiveHunter
from app.storage import Storage


async def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    settings = load_settings()
    storage = Storage(settings.database_path)
    storage.initialize()

    user_client = TelegramClient(settings.session, settings.api_id, settings.api_hash)
    await user_client.connect()
    if not await user_client.is_user_authorized():
        if not sys.stdin.isatty():
            await user_client.disconnect()
            storage.close()
            raise RuntimeError(
                "Telegram session is not authorized. Run '.venv/bin/python authorize.py' interactively first."
            )
        await user_client.start(phone=settings.phone)

    checker = UsernameChecker(user_client, settings.check_delay_seconds)
    dispatcher = build_dispatcher(
        checker=checker,
        generator=UsernameGenerator(),
        storage=storage,
        max_hunt_count=settings.max_hunt_count,
        allowed_user_ids=settings.allowed_user_ids,
        passive_hunt_enabled=settings.passive_hunt_enabled,
        passive_hunt_interval_seconds=settings.passive_hunt_interval_seconds,
        passive_hunt_batch_size=settings.passive_hunt_batch_size,
        passive_hunt_daily_limit=settings.passive_hunt_daily_limit,
        passive_hunt_min_score=settings.passive_hunt_min_score,
    )
    bot = Bot(settings.bot_token)
    passive_task: asyncio.Task[None] | None = None
    if settings.passive_hunt_enabled:
        hunter = PassiveHunter(
            bot=bot,
            checker=checker,
            generator=UsernameGenerator(),
            storage=storage,
            recipients=settings.allowed_user_ids,
            interval_seconds=settings.passive_hunt_interval_seconds,
            batch_size=settings.passive_hunt_batch_size,
            daily_limit=settings.passive_hunt_daily_limit,
            min_score=settings.passive_hunt_min_score,
        )
        passive_task = asyncio.create_task(hunter.run_forever(), name="passive-hunter")

    try:
        await run_bot(bot, dispatcher)
    finally:
        if passive_task:
            passive_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await passive_task
        await bot.session.close()
        await user_client.disconnect()
        storage.close()


if __name__ == "__main__":
    asyncio.run(main())
