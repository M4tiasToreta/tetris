from collections.abc import Callable

from tetris.domain.game import Game


class Match:
    """Aggregate root of a versus match: what one player sends, the other receives."""

    def __init__(self, *games: Game) -> None:
        if len(games) != 2:
            raise ValueError("a match has exactly two players")
        self._games = games
        self._route_attacks()

    def game(self, player: int) -> Game:
        """Read access to a player's game. Change it only through `act`."""
        return self._games[player]

    @property
    def is_over(self) -> bool:
        return any(game.is_over for game in self._games)

    @property
    def winner(self) -> int | None:
        if not self.is_over:
            return None
        standing = [i for i, game in enumerate(self._games) if not game.is_over]
        return standing[0] if standing else None

    def act(self, player: int, action: Callable[[Game], object]) -> None:
        if self.is_over:
            return
        action(self._games[player])
        self._route_attacks()

    def advance(self, elapsed_ms: int) -> None:
        if self.is_over:
            return
        for game in self._games:
            game.advance(elapsed_ms)
        self._route_attacks()

    def _route_attacks(self) -> None:
        for player, game in enumerate(self._games):
            opponent = self._games[1 - player]
            for event in game.pull_events():
                opponent.receive_garbage(event.sent)
