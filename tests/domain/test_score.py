import pytest

from tetris.domain.score import MAX_LEVEL, Score


def test_a_new_game_starts_at_the_chosen_level_with_no_points():
    assert Score().level == 1
    assert Score(start_level=5).level == 5
    assert Score().points == 0


def test_the_starting_level_must_be_between_one_and_the_maximum():
    with pytest.raises(ValueError):
        Score(start_level=0)
    with pytest.raises(ValueError):
        Score(start_level=MAX_LEVEL + 1)


def test_more_points_mean_a_higher_level():
    # Leaving level L costs 1000 x L points: 1000 to reach 2, 3000 to reach 3, 6000 to reach 4.
    assert Score(points=999).level == 1
    assert Score(points=1000).level == 2
    assert Score(points=3000).level == 3
    assert Score(points=6000).level == 4


def test_levels_count_from_the_starting_level():
    assert Score(points=4999, start_level=5).level == 5
    assert Score(points=5000, start_level=5).level == 6


def test_the_level_stops_at_the_maximum():
    assert Score(points=10**9).level == MAX_LEVEL


@pytest.mark.parametrize(("rows", "points"), [(0, 0), (1, 100), (2, 300), (3, 500), (4, 800)])
def test_classic_line_clears_score_by_how_many_rows_at_once(rows, points):
    assert Score().after_line_clear(rows).points == points


def test_line_clear_points_are_multiplied_by_the_level():
    assert Score(start_level=2).after_line_clear(4).points == 1600


def test_clearing_lines_counts_them():
    assert Score().after_line_clear(3).lines == 3


def test_soft_drop_scores_one_point_per_row_and_hard_drop_two():
    assert Score().after_soft_drop(3).points == 3
    assert Score().after_hard_drop(10).points == 20


def test_awarding_points_keeps_the_starting_level():
    assert Score(start_level=3).awarded(10, lines=2) == Score(points=10, lines=2, start_level=3)


def test_gravity_gets_faster_as_the_level_rises():
    assert Score().gravity_interval_ms == 1000
    intervals = [Score(start_level=level).gravity_interval_ms for level in range(1, MAX_LEVEL + 1)]
    assert intervals == sorted(intervals, reverse=True)
    assert intervals[-1] >= 1


def test_score_is_immutable():
    score = Score()
    score.after_line_clear(4)
    assert score.points == 0
