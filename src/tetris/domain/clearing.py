import math
from dataclasses import dataclass
from enum import Enum


class SpinKind(Enum):
    NONE = "none"
    MINI = "mini"
    FULL = "full"


_LINE_NAMES = {1: "SINGLE", 2: "DOUBLE", 3: "TRIPLE", 4: "QUAD"}


@dataclass(frozen=True, slots=True)
class LineClear:
    """What a locked piece did: rows cleared, whether it was a T-spin, perfect clear."""

    lines: int
    spin: SpinKind = SpinKind.NONE
    perfect: bool = False

    @property
    def is_difficult(self) -> bool:
        """Quads and spin clears keep back-to-back alive."""
        return self.lines == 4 or (self.lines > 0 and self.spin is not SpinKind.NONE)

    @property
    def label(self) -> str:
        spin = {SpinKind.NONE: "", SpinKind.MINI: "T-SPIN MINI", SpinKind.FULL: "T-SPIN"}[self.spin]
        lines = _LINE_NAMES.get(self.lines, "")
        return " ".join(part for part in (spin, lines) if part)


@dataclass(frozen=True, slots=True)
class Streak:
    """Combo and back-to-back counters; -1 means no streak running."""

    combo: int = -1
    back_to_back: int = -1

    def after(self, clear: LineClear) -> "Streak":
        if clear.lines == 0:
            return Streak(-1, self.back_to_back)
        back_to_back = self.back_to_back + 1 if clear.is_difficult else -1
        return Streak(self.combo + 1, back_to_back)


# tetr.io attack: lines sent, by spin kind and lines cleared.
_ATTACK = {
    SpinKind.NONE: {0: 0, 1: 0, 2: 1, 3: 2, 4: 4},
    SpinKind.MINI: {0: 0, 1: 0, 2: 1},
    SpinKind.FULL: {0: 0, 1: 2, 2: 4, 3: 6},
}
PERFECT_CLEAR_ATTACK = 10


def attack_for(clear: LineClear, streak: Streak) -> int:
    """Garbage lines sent; `streak` is the streak after this clear."""
    if clear.lines == 0:
        return 0
    base = _ATTACK[clear.spin][clear.lines]
    if clear.is_difficult and streak.back_to_back >= 1:
        base += 1
    combo = max(streak.combo, 0)
    attack = base * (1 + 0.25 * combo) if base > 0 else math.log1p(1.25 * combo)
    return math.floor(attack) + (PERFECT_CLEAR_ATTACK if clear.perfect else 0)


# Guideline scoring, before the level multiplier.
_POINTS = {
    SpinKind.NONE: {0: 0, 1: 100, 2: 300, 3: 500, 4: 800},
    SpinKind.MINI: {0: 100, 1: 200, 2: 400},
    SpinKind.FULL: {0: 400, 1: 800, 2: 1200, 3: 1600},
}
_PERFECT_CLEAR_POINTS = {1: 800, 2: 1200, 3: 1800, 4: 2000}


def modern_points(clear: LineClear, streak: Streak, level: int) -> int:
    """Guideline points for a lock; `streak` is the streak after this clear."""
    points = _POINTS[clear.spin][clear.lines]
    if clear.is_difficult and streak.back_to_back >= 1:
        points = points * 3 // 2
    if clear.lines > 0 and streak.combo >= 1:
        points += 50 * streak.combo
    if clear.perfect:
        points += _PERFECT_CLEAR_POINTS[clear.lines]
    return points * level
