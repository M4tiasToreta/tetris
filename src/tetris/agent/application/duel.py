import random
from dataclasses import dataclass
from typing import Protocol

from tetris.domain.game import Game
from tetris.domain.match import Match
from tetris.domain.ruleset import Ruleset
from tetris.domain.seven_bag import SevenBag


class Player(Protocol):
    def play_piece(self, game: Game) -> None: ...


@dataclass(frozen=True)
class DuelResult:
    wins: tuple[int, int]
    draws: int

    @property
    def matches(self) -> int:
        return sum(self.wins) + self.draws

    def win_rate(self, player: int) -> float:
        return self.wins[player] / self.matches if self.matches else 0.0


class Duel:
    """Use case: two AIs play a series of matches; which one is stronger?

    Fair by construction: both boards get the same pieces, the players place
    pieces in turns, who goes first alternates between matches, and a match
    that reaches `max_pieces` per player is a draw.
    """

    def __init__(
        self, first: Player, second: Player, ruleset: Ruleset, seed: int = 0,
        max_pieces: int = 500,
    ) -> None:
        self._players = (first, second)
        self._ruleset = ruleset
        self._seed = seed
        self._max_pieces = max_pieces

    def play(self, matches: int) -> DuelResult:
        wins = [0, 0]
        draws = 0
        for index in range(matches):
            winner = self.play_match(index)
            if winner is None:
                draws += 1
            else:
                wins[winner] += 1
        return DuelResult((wins[0], wins[1]), draws)

    def play_match(self, index: int) -> int | None:
        """The winning player (0 or 1), or None for a draw."""
        seed = self._seed * 1_000_003 + index
        games = [
            Game(SevenBag(random.Random(seed)), ruleset=self._ruleset,
                 garbage_rng=random.Random(seed + player + 1))
            for player in (0, 1)
        ]
        match = Match(*games)
        order = (0, 1) if index % 2 == 0 else (1, 0)
        for _ in range(self._max_pieces):
            for player in order:
                match.act(player, self._players[player].play_piece)
                if match.is_over:
                    return match.winner
        return None
