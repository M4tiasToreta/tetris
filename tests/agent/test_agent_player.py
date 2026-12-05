import random

from fakes import TSD_SLOT, FixedSequence, ZeroValue, board_from

from tetris.agent.application.agent_player import AgentPlayer
from tetris.domain.clearing import SpinKind
from tetris.domain.game import Game
from tetris.domain.ruleset import CLASSIC, MODERN
from tetris.domain.seven_bag import SevenBag
from tetris.domain.tetromino import Tetromino


def test_with_no_knowledge_the_agent_takes_the_biggest_attack():
    game = Game(FixedSequence(Tetromino.T, Tetromino.O), board_from(*TSD_SLOT), ruleset=MODERN)
    decision = AgentPlayer(ZeroValue()).decide(game)
    assert decision.candidate.outcome.clear.spin is SpinKind.FULL
    assert decision.candidate.outcome.attack == 4


def test_playing_a_decision_locks_the_piece_where_it_planned():
    game = Game(FixedSequence(Tetromino.T, Tetromino.O), board_from(*TSD_SLOT), ruleset=MODERN)
    player = AgentPlayer(ZeroValue())
    player.play(game, player.decide(game))
    [event] = game.pull_events()
    assert event.clear.label == "T-SPIN DOUBLE"


def test_hold_is_considered_as_another_option():
    game = Game(FixedSequence(Tetromino.O, Tetromino.I), ruleset=MODERN)
    candidates, _ = AgentPlayer(ZeroValue()).candidates(game)
    assert {c.uses_hold for c in candidates} == {False, True}
    assert {c.placement.piece.tetromino for c in candidates if c.uses_hold} == {Tetromino.I}


def test_classic_rules_give_no_spin_candidates():
    game = Game(FixedSequence(Tetromino.T), board_from(*TSD_SLOT), ruleset=CLASSIC)
    candidates, _ = AgentPlayer(ZeroValue()).candidates(game)
    assert all(c.placement.spin is SpinKind.NONE for c in candidates)


def test_exploration_picks_random_candidates():
    game = Game(SevenBag(random.Random(3)), ruleset=MODERN)
    player = AgentPlayer(ZeroValue())
    greedy = {player.decide(game).candidate for _ in range(5)}
    explored = {player.decide(game, epsilon=1.0, rng=random.Random(i)).candidate for i in range(20)}
    assert len(greedy) == 1
    assert len(explored) > 5


def test_the_simulated_outcome_matches_the_real_game_piece_after_piece():
    for ruleset in (CLASSIC, MODERN):
        rng = random.Random(7)
        game = Game(SevenBag(rng), ruleset=ruleset, garbage_rng=rng)
        player = AgentPlayer(ZeroValue())
        for _ in range(150):
            if game.is_over:
                break
            if rng.random() < 0.2:
                game.receive_garbage(rng.randint(1, 3))
            decision = player.decide(game, epsilon=0.3, rng=rng)
            player.play(game, decision)
            [event] = game.pull_events()
            assert event.clear == decision.candidate.outcome.clear
            assert event.attack == decision.candidate.outcome.attack
