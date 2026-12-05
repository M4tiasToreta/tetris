from dataclasses import dataclass

from tetris.domain.clearing import LineClear


@dataclass(frozen=True, slots=True)
class PieceLocked:
    """A piece became part of the board."""

    clear: LineClear
    attack: int
    """Garbage lines this lock generated."""
    sent: int
    """Attack left after cancelling the player's own incoming garbage."""
    points: int
    """Points for the clear itself (drops are scored as they happen)."""
