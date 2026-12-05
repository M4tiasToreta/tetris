# tetris

Tetris in Python: a headless, fully unit-tested game engine (Domain-Driven Design), a pygame
interface, and neural-network agents trained by reinforcement learning on tetr.io-style rules.

## Play

```sh
uv run tetris          # or: uv run python -m tetris
```

The start menu chooses:

| Option | Values |
|---|---|
| Mode | **Solo**, **Watch AI**, **You vs AI** (your attack becomes the AI's garbage, and the other way round), **AI vs AI** (two models fight) |
| Rules | **Modern** (tetr.io-style: SRS wall kicks, 500 ms lock delay with 15 resets, T-spins, combos, back-to-back, attack) or **Classic** (no kicks, a resting piece locks on the next gravity step, line-count scoring) |
| Start level | 1–20 |
| AI model, Rival model | any model in `models/` (the rival is the second AI in AI vs AI; a model may fight itself) |
| AI speed | 0.5–20 pieces per second |

**Speed follows points** under both rulesets: leaving level L costs 1000 × L points, and each
level falls faster on the guideline gravity curve.

| Key | Action |
|---|---|
| ← / → | Move (hold to auto-repeat) |
| ↓ | Soft drop |
| Space | Hard drop |
| ↑ / X | Rotate clockwise |
| Z / Left Ctrl | Rotate counterclockwise |
| C / Left Shift | Hold |
| P | Pause |
| R | Restart |
| Esc | Back to the menu (quit from the menu) |

## Train an AI

```sh
uv run tetris-train --name modern-v1 --episodes 2000 --epsilon-decay 300
uv run tetris-train --name modern-v1 --evaluate 10            # greedy play, no learning
uv run tetris-train --name modern-v1 --resume --episodes 1000 # keep training
docker compose run --rm train --name modern-v1 --episodes 2000 # same, in Docker
uv run tetris-duel modern-v1 my-ai --matches 20               # which model wins more?
```

`tetris-duel` plays fair matches: both players get the same pieces, they place pieces in turns,
the first mover swaps every match, and a match that reaches `--max-pieces` is a draw.

How it learns, "the tetr.io way":

- **Rules**: modern rules by default, with random incoming garbage (10% chance per piece, 1–4
  lines) standing in for an opponent.
- **Actions are placements**: for each piece (and the hold swap) a search over left, right,
  rotations with SRS kicks and sonic drops finds every reachable lock, tucks and T-spins included.
- **Reward**: attack (garbage lines sent) first, a little per line cleared and per piece
  survived, and a penalty for topping out. Every weight is a CLI flag.
- **Learning**: a small MLP estimates the value of each afterstate from board features
  (column heights, holes, bumpiness, wells, transitions) and from what the move did (lines,
  attack, T-spin, combo, B2B, pending garbage). The agent plays the placement with the best
  reward + discounted value. TD(0) with experience replay, a target network and ε-greedy
  exploration, on the CPU (PyTorch).
- Training prints attack per piece (**APP**) and pieces survived. Models are saved to
  `models/<name>.pt`, which git ignores.

Decay exploration quickly (`--epsilon-decay` of a few hundred episodes). Random placements top
out fast, so a slow decay keeps episodes too short to learn from.

## Develop

```sh
uv run pytest                     # on the host
docker compose up                 # the headless test suite, in Docker
```

## Architecture

```
src/tetris/
├── domain/           game rules, no pygame: Game and Match (aggregate roots), Board,
│                     ActivePiece, Tetromino + Rotation, SRS kicks, T-spin rule, attack,
│                     scoring, Ruleset, SevenBag, Score
├── application/      PlaySession: Commands in, views out; solo / watch / versus; Autopilot port
├── agent/            the AI bounded context
│   ├── domain/       placement search, afterstate simulation, features, reward, ports
│   ├── application/  AgentPlayer, AgentAutopilot, Trainer, replay buffer
│   └── infrastructure/  PyTorch value network, model files
└── interfaces/
    ├── pygame_ui/    menu, renderer, layout, keys, auto-repeat, GameApp
    └── cli/          tetris-train
```

Dependencies point inward only, and `tests/test_layering.py` enforces it (no torch outside
`agent/infrastructure`, no pygame outside `interfaces`).

## Roadmap

- [x] playable classic tetris
- [x] modern (tetr.io) rules: SRS kicks, lock delay, T-spins, combos, B2B, attack, garbage
- [x] speed rising with points, starting level
- [x] neural-network agent trained by reinforcement learning
- [x] watch the AI, play against it (1v1 vs AI), AI vs AI and duels between models
- [ ] self-play training (agents learn against each other)
- [ ] 1v1 between two humans, free for all
- [ ] api (remote play)
