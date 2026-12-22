"""Find new RTL witnesses with a bounded native search on both ROMs."""

import argparse
import json
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from . import rtl_coverage as coverage
from . import trainer_rtl as rtl
from .console import display
from .trainer_cases import candidates
from .trainer_coverage import check, next_byte, read_events

OUT = Path("build/rtl-search")


def save(name, data):
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT / name).write_text(
        json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    )


def points(image, rom, events):
    found = set()
    for event in events:
        kind, pc, *rest = event
        if kind == "P":
            found.update((f"{image} retire {pc:04x}", f"{image} opcode {rom[pc]:02x}"))
        elif kind == "T":
            found.add(f"{image} lookup {rest[0]:04x}")
        elif kind == "E" and 44 <= rom[pc] <= 46:
            fall = next_byte(pc, 2)
            target = (pc & 0x3F00) | rom[next_byte(pc, 1)]
            if fall != target and rest[0] in (fall, target):
                found.add(
                    f"{image} branch {pc:04x} "
                    + ("taken" if rest[0] == target else "skipped")
                )
    return found


def fast(image, keys, ram=4):
    trainer = image == "trainer"
    root = Path("build/trainer" if trainer else "build/functional")
    rom = root / ("rom.bin" if trainer else "p7.bin")
    with TemporaryDirectory() as work:
        path = Path(work) / "events"
        env = {k: v for k, v in os.environ.items() if not k.startswith("ISKRA_")}
        env["ISKRA_SEMANTIC"] = str(path)
        env["ISKRA_RAM_KIB"] = str(ram)
        if trainer:
            env["ISKRA_TRAINER"] = "1"
        p = subprocess.run(
            ["build/functional/terminal", rom, root / "valid.bin"],
            input=" ".join(keys).encode(),
            capture_output=True,
            env=env,
            timeout=10,
            check=False,
        )
        if (
            p.returncode
            or b"keyboard wait" not in p.stderr
            or (trainer and b"keyboard wait 0f10" not in p.stderr)
        ):
            raise ValueError(p.stderr[-160:])
        events = read_events(path)
        return points(image, rom.read_bytes(), events), events, p.stdout


def minimize(keys, keep):
    width = len(keys) // 2
    while width:
        i = 0
        while i < len(keys):
            trial = keys[:i] + keys[i + width :]
            if trial and keep(trial):
                keys = trial
            else:
                i += width
        width //= 2
    return keys


def deck(args):
    for item in json.loads(Path("build/workloads.json").read_text())["programs"]:
        if item["id"].startswith("manual-") and all(
            len(k) <= 2 for k in item["contacts"]
        ):
            yield item["id"], "p7", item["contacts"], None
    for case in candidates(args.seed, args.count):
        yield case.name, "trainer", case.stream(), case


def rank(args, base, pool):
    def trial(row):
        name, image, keys, case = row
        try:
            seen, _, raw = fast(image, keys)
            if case:
                check(case, display(raw))
            return {
                "name": name,
                "image": image,
                "keys": keys,
                "gain": sorted(seen - base),
            }
        except (ValueError, subprocess.TimeoutExpired) as exc:
            return {"name": name, "reason": str(exc)}

    rows = list(pool.map(trial, deck(args)))
    pending = [r for r in rows if r.get("gain")]
    selected = []
    for image in ("trainer", "p7"):
        goals = set()
        for _ in range(args.limit):
            options = [
                r for r in pending if r["image"] == image and set(r["gain"]) - goals
            ]
            if not options:
                break
            row = min(
                options,
                key=lambda r: (-len(set(r["gain"]) - goals), len(r["keys"]), r["name"]),
            )
            row["gain"] = sorted(set(row["gain"]) - goals)
            goals.update(row["gain"])
            selected.append(row)
    save(
        "search.json",
        {
            "seed": args.seed,
            "count": args.count,
            "selected": selected,
            "review": [r for r in rows if "reason" in r],
        },
    )
    return selected


def reduce_case(row):
    goals = set(row["gain"])

    def keep(keys):
        try:
            return goals <= fast(row["image"], keys)[0]
        except (ValueError, subprocess.TimeoutExpired):
            return False

    return dict(row, contacts=minimize(row["keys"], keep))


