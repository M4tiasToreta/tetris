from fakes import TSD_SLOT, board_from

from tetris.domain.active_piece import ActivePiece
from tetris.domain.clearing import SpinKind
from tetris.domain.position import Position
from tetris.domain.spin import detect_t_spin
from tetris.domain.tetromino import Rotation, Tetromino


def t_piece(rotation: Rotation, row: int, col: int) -> ActivePiece:
    return ActivePiece(Tetromino.T, rotation, Position(row, col))


def blocked(board):
    return lambda cell: not board.fits({cell})


def test_a_t_with_three_corners_and_both_front_corners_filled_is_a_full_t_spin():
    board = board_from(*TSD_SLOT)
    piece = t_piece(Rotation.TWO, 19, 3)
    assert detect_t_spin(piece, blocked(board), kick_index=0) is SpinKind.FULL


def test_a_t_with_only_one_front_corner_filled_is_a_mini():
    board = board_from(
        "#.........",
        "..........",
        "#.#.......",
    )
    piece = t_piece(Rotation.SPAWN, 19, 0)  # points up; front corners (19,0) and (19,2)
    assert detect_t_spin(piece, blocked(board), kick_index=0) is SpinKind.MINI


def test_the_last_srs_kick_upgrades_a_mini_to_a_full_t_spin():
    board = board_from(
        "#.........",
        "..........",
        "#.#.......",
    )
    piece = t_piece(Rotation.SPAWN, 19, 0)
    assert detect_t_spin(piece, blocked(board), kick_index=4) is SpinKind.FULL


def test_walls_and_the_floor_count_as_filled_corners():
    board = board_from("..........")
    piece = t_piece(Rotation.TWO, 20, -1)  # corners outside the left wall and below the floor
    assert detect_t_spin(piece, blocked(board), kick_index=0) is not SpinKind.NONE


def test_fewer_than_three_filled_corners_is_no_spin():
    board = board_from("..........")
    piece = t_piece(Rotation.TWO, 19, 3)
    assert detect_t_spin(piece, blocked(board), kick_index=0) is SpinKind.NONE


def test_only_t_pieces_spin():
    board = board_from(*TSD_SLOT)
    piece = ActivePiece(Tetromino.J, Rotation.TWO, Position(19, 3))
    assert detect_t_spin(piece, blocked(board), kick_index=0) is SpinKind.NONE
