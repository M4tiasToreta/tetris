"""Two trained AIs play a series of matches: `uv run tetris-duel modern-v1 rookie`."""

import argparse
import sys
from typing import TextIO

from tetris.agent.application.duel import Duel
from tetris.agent.infrastructure.model_store import FileModelStore
from tetris.domain.ruleset import RULESETS, Ruleset
from tetris.interfaces.model_loading import load_autopilot


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="tetris-duel", description=__doc__)
    parser.add_argument("first", help="model name in models/")
    parser.add_argument("second", help="model name in models/ (may be the same)")
    parser.add_argument("--matches", type=int, default=20)
    parser.add_argument("--ruleset", choices=sorted(RULESETS), default="modern")
    parser.add_argument("--max-pieces", type=int, default=500,
                        help="pieces per player before a match is a draw")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--models-dir", default="models")
    return parser


def main(argv: list[str] | None = None, out: TextIO = sys.stdout) -> int:
    args = build_parser().parse_args(argv)
    store = FileModelStore(args.models_dir)
    try:
        players = (load_autopilot(store, args.first), load_autopilot(store, args.second))
    except (ValueError, FileNotFoundError) as error:
        raise SystemExit(str(error)) from None
    names = (args.first, args.second)
    duel = Duel(*players, Ruleset.named(args.ruleset), seed=args.seed,
                max_pieces=args.max_pieces)
    wins = [0, 0]
    draws = 0
    for index in range(args.matches):
        winner = duel.play_match(index)
        first = names[index % 2]
        if winner is None:
            draws += 1
            outcome = f"draw after {args.max_pieces} pieces each"
        else:
            wins[winner] += 1
            outcome = f"{names[winner]} wins"
        print(f"match {index + 1:3d}: {outcome:40s} ({first} moved first)", file=out, flush=True)
    total = args.matches
    print(
        f"{names[0]} {wins[0]} wins ({wins[0] / total:.0%})   "
        f"{names[1]} {wins[1]} wins ({wins[1] / total:.0%})   draws {draws}",
        file=out,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