def replay(row, verilator):
    name = "discovery-" + row["name"]
    image = row["image"]
    keys = row["contacts"]
    seen, events, raw = fast(image, keys)
    if not set(row["gain"]) <= seen:
        raise ValueError((name, "lost fast goals"))
    folder = rtl.OUT / "cases" / name
    try:
        actual = rtl.run(name, contacts=keys, p7=image == "p7", accelerate=verilator)
    except ValueError:
        failure = folder / "failure.json"
        if not failure.exists():
            raise
        reason = json.loads(failure.read_text())["category"]
        if reason == "divergence":
            raise
        return dict(row, blocked=reason)
    if raw != actual:
        raise ValueError((name, "display"))
    coverage.check_addresses(name, events)
    observed = {image + " " + p for p in coverage.observations(folder)}
    if set(row["gain"]) - observed:
        raise ValueError(
            (name, "missing RTL goals", sorted(set(row["gain"]) - observed)[:3])
        )
    return dict(row, observed=sorted(observed))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["gaps", "search", "minimize", "verify"])
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument("--seed", type=int, default=1256)
    parser.add_argument("--count", type=int, default=512)
    parser.add_argument("--limit", type=int, default=2, help="RTL budget per image")
    parser.add_argument("--verilator", action="store_true")
    parser.add_argument("--replay")
    parser.add_argument(
        "--extended",
        action="store_true",
        help="Include the completed expansion and timing suites",
    )
    args = parser.parse_args()
    if args.jobs < 1 or args.limit < 1 or args.count < 0:
        parser.error("jobs and limit must be positive, count must be nonnegative")
    if args.replay:
        rows = json.loads((OUT / "minimized.json").read_text())
        row = next(r for r in rows if r["name"] == args.replay)
        result = replay(row, args.verilator)
        if "blocked" in result:
            raise ValueError(result["blocked"])
        return
    from .evidence import validate, stamp
    baseline = validate(coverage.OUT / "coverage.json")
    images = {}
    if args.extended:
        from .trainer_cases import cases
        from .trainer_limits import LIMITS

        for program in ("life", "piton"):
            for ram in (4, 8):
                images[f"{program}-{ram}"] = "p7"
        for case in cases():
            if case.name.startswith(("f-wide-", "f-capacity-")):
                images[("8k-" if case.ram == 8 else "") + case.name] = "trainer"
        for name in ("word-pause", "word-stop", "timed-tail-shift"):
            images[name] = "trainer"
        for row in LIMITS:
            images["timed-" + row[0]] = "trainer"
        for group, name, *_ in rtl.programs():
            if group in ("smoke", "arithmetic"):
                images["timed-" + name] = "trainer"
        baseline = coverage.report(set(baseline["cases"]) | images.keys(), images)
    base = set(baseline["owner"])
    missing = []
    for p in sorted(base):
        if " branch " in p:
            start, outcome = p.rsplit(" ", 1)
            other = start + (" skipped" if outcome == "taken" else " taken")
            if other not in base:
                missing.append(other)
    save(
        "gaps.json",
        {
            "branches": missing,
            "unobservedOpcodes": baseline["unobservedOpcodes"],
            "unanswered": baseline["unanswered"],
        },
    )
    if args.stage == "gaps":
        return
    with ThreadPoolExecutor(args.jobs) as pool:
        selected = rank(args, base, pool)
        if args.stage == "search":
            return
        small = list(pool.map(reduce_case, selected))
        save("minimized.json", small)
        if args.stage == "minimize":
            return
        results = list(pool.map(lambda row: replay(row, args.verilator), small))
    owners = {}
    lines = [
        "# RTL search",
        "",
        "Case | Contacts before and after | New RTL observations",
        "---|---|---",
    ]
    for row in results:
        gain = sorted(set(row.pop("observed", [])) - base - owners.keys())
        for point in gain:
            owners[point] = row["name"]
        row["verified"] = gain
        lines.append(
            f"{row['name']} | {len(row['keys'])} → {len(row['contacts'])} | {row.get('blocked', len(gain))}"
        )
    for row in results:
        if row["verified"]:
            images["discovery-" + row["name"]] = row["image"]
    combined = coverage.report(set(baseline["cases"]) | images.keys(), images)
    if combined["owner"].keys() != base | owners.keys():
        raise ValueError("coverage changed during search")
    coverage.save(combined, OUT / "combined")
    stamp(OUT / "combined/coverage.json", "rtl-extended-verify" if args.extended else "rtl-discoveries-verify", vars(args))
    save(
        "discoveries.json",
        {"owner": owners, "cases": results, "baseline": baseline["cases"]},
    )
    (OUT / "report.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
