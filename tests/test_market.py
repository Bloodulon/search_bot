from app.market import estimate_market_value, score_out_of_ten
from app.scoring import score_username


def test_score_is_presented_on_ten_point_scale() -> None:
    assert score_out_of_ten(58) == 5.8
    assert score_out_of_ten(100) == 10.0


def test_estimate_is_positive_range() -> None:
    score = score_username("velora")
    estimate = estimate_market_value("velora", score)

    assert estimate.low_ton >= 1
    assert estimate.high_ton > estimate.low_ton
    assert estimate.confidence in {"low", "medium"}


def test_dictionary_word_estimate_exceeds_brandable() -> None:
    dictionary = estimate_market_value("ocean", score_username("ocean"))
    brandable = estimate_market_value("velora", score_username("velora"))

    assert dictionary.low_ton > brandable.low_ton
