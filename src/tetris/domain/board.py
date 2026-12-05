from collections.abc import Iterable

from tetris.domain.position import Position
from tetris.domain.tetromino import Tetromino


class Board:
    """The matrix: locked cells, with two hidden rows on top where pieces spawn.

    An entity inside the Game aggregate; only the Game changes it.
    """

    def __init__(self, width: int = 10, visible_rows: int = 20, hidden_rows: int = 2) -> None:
        self.width = width
        self.hidden_rows = hidden_rows
        self.height = visible_rows + hidden_rows
        self._locked: dict[Position, Tetromino] = {}

    def fits(self, cells: Iterable[Position]) -> bool:
        return all(
            0 <= cell.col < self.width and 0 <= cell.row < self.height and cell not in self._locked
            for cell in cells
        )

    def is_hidden(self, cell: Position) -> bool:
        return cell.row < self.hidden_rows

    def lock(self, cells: Iterable[Position], tetromino: Tetromino) -> None:
        for cell in cells:
            self._locked[cell] = tetromino

    def clear_full_rows(self) -> int:
        full = {row for row in range(self.height) if self._is_full(row)}
        if not full:
            return 0
        self._locked = {
            Position(cell.row + sum(1 for r in full if r > cell.row), cell.col): tetromino
            for cell, tetromino in self._locked.items()
            if cell.row not in full
        }
        return len(full)

    def locked_cells(self) -> dict[Position, Tetromino]:
        return dict(self._locked)

    def _is_full(self, row: int) -> bool:
        return all(Position(row, col) in self._locked for col in range(self.width))
