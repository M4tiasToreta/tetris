from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Ruleset:
    """How a game plays. Speed rises with points under every ruleset."""

    name: str
    wall_kicks: bool
    """SRS wall kicks: a blocked rotation tries alternative offsets."""
    spins: bool
    """T-spins, combos, back-to-back, guideline scoring and attack."""
    lock_delay_ms: int | None
    """Time a grounded piece waits before locking; None locks on the next gravity step."""
    max_lock_resets: int
    """Moves or rotations that may restart the lock delay (tetr.io: 15)."""
    soft_drop_locks: bool
    """Classic: soft-dropping a grounded piece locks it."""

    @staticmethod
    def named(name: str) -> "Ruleset":
        try:
            return RULESETS[name]
        except KeyError:
            raise ValueError(f"unknown ruleset {name!r}; choose from {sorted(RULESETS)}") from None


CLASSIC = Ruleset("classic", wall_kicks=False, spins=False, lock_delay_ms=None,
                  max_lock_resets=0, soft_drop_locks=True)
MODERN = Ruleset("modern", wall_kicks=True, spins=True, lock_delay_ms=500,
                 max_lock_resets=15, soft_drop_locks=False)
RULESETS = {ruleset.name: ruleset for ruleset in (CLASSIC, MODERN)}
