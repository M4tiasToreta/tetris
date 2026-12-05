"""Test doubles shared by the test suite."""

from tetris.domain.board import Board
from tetris.domain.position import Position
from tetris.domain.tetromino import Tetromino


class FixedSequence:
    """Deals the given tetrominoes in order, then O pieces forever."""

    def __init__(self, *tetrominoes: Tetromino) -> None:
        self._queue = list(tetrominoes)

    def take(self) -> Tetromino:
        return self._queue.pop(0) if self._queue else Tetromino.O

    def preview(self, count: int) -> list[Tetromino]:
        return (self._queue + [Tetromino.O] * count)[:count]


def board_from(*rows: str) -> Board:
    """Build a board from its bottom rows: '#' is a locked block, '.' is empty."""
    board = Board()
    first = board.height - len(rows)
    for offset, row in enumerate(rows):
        assert len(row) == board.width, row
        cells = {Position(first + offset, col) for col, char in enumerate(row) if char == "#"}
        board.lock(cells, Tetromino.Z)
    return board


# A T-spin double slot: an overhang at (19, 3) over a T-shaped hole.
TSD_SLOT = (
    "...#......",
    "###...####",
    "####.#####",
)
