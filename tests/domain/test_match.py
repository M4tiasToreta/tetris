import random

from fakes import TSD_SLOT, FixedSequence, board_from

from tetris.domain.board import Board
from tetris.domain.game import Game
from tetris.domain.match import Match
from tetris.domain.position import Position
from tetris.domain.ruleset import MODERN
from tetris.domain.tetromino import Tetromino


def player(*tetrominoes, board=None) -> Game:
    return Game(FixedSequence(*tetrominoes), board, ruleset=MODERN, garbage_rng=random.Random(1))


def tsd(game: Game) -> None:
    game.rotate_clockwise()
    for _ in range(19):
        game.soft_drop()
    game.rotate_clockwise()
    game.hard_drop()


def test_attack_sent_by_one_player_arrives_as_garbage_for_the_other():
    match = Match(player(Tetromino.T, board=board_from(*TSD_SLOT)), player(Tetromino.O))
    match.act(0, tsd)
    assert match.game(1).pending_garbage == 4
    assert match.game(0).pending_garbage == 0


def test_the_last_player_standing_wins():
    blocked = Board()
    blocked.lock({Position(row, 4) for row in range(2, 22)}, Tetromino.I)
    match = Match(player(Tetromino.O), player(Tetromino.O, board=blocked))
    assert match.winner is None
    match.act(1, Game.hard_drop)  # locks entirely above the board
    assert match.is_over
    assert match.winner == 0


def test_time_passes_for_both_players():
    match = Match(player(Tetromino.O), player(Tetromino.O))
    match.advance(3000)
    assert match.game(0).active.origin.row == 3
    assert match.game(1).active.origin.row == 3


def test_a_finished_match_ignores_actions():
    blocked = Board()
    blocked.lock({Position(1, 4)}, Tetromino.I)
    match = Match(player(Tetromino.O), player(Tetromino.T, board=blocked))
    assert match.winner == 0
    match.act(0, Game.hard_drop)
    assert match.game(0).locked_cells() == {}
