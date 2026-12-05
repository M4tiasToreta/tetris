import pygame as pg
import pytest

from tetris.application.play_session import GameView, Mode, SessionView
from tetris.interfaces.pygame_ui.colors import BLOCK_COLORS
from tetris.interfaces.pygame_ui.layout import Layout, layouts_for
from tetris.interfaces.pygame_ui.menu import Menu
from tetris.interfaces.pygame_ui.renderer import Renderer


@pytest.fixture
def surface():
    pg.init()
    layout = Layout()
    yield pg.Surface((layout.window_width, layout.window_height))
    pg.quit()


def board(**changes) -> GameView:
    defaults = dict(
        title="YOU", columns=10, rows=20, locked={(19, 0): "L", (19, 1): "G"},
        active=frozenset({(0, 4), (-1, 4)}), active_tetromino="T", ghost=frozenset({(18, 4)}),
        held="I", can_hold=True, next_pieces=["S", "Z", "O", "J", "L"], points=1234, lines=5,
        level=1, pieces=10, attack_sent=4, pending_garbage=3, last_clear="T-SPIN DOUBLE",
        combo=2, back_to_back=1, is_paused=False, is_over=False,
    )
    return GameView(**{**defaults, **changes})


def session(*boards: GameView, paused=False, result=None) -> SessionView:
    mode = Mode.VERSUS if len(boards) == 2 else Mode.SOLO
    return SessionView(mode, "modern", list(boards), paused, result)


def centre(layout: Layout, row: int, col: int) -> tuple[int, int]:
    x, y, w, h = layout.cell_rect(row, col)
    return x + w // 2, y + h // 2


def test_locked_garbage_and_active_cells_are_drawn_in_their_colours(surface):
    layout = Layout()
    Renderer(surface).draw(session(board()))
    assert surface.get_at(centre(layout, 19, 0))[:3] == BLOCK_COLORS["L"]
    assert surface.get_at(centre(layout, 19, 1))[:3] == BLOCK_COLORS["G"]
    assert surface.get_at(centre(layout, 0, 4))[:3] == BLOCK_COLORS["T"]


def test_hidden_rows_are_not_drawn_on_the_board(surface):
    layout = Layout()
    Renderer(surface).draw(session(board()))
    x, y = centre(layout, 0, 4)
    assert surface.get_at((x, y - layout.cell_size))[:3] != BLOCK_COLORS["T"]


def test_versus_draws_both_boards(surface):
    left, right = layouts_for(2)
    Renderer(surface).draw(session(board(), board(title="AI", locked={(19, 9): "I"})))
    assert surface.get_at(centre(left, 19, 0))[:3] == BLOCK_COLORS["L"]
    assert surface.get_at(centre(right, 19, 9))[:3] == BLOCK_COLORS["I"]


def test_incoming_garbage_shows_on_the_meter(surface):
    layout = Layout()
    Renderer(surface).draw(session(board(pending_garbage=3)))
    x, y, w, h = layout.garbage_meter_rect(3)
    assert surface.get_at((x + w // 2, y + h - 2))[:3] == BLOCK_COLORS["Z"]


def test_paused_finished_and_menu_screens_draw_without_errors(surface):
    renderer = Renderer(surface)
    renderer.draw(session(board(is_paused=True), paused=True))
    renderer.draw(session(board(is_over=True, held=None, can_hold=False), result="GAME OVER"))
    renderer.draw(session(board(is_winner=True), board(title="AI", is_over=True),
                          result="YOU WIN"))
    renderer.draw_menu(Menu([]))
