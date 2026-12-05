from collections.abc import Iterable
from enum import Enum

from tetris.domain.position import Position
from tetris.domain.tetromino import Tetromino


class Garbage(Enum):
    """A block that rose from the bottom, sent by an opponent."""

    BLOCK = "G"


Block = Tetromino | Garbage


class Board:
    """The matrix: locked blocks, with two hidden rows on top where pieces spawn.

    An entity inside the Game aggregate; only the Game changes it.
    """

    def __init__(self, width: int = 10, visible_rows: int = 20, hidden_rows: int = 2) -> None:
        self.width = width
        self.hidden_rows = hidden_rows
        self.height = visible_rows + hidden_rows
        self._locked: dict[Position, Block] = {}

    def fits(self, cells: Iterable[Position]) -> bool:
        return all(
            0 <= cell.col < self.width and 0 <= cell.row < self.height and cell not in self._locked
            for cell in cells
        )

    def is_hidden(self, cell: Position) -> bool:
        return cell.row < self.hidden_rows

    def is_empty(self) -> bool:
        return not self._locked

    def lock(self, cells: Iterable[Position], block: Block) -> None:
        for cell in cells:
            self._locked[cell] = block

    def clear_full_rows(self) -> int:
        full = {row for row in range(self.height) if self._is_full(row)}
        if not full:
            return 0
        self._locked = {
            Position(cell.row + sum(1 for r in full if r > cell.row), cell.col): block
            for cell, block in self._locked.items()
            if cell.row not in full
        }
        return len(full)

    def push_garbage(self, rows: int, hole_col: int) -> bool:
        """Raise the stack by `rows` garbage rows with a hole; False if blocks leave the top."""
        raised = {Position(cell.row - rows, cell.col): block for cell, block in self._locked.items()}
        overflow = any(cell.row < 0 for cell in raised)
        self._locked = {cell: block for cell, block in raised.items() if cell.row >= 0}
        for row in range(self.height - rows, self.height):
            for col in range(self.width):
                if col != hole_col:
                    self._locked[Position(row, col)] = Garbage.BLOCK
        return not overflow

    def locked_cells(self) -> dict[Position, Block]:
        return dict(self._locked)

    def _is_full(self, row: int) -> bool:
        return all(Position(row, col) in self._locked for col in range(self.width))
