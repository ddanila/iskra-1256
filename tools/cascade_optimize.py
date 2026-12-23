"""Benchmark stock П7 editions and check the settlement shortcut on device 5."""

import json
import re
import sys

from . import cascade, cascade_geometry as geometry

ROOT = cascade.OUT / "optimization"
VARIANTS = ("reference", "compact", "fast", "optimized")


def intermediate(changes):
    # Statement numbers belong to the hash-pinned 1.0 listing. Only the two
    # intermediate experiments need edits here. The release stands alone.
    lines = []
    for n, line in enumerate(geometry.REFERENCE["lines"], 1):
        if "panel" in changes:
            line = line.replace("HEX(090909090909090909)", "STR(СА17,2,9)")
        if "initial" in changes and n == 30:
            line = "#ПЕРЕХ П06"
        if "floor" in changes and n in (198, 207, 208):
            continue
        if "settlement" in changes:
            if n == 124:
                lines.append("#И15=0ПЕРЕХ М00")
            if n == 226:
                lines.append("#0=>И15")
            if n in (226, 229, 233):
                line = "#ПЕРЕХ П12"
            if n == 235:
                lines.extend(
                    [
                        "#П12",
                        "#ПЕРЕХ П06",
                        "#САИ01=СА31ПЕРЕХ М01",
                        "#ПЕРЕХ М02",
                        "#М01",
                        "#1=>И15",
                        "#М02",
                    ]
                )
        lines.append(line)
    if "labels" in changes:
        lines = [re.sub("П0([1-9])", r"П\1", line) for line in lines]
    return dict(
        geometry.REFERENCE,
        lines=lines,
        contacts=cascade.contacts(lines),
        edition="experimental",
    )


COMPACT = {"panel", "initial", "floor", "labels"}


def workload(name):
    if name == "reference":
        return geometry.REFERENCE
    if name == "optimized":
        return RELEASE
    return intermediate(COMPACT if name == "compact" else COMPACT | {"settlement"})


RELEASE = cascade.GAME


def drop(piece=1, rows=(), *, duration=1100, marker=False, again=False):
    keys = cascade.fixture(rows, piece=piece)
    if marker:
        # Count entries to П8 in a separate run. Character 02 leaves the CRT
        # unchanged and is distinct from the normal line-clear bell.
        code = cascade.contacts(["#П8"])
        at = next(
            i + len(code) for i in range(len(keys)) if keys[i : i + len(code)] == code
        )
        keys[at:at] = cascade.contacts(["#ПЕЧАТЬ(HEX(02),,)"])
    moves = [(100, 0)]
    if again:
        moves.append((2500, 0))
    trace = cascade.play(moves, duration, keys, profile=True)
    polls = [int(s.split()[1]) for s in trace if s.startswith("P ")]
    gap = max(b - a for a, b in zip(polls, polls[1:]))
    assert polls[-1] > moves[-1][0] * 10000 + gap
    scans = sum(s.split()[3] == "2" for s in trace if s.startswith("D "))
    return gap / 10000, scans, trace[-1]


def scenarios(shortcut):
    gaps, frames = {}, {}
    cases = [(f"piece-{i}", i, (), False) for i in range(1, 9)]
    cases.extend(
        [
            ("obstacle", 1, [".....x...."], False),
            ("single", 1, ["xxxxx.xxxx"], True),
            ("double", 1, ["xxxxx.xxxx", "xxxx..xxxx"], True),
            ("chain", 1, cascade.CHAIN, True),
            ("domino", 7, ["xxxx..xxxx"], True),
            ("vertical", 6, ["xxxx.xxxxx"] * 3, True),
        ]
    )
    for label, piece, rows, clear in cases:
        duration = 3500 if clear else 1100
        gap, _, frame = drop(piece, rows, duration=duration)
        gaps[label] = gap
        # Compare cells just after the next spawn, before gravity can change them.
        _, _, frames[label] = drop(piece, rows, duration=int(gap + 250))
        if shortcut:
            _, scans, _ = drop(piece, rows, duration=duration, marker=True)
            assert scans == int(clear), (label, scans)
        if clear:
            assert (
                int(cascade.screen([frame])[1][37:45])
                == {
                    "single": 100,
                    "double": 200,
                    "chain": 300,
                    "domino": 100,
                    "vertical": 300,
                }[label]
            )
    if shortcut:
        # The second drop lands on an empty board after the double clear.
        assert (
            drop(
                rows=["xxxxx.xxxx", "xxxx..xxxx"],
                duration=3600,
                marker=True,
                again=True,
            )[1]
            == 1
        )
    return gaps, frames


def failures(m):
    gates = {
        "contacts": m["contacts"] < 4000,
        "loaded": m["freeBytes"]["loaded"] >= 1175,
        "afterExit": m["freeBytes"]["afterExit"] >= 900,
        "drop": m["dropMs"]["piece-1"] < 450,
        "poll": m["maxPollMs"] <= 100,
        "steering": m["p95Ms"] <= 131.60,
        "startup": m["startupMs"] <= 1100,
    }
    return [k for k, ok in gates.items() if not ok]


def main(target):
    shapes = geometry.orientations()
    assert all(0 <= a[1] <= b[1] for _, a, b in shapes)
    if target == "cascade-optimize-test":
        geometry.probe(RELEASE, shapes)
        assert drop(marker=True)[1] == 0
        assert drop(rows=cascade.CHAIN, duration=3500, marker=True)[1] == 1
        return
    if target == "cascade-optimize-verify":
        report = json.loads((ROOT / "comparison.json").read_text())
        selected = report["selected"]
        with geometry.experiment(selected, root=ROOT, factory=workload):
            cascade.main("cascade-verify")
        return
    for change in sorted(COMPACT | {"settlement"}):
        with geometry.experiment(
            change, root=ROOT, factory=lambda n: intermediate({n})
        ) as (game, _):
            geometry.probe(game, shapes)
            cascade.tests()
    report = {}
    for name in VARIANTS:
        with geometry.experiment(name, root=ROOT, factory=workload) as (game, output):
            print(name, flush=True)
            geometry.probe(game, shapes)
            metrics, frames = geometry.compare(game, output)
            metrics["dropMs"], drops = scenarios(name in ("fast", "optimized"))
            if name == "reference":
                control = frames, drops
            else:
                assert frames == control[0], name
                assert drops == control[1], name
            metrics["failed"] = failures(metrics)
            report[name] = metrics
            print(
                name,
                metrics["contacts"],
                metrics["dropMs"]["piece-1"],
                metrics["failed"],
                flush=True,
            )

    def rank(name):
        m = report[name]
        return m["contacts"], m["dropMs"]["piece-1"], -m["freeBytes"]["afterExit"]

    report["selected"] = min(
        (n for n in VARIANTS if not report[n]["failed"]), key=rank, default="reference"
    )
    (ROOT / "comparison.json").write_text(json.dumps(report, indent=2) + "\n")
    print("Selected", report["selected"])


if __name__ == "__main__":
    main(sys.argv[1])
