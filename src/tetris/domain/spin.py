from collections.abc import Callable

from tetris.domain.active_piece import ActivePiece
from tetris.domain.clearing import SpinKind
from tetris.domain.position import Position
from tetris.domain.tetromino import Rotation, Tetromino

_CORNERS = (Position(0, 0), Position(0, 2), Position(2, 0), Position(2, 2))
_FRONT_CORNERS = {
    Rotation.SPAWN: (Position(0, 0), Position(0, 2)),
    Rotation.RIGHT: (Position(0, 2), Position(2, 2)),
    Rotation.TWO: (Position(2, 0), Position(2, 2)),
    Rotation.LEFT: (Position(0, 0), Position(2, 0)),
}
LAST_KICK_INDEX = 4


def detect_t_spin(
    piece: ActivePiece, is_blocked: Callable[[Position], bool], kick_index: int
) -> SpinKind:
    """Three-corner T-spin rule; call only when the last move was a rotation.

    Walls and the floor count as blocked corners. With both front corners
    blocked it is a full T-spin, otherwise a mini, unless the rotation needed
    the last SRS kick.
    """
    if piece.tetromino is not Tetromino.T:
        return SpinKind.NONE
    if sum(is_blocked(piece.origin + corner) for corner in _CORNERS) < 3:
        return SpinKind.NONE
    front = sum(is_blocked(piece.origin + corner) for corner in _FRONT_CORNERS[piece.rotation])
    if front == 2 or kick_index == LAST_KICK_INDEX:
        return SpinKind.FULL
    return SpinKind.MINI
