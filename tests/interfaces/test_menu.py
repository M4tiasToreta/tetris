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
    assert [selected for _, _, selected in menu.rows()] == [False, False, True, False, False, False]


def test_ai_modes_play_with_the_chosen_model_and_speed():
    menu = Menu(MODELS)
    menu.change(+2)  # You vs AI
    menu.select(+3)
    menu.change(+1)  # second model
    menu.select(+2)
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


def test_ai_vs_ai_pits_the_ai_model_against_the_rival_model():
    menu = Menu(MODELS)
    menu.change(-1)  # wraps to the last mode
    assert row_values(menu)["Mode"] == "AI vs AI"
    assert row_values(menu)["Rival model"] == "classic-v1 (classic, 800 ep)"
    choice = menu.start()
    assert choice.settings.mode is Mode.AI_VS_AI
    assert (choice.model, choice.rival) == ("modern-v1", "classic-v1")


def test_with_one_model_it_can_fight_itself():
    menu = Menu(MODELS[:1])
    menu.change(-1)
    choice = menu.start()
    assert (choice.model, choice.rival) == ("modern-v1", "modern-v1")


def test_other_modes_have_no_rival():
    menu = Menu(MODELS)
    menu.change(+1)
    assert menu.start().rival is None
