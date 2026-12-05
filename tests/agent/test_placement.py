from fakes import TSD_SLOT, board_from

from fakes import FixedSequence

from tetris.agent.application.agent_player import AgentPlayer
from tetris.agent.domain.placement import Matrix, Move, find_placements
from tetris.domain.active_piece import ActivePiece
from tetris.domain.board import Board
from tetris.domain.clearing import SpinKind
from tetris.domain.game import Game
from tetris.domain.position import Position
from tetris.domain.ruleset import MODERN
from tetris.domain.tetromino import Tetromino


def matrix_of(board: Board) -> Matrix:
    return Matrix.from_cells(board.locked_cells(), board.height, board.width)


def placements_on(board: Board, tetromino: Tetromino, wall_kicks=True, spins=True):
    start = ActivePiece.spawn(tetromino, board.width)
    return start, find_placements(start, matrix_of(board), wall_kicks=wall_kicks, spins=spins)


def test_an_o_piece_can_land_in_nine_columns_of_an_empty_board():
    _, placements = placements_on(Board(), Tetromino.O)
    assert len(placements) == 9


def test_placements_with_the_same_cells_are_found_once():
    assert len(placements_on(Board(), Tetromino.T)[1]) == 8 + 9 + 8 + 9
    assert len(placements_on(Board(), Tetromino.I)[1]) == 7 + 10
    assert len(placements_on(Board(), Tetromino.S)[1]) == 8 + 9


def test_every_placement_rests_on_the_stack_and_its_moves_lead_there_in_a_real_game():
    rows = ("..##....#.", "#.##.#..##")
    for tetromino in Tetromino:
        _, placements = placements_on(board_from(*rows), tetromino)
        for placement in placements:
            game = Game(FixedSequence(tetromino), board_from(*rows), ruleset=MODERN)
            AgentPlayer.press_moves(game, placement.moves)
            assert game.active == placement.piece
            assert game.ghost() == game.active  # resting on the stack


def test_the_matrix_treats_walls_and_floor_as_blocked():
    matrix = matrix_of(board_from("#........."))
    assert matrix.is_blocked(Position(21, 0))
    assert not matrix.is_blocked(Position(21, 1))
    assert matrix.is_blocked(Position(22, 1))
    assert matrix.is_blocked(Position(5, -1))
    assert matrix.is_blocked(Position(5, 10))


def test_pieces_can_be_tucked_under_an_overhang():
    board = board_from("###.......", "..........", "..........")
    _, placements = placements_on(board, Tetromino.O)
    cells = [p.piece.cells() for p in placements]
    assert {Position(20, 0), Position(20, 1), Position(21, 0), Position(21, 1)} in cells


def test_the_search_finds_the_t_spin_double():
    _, placements = placements_on(board_from(*TSD_SLOT), Tetromino.T)
    spins = [p for p in placements if p.spin is SpinKind.FULL]
    assert any(
        p.piece.cells() == {Position(20, 3), Position(20, 4), Position(20, 5), Position(21, 4)}
        for p in spins
    )
    assert spins[0].moves[-1] in (Move.ROTATE_CLOCKWISE, Move.ROTATE_COUNTERCLOCKWISE)


def test_without_spin_rules_no_placement_is_a_spin():
    _, placements = placements_on(board_from(*TSD_SLOT), Tetromino.T, wall_kicks=False, spins=False)
    assert all(p.spin is SpinKind.NONE for p in placements)
