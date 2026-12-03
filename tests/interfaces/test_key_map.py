import pygame as pg

from tetris.application.game_session import Command
from tetris.interfaces.pygame_ui.key_map import KEY_BINDINGS, REPEATING


def test_arrow_keys_move_and_rotate():
    assert KEY_BINDINGS[pg.K_LEFT] is Command.MOVE_LEFT
    assert KEY_BINDINGS[pg.K_RIGHT] is Command.MOVE_RIGHT
    assert KEY_BINDINGS[pg.K_DOWN] is Command.SOFT_DROP
    assert KEY_BINDINGS[pg.K_UP] is Command.ROTATE_CLOCKWISE


def test_classic_keys_drop_rotate_hold_pause_and_restart():
    assert KEY_BINDINGS[pg.K_SPACE] is Command.HARD_DROP
    assert KEY_BINDINGS[pg.K_z] is Command.ROTATE_COUNTERCLOCKWISE
    assert KEY_BINDINGS[pg.K_x] is Command.ROTATE_CLOCKWISE
    assert KEY_BINDINGS[pg.K_c] is Command.HOLD
    assert KEY_BINDINGS[pg.K_p] is Command.PAUSE
    assert KEY_BINDINGS[pg.K_r] is Command.RESTART


def test_only_moves_and_soft_drop_repeat_while_held():
    assert REPEATING == {Command.MOVE_LEFT, Command.MOVE_RIGHT, Command.SOFT_DROP}
