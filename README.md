# tetris

Classic Tetris in Python: a headless, fully unit-tested game engine (Domain-Driven Design)
with a pygame interface on top.

## Play

```sh
uv run tetris          # or: uv run python -m tetris
```

| Key | Action |
|---|---|
| ← / → | Move (hold to auto-repeat) |
| ↓ | Soft drop (+1 point per row) |
| Space | Hard drop (+2 points per row) |
| ↑ / X | Rotate clockwise |
| Z / Left Ctrl | Rotate counterclockwise |
| C / Left Shift | Hold |
| P | Pause |
| R | Restart |
| Esc | Quit |

Rules: 10×20 board with 2 hidden spawn rows, SRS rotation states (no wall kicks yet),
7-bag randomizer, 5-piece preview, hold once per piece, ghost piece, guideline scoring
(100/300/500/800 × level), a level every 10 lines with guideline gravity.

## Develop

```sh
uv run pytest                     # on the host
docker compose run --rm tests     # headless, in Docker
```

## Architecture

```
src/tetris/
├── domain/           pure rules, no pygame: Game (aggregate root), Board, ActivePiece,
│                     Tetromino + Rotation, SevenBag, Score, Position
├── application/      GameSession: Commands in, GameView out; pause and restart
└── interfaces/
    └── pygame_ui/    window loop, Renderer, Layout, key bindings, auto-repeat (DAS)
```

Dependencies point inward only, and `tests/test_layering.py` enforces it. Because the engine
is headless, a remote API or a neural-network trainer is just another adapter over `GameSession`.

## Roadmap

- [x] draw grid
- [x] add pieces
- [x] add queue
- [x] add commands
- [x] add gravity
- [x] add hold piece
- [x] be able to play classic tetris
- [ ] SRS wall kicks, lock delay (tetr.io feel)
- [ ] add competitive 1v1
- [ ] add competitive tetr.io rules
- [ ] add competitive free for all (many)
- [ ] add api (remote play will be used to train a neural network)
