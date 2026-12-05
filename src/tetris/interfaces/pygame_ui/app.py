import os

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

from collections.abc import Callable  # noqa: E402

import pygame as pg  # noqa: E402

from tetris.application.play_session import Autopilot, Command, PlaySession  # noqa: E402
from tetris.interfaces.pygame_ui.auto_repeat import AutoRepeat  # noqa: E402
from tetris.interfaces.pygame_ui.key_map import KEY_BINDINGS  # noqa: E402
from tetris.interfaces.pygame_ui.layout import Layout  # noqa: E402
from tetris.interfaces.pygame_ui.menu import Menu, ModelChoice  # noqa: E402
from tetris.interfaces.pygame_ui.renderer import Renderer  # noqa: E402

FRAMES_PER_SECOND = 60
MODELS_DIR = "models"
_MENU_KEYS = {pg.K_UP: ("select", -1), pg.K_DOWN: ("select", 1),
              pg.K_LEFT: ("change", -1), pg.K_RIGHT: ("change", 1)}


class GameApp:
    """Screen flow: the menu, then a play session, Esc back to the menu."""

    def __init__(
        self,
        surface: pg.Surface,
        models: list[ModelChoice],
        load_ai: Callable[[str], Autopilot],
    ) -> None:
        self._renderer = Renderer(surface)
        self._load_ai = load_ai
        self._repeat = AutoRepeat()
        self.menu = Menu(models)
        self.session: PlaySession | None = None
        self.running = True

    def key_down(self, key: int) -> None:
        if self.session is None:
            self._menu_key(key)
        elif key == pg.K_ESCAPE:
            self.session = None
            self._repeat.reset()
        elif key in KEY_BINDINGS:
            command = KEY_BINDINGS[key]
            self.session.handle(command)
            self._repeat.press(command)
            if command in (Command.RESTART, Command.PAUSE):
                self._repeat.reset()

    def key_up(self, key: int) -> None:
        if key in KEY_BINDINGS:
            self._repeat.release(KEY_BINDINGS[key])

    def tick(self, elapsed_ms: int) -> None:
        if self.session is None:
            return
        for command in self._repeat.tick(elapsed_ms):
            self.session.handle(command)
        self.session.update(elapsed_ms)

    def draw(self) -> None:
        if self.session is None:
            self._renderer.draw_menu(self.menu)
        else:
            self._renderer.draw(self.session.view())

    def _menu_key(self, key: int) -> None:
        if key == pg.K_ESCAPE:
            self.running = False
        elif key in _MENU_KEYS:
            action, step = _MENU_KEYS[key]
            getattr(self.menu, action)(step)
        elif key in (pg.K_RETURN, pg.K_KP_ENTER, pg.K_SPACE):
            self._start()

    def _start(self) -> None:
        choice = self.menu.start()
        if choice is None:
            return
        try:
            autopilot = self._load_ai(choice.model) if choice.model else None
        except (SystemExit, FileNotFoundError, ValueError) as error:
            self.menu.message = str(error)
            return
        self.session = PlaySession(choice.settings, autopilot)


def _trained_models(store) -> list[ModelChoice]:
    choices = []
    for name in store.names():
        try:
            _, metadata = store.load(name)
        except Exception:  # a broken file should not stop the game from starting
            continue
        choices.append(ModelChoice(name, metadata.get("ruleset", "?"), metadata.get("episodes", 0)))
    return choices


def main() -> None:
    from tetris.agent.application.agent_player import AgentPlayer
    from tetris.agent.application.autopilot import AgentAutopilot
    from tetris.agent.domain.features import FEATURE_NAMES
    from tetris.agent.domain.reward import RewardPolicy
    from tetris.agent.infrastructure.model_store import FileModelStore

    store = FileModelStore(MODELS_DIR)

    def load_ai(name: str) -> Autopilot:
        network, metadata = store.load(name)
        if metadata.get("feature_names") != list(FEATURE_NAMES):
            raise ValueError(f"{name} was trained on different features; train a new model")
        reward = RewardPolicy(**metadata["reward"]) if "reward" in metadata else RewardPolicy()
        return AgentAutopilot(AgentPlayer(network, reward))

    pg.init()
    layout = Layout()
    surface = pg.display.set_mode((layout.window_width, layout.window_height))
    pg.display.set_caption("Tetris")
    app = GameApp(surface, _trained_models(store), load_ai)
    clock = pg.time.Clock()
    while app.running:
        elapsed_ms = clock.tick(FRAMES_PER_SECOND)
        for event in pg.event.get():
            if event.type == pg.QUIT:
                app.running = False
            elif event.type == pg.KEYDOWN:
                app.key_down(event.key)
            elif event.type == pg.KEYUP:
                app.key_up(event.key)
        app.tick(elapsed_ms)
        app.draw()
        pg.display.flip()
    pg.quit()


if __name__ == "__main__":
    main()
