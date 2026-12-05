"""Train or evaluate a Tetris agent: `uv run tetris-train --name modern-v1`."""

import argparse
import sys
from collections import deque
from datetime import UTC, datetime
from typing import TextIO

import numpy as np

from tetris.agent.application.trainer import (
    EpisodeStats, GarbageSchedule, Trainer, TrainingConfig,
)
from tetris.agent.domain.features import FEATURE_NAMES
from tetris.agent.domain.reward import RewardPolicy
from tetris.agent.infrastructure.model_store import FileModelStore
from tetris.agent.infrastructure.torch_value_network import TorchValueNetwork
from tetris.domain.ruleset import RULESETS

WINDOW = 50


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="tetris-train", description=__doc__)
    parser.add_argument("--name", required=True, help="model name, saved as models/<name>.pt")
    parser.add_argument("--ruleset", choices=sorted(RULESETS), default="modern")
    parser.add_argument("--episodes", type=int, default=1000)
    parser.add_argument("--max-pieces", type=int, default=1000,
                        help="end an episode after this many pieces")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--garbage-chance", type=float, default=0.1,
                        help="chance per piece that 1-4 garbage lines arrive")
    parser.add_argument("--epsilon-start", type=float, default=None,
                        help="exploration at the start (default 1.0, or 0.05 when resuming)")
    parser.add_argument("--epsilon-end", type=float, default=0.01)
    parser.add_argument("--epsilon-decay", type=int, default=None,
                        help="episodes to decay exploration over (default: 300, or a third of a shorter run)")
    parser.add_argument("--discount", type=float, default=0.95)
    defaults = RewardPolicy()
    parser.add_argument("--attack-reward", type=float, default=defaults.attack,
                        help="reward per garbage line sent")
    parser.add_argument("--line-reward", type=float, default=defaults.line,
                        help="reward per line cleared")
    parser.add_argument("--survival-reward", type=float, default=defaults.survival,
                        help="reward per piece placed without topping out")
    parser.add_argument("--top-out-penalty", type=float, default=defaults.top_out,
                        help="reward for topping out (negative)")
    parser.add_argument("--batch-size", type=int, default=512)
    parser.add_argument("--warmup", type=int, default=2000,
                        help="transitions to collect before learning starts")
    parser.add_argument("--hidden", default="128,64", help="hidden layer sizes, e.g. 128,64")
    parser.add_argument("--learning-rate", type=float, default=1e-3)
    parser.add_argument("--save-every", type=int, default=50)
    parser.add_argument("--models-dir", default="models")
    parser.add_argument("--resume", action="store_true", help="continue training a saved model")
    parser.add_argument("--evaluate", type=int, metavar="EPISODES",
                        help="only play greedy episodes with a saved model and report")
    return parser


def main(argv: list[str] | None = None, out: TextIO = sys.stdout) -> int:
    args = build_parser().parse_args(argv)
    store = FileModelStore(args.models_dir)
    if args.evaluate:
        return _evaluate(args, store, out)

    episodes_before = 0
    if args.resume:
        network, metadata = store.load(args.name)
        _check_features(metadata)
        episodes_before = metadata.get("episodes", 0)
        if metadata.get("ruleset") != args.ruleset:
            print(f"note: {args.name} was trained on {metadata.get('ruleset')} rules", file=out)
    else:
        hidden = tuple(int(size) for size in args.hidden.split(","))
        network = TorchValueNetwork(len(FEATURE_NAMES), hidden, args.learning_rate, seed=args.seed)

    config = TrainingConfig(
        ruleset=args.ruleset,
        episodes=args.episodes,
        max_pieces=args.max_pieces,
        discount=args.discount,
        epsilon_start=args.epsilon_start
        if args.epsilon_start is not None
        else (0.05 if args.resume else 1.0),
        epsilon_end=args.epsilon_end,
        epsilon_decay_episodes=args.epsilon_decay or default_epsilon_decay(args.episodes),
        batch_size=args.batch_size,
        warmup=args.warmup,
        garbage=GarbageSchedule(chance=args.garbage_chance),
        reward=_reward_policy(args),
        seed=args.seed + episodes_before,
    )
    recent: deque[EpisodeStats] = deque(maxlen=WINDOW)

    def report(stats: EpisodeStats) -> None:
        recent.append(stats)
        number = episodes_before + stats.episode + 1
        loss = f"{stats.loss:.4f}" if stats.loss is not None else "-"
        print(
            f"episode {number:5d}  pieces {stats.pieces:4d}  attack {stats.attack:4d}  "
            f"APP {stats.attack_per_piece:.2f}  lines {stats.lines:4d}  "
            f"eps {stats.epsilon:.2f}  loss {loss}  "
            f"| last {len(recent)}: APP {np.mean([s.attack_per_piece for s in recent]):.2f} "
            f"pieces {np.mean([s.pieces for s in recent]):.0f}",
            file=out,
            flush=True,
        )
        if (stats.episode + 1) % args.save_every == 0 or stats.episode + 1 == args.episodes:
            store.save(args.name, network, _metadata(args, number, recent))

    Trainer(config, network, on_episode=report).run()
    print(f"saved {args.models_dir}/{args.name}.pt", file=out)
    return 0


def default_epsilon_decay(episodes: int) -> int:
    """Explore briefly: random placements top out fast, so long exploration starves learning."""
    return max(1, min(300, episodes // 3))


def _evaluate(args: argparse.Namespace, store: FileModelStore, out: TextIO) -> int:
    network, metadata = store.load(args.name)
    _check_features(metadata)
    config = TrainingConfig(
        ruleset=args.ruleset, episodes=args.evaluate, max_pieces=args.max_pieces,
        garbage=GarbageSchedule(chance=args.garbage_chance), seed=args.seed + 10_000,
    )
    stats = Trainer(config, network).evaluate(args.evaluate)
    print(f"evaluation of {args.name} over {len(stats)} greedy episodes ({args.ruleset}):", file=out)
    for s in stats:
        print(f"  pieces {s.pieces:5d}  attack {s.attack:5d}  APP {s.attack_per_piece:.2f}  "
              f"lines {s.lines:5d}  points {s.points:8d}  {'topped out' if s.topped_out else ''}",
              file=out)
    print(f"mean attack per piece {np.mean([s.attack_per_piece for s in stats]):.3f}, "
          f"mean pieces {np.mean([s.pieces for s in stats]):.0f}", file=out)
    return 0


def _reward_policy(args: argparse.Namespace) -> RewardPolicy:
    return RewardPolicy(attack=args.attack_reward, line=args.line_reward,
                        survival=args.survival_reward, top_out=args.top_out_penalty)


def _metadata(args, episodes: int, recent) -> dict:
    reward = _reward_policy(args)
    return {
        "ruleset": args.ruleset,
        "reward": {"attack": reward.attack, "line": reward.line,
                   "survival": reward.survival, "top_out": reward.top_out},
        "episodes": episodes,
        "feature_names": list(FEATURE_NAMES),
        "recent_attack_per_piece": float(np.mean([s.attack_per_piece for s in recent])),
        "recent_pieces": float(np.mean([s.pieces for s in recent])),
        "trained_at": datetime.now(UTC).isoformat(timespec="seconds"),
    }


def _check_features(metadata: dict) -> None:
    if metadata.get("feature_names") != list(FEATURE_NAMES):
        raise SystemExit("this model was trained on different features; train a new one")


if __name__ == "__main__":
    raise SystemExit(main())
