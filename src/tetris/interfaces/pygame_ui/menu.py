from dataclasses import dataclass, replace

from tetris.application.play_session import Mode, PlaySettings
from tetris.domain.score import MAX_LEVEL

_MODES = [(Mode.SOLO, "Solo"), (Mode.WATCH, "Watch AI"), (Mode.VERSUS, "You vs AI"),
          (Mode.AI_VS_AI, "AI vs AI")]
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
    rival: str | None = None
    """The second model, in AI vs AI."""


class Menu:
    """The start screen: pick how to play with the arrow keys, Enter to start."""

    LABELS = ("Mode", "Rules", "Start level", "AI model", "Rival model", "AI speed")

    def __init__(self, models: list[ModelChoice]) -> None:
        self._models = models
        self._selected = 0
        rival = 1 if len(models) > 1 else 0
        self._values = [0, 0, 0, 0, rival, _SPEEDS.index(2)]
        self.message = ""

    def select(self, step: int) -> None:
        self._selected = (self._selected + step) % len(self.LABELS)

    def change(self, step: int) -> None:
        models = max(1, len(self._models))
        counts = [len(_MODES), len(_RULES), MAX_LEVEL, models, models, len(_SPEEDS)]
        row = self._selected
        self._values[row] = (self._values[row] + step) % counts[row]
        self.message = ""

    def rows(self) -> list[tuple[str, str, bool]]:
        mode, rules, level, model, rival, speed = self._values
        values = [
            _MODES[mode][1],
            _RULES[rules][1],
            str(level + 1),
            self._model_label(model),
            self._model_label(rival),
            f"{_SPEEDS[speed]:g} pieces/s",
        ]
        return [(label, value, i == self._selected)
                for i, (label, value) in enumerate(zip(self.LABELS, values))]

    def start(self) -> MenuChoice | None:
        mode, rules, level, model, rival, speed = self._values
        chosen_mode = _MODES[mode][0]
        settings = PlaySettings(
            mode=chosen_mode,
            ruleset=_RULES[rules][0],
            start_level=level + 1,
            ai_pieces_per_second=_SPEEDS[speed],
        )
        if chosen_mode is Mode.SOLO:
            return MenuChoice(settings, None)
        if not self._models:
            self.message = _TRAIN_HINT
            return None
        name = self._models[model].name
        if chosen_mode is not Mode.AI_VS_AI:
            return MenuChoice(replace(settings, ai_name=name), name)
        rival_name = self._models[rival].name
        shown = rival_name if rival_name != name else f"{rival_name} (2)"
        return MenuChoice(replace(settings, ai_name=name, rival_name=shown), name, rival_name)

    def _model_label(self, index: int) -> str:
        return self._models[index].label if self._models else "none trained"
