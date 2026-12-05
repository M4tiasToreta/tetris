# tetris

Tetris with a headless DDD engine in Python 3.13, a pygame interface and RL-trained agents
(PyTorch, CPU). Public repo `M4tiasToreta/tetris`. Workspace rules from
`code-playground/CLAUDE.md` apply.

## Ubiquitous language

- **Board**: the 10×20 matrix plus 2 **hidden rows** on top, where pieces spawn.
- **Tetromino** (I O T S Z J L) in a **Rotation** state (SPAWN, RIGHT, TWO, LEFT, from SRS).
- **Active piece**, **ghost**, **lock**, **line clear**, **hold**, **next queue** from the **7-bag**.
- **Ruleset**: **classic** or **modern** (tetr.io: **wall kicks**, **lock delay** with 15
  **lock resets**, **T-spins**, guideline points).
- **Level**: rises with **points** (leaving level L costs 1000 × L), which drives **gravity**.
- **LineClear** (lines, spin kind, perfect clear), **Streak** (**combo**, **back-to-back**).
- **Attack**: garbage lines a lock generates. It first **cancels** the player's incoming
  garbage; the rest is **sent**. **Garbage** rises after a piece that clears nothing.
- **Match**: two games; what one sends, the other receives. **Block out**, **lock out** and
  garbage **top out** end a game.
- Agent: **placement** (a reachable lock plus the **moves** to it), **afterstate**,
  **features**, **reward**, **value function**, **episode**, **APP** (attack per piece).

## Architecture

- `domain/`: `Game` and `Match` are the aggregate roots; change state only through their
  commands. `Game.pull_events()` hands out `PieceLocked` events.
- `application/`: `PlaySession` (solo / watch / versus) with an `Autopilot` port for the AI.
- `agent/`: its own bounded context. `domain/` (pure + numpy): placement search on a bitmask
  `Matrix`, afterstate simulation reusing the game's clearing and attack rules, features, reward.
  `application/`: `AgentPlayer`, `AgentAutopilot`, `Trainer`. `infrastructure/`: torch MLP and
  `FileModelStore`. A test checks, piece after piece, that the simulation matches the real `Game`.
- `interfaces/`: pygame (`GameApp` is the screen flow, `main()` the composition root) and the
  `tetris-train` CLI.
- `tests/test_layering.py`: no torch outside `agent/infrastructure`, no pygame outside
  `interfaces`, the game never imports the agent.
- Models live in `models/` (git-ignored). Their metadata records the feature names, and a model
  trained on other features is refused. Changing the features means retraining.

## Dev environment (documented exception to workspace rule 4)

pygame needs a desktop window, which doesn't work reliably from a container on Windows. So:
- Play on the host: `uv run tetris`.
- Docker: `docker compose up` runs the headless tests; `docker compose run --rm train ...`
  trains (profile `train`, models mounted at `./models`). Torch comes from the CPU wheel index.
