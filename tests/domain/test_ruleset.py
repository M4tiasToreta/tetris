from tetris.domain.ruleset import CLASSIC, MODERN, Ruleset


def test_classic_rules_have_no_kicks_spins_or_lock_delay():
    assert not CLASSIC.wall_kicks
    assert not CLASSIC.spins
    assert CLASSIC.lock_delay_ms is None
    assert CLASSIC.soft_drop_locks


def test_modern_rules_follow_tetr_io():
    assert MODERN.wall_kicks
    assert MODERN.spins
    assert MODERN.lock_delay_ms == 500
    assert MODERN.max_lock_resets == 15
    assert not MODERN.soft_drop_locks


def test_rulesets_are_found_by_name():
    assert Ruleset.named("classic") is CLASSIC
    assert Ruleset.named("modern") is MODERN
