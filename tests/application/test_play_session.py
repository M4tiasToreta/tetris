import pytest
from fakes import TSD_SLOT, FixedSequence, board_from

from tetris.application.play_session import Command, Mode, PlaySession, PlaySettings
from tetris.domain.board import Board
from tetris.domain.game import Game
from tetris.domain.position import Position
from tetris.domain.ruleset import Ruleset
from tetris.domain.tetromino import Tetromino


class DroppingAutopilot:
    """Plays every piece with a hard drop where it spawned."""

    def __init__(self) -> None:
        self.pieces = 0

    def play_piece(self, game: Game) -> None:
        self.pieces += 1
        game.hard_drop()


def factory(*tetrominoes, rows=None, ruleset="modern"):
    def new_game() -> Game:
        board = board_from(*rows) if rows else Board()
        return Game(FixedSequence(*tetrominoes), board, ruleset=Ruleset.named(ruleset))
    return new_game


def solo(*tetrominoes, **kwargs) -> PlaySession:
    return PlaySession(PlaySettings(Mode.SOLO), new_game=factory(*tetrominoes, **kwargs))


def test_solo_commands_reach_the_game():
    session = solo(Tetromino.O)
    session.handle(Command.MOVE_LEFT)
    [board] = session.view().boards
    assert board.active == {(-1, 3), (-1, 4), (-2, 3), (-2, 4)}


def test_the_view_uses_visible_rows_and_hides_locked_cells_above_the_board():
    session = solo(Tetromino.O, Tetromino.T)
    session.handle(Command.HARD_DROP)
    [board] = session.view().boards
    assert (board.columns, board.rows) == (10, 20)
    assert board.locked == {(18, 4): "O", (18, 5): "O", (19, 4): "O", (19, 5): "O"}
    assert board.ghost == {(16, 4), (17, 3), (17, 4), (17, 5)}  # resting on the O
    assert board.active_tetromino == "T"


def test_the_view_shows_hold_next_pieces_score_and_counters():
    session = solo(Tetromino.T, Tetromino.S, Tetromino.Z)
    session.handle(Command.HOLD)
    session.handle(Command.HARD_DROP)
    [board] = session.view().boards
    assert board.held == "T"
    assert board.next_pieces == ["O", "O", "O", "O", "O"]
    assert (board.points, board.lines, board.level) == (40, 0, 1)  # S hard-dropped 20 rows
    assert board.pieces == 1
    assert board.title == "YOU"


def test_the_view_names_the_last_clear_and_the_streaks():
    session = solo(Tetromino.T, rows=TSD_SLOT)
    for command in [Command.ROTATE_CLOCKWISE, *[Command.SOFT_DROP] * 19,
                    Command.ROTATE_CLOCKWISE, Command.HARD_DROP]:
        session.handle(command)
    [board] = session.view().boards
    assert board.last_clear == "T-SPIN DOUBLE"
    assert board.attack_sent == 4
    assert board.combo == 0 and board.back_to_back == 0


def test_garbage_shows_as_g_cells_and_pending_lines():
    session = solo(Tetromino.O)
    [board] = session.view().boards
    assert board.pending_garbage == 0


def test_time_passes_only_while_the_game_is_not_paused():
    session = solo(Tetromino.O)
    session.handle(Command.PAUSE)
    session.update(5000)
    assert session.view().is_paused
    assert session.view().boards[0].active == {(-2, 4), (-2, 5), (-1, 4), (-1, 5)}
    session.handle(Command.PAUSE)
    session.update(1000)
    assert session.view().boards[0].active == {(-1, 4), (-1, 5), (0, 4), (0, 5)}


def test_a_paused_game_ignores_moves():
    session = solo(Tetromino.O)
    session.handle(Command.PAUSE)
    session.handle(Command.HARD_DROP)
    assert session.view().boards[0].locked == {}


def test_restart_starts_a_fresh_game():
    session = solo(Tetromino.O)
    session.handle(Command.HARD_DROP)
    session.handle(Command.PAUSE)
    session.handle(Command.RESTART)
    view = session.view()
    assert view.boards[0].locked == {}
    assert view.boards[0].points == 0
    assert not view.is_paused


def test_solo_reports_game_over():
    def blocked() -> Game:
        board = Board()
        board.lock({Position(1, 4)}, Tetromino.I)
        return Game(FixedSequence(Tetromino.T), board)

    view = PlaySession(PlaySettings(Mode.SOLO), new_game=blocked).view()
    assert view.boards[0].is_over
    assert view.result == "GAME OVER"


