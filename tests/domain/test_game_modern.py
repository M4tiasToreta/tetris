import random

from fakes import TSD_SLOT, FixedSequence, board_from

from tetris.domain.board import Board
from tetris.domain.clearing import LineClear, SpinKind
from tetris.domain.events import PieceLocked
from tetris.domain.game import Game
from tetris.domain.position import Position
from tetris.domain.ruleset import CLASSIC, MODERN
from tetris.domain.tetromino import Tetromino


def modern(*tetrominoes, board=None, **kwargs) -> Game:
    return Game(FixedSequence(*tetrominoes), board, ruleset=MODERN,
                garbage_rng=random.Random(0), **kwargs)


def spin_into_tsd_slot(game: Game) -> None:
    """Drop a T pointing right down column 4, then rotate it into the slot."""
    game.rotate_clockwise()
    for _ in range(19):
        game.soft_drop()
    game.rotate_clockwise()
    game.hard_drop()


def test_a_t_spin_double_scores_1200_and_sends_four_lines():
    game = modern(Tetromino.T, board=board_from(*TSD_SLOT))
    game.pull_events()
    spin_into_tsd_slot(game)
    [event] = game.pull_events()
    assert event == PieceLocked(LineClear(2, SpinKind.FULL), attack=4, sent=4, points=1200)
    assert game.score.points == 1200 + 19
    assert game.last_clear.label == "T-SPIN DOUBLE"


def test_classic_rules_see_the_same_move_as_a_plain_double():
    game = Game(FixedSequence(Tetromino.T), board_from(*TSD_SLOT), ruleset=CLASSIC)
    spin_into_tsd_slot(game)
    [event] = game.pull_events()
    assert event.clear == LineClear(2)
    assert event.points == 300


def test_modern_rotation_kicks_the_i_piece_off_the_wall():
    game = modern(Tetromino.I)
    game.rotate_clockwise()
    while game.move_right():
        pass
    assert game.rotate_clockwise()
    assert max(cell.col for cell in game.active.cells()) == 9


def test_a_grounded_piece_waits_for_the_lock_delay_before_locking():
    game = modern(Tetromino.O, Tetromino.T)
    game.advance(20 * 1000)  # falls to the floor
    game.advance(499)
    assert game.locked_cells() == {}
    game.advance(1)
    assert len(game.locked_cells()) == 4


def test_moving_a_grounded_piece_restarts_the_lock_delay():
    game = modern(Tetromino.O, Tetromino.T)
    game.advance(20 * 1000)
    game.advance(400)
    assert game.move_left()
    game.advance(400)
    assert game.locked_cells() == {}
    game.advance(100)
    assert len(game.locked_cells()) == 4


def test_the_lock_delay_restarts_at_most_fifteen_times():
    game = modern(Tetromino.O, Tetromino.T)
    game.advance(20 * 1000)
    for step in range(15):
        game.advance(400)
        assert game.move_left() if step % 2 == 0 else game.move_right()
    assert game.locked_cells() == {}
    game.advance(400)
    game.move_left()  # sixteenth move: no restart
    game.advance(100)
    assert len(game.locked_cells()) == 4


def test_modern_soft_drop_on_the_floor_does_not_lock():
    game = modern(Tetromino.O)
    for _ in range(20):
        game.soft_drop()
    assert not game.soft_drop()
    assert game.locked_cells() == {}


def test_incoming_garbage_rises_under_the_stack_after_a_piece_that_clears_nothing():
    game = modern(Tetromino.O, Tetromino.T)
    game.receive_garbage(2)
    assert game.pending_garbage == 2
    game.hard_drop()
    cells = game.locked_cells()
    for row in (20, 21):
        garbage = [col for col in range(10) if cells.get(Position(row, col)) is not None]
        assert len(garbage) == 9
    holes = {col for row in (20, 21) for col in range(10) if Position(row, col) not in cells}
    assert len(holes) == 1
    assert cells[Position(18, 4)] is Tetromino.O
    assert game.pending_garbage == 0


def test_a_piece_that_clears_lines_holds_garbage_back():
    game = modern(Tetromino.I, board=board_from("#.........", "###....###"))
    game.receive_garbage(3)
    game.hard_drop()
    assert set(game.locked_cells()) == {Position(21, 0)}  # one line cleared, no garbage rose
    assert game.pending_garbage == 3


def test_a_perfect_clear_sends_ten_lines():
    game = modern(Tetromino.I, board=board_from("###....###"))
    game.hard_drop()
    [event] = game.pull_events()
    assert event.clear.perfect
    assert event.attack == 10


def test_attack_cancels_incoming_garbage_before_it_is_sent():
    game = modern(Tetromino.T, board=board_from(*TSD_SLOT))
    game.receive_garbage(3)
    spin_into_tsd_slot(game)
    [event] = game.pull_events()
    assert (event.attack, event.sent) == (4, 1)
    assert game.pending_garbage == 0


def test_garbage_that_pushes_blocks_above_the_board_ends_the_game():
    board = Board()
    board.lock({Position(row, 0) for row in range(1, 22)}, Tetromino.I)
    game = modern(Tetromino.O, board=board)
    game.receive_garbage(3)
    game.hard_drop()
    assert game.is_over


def test_events_are_handed_out_once():
    game = modern(Tetromino.O)
    game.hard_drop()
    assert len(game.pull_events()) == 1
    assert game.pull_events() == []


def test_a_game_can_start_at_a_higher_speed_level():
    game = modern(Tetromino.O, start_level=10)
    assert game.score.level == 10


def test_the_game_counts_locked_pieces_and_attack_sent():
    game = modern(Tetromino.T, board=board_from(*TSD_SLOT))
    game.receive_garbage(1)
    spin_into_tsd_slot(game)
    game.hard_drop()
    assert game.pieces_locked == 2
    assert game.attack_sent == 3
