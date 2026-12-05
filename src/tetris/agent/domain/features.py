"""What the value network sees of an afterstate: board shape plus what the move did."""

import numpy as np

from tetris.agent.domain.afterstate import Outcome
from tetris.domain.clearing import SpinKind

BOARD_FEATURES = (
    "holes", "rows_with_holes", "bumpiness", "aggregate_height", "max_height",
    "row_transitions", "column_transitions", "wells", "deepest_well",
)
MOVE_FEATURES = (
    "lines", "attack", "t_spin", "t_spin_mini", "perfect_clear", "combo", "back_to_back",
    "pending_garbage",
)
FEATURE_NAMES = tuple(f"height_{col}" for col in range(10)) + BOARD_FEATURES + MOVE_FEATURES

_SCALE = np.array(
    [20.0] * 10
    + [40, 20, 60, 200, 20, 150, 150, 40, 20]
    + [4, 10, 1, 1, 1, 10, 1, 20],
    dtype=np.float32,
)


def board_features(grids: np.ndarray) -> dict[str, np.ndarray]:
    """Raw shape features of a batch of occupancy grids shaped (N, rows, columns)."""
    count, rows, _ = grids.shape
    filled_columns = grids.any(axis=1)
    first_filled = grids.argmax(axis=1)
    heights = np.where(filled_columns, rows - first_filled, 0)

    covered = np.maximum.accumulate(grids, axis=1)
    holes_mask = covered & ~grids

    walled = np.pad(grids, ((0, 0), (0, 0), (1, 1)), constant_values=True)
    row_transitions = (walled[:, :, 1:] != walled[:, :, :-1]).sum(axis=(1, 2))
    floored = np.pad(grids, ((0, 0), (0, 1), (0, 0)), constant_values=True)
    column_transitions = (floored[:, 1:, :] != floored[:, :-1, :]).sum(axis=(1, 2))

    tall = np.full((count, 1), rows)
    sides = np.concatenate([tall, heights, tall], axis=1)
    well_depths = np.clip(np.minimum(sides[:, :-2], sides[:, 2:]) - heights, 0, None)

    return {
        "heights": heights,
        "holes": holes_mask.sum(axis=(1, 2)),
        "rows_with_holes": holes_mask.any(axis=2).sum(axis=1),
        "bumpiness": np.abs(np.diff(heights, axis=1)).sum(axis=1),
        "aggregate_height": heights.sum(axis=1),
        "max_height": heights.max(axis=1),
        "row_transitions": row_transitions,
        "column_transitions": column_transitions,
        "wells": well_depths.sum(axis=1),
        "deepest_well": well_depths.max(axis=1),
    }


def feature_matrix(outcomes: list[Outcome]) -> np.ndarray:
    """Normalised features, one row per outcome, in FEATURE_NAMES order."""
    board = board_features(np.stack([outcome.grid for outcome in outcomes]))
    move = np.array(
        [
            [
                o.clear.lines,
                o.attack,
                o.clear.spin is SpinKind.FULL,
                o.clear.spin is SpinKind.MINI,
                o.clear.perfect,
                max(o.streak.combo, 0),
                o.streak.back_to_back >= 0,
                o.pending_garbage,
            ]
            for o in outcomes
        ],
        dtype=np.float32,
    )
    columns = [board["heights"]] + [board[name][:, None] for name in BOARD_FEATURES] + [move]
    return (np.concatenate(columns, axis=1).astype(np.float32) / _SCALE).astype(np.float32)
