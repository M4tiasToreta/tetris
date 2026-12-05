from tetris.application.play_session import Mode
from tetris.interfaces.pygame_ui.menu import Menu, ModelChoice

MODELS = [ModelChoice("modern-v1", "modern", 3000), ModelChoice("classic-v1", "classic", 800)]


def row_values(menu: Menu) -> dict[str, str]:
    return {label: value for label, value, _ in menu.rows()}


def test_the_menu_starts_on_solo_modern_level_one():
    menu = Menu(MODELS)
    assert row_values(menu)["Mode"] == "Solo"
    assert row_values(menu)["Rules"] == "Modern"
    assert row_values(menu)["Start level"] == "1"
    choice = menu.start()
    assert (choice.settings.mode, choice.settings.ruleset, choice.settings.start_level) == (
        Mode.SOLO, "modern", 1)
    assert choice.model is None


def test_arrows_select_an_option_and_change_its_value():
    menu = Menu(MODELS)
    menu.change(+1)
    assert row_values(menu)["Mode"] == "Watch AI"
    menu.select(+1)
    menu.change(+1)
    assert row_values(menu)["Rules"] == "Classic"
    menu.select(+1)
    menu.change(-1)
    assert row_values(menu)["Start level"] == "20"  # wraps around


def test_the_selected_row_is_marked():
    menu = Menu(MODELS)
    menu.select(+2)
    assert [selected for _, _, selected in menu.rows()] == [False, False, True, False, False]


def test_ai_modes_play_with_the_chosen_model_and_speed():
    menu = Menu(MODELS)
    menu.change(+2)  # You vs AI
    menu.select(+3)
    menu.change(+1)  # second model
    menu.select(+1)
    menu.change(+1)  # faster
    choice = menu.start()
    assert choice.settings.mode is Mode.VERSUS
    assert choice.model == "classic-v1"
    assert choice.settings.ai_pieces_per_second == 3


def test_models_are_listed_with_their_rules_and_training():
    assert row_values(Menu(MODELS))["AI model"] == "modern-v1 (modern, 3000 ep)"


def test_ai_modes_without_a_trained_model_explain_how_to_train_one():
    menu = Menu([])
    menu.change(+1)
    assert menu.start() is None
    assert "tetris-train" in menu.message
    assert row_values(menu)["AI model"] == "none trained"
