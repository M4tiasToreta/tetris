import pygame as pg
import pytest

from tetris.application.game_session import GameView
from tetris.interfaces.pygame_ui.colors import TETROMINO_COLORS
from tetris.interfaces.pygame_ui.layout import Layout
from tetris.interfaces.pygame_ui.renderer import Renderer


@pytest.fixture
def surface():
    pg.init()
    layout = Layout()
    yield pg.Surface((layout.window_width, layout.window_height))
    pg.quit()


def view(**changes) -> GameView:
    defaults = dict(
        columns=10, rows=20, locked={(19, 0): "L"}, active=frozenset({(0, 4), (-1, 4)}),
        active_tetromino="T", ghost=frozenset({(18, 4)}), held="I", can_hold=True,
        next_pieces=["S", "Z", "O", "J", "L"], points=1234, lines=5, level=1,
        is_paused=False, is_over=False,
    )
    return GameView(**{**defaults, **changes})


def centre(layout: Layout, row: int, col: int) -> tuple[int, int]:
    x, y, w, h = layout.cell_rect(row, col)
    return x + w // 2, y + h // 2


def test_locked_and_active_cells_are_drawn_in_their_tetromino_colour(surface):
    layout = Layout()
    Renderer(surface, layout).draw(view())
    assert surface.get_at(centre(layout, 19, 0))[:3] == TETROMINO_COLORS["L"]
    assert surface.get_at(centre(layout, 0, 4))[:3] == TETROMINO_COLORS["T"]


def test_hidden_rows_are_not_drawn_on_the_board(surface):
    layout = Layout()
    Renderer(surface, layout).draw(view())
    x, y = centre(layout, 0, 4)
    assert surface.get_at((x, y - layout.cell_size))[:3] != TETROMINO_COLORS["T"]


def test_paused_and_game_over_screens_draw_without_errors(surface):
    renderer = Renderer(surface, Layout())
    renderer.draw(view(is_paused=True))
    renderer.draw(view(is_over=True, held=None, can_hold=False))
