from dataclasses import dataclass

import numpy as np

from tetris.agent.domain.afterstate import Outcome, board_grid, simulate
from tetris.agent.domain.features import feature_matrix
from tetris.agent.domain.placement import Matrix, Move, Placement, find_placements
from tetris.agent.domain.ports import ValueFunction
from tetris.agent.domain.reward import RewardPolicy
from tetris.domain.active_piece import ActivePiece
from tetris.domain.game import Game


@dataclass(frozen=True)
class Candidate:
    placement: Placement
    uses_hold: bool
    outcome: Outcome
    reward: float

    def __hash__(self) -> int:
        return hash((self.placement, self.uses_hold))

    def __eq__(self, other: object) -> bool:
        return (
            isinstance(other, Candidate)
            and (self.placement, self.uses_hold) == (other.placement, other.uses_hold)
        )


@dataclass(frozen=True)
class Decision:
    candidate: Candidate
    features: np.ndarray
    """The chosen afterstate's features, as the value network saw them."""


class AgentPlayer:
    """Use case: pick and play the placement worth most (reward now + value later)."""

    def __init__(
        self, value: ValueFunction, reward: RewardPolicy | None = None, discount: float = 0.95
    ) -> None:
        self._value = value
        self._reward = reward or RewardPolicy()
        self._discount = discount

    def candidates(self, game: Game) -> tuple[list[Candidate], np.ndarray]:
        """Every placement of the active piece and, if allowed, of the hold swap."""
        locked = game.locked_cells()
        grid = board_grid(locked, game.board_height, game.board_width)
        matrix = Matrix.from_cells(locked, game.board_height, game.board_width)
        starts = [(game.active, False)]
        if game.can_hold:
            swapped = game.held or game.next_pieces(1)[0]
            spawn = ActivePiece.spawn(swapped, game.board_width)
            if game.fits(spawn.cells()):
                starts.append((spawn, True))
        candidates = []
        for start, uses_hold in starts:
            for placement in find_placements(
                start, matrix, game.ruleset.wall_kicks, game.ruleset.spins
            ):
                outcome = simulate(grid, placement, game.streak, game.pending_garbage)
                reward = self._reward.reward(outcome.clear, outcome.attack, outcome.tops_out)
                candidates.append(Candidate(placement, uses_hold, outcome, reward))
        if not candidates:
            return [], np.zeros((0, 0), dtype=np.float32)
        return candidates, feature_matrix([c.outcome for c in candidates])

    def decide(self, game: Game, epsilon: float = 0.0, rng=None) -> Decision | None:
        """Greedy on reward + discounted value; random with probability epsilon."""
        candidates, features = self.candidates(game)
        if not candidates:
            return None
        if rng is not None and rng.random() < epsilon:
            index = int(rng.random() * len(candidates))
        else:
            rewards = np.array([c.reward for c in candidates], dtype=np.float32)
            terminal = np.array([c.outcome.tops_out for c in candidates])
            future = np.where(terminal, 0.0, self._discount * self._value.predict(features))
            index = int(np.argmax(rewards + future))
        return Decision(candidates[index], features[index])

    @staticmethod
    def play(game: Game, decision: Decision) -> None:
        """Press the keys: hold if planned, the moves, then a hard drop."""
        if decision.candidate.uses_hold:
            game.hold()
        AgentPlayer.press_moves(game, decision.candidate.placement.moves)
        game.hard_drop()

    @staticmethod
    def press_moves(game: Game, moves: tuple[Move, ...]) -> None:
        for move in moves:
            if move is Move.LEFT:
                game.move_left()
            elif move is Move.RIGHT:
                game.move_right()
            elif move is Move.ROTATE_CLOCKWISE:
                game.rotate_clockwise()
            elif move is Move.ROTATE_COUNTERCLOCKWISE:
                game.rotate_counterclockwise()
            else:
                while game.ghost() != game.active:
                    game.soft_drop()
