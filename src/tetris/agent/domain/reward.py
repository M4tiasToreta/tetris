from dataclasses import dataclass

from tetris.domain.clearing import LineClear


@dataclass(frozen=True, slots=True)
class RewardPolicy:
    """What the agent is paid for a placement: tetr.io style, attack first."""

    attack: float = 1.0
    """Per garbage line sent."""
    line: float = 0.1
    """Per line cleared; a nudge that helps early learning."""
    survival: float = 0.02
    """Per piece placed without topping out."""
    top_out: float = -5.0

    def reward(self, clear: LineClear, attack: int, tops_out: bool) -> float:
        if tops_out:
            return self.top_out
        return self.attack * attack + self.line * clear.lines + self.survival
