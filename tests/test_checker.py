import asyncio

from app.checker import UsernameChecker
from app.models import Availability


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
