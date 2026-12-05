import os

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pygame as pg  # noqa: E402

from tetris.application.game_session import Command, GameSession  # noqa: E402
from tetris.interfaces.pygame_ui.auto_repeat import AutoRepeat  # noqa: E402
from tetris.interfaces.pygame_ui.key_map import KEY_BINDINGS  # noqa: E402
from tetris.interfaces.pygame_ui.layout import Layout  # noqa: E402
from tetris.interfaces.pygame_ui.renderer import Renderer  # noqa: E402

FRAMES_PER_SECOND = 60


def main() -> None:
    pg.init()
    layout = Layout()
    surface = pg.display.set_mode((layout.window_width, layout.window_height))
    pg.display.set_caption("Tetris")
    renderer = Renderer(surface, layout)
    session = GameSession()
    repeat = AutoRepeat()
    clock = pg.time.Clock()

    running = True
    while running:
        elapsed_ms = clock.tick(FRAMES_PER_SECOND)
        for event in pg.event.get():
            if event.type == pg.QUIT or (event.type == pg.KEYDOWN and event.key == pg.K_ESCAPE):
                running = False
            elif event.type == pg.KEYDOWN and event.key in KEY_BINDINGS:
                command = KEY_BINDINGS[event.key]
                session.handle(command)
                repeat.press(command)
                if command in (Command.RESTART, Command.PAUSE):
                    repeat.reset()
            elif event.type == pg.KEYUP and event.key in KEY_BINDINGS:
                repeat.release(KEY_BINDINGS[event.key])
        for command in repeat.tick(elapsed_ms):
            session.handle(command)
        session.update(elapsed_ms)
        renderer.draw(session.view())
        pg.display.flip()

    pg.quit()


if __name__ == "__main__":
    main()
