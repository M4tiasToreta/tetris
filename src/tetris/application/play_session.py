from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum, auto
from typing import Protocol

from tetris.domain.game import Game
from tetris.domain.match import Match
from tetris.domain.ruleset import Ruleset


class Command(Enum):
    """What a player can ask for, whatever the input device."""

    MOVE_LEFT = auto()
    MOVE_RIGHT = auto()
    ROTATE_CLOCKWISE = auto()
    ROTATE_COUNTERCLOCKWISE = auto()
    SOFT_DROP = auto()
    HARD_DROP = auto()
    HOLD = auto()
    PAUSE = auto()
    RESTART = auto()


_ACTIONS: dict[Command, Callable[[Game], object]] = {
    Command.MOVE_LEFT: Game.move_left,
    Command.MOVE_RIGHT: Game.move_right,
    Command.ROTATE_CLOCKWISE: Game.rotate_clockwise,
    Command.ROTATE_COUNTERCLOCKWISE: Game.rotate_counterclockwise,
    Command.SOFT_DROP: Game.soft_drop,
    Command.HARD_DROP: Game.hard_drop,
    Command.HOLD: Game.hold,
}


class Mode(Enum):
    SOLO = "solo"
    WATCH = "watch"
    """The AI plays alone."""
    VERSUS = "versus"
    """You against the AI; attack becomes the other's garbage."""


class Autopilot(Protocol):
    """Something that plays a whole piece by itself (the trained agent)."""

    def play_piece(self, game: Game) -> None: ...


@dataclass(frozen=True)
class PlaySettings:
    mode: Mode = Mode.SOLO
    ruleset: str = "modern"
    start_level: int = 1
    ai_pieces_per_second: float = 2.0


Cell = tuple[int, int]
"""(row, col) on the visible board: row 0 is the top visible row, negative rows are hidden."""


@dataclass(frozen=True)
class GameView:
    """Read model of one board, ready to be drawn or sent over the wire."""

    title: str
    columns: int
    rows: int
    locked: dict[Cell, str]
    active: frozenset[Cell]
    active_tetromino: str
    ghost: frozenset[Cell]
    held: str | None
    can_hold: bool
    next_pieces: list[str]
    points: int
    lines: int
    level: int
    pieces: int
    attack_sent: int
    pending_garbage: int
    last_clear: str
    combo: int
    back_to_back: int
    is_paused: bool
    is_over: bool
    is_winner: bool = False


@dataclass(frozen=True)
class SessionView:
    mode: Mode
    ruleset: str
    boards: list[GameView]
    is_paused: bool
    result: str | None
    """GAME OVER, YOU WIN or AI WINS once the session has ended."""


class PlaySession:
    """Use case: play solo, watch the AI, or play against it; with pause and restart."""

    NEXT_PIECES_SHOWN = 5

    def __init__(
        self,
        settings: PlaySettings,
        autopilot: Autopilot | None = None,
        new_game: Callable[[], Game] | None = None,
    ) -> None:
        if settings.mode is not Mode.SOLO and autopilot is None:
            raise ValueError(f"{settings.mode.value} mode needs an AI to play")
        self._settings = settings
        self._autopilot = autopilot
        ruleset = Ruleset.named(settings.ruleset)
        self._new_game = new_game or (
            lambda: Game(ruleset=ruleset, start_level=settings.start_level)
        )
        self._human = {Mode.SOLO: 0, Mode.WATCH: None, Mode.VERSUS: 0}[settings.mode]
        self._ai = {Mode.SOLO: None, Mode.WATCH: 0, Mode.VERSUS: 1}[settings.mode]
        self._start()

    def handle(self, command: Command) -> None:
        if command is Command.RESTART:
            self._start()
        elif command is Command.PAUSE:
            self._paused = not self._paused and not self._is_over()
        elif not self._paused and self._human is not None:
            self._act(self._human, _ACTIONS[command])

    def update(self, elapsed_ms: int) -> None:
        if self._paused or self._is_over():
            return
        if self._match:
            self._match.advance(elapsed_ms)
        else:
            self._games[0].advance(elapsed_ms)
            self._games[0].pull_events()
        if self._ai is not None:
            self._ai_elapsed_ms += elapsed_ms
            interval = 1000 / self._settings.ai_pieces_per_second
            while self._ai_elapsed_ms >= interval and not self._is_over():
                self._ai_elapsed_ms -= interval
                self._act(self._ai, self._autopilot.play_piece)

    def view(self) -> SessionView:
        winner = self._match.winner if self._match else None
        boards = [
            self._board_view(game, self._title(player), player == winner)
            for player, game in enumerate(self._games)
        ]
        return SessionView(
            self._settings.mode, self._settings.ruleset, boards, self._paused, self._result()
        )

    # --- internals -------------------------------------------------------

    def _start(self) -> None:
        players = 2 if self._settings.mode is Mode.VERSUS else 1
        self._games = [self._new_game() for _ in range(players)]
        self._match = Match(*self._games) if players == 2 else None
        self._paused = False
        self._ai_elapsed_ms = 0.0

    def _act(self, player: int, action: Callable[[Game], object]) -> None:
        if self._match:
            self._match.act(player, action)
        elif not self._games[player].is_over:
            action(self._games[player])
            self._games[player].pull_events()

    def _is_over(self) -> bool:
        return self._match.is_over if self._match else self._games[0].is_over

    def _title(self, player: int) -> str:
        return "AI" if player == self._ai else "YOU"

    def _result(self) -> str | None:
        if not self._is_over():
            return None
        if not self._match:
            return "GAME OVER"
        winner = self._match.winner
        if winner is None:
            return "DRAW"
        return "AI WINS" if winner == self._ai else "YOU WIN"

    def _board_view(self, game: Game, title: str, is_winner: bool) -> GameView:
        hidden = game.hidden_rows

        def visible(cells) -> frozenset[Cell]:
            return frozenset((cell.row - hidden, cell.col) for cell in cells)

        return GameView(
            title=title,
            columns=game.board_width,
            rows=game.visible_rows,
            locked={
                (cell.row - hidden, cell.col): block.value
                for cell, block in game.locked_cells().items()
                if cell.row >= hidden
            },
            active=visible(game.active.cells()),
            active_tetromino=game.active.tetromino.value,
            ghost=visible(game.ghost().cells()),
            held=game.held.value if game.held else None,
            can_hold=game.can_hold,
            next_pieces=[t.value for t in game.next_pieces(self.NEXT_PIECES_SHOWN)],
            points=game.score.points,
            lines=game.score.lines,
            level=game.score.level,
            pieces=game.pieces_locked,
            attack_sent=game.attack_sent,
            pending_garbage=game.pending_garbage,
            last_clear=game.last_clear.label,
            combo=game.streak.combo,
            back_to_back=game.streak.back_to_back,
            is_paused=self._paused,
            is_over=game.is_over,
            is_winner=is_winner,
        )
