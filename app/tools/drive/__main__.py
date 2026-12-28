"""From app/, after `python -m tools.compile_sheets`:

    python -m tools.drive run OUT [--policy P.json] [--random SEED] [--from OUT0/end-i-1.save] [--until i-3]
    python -m tools.drive replay OUT
"""
import argparse
import sys
import time
from collections import Counter
from dataclasses import replace
from pathlib import Path

from ashfall_app.catalogue_file import load_catalogue

from .policy import load
from .run import Limits, play, replay
from .wrong import FATAL

CATALOGUE = Path(__file__).resolve().parents[2] / "ashfall_app/build/catalogue.jsonl"


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m tools.drive")
    parser.add_argument("do", choices=("run", "replay"))
    parser.add_argument("out", type=Path, help="the play's folder")
    parser.add_argument("--policy", type=Path)
    parser.add_argument("--random", type=int, help="answers and jobs at random by this seed")
    parser.add_argument("--from", dest="start", type=Path, help="a kept save to begin from")
    parser.add_argument("--until", help="stop when this stretch ends")
    parser.add_argument("--visits", type=int, default=Limits.visits)
    parser.add_argument("--actions", type=int, default=Limits.actions)
    parser.add_argument("--seconds", type=float, default=Limits.seconds)
    args = parser.parse_args()
    catalogue, began = load_catalogue(CATALOGUE), time.monotonic()
    if args.do == "replay":
        differs = replay(catalogue, args.out)
        print(f"event=drive.replay result={'same' if differs is None else 'differs'} took_s={time.monotonic() - began:.1f}")
        if differs:
            print(differs)
        return 1 if differs else 0
    policy = load(args.policy)
    if args.random is not None:
        policy = replace(policy, seed=args.random, default="random", jobs="random", stuck_after=40)
    print(f"event=drive.start out={args.out}", flush=True)
    tally = Counter[str]()
    why = play(catalogue, policy, args.out, Limits(args.until, args.visits, args.actions, args.seconds), args.start, tally)
    for kind, seen in sorted(tally.items()):
        print(f"event=drive.wrong kind={kind} seen={seen}")
    print(f"event=drive.stop why=\"{why}\" took_s={time.monotonic() - began:.1f}")
    return 1 if any(tally[kind] for kind in FATAL) else 0


if __name__ == "__main__":
    sys.exit(main())
