from fakes import HeuristicValue

from tetris.agent.application.agent_player import AgentPlayer
from tetris.agent.application.autopilot import AgentAutopilot
from tetris.agent.application.duel import Duel
from tetris.domain.game import Game
from tetris.domain.ruleset import MODERN


class SpawnDropper:
    """A hopeless player: hard-drops every piece where it spawns."""

    def play_piece(self, game: Game) -> None:
        game.hard_drop()


class Idle:
    """Never places a piece."""

    def play_piece(self, game: Game) -> None:
        pass


def agent() -> AgentAutopilot:
    return AgentAutopilot(AgentPlayer(HeuristicValue()))


def test_a_real_agent_beats_a_player_that_drops_at_spawn():
    result = Duel(agent(), SpawnDropper(), MODERN, max_pieces=300).play(4)
    assert result.wins == (4, 0)
    assert result.draws == 0


def test_every_match_is_counted_once():
    result = Duel(agent(), agent(), MODERN, max_pieces=60).play(3)
    assert sum(result.wins) + result.draws == result.matches == 3


def test_a_match_that_reaches_the_piece_limit_is_a_draw():
    result = Duel(Idle(), Idle(), MODERN, max_pieces=10).play(2)
    assert result.draws == 2


def test_who_moves_first_alternates_between_matches():
    order: list[str] = []

    class Named:
        def __init__(self, name: str) -> None:
            self.name = name

        def play_piece(self, game: Game) -> None:
            order.append(self.name)
            game.hard_drop()

    Duel(Named("a"), Named("b"), MODERN, max_pieces=1).play(2)
    assert order == ["a", "b", "b", "a"]


def test_the_same_seed_gives_the_same_result():
    first = Duel(agent(), SpawnDropper(), MODERN, seed=5, max_pieces=100).play(2)
    second = Duel(agent(), SpawnDropper(), MODERN, seed=5, max_pieces=100).play(2)
    assert first == second


def test_the_result_reports_win_rates():
    result = Duel(agent(), SpawnDropper(), MODERN, max_pieces=300).play(2)
    assert result.win_rate(0) == 1.0
    assert result.win_rate(1) == 0.0
