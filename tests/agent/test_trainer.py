import numpy as np
import pytest
from fakes import ZeroValue

from tetris.agent.application.replay_buffer import ReplayBuffer
from tetris.agent.application.trainer import (
    GarbageSchedule, Trainer, TrainingConfig, td_targets,
)


def small_config(**changes) -> TrainingConfig:
    defaults = dict(episodes=3, max_pieces=25, warmup=10, batch_size=8, train_every=1,
                    target_sync_every=5, epsilon_decay_episodes=2, seed=11)
    return TrainingConfig(**{**defaults, **changes})


def test_td_targets_bootstrap_from_the_next_afterstate_unless_the_game_ended():
    targets = td_targets(np.array([1.0, -5.0]), np.array([10.0, 10.0]), np.array([False, True]),
                         discount=0.9)
    assert targets.tolist() == pytest.approx([10.0, -5.0])


def test_the_replay_buffer_keeps_the_latest_transitions_up_to_its_capacity():
    buffer = ReplayBuffer(capacity=3, feature_count=2)
    for i in range(5):
        buffer.add(np.full(2, i), float(i), np.full(2, i + 1), False)
    assert len(buffer) == 3
    states, rewards, _, _ = buffer.sample(10, np.random.default_rng(0))
    assert set(rewards.tolist()) <= {2.0, 3.0, 4.0}
    assert states.shape == (10, 2)


def test_exploration_decays_linearly_over_the_decay_episodes():
    trainer = Trainer(small_config(epsilon_start=1.0, epsilon_end=0.1, epsilon_decay_episodes=10),
                      ZeroValue())
    assert trainer.epsilon_for(0) == 1.0
    assert trainer.epsilon_for(5) == pytest.approx(0.55)
    assert trainer.epsilon_for(50) == pytest.approx(0.1)


def test_training_plays_episodes_and_learns_from_replayed_transitions():
    value = ZeroValue()
    seen = []
    stats = Trainer(small_config(), value, on_episode=seen.append).run()
    assert len(stats) == 3 == len(seen)
    assert all(0 < s.pieces <= 25 for s in stats)
    assert value.fits
    features, targets = value.fits[0]
    assert features.shape == (8, features.shape[1]) and targets.shape == (8,)
    assert value.syncs >= 1


def test_the_same_seed_trains_the_same_way():
    first = Trainer(small_config(), ZeroValue()).run()
    second = Trainer(small_config(), ZeroValue()).run()
    assert [(s.pieces, s.attack) for s in first] == [(s.pieces, s.attack) for s in second]


def test_episode_stats_report_attack_per_piece():
    stats = Trainer(small_config(episodes=1), ZeroValue()).run()[0]
    assert stats.attack_per_piece == pytest.approx(stats.attack / stats.pieces)


def test_the_garbage_schedule_sends_between_its_bounds():
    schedule = GarbageSchedule(chance=1.0, min_lines=2, max_lines=3)
    rng = np.random.default_rng(0)
    assert {schedule.incoming(rng) for _ in range(50)} == {2, 3}
    assert GarbageSchedule(chance=0.0).incoming(rng) == 0


def test_evaluation_plays_greedily_without_learning():
    value = ZeroValue()
    stats = Trainer(small_config(), value).evaluate(2)
    assert len(stats) == 2
    assert all(s.epsilon == 0.0 for s in stats)
    assert value.fits == []
