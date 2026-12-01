from app.scoring import classify_username, score_username


def test_score_is_bounded() -> None:
    for value in ("ocean", "velora", "77777", "abcba", "trade88", "a_b_c"):
        score = score_username(value)
        assert 0 <= score.total <= 100


def test_classification() -> None:
    assert classify_username("ocean") == "dictionary"
    assert classify_username("77777") == "numeric"
    assert classify_username("trade88") == "mixed"
    assert classify_username("abcba") == "pattern"


def test_short_clean_name_beats_long_underscore_name() -> None:
    assert score_username("novax").total > score_username("long_name_with_many_parts").total
