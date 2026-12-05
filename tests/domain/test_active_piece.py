import pytest

from tetris.domain.active_piece import ActivePiece
from tetris.domain.position import Position
from tetris.domain.tetromino import Rotation, Tetromino


def test_pieces_spawn_centred_in_a_ten_wide_board():
    assert {c.col for c in ActivePiece.spawn(Tetromino.I, 10).cells()} == {3, 4, 5, 6}
    assert {c.col for c in ActivePiece.spawn(Tetromino.O, 10).cells()} == {4, 5}
    assert {c.col for c in ActivePiece.spawn(Tetromino.T, 10).cells()} == {3, 4, 5}


def test_pieces_spawn_in_the_two_hidden_rows_above_the_visible_board():
    for tetromino in Tetromino:
        assert {c.row for c in ActivePiece.spawn(tetromino, 10).cells()} <= {0, 1}


def test_moving_a_piece_shifts_every_cell():
    piece = ActivePiece.spawn(Tetromino.O, 10)
    moved = piece.moved(rows=2, cols=-1)
    assert moved.cells() == {Position(c.row + 2, c.col - 1) for c in piece.cells()}


def test_active_piece_is_immutable():
    piece = ActivePiece.spawn(Tetromino.T, 10)
    piece.moved(rows=1, cols=0)
    piece.rotated_clockwise()
    assert piece == ActivePiece.spawn(Tetromino.T, 10)
    with pytest.raises(AttributeError):
        piece.rotation = Rotation.LEFT  # type: ignore[misc]


def test_rotating_keeps_the_origin_and_changes_the_rotation():
    piece = ActivePiece.spawn(Tetromino.T, 10)
    rotated = piece.rotated_clockwise()
    assert rotated.origin == piece.origin
    assert rotated.rotation is Rotation.RIGHT
    assert rotated.rotated_counterclockwise() == piece


def test_position_addition():
    assert Position(1, 2) + Position(3, 4) == Position(4, 6)
