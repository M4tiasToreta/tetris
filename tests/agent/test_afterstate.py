from fakes import TSD_SLOT, board_from

from tetris.agent.domain.afterstate import board_grid, simulate
from tetris.agent.domain.placement import Placement
from tetris.domain.active_piece import ActivePiece
from tetris.domain.board import Board
from tetris.domain.clearing import LineClear, SpinKind, Streak
from tetris.domain.position import Position
from tetris.domain.tetromino import Rotation, Tetromino


def grid_of(board: Board):
    return board_grid(board.locked_cells(), board.height, board.width)


def test_the_grid_marks_locked_cells():
    grid = grid_of(board_from("#........#"))
    assert grid.shape == (22, 10)
    assert grid[21, 0] and grid[21, 9] and not grid[21, 1]


def test_simulating_a_t_spin_double_clears_two_rows_and_sends_four():
    piece = ActivePiece(Tetromino.T, Rotation.TWO, Position(19, 3))
    outcome = simulate(grid_of(board_from(*TSD_SLOT)), Placement(piece, (), SpinKind.FULL),
                       Streak(), pending_garbage=0)
    assert outcome.clear == LineClear(2, SpinKind.FULL)
    assert outcome.attack == 4
    assert outcome.streak == Streak(combo=0, back_to_back=0)
    assert outcome.grid[21, 3] and outcome.grid.sum() == 1  # only the overhang is left
    assert not outcome.tops_out


def test_simulation_does_not_change_the_original_grid():
    grid = grid_of(Board())
    piece = ActivePiece(Tetromino.O, Rotation.SPAWN, Position(20, 0))
    simulate(grid, Placement(piece, (), SpinKind.NONE), Streak(), 0)
    assert grid.sum() == 0


def test_attack_cancels_pending_garbage_in_the_simulation():
    piece = ActivePiece(Tetromino.T, Rotation.TWO, Position(19, 3))
    outcome = simulate(grid_of(board_from(*TSD_SLOT)), Placement(piece, (), SpinKind.FULL),
                       Streak(), pending_garbage=6)
    assert outcome.pending_garbage == 2


def test_locking_entirely_in_the_hidden_rows_tops_out():
    piece = ActivePiece(Tetromino.O, Rotation.SPAWN, Position(0, 4))
    outcome = simulate(grid_of(Board()), Placement(piece, (), SpinKind.NONE), Streak(), 0)
    assert outcome.tops_out


def test_a_cleared_board_is_a_perfect_clear():
    piece = ActivePiece(Tetromino.I, Rotation.SPAWN, Position(20, 3))
    outcome = simulate(grid_of(board_from("###....###")), Placement(piece, (), SpinKind.NONE),
                       Streak(), 0)
    assert outcome.clear.perfect
    assert outcome.attack == 10
