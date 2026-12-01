from app.generator import UsernameGenerator


def test_generates_valid_unique_usernames() -> None:
    generator = UsernameGenerator(seed=42).generate("brandable")
    values = [next(generator) for _ in range(20)]

    assert len(values) == len(set(values))
    assert all(5 <= len(value) <= 32 for value in values)
    assert all(value.replace("_", "").isalnum() for value in values)


def test_numeric_generator_produces_digits() -> None:
    generator = UsernameGenerator(seed=1).generate("numeric")
    assert all(next(generator).isdigit() for _ in range(10))


def test_finite_strategies_do_not_exhaust_early() -> None:
    for category in ("premium", "brandable", "dictionary", "numeric", "mixed"):
        generator = UsernameGenerator(seed=7).generate(category)
        values = [next(generator) for _ in range(200)]
        assert len(values) == len(set(values))
