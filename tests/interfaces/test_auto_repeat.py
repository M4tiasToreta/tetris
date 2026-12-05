from tetris.application.play_session import Command
from tetris.interfaces.pygame_ui.auto_repeat import AutoRepeat


def test_a_held_move_repeats_after_the_delay_at_the_repeat_rate():
    repeat = AutoRepeat(delay_ms=170, interval_ms=50)
    repeat.press(Command.MOVE_LEFT)
    assert repeat.tick(169) == []
    assert repeat.tick(1) == [Command.MOVE_LEFT]
    assert repeat.tick(100) == [Command.MOVE_LEFT, Command.MOVE_LEFT]


def test_releasing_the_key_stops_the_repeat():
    repeat = AutoRepeat(delay_ms=170, interval_ms=50)
    repeat.press(Command.MOVE_LEFT)
    repeat.release(Command.MOVE_LEFT)
    assert repeat.tick(1000) == []


def test_the_last_pressed_direction_wins():
    repeat = AutoRepeat(delay_ms=100, interval_ms=50)
    repeat.press(Command.MOVE_LEFT)
    repeat.tick(80)
    repeat.press(Command.MOVE_RIGHT)
    assert repeat.tick(100) == [Command.MOVE_RIGHT]
    repeat.release(Command.MOVE_RIGHT)
    assert repeat.tick(100) == [Command.MOVE_LEFT]  # its delay starts again


def test_soft_drop_repeats_alongside_a_held_direction():
    repeat = AutoRepeat(delay_ms=100, interval_ms=50)
    repeat.press(Command.MOVE_LEFT)
    repeat.press(Command.SOFT_DROP)
    assert sorted(c.name for c in repeat.tick(100)) == ["MOVE_LEFT", "SOFT_DROP"]


def test_reset_forgets_every_held_key():
    repeat = AutoRepeat(delay_ms=100, interval_ms=50)
    repeat.press(Command.SOFT_DROP)
    repeat.reset()
    assert repeat.tick(1000) == []
