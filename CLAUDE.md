# tetris

Classic Tetris: a headless DDD engine in Python 3.13 with a pygame interface. Public repo
`M4tiasToreta/tetris`. Workspace rules from `code-playground/CLAUDE.md` apply.

## Ubiquitous language

- **Board**: the 10×20 matrix plus 2 **hidden rows** on top, where pieces spawn.
- **Tetromino** (I O T S Z J L) in a **Rotation** state (SPAWN, RIGHT, TWO, LEFT, from SRS).
- **Active piece**: the falling tetromino. **Ghost**: where a hard drop would put it.
- **Lock**: the active piece becomes part of the board. **Line clear**: full rows vanish.
- **Gravity**: the active piece falls one row per interval, and the interval shrinks with
  the **level** (+1 every 10 lines).
- **Soft drop / hard drop**, **hold** (once per piece), **next queue** (from the **7-bag**).
- **Block out**: a new piece cannot spawn. **Lock out**: a piece locks entirely in the hidden
  rows. Either one means **game over**.

## Architecture

- `domain/`: `Game` is the only aggregate root. Change state only through its commands
  (`move_left`, `rotate_clockwise`, `soft_drop`, `hard_drop`, `hold`, `advance(ms)`).
  `PieceSource` is the port for the randomizer; tests inject a fixed sequence.
- `application/`: `GameSession` maps `Command`s to the game and exposes a `GameView`
  read model in visible-board coordinates.
- `interfaces/pygame_ui/`: the only place that imports pygame. Keep the logic in pure,
  tested classes (`Layout`, `AutoRepeat`, `KEY_BINDINGS`); `app.py` is just the loop.
- `tests/test_layering.py` fails if the domain or application imports pygame or an outer layer.

## Dev environment (documented exception to workspace rule 4)

pygame needs a desktop window, which doesn't work reliably from a container on Windows. So:
- Play on the host: `uv run tetris`.
- Docker is the headless test environment: `docker compose run --rm tests`
  (`SDL_VIDEODRIVER=dummy`). `uv run pytest` works on the host too.
