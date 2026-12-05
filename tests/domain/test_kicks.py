from tetris.domain.active_piece import ActivePiece
from tetris.domain.kicks import kick_offsets, rotation_candidates
from tetris.domain.position import Position
from tetris.domain.tetromino import Rotation, Tetromino


def test_without_wall_kicks_a_rotation_has_one_candidate_in_place():
    piece = ActivePiece.spawn(Tetromino.T, 10)
    candidates = rotation_candidates(piece, clockwise=True, wall_kicks=False)
    assert candidates == [(piece.rotated_clockwise(), 0)]


def test_srs_gives_five_kick_tests_for_every_piece_but_o():
    for tetromino in Tetromino:
        for rotation in Rotation:
            offsets = kick_offsets(tetromino, rotation, rotation.clockwise())
            assert len(offsets) == (1 if tetromino is Tetromino.O else 5)
            assert offsets[0] == Position(0, 0)


def test_srs_kick_offsets_turn_y_up_into_rows_down():
    # JLSTZ 0->R is (0,0) (-1,0) (-1,+1) (0,-2) (-1,-2) with y pointing up.
    assert kick_offsets(Tetromino.T, Rotation.SPAWN, Rotation.RIGHT) == (
        Position(0, 0), Position(0, -1), Position(-1, -1), Position(2, 0), Position(2, -1)
    )
    # I R->2 is (0,0) (-1,0) (+2,0) (-1,+2) (+2,-1).
    assert kick_offsets(Tetromino.I, Rotation.RIGHT, Rotation.TWO) == (
        Position(0, 0), Position(0, -1), Position(0, 2), Position(-2, -1), Position(1, 2)
    )


def test_kick_candidates_are_tried_in_order_with_their_index():
    piece = ActivePiece.spawn(Tetromino.J, 10)
    candidates = rotation_candidates(piece, clockwise=False, wall_kicks=True)
    assert [index for _, index in candidates] == [0, 1, 2, 3, 4]
    assert all(candidate.rotation is Rotation.LEFT for candidate, _ in candidates)
