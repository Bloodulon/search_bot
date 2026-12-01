from app.cards import render_result_card
from app.models import Availability, CheckResult
from app.scoring import score_username


def test_render_result_card_is_png() -> None:
    result = CheckResult("velora", Availability.AVAILABLE, score_username("velora"))
    card = render_result_card(result)

    assert card.startswith(b"\x89PNG\r\n\x1a\n")
    assert len(card) > 10_000
