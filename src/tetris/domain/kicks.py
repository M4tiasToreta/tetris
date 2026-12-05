from tetris.domain.active_piece import ActivePiece
from tetris.domain.position import Position
from tetris.domain.tetromino import Rotation, Tetromino

# SRS kick tests as (x, y) with y pointing up, keyed by (from, to) rotation state.
_R0, _RR, _R2, _RL = Rotation.SPAWN, Rotation.RIGHT, Rotation.TWO, Rotation.LEFT

_JLSTZ = {
    (_R0, _RR): ((0, 0), (-1, 0), (-1, 1), (0, -2), (-1, -2)),
    (_RR, _R0): ((0, 0), (1, 0), (1, -1), (0, 2), (1, 2)),
    (_RR, _R2): ((0, 0), (1, 0), (1, -1), (0, 2), (1, 2)),
    (_R2, _RR): ((0, 0), (-1, 0), (-1, 1), (0, -2), (-1, -2)),
    (_R2, _RL): ((0, 0), (1, 0), (1, 1), (0, -2), (1, -2)),
    (_RL, _R2): ((0, 0), (-1, 0), (-1, -1), (0, 2), (-1, 2)),
    (_RL, _R0): ((0, 0), (-1, 0), (-1, -1), (0, 2), (-1, 2)),
    (_R0, _RL): ((0, 0), (1, 0), (1, 1), (0, -2), (1, -2)),
}
_I = {
    (_R0, _RR): ((0, 0), (-2, 0), (1, 0), (-2, -1), (1, 2)),
    (_RR, _R0): ((0, 0), (2, 0), (-1, 0), (2, 1), (-1, -2)),
    (_RR, _R2): ((0, 0), (-1, 0), (2, 0), (-1, 2), (2, -1)),
    (_R2, _RR): ((0, 0), (1, 0), (-2, 0), (1, -2), (-2, 1)),
    (_R2, _RL): ((0, 0), (2, 0), (-1, 0), (2, 1), (-1, -2)),
    (_RL, _R2): ((0, 0), (-2, 0), (1, 0), (-2, -1), (1, 2)),
    (_RL, _R0): ((0, 0), (1, 0), (-2, 0), (1, -2), (-2, 1)),
    (_R0, _RL): ((0, 0), (-1, 0), (2, 0), (-1, -2), (2, 1)),
}


def kick_offsets(tetromino: Tetromino, start: Rotation, end: Rotation) -> tuple[Position, ...]:
    """SRS kick tests for a rotation, as board offsets (rows grow downwards)."""
    if tetromino is Tetromino.O:
        return (Position(0, 0),)
    table = _I if tetromino is Tetromino.I else _JLSTZ
    return tuple(Position(-y, x) for x, y in table[(start, end)])


def rotation_candidates(
    piece: ActivePiece, clockwise: bool, wall_kicks: bool
) -> list[tuple[ActivePiece, int]]:
    """Positions to try, in order, when rotating; each with its kick index (0 = in place)."""
    rotated = piece.rotated_clockwise() if clockwise else piece.rotated_counterclockwise()
    if not wall_kicks:
        return [(rotated, 0)]
    offsets = kick_offsets(piece.tetromino, piece.rotation, rotated.rotation)
    return [(rotated.moved(o.row, o.col), index) for index, o in enumerate(offsets)]
