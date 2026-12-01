from __future__ import annotations

import math
import re

from app.models import ScoreBreakdown


COMMON_WORDS = {
    "alpha", "aura", "bank", "base", "bit", "byte", "cash", "chat",
    "cloud", "coin", "core", "data", "dream", "flow", "game", "gold",
    "hero", "lab", "link", "market", "meta", "moon", "nova", "ocean",
    "pixel", "prime", "shop", "star", "tech", "trade", "vault", "wave",
}
BRAND_SUFFIXES = ("ai", "app", "bot", "box", "hub", "io", "lab", "pay", "pro", "x")
VOWELS = set("aeiouy")


def _clamp(value: float) -> int:
    return max(0, min(100, round(value)))


def _repetition_score(value: str) -> int:
    if len(set(value)) == 1:
        return 100
    pairs = sum(a == b for a, b in zip(value, value[1:]))
    return _clamp(30 + pairs * 25)


def _sequence_score(value: str) -> int:
    digits = "0123456789"
    letters = "abcdefghijklmnopqrstuvwxyz"
    reversed_value = value[::-1]
    if value in digits or reversed_value in digits or value in letters or reversed_value in letters:
        return 95
    return 35


def _pronounceability(value: str) -> int:
    letters = [char for char in value if char.isalpha()]
    if not letters:
        return 40
    transitions = sum((a in VOWELS) != (b in VOWELS) for a, b in zip(letters, letters[1:]))
    ratio = transitions / max(1, len(letters) - 1)
    consonant_runs = max((len(run) for run in re.findall(r"[^aeiouy]+", "".join(letters))), default=0)
    return _clamp(45 + ratio * 50 - max(0, consonant_runs - 3) * 12)


def classify_username(username: str) -> str:
    value = username.lower().strip().lstrip("@")
    if value.isdigit():
        return "numeric"
    if any(char.isdigit() for char in value):
        return "mixed"
    if value in COMMON_WORDS:
        return "dictionary"
    if value == value[::-1]:
        return "pattern"
    return "brandable"


def score_username(username: str) -> ScoreBreakdown:
    value = username.lower().strip().lstrip("@")
    category = classify_username(value)
    length = len(value)

    brevity = _clamp(110 - max(0, length - 3) * 11)
    palindrome = value == value[::-1]
    repetition = _repetition_score(value)
    sequence = _sequence_score(value)
    pronounceability = _pronounceability(value)

    dictionary_value = 100 if value in COMMON_WORDS else 20
    if value.rstrip("0123456789") in COMMON_WORDS:
        dictionary_value = max(dictionary_value, 70)

    rarity = _clamp(
        brevity * 0.45
        + repetition * 0.25
        + sequence * 0.15
        + (100 if palindrome else 25) * 0.15
    )
    memorability = _clamp(
        pronounceability * 0.45
        + repetition * 0.20
        + (95 if palindrome else 45) * 0.20
        + sequence * 0.15
    )
    clean_chars = 100 - value.count("_") * 25
    visual = _clamp(clean_chars * 0.45 + repetition * 0.20 + (100 if palindrome else 55) * 0.20 + brevity * 0.15)

    brand_bonus = 20 if value.endswith(BRAND_SUFFIXES) else 0
    commercial = _clamp(dictionary_value * 0.35 + pronounceability * 0.30 + brevity * 0.20 + brand_bonus)

    weights = {
        "dictionary": (0.15, 0.30, 0.12, 0.15, 0.20, 0.08),
        "numeric": (0.28, 0.02, 0.20, 0.20, 0.18, 0.12),
        "mixed": (0.22, 0.08, 0.20, 0.18, 0.20, 0.12),
        "pattern": (0.27, 0.08, 0.16, 0.22, 0.15, 0.12),
        "brandable": (0.18, 0.14, 0.15, 0.18, 0.25, 0.10),
    }[category]
    metrics = (rarity, dictionary_value, brevity, memorability, commercial, visual)
    total = _clamp(math.fsum(weight * metric for weight, metric in zip(weights, metrics)))

    return ScoreBreakdown(
        total=total,
        rarity=rarity,
        dictionary_value=dictionary_value,
        brevity=brevity,
        memorability=memorability,
        commercial=commercial,
        visual=visual,
        category=category,
    )
