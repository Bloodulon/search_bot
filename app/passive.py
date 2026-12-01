from __future__ import annotations

import asyncio
import logging

from aiogram import Bot
from aiogram.types import BufferedInputFile

from app.cards import render_result_card
from app.checker import UsernameChecker
from app.generator import UsernameGenerator
from app.market import estimate_market_value, score_out_of_ten
from app.models import Availability
from app.scoring import score_username
from app.storage import Storage


logger = logging.getLogger(__name__)


class PassiveHunter:
    def __init__(
        self,
        bot: Bot,
        checker: UsernameChecker,
        generator: UsernameGenerator,
        storage: Storage,
        recipients: frozenset[int],
        interval_seconds: int,
        batch_size: int,
        daily_limit: int,
        min_score: int,
    ) -> None:
        self.bot = bot
        self.checker = checker
        self.generator = generator
        self.storage = storage
        self.recipients = recipients
        self.interval_seconds = interval_seconds
        self.batch_size = batch_size
        self.daily_limit = daily_limit
        self.min_score = min_score
        self._candidates = generator.generate("premium")

    def _ranked_candidates(self, count: int) -> list[str]:
        pool: set[str] = set()
        attempts = 0
        while len(pool) < max(100, count * 30) and attempts < 2_000:
            candidate = next(self._candidates)
            attempts += 1
            if not self.storage.has_checked(candidate):
                pool.add(candidate)
        return sorted(pool, key=lambda value: score_username(value).total, reverse=True)[:count]

    async def run_once(self) -> None:
        remaining = self.daily_limit - self.storage.passive_checks_today()
        if remaining <= 0:
            logger.info("Passive hunt daily limit reached")
            return

        for candidate in self._ranked_candidates(min(self.batch_size, remaining)):
            result = await self.checker.check(candidate)
            self.storage.save(result, source="passive")
            if result.availability is Availability.ERROR:
                logger.warning("Passive hunt stopped after Telegram error: %s", result.detail)
                return
            if result.availability is not Availability.AVAILABLE or result.score.total < self.min_score:
                continue

            caption = (
                "Passive Hunt\n\n"
                f"@{result.username} / {score_out_of_ten(result.score.total):.1f}/10\n"
                f"Свободен / {result.score.category}\n"
                f"Ориентир: {estimate_market_value(result.username, result.score).display}"
            )
            for chat_id in self.recipients:
                try:
                    await self.bot.send_photo(
                        chat_id,
                        BufferedInputFile(
                            await asyncio.to_thread(render_result_card, result),
                            filename=f"{result.username}.png",
                        ),
                        caption=caption,
                    )
                except Exception:
                    logger.exception("Failed to send passive result to %s", chat_id)

    async def run_forever(self) -> None:
        if not self.recipients:
            logger.warning("Passive hunt disabled because ALLOWED_USER_IDS is empty")
            return
        logger.info(
            "Passive hunt started: batch=%s interval=%ss daily_limit=%s",
            self.batch_size,
            self.interval_seconds,
            self.daily_limit,
        )
        while True:
            try:
                await self.run_once()
            except asyncio.CancelledError:
                raise
            except Exception:
                logger.exception("Passive hunt cycle failed")
            await asyncio.sleep(self.interval_seconds)
