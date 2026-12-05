from collections import deque
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from enum import Enum

from tetris.domain.active_piece import ActivePiece
from tetris.domain.clearing import SpinKind
from tetris.domain.kicks import rotation_candidates
from tetris.domain.position import Position
from tetris.domain.spin import LAST_KICK_INDEX, detect_t_spin
from tetris.domain.tetromino import Tetromino

Fits = Callable[[Iterable[Position]], bool]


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


def apply_move(
    piece: ActivePiece, move: Move, fits: Fits, wall_kicks: bool
) -> tuple[ActivePiece | None, bool, int]:
    """The piece after a move, whether the move was a rotation, and the kick used."""
    if move is Move.LEFT or move is Move.RIGHT:
        moved = piece.moved(0, -1 if move is Move.LEFT else 1)
        return (moved if fits(moved.cells()) else None), False, 0
    if move is Move.SONIC_DROP:
        dropped = piece
        while fits(dropped.moved(1, 0).cells()):
            dropped = dropped.moved(1, 0)
        return (dropped if dropped != piece else None), False, 0
    clockwise = move is Move.ROTATE_CLOCKWISE
    for candidate, kick_index in rotation_candidates(piece, clockwise, wall_kicks):
        if fits(candidate.cells()):
            return candidate, True, kick_index
    return None, True, 0


def find_placements(
    start: ActivePiece, fits: Fits, wall_kicks: bool, spins: bool
) -> list[Placement]:
    """Every distinct way to lock the piece, each with its shortest move sequence."""
    tracks_spin = spins and start.tetromino is Tetromino.T

    def key(piece: ActivePiece, rotated: bool, kick_index: int) -> tuple:
        if not tracks_spin:
            return (piece,)
        return (piece, rotated, rotated and kick_index == LAST_KICK_INDEX)

    def blocked(cell: Position) -> bool:
        return not fits((cell,))

    found: dict[tuple, Placement] = {}
    seen = {key(start, False, 0)}
    queue = deque([(start, False, 0, ())])
    while queue:
        piece, rotated, kick_index, moves = queue.popleft()
        if not fits(piece.moved(1, 0).cells()):
            spin = (
                detect_t_spin(piece, blocked, kick_index)
                if tracks_spin and rotated
                else SpinKind.NONE
            )
            result = (piece.cells(), spin)
            if result not in found:
                found[result] = Placement(piece, moves, spin)
        for move in Move:
            moved, was_rotation, kick = apply_move(piece, move, fits, wall_kicks)
            if moved is None:
                continue
            state = key(moved, was_rotation, kick)
            if state not in seen:
                seen.add(state)
                queue.append((moved, was_rotation, kick, (*moves, move)))
    return list(found.values())
