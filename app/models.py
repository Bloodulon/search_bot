from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class Availability(StrEnum):
    AVAILABLE = "available"
    OCCUPIED = "occupied"
    COLLECTIBLE = "collectible"
    INVALID = "invalid"
    ERROR = "error"


@dataclass(frozen=True)
class ScoreBreakdown:
    total: int
    rarity: int
    dictionary_value: int
    brevity: int
    memorability: int
    commercial: int
    visual: int
    category: str


@dataclass(frozen=True)
class CheckResult:
    username: str
    availability: Availability
    score: ScoreBreakdown
    detail: str = ""
