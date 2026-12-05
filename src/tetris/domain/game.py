import random
from typing import Protocol

from tetris.domain.active_piece import ActivePiece
from tetris.domain.board import Block, Board
from tetris.domain.clearing import LineClear, SpinKind, Streak, attack_for, modern_points
from tetris.domain.events import PieceLocked
from tetris.domain.kicks import rotation_candidates
from tetris.domain.position import Position
from tetris.domain.ruleset import CLASSIC, Ruleset
from tetris.domain.score import Score
from tetris.domain.seven_bag import SevenBag
from tetris.domain.spin import detect_t_spin
from tetris.domain.tetromino import Tetromino

GARBAGE_CAP_PER_PIECE = 8
"""Most garbage rows that rise after a single piece (tetr.io)."""


class PieceSource(Protocol):
    """Where the next tetrominoes come from (the 7-bag in a real game)."""

    def take(self) -> Tetromino: ...

    def preview(self, count: int) -> list[Tetromino]: ...


class Game:
    """Aggregate root of one player's game.

    Every change to the board, the active piece, the hold, the score or the
    incoming garbage goes through these commands, so the rules hold no matter
    who plays: a keyboard, a remote client or a neural network.
    """

    def __init__(
        self,
        source: PieceSource | None = None,
        board: Board | None = None,
        ruleset: Ruleset = CLASSIC,
        start_level: int = 1,
        garbage_rng: random.Random | None = None,
    ) -> None:
        self._source = source or SevenBag()
        self._board = board or Board()
        self._ruleset = ruleset
        self._garbage_rng = garbage_rng or random.Random()
        self._score = Score(start_level=start_level)
        self._streak = Streak()
        self._last_clear = LineClear(0)
        self._pending_garbage: list[int] = []
        self._events: list[PieceLocked] = []
        self._pieces_locked = 0
        self._attack_sent = 0
        self._held: Tetromino | None = None
        self._can_hold = True
        self._is_over = False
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
    def streak(self) -> Streak:
        return self._streak

    @property
    def last_clear(self) -> LineClear:
        """The latest lock that cleared lines or spun."""
        return self._last_clear

    @property
    def pieces_locked(self) -> int:
        return self._pieces_locked

    @property
    def attack_sent(self) -> int:
        """Garbage lines sent to opponents (after cancelling incoming garbage)."""
        return self._attack_sent

    @property
    def ruleset(self) -> Ruleset:
        return self._ruleset

    @property
    def pending_garbage(self) -> int:
        return sum(self._pending_garbage)

    @property
    def is_over(self) -> bool:
        return self._is_over

    @property
    def board_width(self) -> int:
        return self._board.width

    @property
    def board_height(self) -> int:
        return self._board.height

    @property
    def visible_rows(self) -> int:
        return self._board.height - self._board.hidden_rows

    @property
    def hidden_rows(self) -> int:
        return self._board.hidden_rows

    def fits(self, cells) -> bool:
        return self._board.fits(cells)

    def locked_cells(self) -> dict[Position, Block]:
        return self._board.locked_cells()

    def next_pieces(self, count: int) -> list[Tetromino]:
        return self._source.preview(count)

    def ghost(self) -> ActivePiece:
        """Where the active piece would land on a hard drop."""
        piece = self._active
        while self._board.fits(piece.moved(1, 0).cells()):
            piece = piece.moved(1, 0)
        return piece

    def pull_events(self) -> list[PieceLocked]:
        events, self._events = self._events, []
        return events

    # --- commands --------------------------------------------------------

    def move_left(self) -> bool:
        return self._shift(self._active.moved(0, -1))

    def move_right(self) -> bool:
        return self._shift(self._active.moved(0, 1))

    def rotate_clockwise(self) -> bool:
        return self._rotate(clockwise=True)

    def rotate_counterclockwise(self) -> bool:
        return self._rotate(clockwise=False)

    def soft_drop(self) -> bool:
        """Move down one row for a point. Under classic rules a resting piece locks."""
        if self._is_over:
            return False
        if self._fall():
            self._score = self._score.after_soft_drop(1)
            self._gravity_elapsed_ms = 0
            return True
        if self._ruleset.soft_drop_locks:
            self._lock()
        return False

    def hard_drop(self) -> None:
        if self._is_over:
            return
        landing = self.ghost()
        distance = landing.origin.row - self._active.origin.row
        if distance:
            self._active = landing
            self._last_move_was_rotation = False
        self._score = self._score.after_hard_drop(distance)
        self._lock()

    def hold(self) -> bool:
        if not self.can_hold:
            return False
        swapped_in = self._held
        self._held = self._active.tetromino
        self._active = self._spawn(swapped_in or self._source.take())
        self._can_hold = False
        return True

    def receive_garbage(self, lines: int) -> None:
        """An opponent's attack: rows that rise after the next piece that clears nothing."""
        if lines > 0 and not self._is_over:
            self._pending_garbage.append(lines)

    def advance(self, elapsed_ms: int) -> None:
        """Let time pass: gravity pulls the piece down; a grounded piece locks."""
        if self._is_over:
            return
        self._gravity_elapsed_ms += elapsed_ms
        while not self._is_over:
            interval = self._score.gravity_interval_ms
            if not self._is_grounded():
                if self._gravity_elapsed_ms < interval:
                    return
                self._gravity_elapsed_ms -= interval
                self._fall()
            elif self._ruleset.lock_delay_ms is None:
                if self._gravity_elapsed_ms < interval:
                    return
                self._lock()
            else:
                self._lock_elapsed_ms += self._gravity_elapsed_ms
                self._gravity_elapsed_ms = 0
                if self._lock_elapsed_ms < self._ruleset.lock_delay_ms:
                    return
                self._lock()

    # --- rules -----------------------------------------------------------

    def _is_grounded(self) -> bool:
        return not self._board.fits(self._active.moved(1, 0).cells())

    def _fall(self) -> bool:
        piece = self._active.moved(1, 0)
        if not self._board.fits(piece.cells()):
            return False
        self._active = piece
        self._last_move_was_rotation = False
        return True

    def _shift(self, piece: ActivePiece) -> bool:
        return self._apply(piece, rotated=False, kick_index=0)

    def _rotate(self, clockwise: bool) -> bool:
        if self._is_over:
            return False
        for piece, kick_index in rotation_candidates(
            self._active, clockwise, self._ruleset.wall_kicks
        ):
            if self._apply(piece, rotated=True, kick_index=kick_index):
                return True
        return False

    def _apply(self, piece: ActivePiece, rotated: bool, kick_index: int) -> bool:
        if self._is_over or not self._board.fits(piece.cells()):
            return False
        grounded_before = self._is_grounded()
        self._active = piece
        self._last_move_was_rotation = rotated
        self._last_kick_index = kick_index
        if grounded_before and self._lock_resets < self._ruleset.max_lock_resets:
            self._lock_elapsed_ms = 0
            self._lock_resets += 1
        return True

    def _lock(self) -> None:
        piece = self._active
        spin = self._spin_of(piece)
        self._board.lock(piece.cells(), piece.tetromino)
        if all(self._board.is_hidden(cell) for cell in piece.cells()):
            self._is_over = True  # lock out
            return
        lines = self._board.clear_full_rows()
        clear = LineClear(lines, spin, perfect=lines > 0 and self._board.is_empty())
        self._streak = self._streak.after(clear)
        attack = attack_for(clear, self._streak)
        points = self._points_for(clear)
        self._score = self._score.awarded(points, lines)
        if clear.label:
            self._last_clear = clear
        sent = self._cancel_incoming(attack)
        self._pieces_locked += 1
        self._attack_sent += sent
        self._events.append(PieceLocked(clear, attack, sent, points))
        if lines == 0 and not self._raise_garbage():
            self._is_over = True  # topped out by garbage
            return
        self._can_hold = True
        self._active = self._spawn(self._source.take())

    def _spin_of(self, piece: ActivePiece) -> SpinKind:
        if not (self._ruleset.spins and self._last_move_was_rotation):
            return SpinKind.NONE
        return detect_t_spin(
            piece, lambda cell: not self._board.fits((cell,)), self._last_kick_index
        )

    def _points_for(self, clear: LineClear) -> int:
        if self._ruleset.spins:
            return modern_points(clear, self._streak, self._score.level)
        return Score(start_level=self._score.level).after_line_clear(clear.lines).points

    def _cancel_incoming(self, attack: int) -> int:
        while attack and self._pending_garbage:
            cancelled = min(attack, self._pending_garbage[0])
            attack -= cancelled
            self._pending_garbage[0] -= cancelled
            if self._pending_garbage[0] == 0:
                self._pending_garbage.pop(0)
        return attack

    def _raise_garbage(self) -> bool:
        budget = GARBAGE_CAP_PER_PIECE
        while self._pending_garbage and budget:
            rows = min(self._pending_garbage[0], budget)
            budget -= rows
            self._pending_garbage[0] -= rows
            if self._pending_garbage[0] == 0:
                self._pending_garbage.pop(0)
            if not self._board.push_garbage(rows, self._garbage_rng.randrange(self._board.width)):
                return False
        return True

    def _spawn(self, tetromino: Tetromino) -> ActivePiece:
        piece = ActivePiece.spawn(tetromino, self._board.width)
        self._gravity_elapsed_ms = 0
        self._lock_elapsed_ms = 0
        self._lock_resets = 0
        self._last_move_was_rotation = False
        self._last_kick_index = 0
        if not self._board.fits(piece.cells()):
            self._is_over = True  # block out
        return piece
