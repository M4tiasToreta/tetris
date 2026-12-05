import numpy as np
from fakes import board_from

from tetris.agent.domain.afterstate import board_grid
from tetris.agent.domain.features import FEATURE_NAMES, board_features, feature_matrix
from tetris.agent.domain.afterstate import Outcome
from tetris.domain.clearing import LineClear, SpinKind, Streak


def raw(*rows: str) -> dict[str, np.ndarray]:
    board = board_from(*rows)
    grid = board_grid(board.locked_cells(), board.height, board.width)
    return {name: values[0] for name, values in board_features(grid[None]).items()}


def test_an_empty_board_has_no_height_holes_or_bumps():
    features = raw("..........")
    assert features["max_height"] == 0
    assert features["holes"] == 0
    assert features["bumpiness"] == 0
    assert list(features["heights"]) == [0] * 10


def test_column_heights_count_from_the_floor():
    features = raw("#.........", "##........")
    assert list(features["heights"][:3]) == [2, 1, 0]
    assert features["aggregate_height"] == 3
    assert features["bumpiness"] == 2


def test_empty_cells_covered_from_above_are_holes():
    features = raw("##........", ".#........", "..........")
    assert features["holes"] == 3
    assert features["rows_with_holes"] == 2


def test_wells_are_columns_lower_than_both_neighbours():
    features = raw("#.########", "#.########")
    assert features["wells"] == 2
    assert features["deepest_well"] == 2


def test_the_feature_matrix_has_one_normalised_row_per_outcome():
    board = board_from("#.........")
    grid = board_grid(board.locked_cells(), board.height, board.width)
    outcomes = [
        Outcome(LineClear(0), 0, Streak(), grid, False, 0),
        Outcome(LineClear(2, SpinKind.FULL), 4, Streak(0, 0), grid, False, 3),
    ]
    matrix = feature_matrix(outcomes)
    assert matrix.shape == (2, len(FEATURE_NAMES))
    assert matrix.dtype == np.float32
    assert np.all(np.abs(matrix) <= 1.5)
    tspin = FEATURE_NAMES.index("t_spin")
    assert (matrix[0, tspin], matrix[1, tspin]) == (0, 1)
