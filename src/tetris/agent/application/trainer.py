import random
from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np

from tetris.agent.application.agent_player import AgentPlayer
from tetris.agent.application.replay_buffer import ReplayBuffer
from tetris.agent.domain.features import FEATURE_NAMES
from tetris.agent.domain.ports import ValueFunction
from tetris.agent.domain.reward import RewardPolicy
from tetris.domain.game import Game
from tetris.domain.ruleset import Ruleset
from tetris.domain.seven_bag import SevenBag


@dataclass(frozen=True)
class GarbageSchedule:
    """A stand-in opponent: before each piece, maybe some garbage arrives."""

    chance: float = 0.1
    min_lines: int = 1
    max_lines: int = 4

    def incoming(self, rng: np.random.Generator) -> int:
        if rng.random() >= self.chance:
            return 0
        return int(rng.integers(self.min_lines, self.max_lines + 1))


@dataclass(frozen=True)
class TrainingConfig:
    ruleset: str = "modern"
    episodes: int = 1000
    max_pieces: int = 1000
    discount: float = 0.95
    epsilon_start: float = 1.0
    epsilon_end: float = 0.01
    epsilon_decay_episodes: int = 300
    batch_size: int = 512
    replay_capacity: int = 100_000
    warmup: int = 2_000
    train_every: int = 1
    target_sync_every: int = 500
    garbage: GarbageSchedule = field(default_factory=GarbageSchedule)
    reward: RewardPolicy = field(default_factory=RewardPolicy)
    seed: int = 0


@dataclass(frozen=True)
class EpisodeStats:
    episode: int
    pieces: int
    attack: int
    lines: int
    points: int
    epsilon: float
    loss: float | None
    topped_out: bool

    @property
    def attack_per_piece(self) -> float:
        return self.attack / self.pieces if self.pieces else 0.0


def td_targets(rewards, next_values, dones, discount: float) -> np.ndarray:
    """Afterstate TD(0): V(s) <- r + discount * V(s'), with V = 0 after the game ends."""
    return (rewards + discount * next_values * (~dones)).astype(np.float32)


class Trainer:
    """Use case: teach a value function to play by playing (afterstate TD learning)."""

    def __init__(
        self,
        config: TrainingConfig,
        value: ValueFunction,
        on_episode: Callable[[EpisodeStats], None] = lambda stats: None,
    ) -> None:
        self._config = config
        self._value = value
        self._on_episode = on_episode
        self._ruleset = Ruleset.named(config.ruleset)
        self._player = AgentPlayer(value, config.reward, config.discount)
        self._buffer = ReplayBuffer(config.replay_capacity, len(FEATURE_NAMES))
        self._rng = np.random.default_rng(config.seed)
        self._game_rng = random.Random(config.seed)
        self._steps = 0
        self._fits = 0

    def epsilon_for(self, episode: int) -> float:
        c = self._config
        progress = min(1.0, episode / max(1, c.epsilon_decay_episodes))
        return c.epsilon_start + (c.epsilon_end - c.epsilon_start) * progress

    def run(self) -> list[EpisodeStats]:
        stats = []
        for episode in range(self._config.episodes):
            result = self.play_episode(episode)
            stats.append(result)
            self._on_episode(result)
        return stats

    def evaluate(self, episodes: int) -> list[EpisodeStats]:
        """Play greedy episodes without exploring or learning."""
        return [self.play_episode(episode, learn=False) for episode in range(episodes)]

    def play_episode(self, episode: int, learn: bool = True) -> EpisodeStats:
        c = self._config
        epsilon = self.epsilon_for(episode) if learn else 0.0
        game = Game(SevenBag(self._game_rng), ruleset=self._ruleset, garbage_rng=self._game_rng)
        previous: np.ndarray | None = None
        pieces = attack = 0
        losses: list[float] = []
        while not game.is_over and pieces < c.max_pieces:
            game.receive_garbage(c.garbage.incoming(self._rng))
            decision = self._player.decide(game, epsilon, self._rng)
            if decision is None:
                break
            AgentPlayer.play(game, decision)
            events = game.pull_events()
            pieces += 1
            attack += sum(event.attack for event in events)
            clear = events[0].clear if events else decision.candidate.outcome.clear
            reward = c.reward.reward(clear, sum(e.attack for e in events), game.is_over)
            if not learn:
                continue
            if previous is not None:
                self._buffer.add(previous, reward, decision.features, game.is_over)
            previous = decision.features
            self._steps += 1
            loss = self._learn()
            if loss is not None:
                losses.append(loss)
        return EpisodeStats(
            episode=episode,
            pieces=pieces,
            attack=attack,
            lines=game.score.lines,
            points=game.score.points,
            epsilon=epsilon,
            loss=float(np.mean(losses)) if losses else None,
            topped_out=game.is_over,
        )

    def _learn(self) -> float | None:
        c = self._config
        if len(self._buffer) < max(c.warmup, c.batch_size) or self._steps % c.train_every:
            return None
        states, rewards, next_states, dones = self._buffer.sample(c.batch_size, self._rng)
        targets = td_targets(rewards, self._value.predict_target(next_states), dones, c.discount)
        loss = self._value.fit(states, targets)
        self._fits += 1
        if self._fits % c.target_sync_every == 0:
            self._value.sync_target()
        return loss
