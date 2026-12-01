from __future__ import annotations

from dataclasses import dataclass

from app.models import ScoreBreakdown


@dataclass(frozen=True)
class MarketEstimate:
    low_ton: int
    high_ton: int
    confidence: str
    segment: str

    @property
    def display(self) -> str:
        if self.low_ton == self.high_ton:
            return f"~{self.low_ton} TON"
        return f"{self.low_ton}-{self.high_ton} TON"


def score_out_of_ten(score: int) -> float:
    return round(max(0, min(100, score)) / 10, 1)


def estimate_market_value(username: str, score: ScoreBreakdown) -> MarketEstimate:
    """Return a conservative heuristic range, not a listing or guaranteed sale price."""
    value = username.lower().lstrip("@")
    length = len(value)

    if length <= 4:
        base_low, base_high = 2_500, 8_000
        segment = "4-character collectible"
    elif score.category == "dictionary" and length <= 6:
        base_low, base_high = 250, 3_000
        segment = "short dictionary"
    elif score.category == "dictionary":
        base_low, base_high = 80, 600
        segment = "dictionary"
    elif score.category in {"numeric", "pattern"} and length <= 6:
        base_low, base_high = 40, 350
        segment = "short pattern"
    elif score.category == "mixed":
        base_low, base_high = 8, 35
        segment = "letters and digits"
    elif length <= 6:
        base_low, base_high = 10, 45
        segment = "short brandable"
    else:
        base_low, base_high = 5, 20
        segment = "brandable"

    quality = max(0.65, min(2.2, score.total / 55))
    commercial_factor = 0.75 + score.commercial / 200
    low = max(1, round(base_low * quality * commercial_factor))
    high = max(low + 1, round(base_high * quality * commercial_factor))

    confidence = "medium" if score.category == "dictionary" else "low"
    return MarketEstimate(low, high, confidence, segment)
