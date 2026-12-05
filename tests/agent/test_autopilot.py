from fakes import TSD_SLOT, FixedSequence, ZeroValue, board_from

from tetris.agent.application.agent_player import AgentPlayer
from tetris.agent.application.autopilot import AgentAutopilot
from tetris.application.play_session import Mode, PlaySession, PlaySettings
from tetris.domain.board import Board
from tetris.domain.game import Game
from tetris.domain.position import Position
from tetris.domain.ruleset import MODERN
from tetris.domain.tetromino import Tetromino


def test_the_autopilot_plays_one_whole_piece():
    game = Game(FixedSequence(Tetromino.T, Tetromino.O), board_from(*TSD_SLOT), ruleset=MODERN)
    AgentAutopilot(AgentPlayer(ZeroValue())).play_piece(game)
    assert game.pieces_locked == 1
    assert game.last_clear.label == "T-SPIN DOUBLE"


def test_the_autopilot_does_nothing_when_no_placement_exists():
    board = Board()
    board.lock({Position(1, 4)}, Tetromino.I)
    game = Game(FixedSequence(Tetromino.T), board, ruleset=MODERN)
    AgentAutopilot(AgentPlayer(ZeroValue())).play_piece(game)
    assert game.pieces_locked == 0


def test_the_trained_agent_can_drive_a_watch_session():
    session = PlaySession(PlaySettings(Mode.WATCH, ai_pieces_per_second=10),
                          AgentAutopilot(AgentPlayer(ZeroValue())))
    session.update(1000)
    assert session.view().boards[0].pieces == 10
