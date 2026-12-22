"""Select witnesses with the fast CPU and measure only verified RTL runs."""

import argparse
import json
import os
import subprocess
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from . import trainer_rtl as rtl
from .trainer_cases import Case
from .trainer_coverage import execute, read_events

OUT = Path("build/rtl-coverage")


def select(events):
    remaining = set().union(*events.values())
    chosen = []
    while remaining:
        name = min(events, key=lambda n: (-len(events[n] & remaining), n))
        chosen.append(name)
        remaining -= events[name]
    return chosen


def observations(folder):
    if not (folder / "result.json").exists():
        raise ValueError(f"{folder} has no verified result")
    points = set((folder / "observations").read_text().splitlines())
    hits = {p.split()[1] for p in points if p.startswith("fetch ")}
    retired = {p.split()[1] for p in points if p.startswith("retire ")}
    if not retired or retired - hits:
        raise ValueError(f"{folder} inconsistent capture and retirement")
    return points


def report(names, images=None):
    evidence = {}
    for name in sorted(names):
        root = rtl.OUT / "cases" / name
        image = (images or {}).get(name, "p7" if name.startswith("p7") else "trainer")
        evidence[name] = {image + " " + p for p in observations(root)}
    chosen = select(evidence)
    owners = {}
    for name in chosen:
        for point in sorted(evidence[name]):
            owners.setdefault(point, name)
    counts = Counter(" ".join(point.split()[:2]) for point in owners)
    # Never infer unsupported instructions from the absence of a witness.
    unseen = {
        image: [
            f"{op:02x}" for op in range(256) if f"{image} opcode {op:02x}" not in owners
        ]
        for image in ("p7", "trainer")
    }
    silent = sorted(
        point for point in owners if " io " in point and point.endswith(" 0")
    )
    return {
        "unobservedOpcodes": unseen,
        "unanswered": silent,
        "cases": sorted(names),
        "witnesses": chosen,
        "counts": dict(counts),
        "owner": owners,
    }


