import random
from collections import deque

from tetris.domain.tetromino import Tetromino


class SevenBag:
    """Random generator that deals the seven tetrominoes in shuffled bags of seven."""

    def __init__(self, rng: random.Random | None = None) -> None:
        self._rng = rng or random.Random()
        self._upcoming: deque[Tetromino] = deque()

    def take(self) -> Tetromino:
        self._fill(1)
        return self._upcoming.popleft()

    def preview(self, count: int) -> list[Tetromino]:
        self._fill(count)
        return list(self._upcoming)[:count]

    def _fill(self, count: int) -> None:
        while len(self._upcoming) < count:
            bag = list(Tetromino)
            self._rng.shuffle(bag)
            self._upcoming.extend(bag)
