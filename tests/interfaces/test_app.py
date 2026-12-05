import pygame as pg
import pytest
from fakes import ZeroValue

from tetris.agent.application.agent_player import AgentPlayer
from tetris.agent.application.autopilot import AgentAutopilot
from tetris.interfaces.pygame_ui.app import GameApp
from tetris.interfaces.pygame_ui.menu import ModelChoice


@pytest.fixture
def surface():
    pg.init()
    yield pg.Surface((1500, 900))
    pg.quit()


def make_app(surface, models=(), fail=False) -> GameApp:
    def load_ai(name: str):
        if fail:
            raise SystemExit("this model was trained on different features; train a new one")
        return AgentAutopilot(AgentPlayer(ZeroValue()))

    return GameApp(surface, list(models), load_ai)


def press(app: GameApp, *keys: int) -> None:
    for key in keys:
        app.key_down(key)
        app.key_up(key)


def test_the_app_opens_on_the_menu_and_enter_starts_a_solo_game(surface):
    app = make_app(surface)
    assert app.session is None
    press(app, pg.K_RETURN)
    assert len(app.session.view().boards) == 1


def test_escape_goes_back_to_the_menu_and_then_quits(surface):
    app = make_app(surface)
    press(app, pg.K_RETURN, pg.K_ESCAPE)
    assert app.session is None and app.running
    press(app, pg.K_ESCAPE)
    assert not app.running


def test_choosing_you_vs_ai_starts_two_boards_with_the_agent_playing(surface):
    app = make_app(surface, [ModelChoice("m", "modern", 10)])
    press(app, pg.K_RIGHT, pg.K_RIGHT, pg.K_RETURN)
    assert [b.title for b in app.session.view().boards] == ["YOU", "m"]
    app.tick(2000)
    assert app.session.view().boards[1].pieces >= 3
    app.draw()


def test_a_model_that_cannot_load_keeps_the_menu_with_the_reason(surface):
    app = make_app(surface, [ModelChoice("m", "modern", 10)], fail=True)
    press(app, pg.K_RIGHT, pg.K_RETURN)
    assert app.session is None
    assert "different features" in app.menu.message


def test_game_keys_reach_the_human_board(surface):
    app = make_app(surface)
    press(app, pg.K_RETURN, pg.K_SPACE)
    assert app.session.view().boards[0].pieces == 1


def test_ai_vs_ai_loads_both_models_and_names_the_boards(surface):
    app = make_app(surface, [ModelChoice("m", "modern", 10), ModelChoice("r", "modern", 5)])
    press(app, pg.K_LEFT, pg.K_RETURN)
    assert [b.title for b in app.session.view().boards] == ["m", "r"]
    app.tick(2000)
    assert all(b.pieces >= 3 for b in app.session.view().boards)


def test_a_model_fighting_itself_gets_told_apart(surface):
    app = make_app(surface, [ModelChoice("m", "modern", 10)])
    press(app, pg.K_LEFT, pg.K_RETURN)
    assert [b.title for b in app.session.view().boards] == ["m", "m (2)"]
