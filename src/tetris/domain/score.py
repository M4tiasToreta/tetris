from dataclasses import dataclass

MAX_LEVEL = 20
POINTS_PER_LEVEL_STEP = 1000
"""Leaving level L costs POINTS_PER_LEVEL_STEP x L points, so speed follows points."""

_CLASSIC_LINE_CLEAR_POINTS = {0: 0, 1: 100, 2: 300, 3: 500, 4: 800}


@dataclass(frozen=True, slots=True)
class Score:
    """Points and cleared lines. The level, and so the speed, rises with points."""

    points: int = 0
    lines: int = 0
    start_level: int = 1

    def __post_init__(self) -> None:
        if not 1 <= self.start_level <= MAX_LEVEL:
            raise ValueError(f"start level must be between 1 and {MAX_LEVEL}")

    @property
    def level(self) -> int:
        level, needed = self.start_level, 0
        while level < MAX_LEVEL:
            needed += POINTS_PER_LEVEL_STEP * level
            if self.points < needed:
                break
            level += 1
        return level

    @property
    def gravity_interval_ms(self) -> int:
        """Time for the active piece to fall one row (guideline gravity curve)."""
        seconds = (0.8 - (self.level - 1) * 0.007) ** (self.level - 1)
        return max(1, round(seconds * 1000))

    def awarded(self, points: int, lines: int = 0) -> "Score":
        return Score(self.points + points, self.lines + lines, self.start_level)

    def after_line_clear(self, rows: int) -> "Score":
        """Classic scoring: 100 / 300 / 500 / 800 x level."""
        return self.awarded(_CLASSIC_LINE_CLEAR_POINTS[rows] * self.level, rows)

    def after_soft_drop(self, rows: int) -> "Score":
        return self.awarded(rows)

    def after_hard_drop(self, rows: int) -> "Score":
        return self.awarded(2 * rows)
