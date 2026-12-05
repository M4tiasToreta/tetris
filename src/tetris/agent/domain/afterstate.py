from collections.abc import Iterable
from dataclasses import dataclass

import numpy as np

from tetris.agent.domain.placement import Placement
from tetris.domain.clearing import LineClear, Streak, attack_for
from tetris.domain.position import Position

HIDDEN_ROWS = 2


@dataclass(frozen=True)
class Outcome:
    """The board and counters right after a placement locks (before garbage rises)."""

    clear: LineClear
    attack: int
    streak: Streak
    grid: np.ndarray
    tops_out: bool
    pending_garbage: int


def board_grid(cells: Iterable[Position], height: int, width: int) -> np.ndarray:
    """Occupancy grid, True where a block is locked; row 0 is the top hidden row."""
    grid = np.zeros((height, width), dtype=bool)
    for cell in cells:
        grid[cell.row, cell.col] = True
    return grid


def simulate(grid: np.ndarray, placement: Placement, streak: Streak, pending_garbage: int) -> Outcome:
    """Lock the placement on a copy of the grid and apply the clearing rules."""
    after = grid.copy()
    cells = placement.piece.cells()
    for cell in cells:
        after[cell.row, cell.col] = True
    tops_out = all(cell.row < HIDDEN_ROWS for cell in cells)
    full = after.all(axis=1)
    lines = int(full.sum())
    if lines:
        kept = after[~full]
        after = np.vstack([np.zeros((lines, after.shape[1]), dtype=bool), kept])
    clear = LineClear(lines, placement.spin, perfect=lines > 0 and not after.any())
    streak = streak.after(clear)
    attack = attack_for(clear, streak)
    return Outcome(clear, attack, streak, after, tops_out, max(0, pending_garbage - attack))