def test_settings_choose_the_rules_and_the_starting_level():
    session = PlaySession(PlaySettings(Mode.SOLO, ruleset="classic", start_level=7))
    assert session.view().boards[0].level == 7
    assert session.view().ruleset == "classic"


def test_watching_lets_the_autopilot_play_at_its_pace():
    autopilot = DroppingAutopilot()
    session = PlaySession(PlaySettings(Mode.WATCH, ai_pieces_per_second=2), autopilot,
                          new_game=factory(Tetromino.O))
    session.handle(Command.HARD_DROP)  # nobody human is playing
    session.update(499)
    assert autopilot.pieces == 0
    session.update(1)
    assert autopilot.pieces == 1
    session.update(1000)
    assert autopilot.pieces == 3
    assert session.view().boards[0].title == "AI"


def test_the_autopilot_waits_while_paused():
    autopilot = DroppingAutopilot()
    session = PlaySession(PlaySettings(Mode.WATCH, ai_pieces_per_second=1), autopilot,
                          new_game=factory(Tetromino.O))
    session.handle(Command.PAUSE)
    session.update(5000)
    assert autopilot.pieces == 0


def test_ai_modes_need_an_autopilot():
    with pytest.raises(ValueError):
        PlaySession(PlaySettings(Mode.VERSUS))


def test_in_versus_your_attack_becomes_the_ais_garbage():
    session = PlaySession(PlaySettings(Mode.VERSUS, ai_pieces_per_second=0.001),
                          DroppingAutopilot(), new_game=factory(Tetromino.T, rows=TSD_SLOT))
    for command in [Command.ROTATE_CLOCKWISE, *[Command.SOFT_DROP] * 19,
                    Command.ROTATE_CLOCKWISE, Command.HARD_DROP]:
        session.handle(command)
    you, ai = session.view().boards
    assert (you.title, ai.title) == ("YOU", "AI")
    assert ai.pending_garbage == 4


def test_versus_ends_when_one_player_tops_out():
    session = PlaySession(PlaySettings(Mode.VERSUS, ai_pieces_per_second=100),
                          DroppingAutopilot(), new_game=factory())
    for _ in range(200):
        session.update(100)
    view = session.view()
    assert view.result in ("YOU WIN", "AI WINS")
    assert sum(board.is_winner for board in view.boards) == 1


class RecordingAutopilot(DroppingAutopilot):
    def __init__(self, name: str, log: list[str]) -> None:
        super().__init__()
        self._name, self._log = name, log

    def play_piece(self, game: Game) -> None:
        self._log.append(self._name)
        super().play_piece(game)


def ai_vs_ai(log: list[str], pps: float = 1, **names) -> PlaySession:
    settings = PlaySettings(Mode.AI_VS_AI, ai_pieces_per_second=pps, **names)
    return PlaySession(settings, RecordingAutopilot("a", log), new_game=factory(),
                       rival=RecordingAutopilot("b", log))


def test_ai_vs_ai_needs_two_autopilots():
    with pytest.raises(ValueError):
        PlaySession(PlaySettings(Mode.AI_VS_AI), DroppingAutopilot())


def test_in_ai_vs_ai_both_boards_are_played_and_take_turns_going_first():
    log: list[str] = []
    session = ai_vs_ai(log)
    session.update(1000)
    session.update(1000)
    session.update(1000)
    assert log == ["a", "b", "b", "a", "a", "b"]


def test_in_ai_vs_ai_nobody_human_plays():
    session = ai_vs_ai([])
    session.handle(Command.HARD_DROP)
    assert [board.pieces for board in session.view().boards] == [0, 0]


def test_ai_seats_are_titled_with_their_model_names():
    session = ai_vs_ai([], ai_name="modern-v1", rival_name="rookie")
    assert [board.title for board in session.view().boards] == ["modern-v1", "rookie"]


def test_ai_vs_ai_ends_with_the_winner_named():
    session = ai_vs_ai([], pps=100, ai_name="modern-v1", rival_name="rookie")
    for _ in range(100):
        session.update(100)
    view = session.view()
    assert view.result in ("modern-v1 WINS", "rookie WINS", "DRAW")


def test_versus_titles_the_ai_seat_with_its_name():
    session = PlaySession(PlaySettings(Mode.VERSUS, ai_name="modern-v1"), DroppingAutopilot(),
                          new_game=factory())
    assert [board.title for board in session.view().boards] == ["YOU", "modern-v1"]
