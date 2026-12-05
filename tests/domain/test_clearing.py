import pytest

from tetris.domain.clearing import LineClear, SpinKind, Streak, attack_for, modern_points


def clear(lines: int, spin: SpinKind = SpinKind.NONE, perfect: bool = False) -> LineClear:
    return LineClear(lines, spin, perfect)


@pytest.mark.parametrize(
    ("line_clear", "label"),
    [
        (clear(1), "SINGLE"),
        (clear(4), "QUAD"),
        (clear(2, SpinKind.FULL), "T-SPIN DOUBLE"),
        (clear(1, SpinKind.MINI), "T-SPIN MINI SINGLE"),
        (clear(0, SpinKind.FULL), "T-SPIN"),
        (clear(0), ""),
    ],
)
def test_line_clears_are_named_like_tetr_io(line_clear, label):
    assert line_clear.label == label


def test_quads_and_spin_clears_are_difficult_and_others_are_not():
    assert clear(4).is_difficult
    assert clear(1, SpinKind.MINI).is_difficult
    assert not clear(3).is_difficult
    assert not clear(0, SpinKind.FULL).is_difficult


def test_the_combo_counts_consecutive_clearing_pieces_and_breaks_on_a_miss():
    streak = Streak()
    streak = streak.after(clear(1)).after(clear(1)).after(clear(2))
    assert streak.combo == 2
    assert streak.after(clear(0)).combo == -1


def test_back_to_back_survives_pieces_that_clear_nothing_but_not_easy_clears():
    streak = Streak().after(clear(4)).after(clear(0)).after(clear(2, SpinKind.FULL))
    assert streak.back_to_back == 1
    assert streak.after(clear(1)).back_to_back == -1


@pytest.mark.parametrize(
    ("line_clear", "attack"),
    [
        (clear(1), 0), (clear(2), 1), (clear(3), 2), (clear(4), 4),
        (clear(1, SpinKind.MINI), 0), (clear(2, SpinKind.MINI), 1),
        (clear(1, SpinKind.FULL), 2), (clear(2, SpinKind.FULL), 4), (clear(3, SpinKind.FULL), 6),
    ],
)
def test_attack_follows_the_tetr_io_table(line_clear, attack):
    assert attack_for(line_clear, Streak().after(line_clear)) == attack


def test_back_to_back_adds_one_line_of_attack():
    streak = Streak().after(clear(4)).after(clear(0)).after(clear(4))  # no combo
    assert attack_for(clear(4), streak) == 5


def test_combos_multiply_attack_and_make_singles_send_lines():
    streak = Streak()
    for _ in range(4):
        streak = streak.after(clear(2))
    assert streak.combo == 3
    assert attack_for(clear(2), streak) == 1  # 1 x 1.75, rounded down
    singles = Streak()
    for _ in range(3):
        singles = singles.after(clear(1))
    assert attack_for(clear(1), singles) == 1  # log(1 + 1.25 x 2) rounded down


def test_a_perfect_clear_sends_ten_more_lines():
    assert attack_for(clear(4, perfect=True), Streak().after(clear(4))) == 14


@pytest.mark.parametrize(
    ("line_clear", "points"),
    [
        (clear(1), 100), (clear(4), 800), (clear(0, SpinKind.MINI), 100),
        (clear(1, SpinKind.MINI), 200), (clear(0, SpinKind.FULL), 400),
        (clear(2, SpinKind.FULL), 1200), (clear(3, SpinKind.FULL), 1600),
    ],
)
def test_modern_points_follow_the_guideline_table(line_clear, points):
    assert modern_points(line_clear, Streak().after(line_clear), level=1) == points


def test_modern_points_scale_with_level_back_to_back_and_combo():
    b2b = Streak().after(clear(4)).after(clear(0)).after(clear(4))
    assert modern_points(clear(4), b2b, level=2) == 2400  # 800 x 2 x 1.5
    combo = Streak().after(clear(1)).after(clear(1)).after(clear(1))
    assert modern_points(clear(1), combo, level=1) == 100 + 50 * 2
    assert modern_points(clear(4, perfect=True), Streak().after(clear(4)), level=1) == 800 + 2000
