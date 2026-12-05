from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum, auto

from tetris.domain.game import Game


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


Cell = tuple[int, int]
"""(row, col) on the visible board: row 0 is the top visible row, negative rows are hidden."""


@dataclass(frozen=True)
class GameView:
    """Read model of a game, ready to be drawn or sent over the wire."""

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
    is_paused: bool
    is_over: bool


class GameSession:
    """Use case: play one game at a time, with pause and restart."""

    NEXT_PIECES_SHOWN = 5

    def __init__(self, new_game: Callable[[], Game] = Game) -> None:
        self._new_game = new_game
        self._game = new_game()
        self._paused = False

    def handle(self, command: Command) -> None:
        if command is Command.RESTART:
            self._game = self._new_game()
            self._paused = False
            return
        if command is Command.PAUSE:
            self._paused = not self._paused and not self._game.is_over
            return
        if self._paused:
            return
        game = self._game
        actions: dict[Command, Callable[[], object]] = {
            Command.MOVE_LEFT: game.move_left,
            Command.MOVE_RIGHT: game.move_right,
            Command.ROTATE_CLOCKWISE: game.rotate_clockwise,
            Command.ROTATE_COUNTERCLOCKWISE: game.rotate_counterclockwise,
            Command.SOFT_DROP: game.soft_drop,
            Command.HARD_DROP: game.hard_drop,
            Command.HOLD: game.hold,
        }
        actions[command]()

    def update(self, elapsed_ms: int) -> None:
        if not self._paused:
            self._game.advance(elapsed_ms)

    def view(self) -> GameView:
        game = self._game
        hidden = game.hidden_rows

        def visible(cells) -> frozenset[Cell]:
            return frozenset((cell.row - hidden, cell.col) for cell in cells)

        return GameView(
            columns=game.board_width,
            rows=game.visible_rows,
            locked={
                (cell.row - hidden, cell.col): tetromino.value
                for cell, tetromino in game.locked_cells().items()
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
            is_paused=self._paused,
            is_over=game.is_over,
        )
