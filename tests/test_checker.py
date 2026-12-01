import asyncio

from app.checker import UsernameChecker
from app.models import Availability
from telethon.errors import UsernameNotOccupiedError


class FakeClient:
    async def __call__(self, request: object) -> bool:
        return True


def test_numeric_candidate_reaches_telegram_check() -> None:
    checker = UsernameChecker(FakeClient(), delay_seconds=0)
    result = asyncio.run(checker.check("77777"))

    assert result.availability is Availability.AVAILABLE


def test_invalid_characters_are_rejected_locally() -> None:
    checker = UsernameChecker(FakeClient(), delay_seconds=0)
    result = asyncio.run(checker.check("bad-name"))

    assert result.availability is Availability.INVALID


class AvailableByErrorClient:
    async def __call__(self, request: object) -> bool:
        raise UsernameNotOccupiedError(request)


def test_username_not_occupied_error_means_available() -> None:
    checker = UsernameChecker(AvailableByErrorClient(), delay_seconds=0)
    result = asyncio.run(checker.check("velora"))

    assert result.availability is Availability.AVAILABLE
