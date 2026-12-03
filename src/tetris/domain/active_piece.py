from dataclasses import dataclass

from tetris.domain.position import Position
from tetris.domain.tetromino import Rotation, Tetromino


@dataclass(frozen=True, slots=True)
class ActivePiece:
    """The falling tetromino: which one, how it is rotated, where its box sits."""

    tetromino: Tetromino
    rotation: Rotation
    origin: Position

    @classmethod
    def spawn(cls, tetromino: Tetromino, board_width: int) -> "ActivePiece":
        col = (board_width - tetromino.box_size) // 2
        return cls(tetromino, Rotation.SPAWN, Position(0, col))

    def cells(self) -> frozenset[Position]:
        return frozenset(self.origin + cell for cell in self.tetromino.cells(self.rotation))

    def moved(self, rows: int, cols: int) -> "ActivePiece":
        return ActivePiece(self.tetromino, self.rotation, self.origin + Position(rows, cols))

    def rotated_clockwise(self) -> "ActivePiece":
        return ActivePiece(self.tetromino, self.rotation.clockwise(), self.origin)

    def rotated_counterclockwise(self) -> "ActivePiece":
        return ActivePiece(self.tetromino, self.rotation.counterclockwise(), self.origin)
