from __future__ import annotations

import asyncio
import re
import time

from telethon import TelegramClient, functions
from telethon.errors import (
    FloodWaitError,
    RPCError,
    UsernameInvalidError,
    UsernameNotOccupiedError,
    UsernameOccupiedError,
    UsernamePurchaseAvailableError,
)

from app.models import Availability, CheckResult
from app.scoring import score_username


USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{5,32}$")


class UsernameChecker:
    def __init__(self, client: TelegramClient, delay_seconds: float = 1.5) -> None:
        self.client = client
        self.delay_seconds = delay_seconds
        self._lock = asyncio.Lock()
        self._last_check = 0.0

    async def check(self, username: str) -> CheckResult:
        value = username.strip().lstrip("@").lower()
        score = score_username(value)
        if not USERNAME_RE.fullmatch(value):
            return CheckResult(value, Availability.INVALID, score, "Use 5-32 Latin letters, digits or underscores.")

        async with self._lock:
            elapsed = time.monotonic() - self._last_check
            if elapsed < self.delay_seconds:
                await asyncio.sleep(self.delay_seconds - elapsed)
            try:
                available = await self.client(functions.account.CheckUsernameRequest(value))
                status = Availability.AVAILABLE if available else Availability.OCCUPIED
                detail = ""
            except FloodWaitError as exc:
                status = Availability.ERROR
                detail = f"Telegram rate limit: retry after {exc.seconds} seconds."
            except UsernameNotOccupiedError:
                status = Availability.AVAILABLE
                detail = ""
            except UsernamePurchaseAvailableError:
                status = Availability.COLLECTIBLE
                detail = "Available for purchase on Fragment, not free registration."
            except UsernameOccupiedError:
                status = Availability.OCCUPIED
                detail = ""
            except UsernameInvalidError:
                status = Availability.INVALID
                detail = "Telegram rejected this username format."
            except RPCError as exc:
                error = f"{getattr(exc, 'message', '')} {exc}".upper()
                if "USERNAME_PURCHASE_AVAILABLE" in error:
                    status = Availability.COLLECTIBLE
                    detail = "Available for purchase on Fragment, not free registration."
                elif "USERNAME_NOT_OCCUPIED" in error or "NOBODY IS USING THIS USERNAME" in error:
                    status = Availability.AVAILABLE
                    detail = ""
                elif "USERNAME_OCCUPIED" in error:
                    status = Availability.OCCUPIED
                    detail = ""
                elif "USERNAME_INVALID" in error:
                    status = Availability.INVALID
                    detail = "Telegram rejected this username format."
                else:
                    status = Availability.ERROR
                    detail = str(exc)
            finally:
                self._last_check = time.monotonic()

        return CheckResult(value, status, score, detail)
