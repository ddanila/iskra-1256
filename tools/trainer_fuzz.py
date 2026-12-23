"""Explore trainer inputs against the reviewed ROM evidence and replay candidates."""

import argparse
from collections import Counter

from . import trainer_fuzz_probe as fp
from .trainer_fuzz_modes import directed, equipment, external
from .trainer_fuzz_replay import review
from .trainer_fuzz_search import campaign


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--mode", choices=("stock", "equipment", "directed"), default="stock"
    )
    parser.add_argument("--seed", type=int, default=1256)
    parser.add_argument("--count", type=int, default=4096)
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument(
        "--review", type=int, default=1, help="maximum candidates to replay"
    )
    args = parser.parse_args()
    if args.jobs < 1 or args.count < 1 or args.review < 0:
        parser.error("jobs and count must be positive and review cannot be negative")
    if args.resume and args.mode != "stock":
        parser.error("only stock campaigns can resume")
    root = fp.ROOT / "runs"
    folder = root / f"{args.mode}-{args.seed}"
    if args.resume and not (folder / "state.json").exists():
        parser.error(f"no campaign to resume in {folder}")
    try:
        base = fp.baseline(args.jobs)
    except FileNotFoundError as exc:
        parser.error(
            f"missing {exc.filename}, prepare the archive with make trainer-rom-verify"
        )
    if args.mode == "stock":
        state = campaign(base, args.jobs, args.seed, args.count, args.resume, root)
    elif args.mode == "equipment":
        trials = equipment(base, args.seed, args.count)
        state = external(base, folder, args.seed, args.jobs, trials)
    else:
        state = directed(base, folder, args.seed, args.jobs, args.count)
    print(folder, state["trials"], "trials,", len(state["owners"]), "new features")
    records = review(base, state, folder, args.jobs, args.review)
    results = Counter(r["result"] for r in records.values())
    print("Replay", dict(results))
    if results["disagreement"] or results["unconfirmed"]:
        raise SystemExit(f"Inspect {folder / 'review.json'}")


if __name__ == "__main__":
    main()
