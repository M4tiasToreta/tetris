from tetris.agent.application.agent_player import AgentPlayer
from tetris.domain.game import Game


class AgentAutopilot:
    """Lets a trained agent sit at a PlaySession: one decision per piece."""

    def __init__(self, player: AgentPlayer) -> None:
        self._player = player

    def play_piece(self, game: Game) -> None:
        if game.is_over:
            return
        decision = self._player.decide(game)
        if decision is not None:
            self._player.play(game, decision)
