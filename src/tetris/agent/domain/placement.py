"""Every place the active piece can lock, found by searching the moves a player can make.

The search runs on a bitmask copy of the board (one int per row) because it is
the agent's hot loop; the moves it returns are replayed on the real Game.
"""

from collections import deque
from collections.abc import Iterable
from dataclasses import dataclass
from enum import Enum

from tetris.domain.active_piece import ActivePiece
from tetris.domain.clearing import SpinKind
from tetris.domain.kicks import kick_offsets
from tetris.domain.position import Position
from tetris.domain.spin import LAST_KICK_INDEX, detect_t_spin
from tetris.domain.tetromino import Rotation, Tetromino


class Move(Enum):
    """The inputs the agent plans with; a hard drop always ends the plan."""

    LEFT = "left"
    RIGHT = "right"
    ROTATE_CLOCKWISE = "cw"
    ROTATE_COUNTERCLOCKWISE = "ccw"
    SONIC_DROP = "sonic"
    """Fall to the stack without locking (repeated soft drops)."""


@dataclass(frozen=True, slots=True)
class Placement:
    """Where a piece can lock, the moves that take it there and whether it spins."""

    piece: ActivePiece
    moves: tuple[Move, ...]
    spin: SpinKind


@dataclass(frozen=True, slots=True)
class _Shape:
    rows: tuple[tuple[int, int], ...]  # (row offset, column bitmask at col 0)
    min_col: int
    max_col: int
    max_row: int


def _shape(tetromino: Tetromino, rotation: Rotation) -> _Shape:
    cells = tetromino.cells(rotation)
    masks: dict[int, int] = {}
    for cell in cells:
        masks[cell.row] = masks.get(cell.row, 0) | (1 << cell.col)
    return _Shape(
        tuple(sorted(masks.items())),
        min(c.col for c in cells),
        max(c.col for c in cells),
        max(c.row for c in cells),
    )


_SHAPES = {(t, r.value): _shape(t, r) for t in Tetromino for r in Rotation}
_KICKS = {
    (t, start.value, clockwise): tuple(
        (o.row, o.col)
        for o in kick_offsets(t, start, start.clockwise() if clockwise else start.counterclockwise())
    )
    for t in Tetromino
    for start in Rotation
    for clockwise in (True, False)
}


class Matrix:
    """Bitmask occupancy of the board: bit c of rows[r] is set when (r, c) is filled."""

    def __init__(self, rows: list[int], width: int) -> None:
        self.rows = rows
        self.width = width
        self.height = len(rows)

    @classmethod
    def from_cells(cls, cells: Iterable[Position], height: int, width: int) -> "Matrix":
        rows = [0] * height
        for cell in cells:
            rows[cell.row] |= 1 << cell.col
        return cls(rows, width)

    def is_blocked(self, cell: Position) -> bool:
        if not (0 <= cell.col < self.width and 0 <= cell.row < self.height):
            return True
        return bool(self.rows[cell.row] >> cell.col & 1)

    def fits(self, tetromino: Tetromino, rotation: int, row: int, col: int) -> bool:
        shape = _SHAPES[(tetromino, rotation)]
        if col + shape.min_col < 0 or col + shape.max_col >= self.width:
            return False
        if row + shape.max_row >= self.height:
            return False
        rows = self.rows
        for offset, mask in shape.rows:
            r = row + offset
            if r < 0 or rows[r] & (mask << col if col >= 0 else mask >> -col):
                return False
        return True


def find_placements(
    start: ActivePiece, matrix: Matrix, wall_kicks: bool, spins: bool
) -> list[Placement]:
    """Every distinct way to lock the piece, each with its shortest move sequence."""
    tetromino = start.tetromino
    tracks_spin = spins and tetromino is Tetromino.T
    fits = matrix.fits

    # state: (rotation, row, col, rotated, kick index)
    def key(state: tuple) -> tuple:
        rotation, row, col, rotated, kick = state
        if not tracks_spin:
            return (rotation, row, col)
        return (rotation, row, col, rotated, rotated and kick == LAST_KICK_INDEX)

    def successors(state: tuple):
        rotation, row, col, _, _ = state
        if fits(tetromino, rotation, row, col - 1):
            yield Move.LEFT, (rotation, row, col - 1, False, 0)
        if fits(tetromino, rotation, row, col + 1):
            yield Move.RIGHT, (rotation, row, col + 1, False, 0)
        for move, clockwise, turned in (
            (Move.ROTATE_CLOCKWISE, True, (rotation + 1) % 4),
            (Move.ROTATE_COUNTERCLOCKWISE, False, (rotation - 1) % 4),
        ):
            offsets = _KICKS[(tetromino, rotation, clockwise)] if wall_kicks else ((0, 0),)
            for kick, (dr, dc) in enumerate(offsets):
                if fits(tetromino, turned, row + dr, col + dc):
                    yield move, (turned, row + dr, col + dc, True, kick)
                    break
        dropped = row
        while fits(tetromino, rotation, dropped + 1, col):
            dropped += 1
        if dropped != row:
            yield Move.SONIC_DROP, (rotation, dropped, col, False, 0)

    first = (start.rotation.value, start.origin.row, start.origin.col, False, 0)
    seen = {key(first)}
    queue = deque([(first, ())])
    found: dict[tuple, Placement] = {}
    while queue:
        state, moves = queue.popleft()
        rotation, row, col, rotated, kick = state
        if not fits(tetromino, rotation, row + 1, col):
            piece = ActivePiece(tetromino, Rotation(rotation), Position(row, col))
            spin = (
                detect_t_spin(piece, matrix.is_blocked, kick)
                if tracks_spin and rotated
                else SpinKind.NONE
            )
            result = (piece.cells(), spin)
            if result not in found:
                found[result] = Placement(piece, moves, spin)
        for move, successor in successors(state):
            successor_key = key(successor)
            if successor_key not in seen:
                seen.add(successor_key)
                queue.append((successor, (*moves, move)))
    return list(found.values())
