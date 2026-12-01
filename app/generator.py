from __future__ import annotations

import random
import string
from collections.abc import Iterator


PREFIXES = ("neo", "zen", "nova", "luma", "velo", "aero", "meta", "hyper", "prime", "orbit")
ROOTS = ("pay", "bit", "coin", "cloud", "data", "trade", "market", "vault", "link", "flow", "pixel", "wave")
SUFFIXES = ("ai", "x", "io", "lab", "hub", "app", "pro", "box")
ONSETS = ("b", "br", "c", "d", "dr", "f", "fl", "g", "gr", "k", "l", "m", "n", "p", "pr", "r", "s", "st", "t", "tr", "v", "z")
NUCLEI = ("a", "e", "i", "o", "u", "ae", "ai", "io", "oa")
CODAS = ("", "l", "m", "n", "r", "s", "x")


class UsernameGenerator:
    def __init__(self, seed: int | None = None) -> None:
        self.random = random.Random(seed)

    def generate(self, category: str = "brandable") -> Iterator[str]:
        seen: set[str] = set()
        while True:
            candidate = self._candidate(category)
            if 5 <= len(candidate) <= 32 and candidate not in seen:
                seen.add(candidate)
                yield candidate

    def _candidate(self, category: str) -> str:
        match category:
            case "premium":
                return self._premium()
            case "numeric":
                return self._numeric()
            case "pattern":
                return self._pattern()
            case "mixed":
                return self._mixed()
            case "dictionary":
                return self._dictionary()
            case _:
                return self._brandable()

    def _brandable(self) -> str:
        patterns = (
            lambda: self.random.choice(PREFIXES) + self.random.choice(ROOTS),
            lambda: self.random.choice(ROOTS) + self.random.choice(SUFFIXES),
            lambda: self.random.choice(PREFIXES) + self.random.choice(SUFFIXES),
            lambda: self.random.choice(PREFIXES) + self.random.choice(ROOTS) + str(self.random.randint(1, 999)),
        )
        return self.random.choice(patterns)()

    def _premium(self) -> str:
        syllables = self.random.choice((2, 2, 2, 3))
        value = "".join(
            self.random.choice(ONSETS)
            + self.random.choice(NUCLEI)
            + self.random.choice(CODAS)
            for _ in range(syllables)
        )
        if len(value) > 9:
            value = value[:9].rstrip("_")
        return value

    def _dictionary(self) -> str:
        root = self.random.choice(ROOTS)
        ending = self.random.choice(SUFFIXES)
        if self.random.random() < 0.45:
            return root + ending
        return root + ending + str(self.random.randint(1, 9999))

    def _numeric(self) -> str:
        digit = self.random.choice(string.digits[1:])
        patterns = (
            digit * self.random.randint(5, 10),
            "123" + digit * 2 + str(self.random.randint(0, 999)),
            digit + "789" + digit + str(self.random.randint(0, 999)),
            digit * 2 + self.random.choice(("777", "888", "999")) + str(self.random.randint(0, 999)),
        )
        return self.random.choice(patterns)

    def _mixed(self) -> str:
        root = self.random.choice(ROOTS)
        number = self.random.choice(("7", "77", "88", "24", "365", "360"))
        tail = "" if self.random.random() < 0.5 else str(self.random.randint(1, 9999))
        return root + number + tail

    def _pattern(self) -> str:
        half = "".join(self.random.choices(string.ascii_lowercase, k=self.random.randint(2, 3)))
        return half + self.random.choice(string.ascii_lowercase) + half[::-1]
