from tetris.domain.board import Board
from tetris.domain.position import Position
from tetris.domain.tetromino import Tetromino


def fill_row(board: Board, row: int, except_col: int | None = None) -> None:
    cells = {Position(row, col) for col in range(board.width) if col != except_col}
    board.lock(cells, Tetromino.I)


def test_an_empty_board_has_ten_columns_and_twenty_two_rows():
    board = Board()
    assert (board.width, board.height) == (10, 22)
    assert board.hidden_rows == 2
    assert board.locked_cells() == {}


def test_cells_outside_the_walls_or_below_the_floor_do_not_fit():
    board = Board()
    assert board.fits({Position(0, 0), Position(21, 9)})
    assert not board.fits({Position(5, -1)})
    assert not board.fits({Position(5, 10)})
    assert not board.fits({Position(22, 0)})
    assert not board.fits({Position(-1, 0)})


def test_locked_cells_block_other_cells():
    board = Board()
    board.lock({Position(21, 4)}, Tetromino.T)
    assert not board.fits({Position(21, 4)})
    assert board.locked_cells() == {Position(21, 4): Tetromino.T}


def test_clearing_a_full_row_drops_the_rows_above_it():
    board = Board()
    fill_row(board, 21)
    board.lock({Position(20, 3)}, Tetromino.S)
    assert board.clear_full_rows() == 1
    assert board.locked_cells() == {Position(21, 3): Tetromino.S}


def test_a_row_with_a_gap_is_not_cleared():
    board = Board()
    fill_row(board, 21, except_col=7)
    assert board.clear_full_rows() == 0
    assert len(board.locked_cells()) == 9


def test_clearing_four_rows_at_once_is_a_tetris():
    board = Board()
    for row in range(18, 22):
        fill_row(board, row)
    board.lock({Position(17, 0)}, Tetromino.J)
    assert board.clear_full_rows() == 4
    assert board.locked_cells() == {Position(21, 0): Tetromino.J}


def test_non_adjacent_full_rows_are_both_cleared():
    board = Board()
    fill_row(board, 21)
    fill_row(board, 20, except_col=0)
    fill_row(board, 19)
    assert board.clear_full_rows() == 2
    assert set(board.locked_cells()) == {Position(21, col) for col in range(1, 10)}


def test_a_cell_is_hidden_when_it_is_above_the_visible_board():
    board = Board()
    assert board.is_hidden(Position(1, 0))
    assert not board.is_hidden(Position(2, 0))
