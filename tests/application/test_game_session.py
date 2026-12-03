from tetris.application.game_session import Command, GameSession
from tetris.domain.board import Board
from tetris.domain.game import Game
from tetris.domain.position import Position
from tetris.domain.tetromino import Tetromino


class FixedSequence:
    def __init__(self, *tetrominoes: Tetromino) -> None:
        self._queue = list(tetrominoes)

    def take(self) -> Tetromino:
        return self._queue.pop(0) if self._queue else Tetromino.O

    def preview(self, count: int) -> list[Tetromino]:
        return (self._queue + [Tetromino.O] * count)[:count]


def session_with(*tetrominoes: Tetromino, board_factory=Board) -> GameSession:
    return GameSession(lambda: Game(FixedSequence(*tetrominoes), board_factory()))


def test_commands_reach_the_game():
    session = session_with(Tetromino.O)
    session.handle(Command.MOVE_LEFT)
    assert session.view().active == {(-1, 3), (-1, 4), (-2, 3), (-2, 4)}


def test_the_view_uses_visible_rows_and_hides_locked_cells_above_the_board():
    session = session_with(Tetromino.O, Tetromino.T)
    session.handle(Command.HARD_DROP)
    view = session.view()
    assert (view.columns, view.rows) == (10, 20)
    assert view.locked == {(18, 4): "O", (18, 5): "O", (19, 4): "O", (19, 5): "O"}
    assert view.ghost == {(16, 4), (17, 3), (17, 4), (17, 5)}  # resting on the O
    assert view.active_tetromino == "T"


def test_the_view_shows_hold_next_pieces_and_score():
    session = session_with(Tetromino.T, Tetromino.S, Tetromino.Z)
    session.handle(Command.HOLD)
    view = session.view()
    assert view.held == "T"
    assert not view.can_hold
    assert view.next_pieces == ["Z", "O", "O", "O", "O"]
    assert (view.points, view.lines, view.level) == (0, 0, 1)


def test_time_passes_only_while_the_game_is_not_paused():
    session = session_with(Tetromino.O)
    session.handle(Command.PAUSE)
    session.update(5000)
    assert session.view().is_paused
    assert session.view().active == {(-2, 4), (-2, 5), (-1, 4), (-1, 5)}
    session.handle(Command.PAUSE)
    session.update(1000)
    assert session.view().active == {(-1, 4), (-1, 5), (0, 4), (0, 5)}


def test_a_paused_game_ignores_moves():
    session = session_with(Tetromino.O)
    session.handle(Command.PAUSE)
    session.handle(Command.HARD_DROP)
    assert session.view().locked == {}


def test_restart_starts_a_fresh_game():
    session = session_with(Tetromino.O)
    session.handle(Command.HARD_DROP)
    session.handle(Command.PAUSE)
    session.handle(Command.RESTART)
    view = session.view()
    assert view.locked == {}
    assert view.points == 0
    assert not view.is_paused


def test_the_view_reports_game_over():
    def blocked_board() -> Board:
        board = Board()
        board.lock({Position(1, 4)}, Tetromino.I)
        return board

    session = session_with(Tetromino.T, board_factory=blocked_board)
    assert session.view().is_over
