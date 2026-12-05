import pytest

from tetris.domain.position import Position
from tetris.domain.tetromino import Rotation, Tetromino


def test_every_tetromino_has_four_cells_in_every_rotation():
    for tetromino in Tetromino:
        for rotation in Rotation:
            assert len(tetromino.cells(rotation)) == 4


def test_rotating_clockwise_four_times_returns_to_spawn():
    rotation = Rotation.SPAWN
    for _ in range(4):
        rotation = rotation.clockwise()
    assert rotation is Rotation.SPAWN


def test_counterclockwise_undoes_clockwise():
    for rotation in Rotation:
        assert rotation.clockwise().counterclockwise() is rotation


def test_o_tetromino_looks_the_same_in_every_rotation():
    shapes = {Tetromino.O.cells(rotation) for rotation in Rotation}
    assert len(shapes) == 1


def test_t_tetromino_points_up_at_spawn_and_right_after_rotating_clockwise():
    assert Tetromino.T.cells(Rotation.SPAWN) == {
        Position(0, 1), Position(1, 0), Position(1, 1), Position(1, 2)
    }
    assert Tetromino.T.cells(Rotation.RIGHT) == {
        Position(0, 1), Position(1, 1), Position(1, 2), Position(2, 1)
    }


def test_i_tetromino_is_horizontal_at_spawn_and_vertical_after_rotating():
    assert {cell.row for cell in Tetromino.I.cells(Rotation.SPAWN)} == {1}
    assert {cell.col for cell in Tetromino.I.cells(Rotation.RIGHT)} == {2}


@pytest.mark.parametrize("tetromino", list(Tetromino))
def test_cells_stay_inside_the_bounding_box(tetromino):
    for rotation in Rotation:
        for cell in tetromino.cells(rotation):
            assert 0 <= cell.row < tetromino.box_size
            assert 0 <= cell.col < tetromino.box_size
