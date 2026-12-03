import pytest

from tetris.domain.score import Score


def test_a_new_game_starts_at_level_one_with_no_points():
    assert Score() == Score(points=0, lines=0)
    assert Score().level == 1


@pytest.mark.parametrize(("rows", "points"), [(0, 0), (1, 100), (2, 300), (3, 500), (4, 800)])
def test_line_clears_score_by_how_many_rows_at_once(rows, points):
    assert Score().after_line_clear(rows).points == points


def test_line_clear_points_are_multiplied_by_the_level():
    score = Score(points=0, lines=10)
    assert score.level == 2
    assert score.after_line_clear(4).points == 1600


def test_every_ten_lines_raise_the_level():
    score = Score()
    for _ in range(10):
        score = score.after_line_clear(1)
    assert (score.lines, score.level) == (10, 2)


def test_soft_drop_scores_one_point_per_row_and_hard_drop_two():
    assert Score().after_soft_drop(3).points == 3
    assert Score().after_hard_drop(10).points == 20


def test_gravity_gets_faster_as_the_level_rises():
    assert Score().gravity_interval_ms == 1000
    intervals = [Score(lines=10 * (level - 1)).gravity_interval_ms for level in range(1, 16)]
    assert intervals == sorted(intervals, reverse=True)
    assert intervals[-1] > 0


def test_score_is_immutable():
    score = Score()
    score.after_line_clear(4)
    assert score.points == 0
