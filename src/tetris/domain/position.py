from dataclasses import dataclass


@dataclass(frozen=True, slots=True, order=True)
class Position:
    """A cell on the board: row 0 is the top hidden row, col 0 the left wall."""

    row: int
    col: int

    def __add__(self, other: "Position") -> "Position":
        return Position(self.row + other.row, self.col + other.col)