def save(data, out=OUT):
    out.mkdir(exist_ok=True, parents=True)
    (out / "coverage.json").write_text(
        json.dumps(data, indent=2, sort_keys=True) + "\n"
    )
    lines = [
        "# Integrated RTL observations",
        "",
        "Image and observation | Unique values",
        "---|---:",
    ]
    lines += [f"{k} | {v}" for k, v in sorted(data["counts"].items())]
    lines += ["", "Opcode bytes without a retirement witness", ""]
    lines += [
        f"- {image} — {' '.join(values)}"
        for image, values in data["unobservedOpcodes"].items()
    ]
    lines += ["", "Unanswered selections and commands", ""]
    lines += [f"- {point} — {data['owner'][point]}" for point in data["unanswered"]]
    if "baseline" in data:
        lines += ["", "Additional observations from devices and guarded prefixes", ""]
        lines += [
            f"- {k} +{v - data['baseline'].get(k, 0)}"
            for k, v in sorted(data["counts"].items())
            if v > data["baseline"].get(k, 0)
        ]
        lines += ["", "Unresolved decimal inputs", ""] + [
            f"- {n} — {v}" for n, v in data["unresolved"].items()
        ]
    lines += ["", "Greedy cover of observed events", "", ", ".join(data["witnesses"])]
    (out / "report.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


def negative_control():
    """A stream error must stop on the first bad event with prior context."""
    root = rtl.OUT / "cases" / "boot"
    rom = Path("build/trainer")
    raw = subprocess.check_output(
        ["build/keyboard-edges", "1", "0", root / "keys", "1", "0"],
        input=(rom / "rom.bin").read_bytes() + (rom / "valid.bin").read_bytes(),
        stderr=subprocess.PIPE,
    )
    # First record is a RAM answer followed by its transfer. Corrupt
    # the next step number, leaving the ROM and actual pins untouched.
    rows = raw.splitlines(keepends=True)
    if not int(rows[0].split()[1], 16) & 8192:
        raise ValueError("expected first RAM answer")
    rows[2] = b"7fffffff " + rows[2].split(b" ", 1)[1]
    result = subprocess.run(
        [
            "vvp",
            "build/keyboard.vvp",
            "+trainer",
            "+compact",
            "+seed=1",
            "+trace=/dev/stdin",
        ],
        input=b"".join(rows),
        capture_output=True,
        timeout=30,
        check=False,
    )
    if (
        not result.returncode
        or b"2147483647" not in result.stdout
        or b"events " not in result.stdout
    ):
        raise ValueError(result.stdout[-600:])
    (root / "negative.log").write_bytes(result.stdout)


def extend(data):
    from .peripheral_rtl import PRINTER, TAPE
    from .trainer_limits import LIMITS

    stops = ["tail-shift", *(row[0] for row in LIMITS)]
    full = report(
        sorted(
            set(data["cases"])
            | set(PRINTER + TAPE + stops + ["p12-record-algol", "key", "boot"])
        )
    )
    full["baseline"] = data["counts"]
    full["additional"] = sorted(full["owner"].keys() - data["owner"].keys())
    full["unresolved"] = {}
    for name in stops:
        folder = rtl.OUT / "cases" / name
        line = next(
            x
            for x in (folder / "native.log").read_text().splitlines()
            if x.startswith("guard ")
        )
        full["unresolved"][name] = line + " (invalid packed digit, IV.t2 open)"
    return full


def check_addresses(name, events):
    points = observations(rtl.OUT / "cases" / name)
    for tag, index, role in [("P", 1, "fetch"), ("T", 2, "lookup")]:
        fast = {e[index] for e in events if e[0] == tag}
        actual = {int(p.split()[1], 16) for p in points if p.startswith(role + " ")}
        if fast != actual:
            raise ValueError((name, role, sorted(fast ^ actual)[:5]))


def p7_sessions(accelerate):
    catalog = json.loads(Path("build/workloads.json").read_text())["programs"]
    for key in ("manual-05", "manual-rounding", "manual-power"):
        item = next(i for i in catalog if i["id"] == key)
        contacts = item["contacts"]
        env = {k: v for k, v in os.environ.items() if not k.startswith("ISKRA_")}
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "events"
            env["ISKRA_SEMANTIC"] = str(path)
            fast = subprocess.run(
                [
                    "build/functional/terminal",
                    "build/functional/p7.bin",
                    "build/functional/valid.bin",
                ],
                env=env,
                input=" ".join(contacts).encode(),
                capture_output=True,
                check=True,
                timeout=60,
            )
            events = read_events(path)
        name = "p7-" + key
        if (
            rtl.run(name, contacts=contacts, p7=True, accelerate=accelerate)
            != fast.stdout
        ):
            raise ValueError((name, "П7 display"))
        check_addresses(name, events)
        yield name


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument("--verilator", action="store_true")
    parser.add_argument("--verify", action="store_true")
    parser.add_argument(
        "--integrated",
        action="store_true",
        help="Use completed suite results from make rtl-verify",
    )
    args = parser.parse_args()
    deck = {n: (s, t) for _, n, s, t in rtl.programs()}
    events = {}
    for name, (source, _) in deck.items():
        case = Case(
            name,
            "a",
            source,
            keys=("<D-RUN>" if name.endswith("-wide") else "") + "<DISPLAY>",
        )
        _, events[name] = execute(case, True, case.stream())
    names = select(events)

    def replay(n):
        rtl.run(n, *deck[n], accelerate=args.verilator)

    if not args.integrated:
        with ThreadPoolExecutor(args.jobs) as pool:
            list(pool.map(replay, names))
    else:
        names = sorted(deck)
    rtl.run("p7", p7=True)
    for name in names:
        check_addresses(name, events[name])
    names.append("p7")
    names.extend(p7_sessions(args.verilator))
    data = report(names)
    if args.integrated:
        data = extend(data)
    if args.verify:
        if not args.integrated:
            rtl.run("boot")
        negative_control()
        for name in ("add", "add-repeat"):
            rtl.run(name, *deck["add"], accelerate=args.verilator)
        root = rtl.OUT / "cases"
        if observations(root / "add") != observations(root / "add-repeat"):
            raise ValueError("non-deterministic RTL coverage")
        if (
            args.integrated
            and args.verilator
            and observations(root / "add-icarus") != observations(root / "add")
        ):
            raise ValueError("four-state coverage mismatch")
        if report(data["witnesses"])["owner"].keys() != data["owner"].keys():
            raise ValueError("incomplete witness set")
    save(data)
    from .evidence import stamp
    stamp(OUT / "coverage.json", "rtl-verify" if args.integrated else "rtl-coverage-verify", vars(args))


if __name__ == "__main__":
    main()
