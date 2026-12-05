"""Test doubles shared by the test suite."""

from tetris.domain.board import Board
from tetris.domain.position import Position
from tetris.domain.tetromino import Tetromino


class FixedSequence:
    """Deals the given tetrominoes in order, then O pieces forever."""

    def __init__(self, *tetrominoes: Tetromino) -> None:
        self._queue = list(tetrominoes)

    def take(self) -> Tetromino:
        return self._queue.pop(0) if self._queue else Tetromino.O

    def preview(self, count: int) -> list[Tetromino]:
        return (self._queue + [Tetromino.O] * count)[:count]


def board_from(*rows: str) -> Board:
    """Build a board from its bottom rows: '#' is a locked block, '.' is empty."""
    board = Board()
    first = board.height - len(rows)
    for offset, row in enumerate(rows):
        assert len(row) == board.width, row
        cells = {Position(first + offset, col) for col, char in enumerate(row) if char == "#"}
        board.lock(cells, Tetromino.Z)
    return board


# A T-spin double slot: an overhang at (19, 3) over a T-shaped hole.
TSD_SLOT = (
    "...#......",
    "###...####",
    "####.#####",
)


class ZeroValue:
    """A value function that knows nothing: every afterstate is worth 0."""

    def __init__(self) -> None:
        self.fits: list[tuple] = []
        self.syncs = 0

    def predict(self, features):
        import numpy as np

        return np.zeros(len(features), dtype=np.float32)

    predict_target = predict

    def fit(self, features, targets) -> float:
        self.fits.append((features, targets))
        return 0.5

    def sync_target(self) -> None:
        self.syncs += 1


class HeuristicValue(ZeroValue):
    """A hand-written value function: keep the stack low, flat and free of holes."""

    def predict(self, features):
        from tetris.agent.domain.features import FEATURE_NAMES

        index = FEATURE_NAMES.index
        return -(
            5 * features[:, index("holes")]
            + 2 * features[:, index("aggregate_height")]
            + features[:, index("bumpiness")]
        )

    predict_target = predict
