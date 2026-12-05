from tetris.application.play_session import Command
from tetris.interfaces.pygame_ui.key_map import REPEATING

_DIRECTIONS = (Command.MOVE_LEFT, Command.MOVE_RIGHT)


class AutoRepeat:
    """Delayed auto shift: a held move repeats after a delay, at a fixed rate.

    Of two held directions only the last pressed repeats; soft drop repeats
    independently. The first move happens on key press, not here.
    """

    def __init__(self, delay_ms: int = 170, interval_ms: int = 50) -> None:
        self._delay_ms = delay_ms
        self._interval_ms = interval_ms
        self._charge: dict[Command, int] = {}
        self._directions: list[Command] = []

    def press(self, command: Command) -> None:
        if command not in REPEATING:
            return
        self._charge[command] = -self._delay_ms
        if command in _DIRECTIONS:
            if command in self._directions:
                self._directions.remove(command)
            self._directions.append(command)

    def release(self, command: Command) -> None:
        self._charge.pop(command, None)
        if command not in self._directions:
            return
        was_active = self._directions[-1] is command
        self._directions.remove(command)
        if was_active and self._directions:
            self._charge[self._directions[-1]] = -self._delay_ms

    def reset(self) -> None:
        self._charge.clear()
        self._directions.clear()

    def tick(self, elapsed_ms: int) -> list[Command]:
        active = self._directions[-1:]
        if Command.SOFT_DROP in self._charge:
            active.append(Command.SOFT_DROP)
        repeated: list[Command] = []
        for command in active:
            self._charge[command] += elapsed_ms
            while self._charge[command] >= 0:
                repeated.append(command)
                self._charge[command] -= self._interval_ms
        return repeated
