from typing import Protocol

from tetris.domain.active_piece import ActivePiece
from tetris.domain.board import Board
from tetris.domain.position import Position
from tetris.domain.score import Score
from tetris.domain.seven_bag import SevenBag
from tetris.domain.tetromino import Tetromino


class PieceSource(Protocol):
    """Where the next tetrominoes come from (the 7-bag in a real game)."""

    def take(self) -> Tetromino: ...

    def preview(self, count: int) -> list[Tetromino]: ...


class Game:
    """Aggregate root of a single-player game of classic Tetris.

    Every change to the board, the active piece, the hold or the score goes
    through these commands, so the rules hold no matter who plays: a
    keyboard, a remote client or a neural network.
    """

    def __init__(self, source: PieceSource | None = None, board: Board | None = None) -> None:
        self._source = source or SevenBag()
        self._board = board or Board()
        self._score = Score()
        self._held: Tetromino | None = None
        self._can_hold = True
        self._is_over = False
        self._gravity_elapsed_ms = 0
        self._active = self._spawn(self._source.take())

    # --- state -----------------------------------------------------------

    @property
    def active(self) -> ActivePiece:
        return self._active

    @property
    def held(self) -> Tetromino | None:
        return self._held

    @property
    def can_hold(self) -> bool:
        return self._can_hold and not self._is_over

    @property
    def score(self) -> Score:
        return self._score

    @property
    def is_over(self) -> bool:
        return self._is_over

    @property
    def board_width(self) -> int:
        return self._board.width

    @property
    def visible_rows(self) -> int:
        return self._board.height - self._board.hidden_rows

    @property
    def hidden_rows(self) -> int:
        return self._board.hidden_rows

    def locked_cells(self) -> dict[Position, Tetromino]:
        return self._board.locked_cells()

    def next_pieces(self, count: int) -> list[Tetromino]:
        return self._source.preview(count)

    def ghost(self) -> ActivePiece:
        """Where the active piece would land on a hard drop."""
        piece = self._active
        while self._board.fits(piece.moved(1, 0).cells()):
            piece = piece.moved(1, 0)
        return piece

    # --- commands --------------------------------------------------------

    def move_left(self) -> bool:
        return self._try_replace(self._active.moved(0, -1))

    def move_right(self) -> bool:
        return self._try_replace(self._active.moved(0, 1))

    def rotate_clockwise(self) -> bool:
        return self._try_replace(self._active.rotated_clockwise())

    def rotate_counterclockwise(self) -> bool:
        return self._try_replace(self._active.rotated_counterclockwise())

    def soft_drop(self) -> bool:
        """Move down one row for a point; lock if the piece is already resting."""
        if self._is_over:
            return False
        if self._try_replace(self._active.moved(1, 0)):
            self._score = self._score.after_soft_drop(1)
            self._gravity_elapsed_ms = 0
            return True
        self._lock()
        return False

    def hard_drop(self) -> None:
        if self._is_over:
            return
        landing = self.ghost()
        self._score = self._score.after_hard_drop(landing.origin.row - self._active.origin.row)
        self._active = landing
        self._lock()

    def hold(self) -> bool:
        if not self.can_hold:
            return False
        swapped_in = self._held
        self._held = self._active.tetromino
        self._active = self._spawn(swapped_in or self._source.take())
        self._can_hold = False
        return True

    def advance(self, elapsed_ms: int) -> None:
        """Let time pass: gravity pulls the piece down and locks it on the stack."""
        if self._is_over:
            return
        self._gravity_elapsed_ms += elapsed_ms
        while not self._is_over and self._gravity_elapsed_ms >= self._score.gravity_interval_ms:
            self._gravity_elapsed_ms -= self._score.gravity_interval_ms
            if not self._try_replace(self._active.moved(1, 0)):
                self._lock()

    # --- rules -----------------------------------------------------------

    def _try_replace(self, piece: ActivePiece) -> bool:
        if self._is_over or not self._board.fits(piece.cells()):
            return False
        self._active = piece
        return True

    def _lock(self) -> None:
        cells = self._active.cells()
        self._board.lock(cells, self._active.tetromino)
        if all(self._board.is_hidden(cell) for cell in cells):
            self._is_over = True  # lock out
            return
        self._score = self._score.after_line_clear(self._board.clear_full_rows())
        self._can_hold = True
        self._active = self._spawn(self._source.take())

    def _spawn(self, tetromino: Tetromino) -> ActivePiece:
        piece = ActivePiece.spawn(tetromino, self._board.width)
        self._gravity_elapsed_ms = 0
        if not self._board.fits(piece.cells()):
            self._is_over = True  # block out
        return piece
