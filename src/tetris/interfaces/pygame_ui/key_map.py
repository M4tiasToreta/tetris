import pygame as pg

from tetris.application.game_session import Command

KEY_BINDINGS: dict[int, Command] = {
    pg.K_LEFT: Command.MOVE_LEFT,
    pg.K_RIGHT: Command.MOVE_RIGHT,
    pg.K_DOWN: Command.SOFT_DROP,
    pg.K_UP: Command.ROTATE_CLOCKWISE,
    pg.K_x: Command.ROTATE_CLOCKWISE,
    pg.K_z: Command.ROTATE_COUNTERCLOCKWISE,
    pg.K_LCTRL: Command.ROTATE_COUNTERCLOCKWISE,
    pg.K_SPACE: Command.HARD_DROP,
    pg.K_c: Command.HOLD,
    pg.K_LSHIFT: Command.HOLD,
    pg.K_p: Command.PAUSE,
    pg.K_r: Command.RESTART,
}

REPEATING: frozenset[Command] = frozenset(
    {Command.MOVE_LEFT, Command.MOVE_RIGHT, Command.SOFT_DROP}
)
