from dataclasses import dataclass

from tetris.application.play_session import Mode, PlaySettings
from tetris.domain.score import MAX_LEVEL

_MODES = [(Mode.SOLO, "Solo"), (Mode.WATCH, "Watch AI"), (Mode.VERSUS, "You vs AI")]
_RULES = [("modern", "Modern"), ("classic", "Classic")]
_SPEEDS = [0.5, 1, 2, 3, 5, 10, 20]
_TRAIN_HINT = "No trained AI yet: run  uv run tetris-train --name modern-v1"


@dataclass(frozen=True)
class ModelChoice:
    name: str
    ruleset: str
    episodes: int

    @property
    def label(self) -> str:
        return f"{self.name} ({self.ruleset}, {self.episodes} ep)"


@dataclass(frozen=True)
class MenuChoice:
    settings: PlaySettings
    model: str | None


class Menu:
    """The start screen: pick how to play with the arrow keys, Enter to start."""

    LABELS = ("Mode", "Rules", "Start level", "AI model", "AI speed")

    def __init__(self, models: list[ModelChoice]) -> None:
        self._models = models
        self._selected = 0
        self._values = [0, 0, 0, 0, _SPEEDS.index(2)]
        self.message = ""

    def select(self, step: int) -> None:
        self._selected = (self._selected + step) % len(self.LABELS)

    def change(self, step: int) -> None:
        counts = [len(_MODES), len(_RULES), MAX_LEVEL, max(1, len(self._models)), len(_SPEEDS)]
        row = self._selected
        self._values[row] = (self._values[row] + step) % counts[row]
        self.message = ""

    def rows(self) -> list[tuple[str, str, bool]]:
        mode, rules, level, model, speed = self._values
        model_text = self._models[model].label if self._models else "none trained"
        values = [
            _MODES[mode][1],
            _RULES[rules][1],
            str(level + 1),
            model_text,
            f"{_SPEEDS[speed]:g} pieces/s",
        ]
        return [(label, value, i == self._selected)
                for i, (label, value) in enumerate(zip(self.LABELS, values))]

    def start(self) -> MenuChoice | None:
        mode, rules, level, model, speed = self._values
        settings = PlaySettings(
            mode=_MODES[mode][0],
            ruleset=_RULES[rules][0],
            start_level=level + 1,
            ai_pieces_per_second=_SPEEDS[speed],
        )
        if settings.mode is Mode.SOLO:
            return MenuChoice(settings, None)
        if not self._models:
            self.message = _TRAIN_HINT
            return None
        return MenuChoice(settings, self._models[model].name)
