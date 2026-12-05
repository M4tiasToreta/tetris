from enum import Enum

from tetris.domain.position import Position


class Rotation(Enum):
    """The four SRS rotation states."""

    SPAWN = 0
    RIGHT = 1
    TWO = 2
    LEFT = 3

    def clockwise(self) -> "Rotation":
        return Rotation((self.value + 1) % 4)

    def counterclockwise(self) -> "Rotation":
        return Rotation((self.value - 1) % 4)


# Spawn-state cells (row, col) inside each tetromino's bounding box, per SRS.
_SPAWN_CELLS: dict[str, tuple[int, tuple[tuple[int, int], ...]]] = {
    "I": (4, ((1, 0), (1, 1), (1, 2), (1, 3))),
    "O": (2, ((0, 0), (0, 1), (1, 0), (1, 1))),
    "T": (3, ((0, 1), (1, 0), (1, 1), (1, 2))),
    "S": (3, ((0, 1), (0, 2), (1, 0), (1, 1))),
    "Z": (3, ((0, 0), (0, 1), (1, 1), (1, 2))),
    "J": (3, ((0, 0), (1, 0), (1, 1), (1, 2))),
    "L": (3, ((0, 2), (1, 0), (1, 1), (1, 2))),
}


def _rotate_clockwise(cells: frozenset[Position], box_size: int) -> frozenset[Position]:
    return frozenset(Position(cell.col, box_size - 1 - cell.row) for cell in cells)


class Tetromino(Enum):
    """The seven one-sided tetrominoes."""

    I = "I"
    O = "O"
    T = "T"
    S = "S"
    Z = "Z"
    J = "J"
    L = "L"

    @property
    def box_size(self) -> int:
        return _SPAWN_CELLS[self.value][0]

    def cells(self, rotation: Rotation) -> frozenset[Position]:
        return _ROTATED_CELLS[(self, rotation)]


def _build_rotation_table() -> dict[tuple[Tetromino, Rotation], frozenset[Position]]:
    table = {}
    for tetromino in Tetromino:
        cells = frozenset(Position(r, c) for r, c in _SPAWN_CELLS[tetromino.value][1])
        for rotation in Rotation:
            table[(tetromino, rotation)] = cells
            cells = _rotate_clockwise(cells, tetromino.box_size)
    return table


_ROTATED_CELLS = _build_rotation_table()
