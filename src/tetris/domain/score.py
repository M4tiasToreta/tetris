from dataclasses import dataclass

LINES_PER_LEVEL = 10
_LINE_CLEAR_POINTS = {0: 0, 1: 100, 2: 300, 3: 500, 4: 800}


@dataclass(frozen=True, slots=True)
class Score:
    """Points, cleared lines and the level they lead to (guideline scoring)."""

    points: int = 0
    lines: int = 0

    @property
    def level(self) -> int:
        return 1 + self.lines // LINES_PER_LEVEL

    @property
    def gravity_interval_ms(self) -> int:
        """Time for the active piece to fall one row (guideline gravity curve)."""
        seconds = (0.8 - (self.level - 1) * 0.007) ** (self.level - 1)
        return max(1, round(seconds * 1000))

    def after_line_clear(self, rows: int) -> "Score":
        return Score(self.points + _LINE_CLEAR_POINTS[rows] * self.level, self.lines + rows)

    def after_soft_drop(self, rows: int) -> "Score":
        return Score(self.points + rows, self.lines)

    def after_hard_drop(self, rows: int) -> "Score":
        return Score(self.points + 2 * rows, self.lines)
