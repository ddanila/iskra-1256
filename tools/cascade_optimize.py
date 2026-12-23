"""Benchmark stock П7 editions and check the settlement shortcut on device 5."""

import json
import re
import sys
from pathlib import Path

from . import cascade, cascade_geometry as geometry

ROOT = cascade.OUT / "optimization"
HISTORICAL = ("reference", "compact", "fast", "optimized")
VARIANTS = ("optimized", "preview", "merge", "floor", "release")
EDITIONS = json.loads(Path("build/workloads.json").read_text())
BASE = EDITIONS["cascade-1.1"]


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
    if name in ("compact", "fast"):
        return intermediate(COMPACT if name == "compact" else COMPACT | {"settlement"})
    if name == "optimized":
        return BASE
    if name == "release":
        return RELEASE
    return candidate({name})


def candidate(changes):
    # Statement numbers refer to the hash-pinned 1.1 listing. Keep П6 close
    # to the merged main loop to limit steering latency on the interpreter.
    lines = []
    for n, line in enumerate(BASE["lines"], 1):
        if "merge" in changes:
            if n in (19, 53, 122, 210, 214, 229, 230):
                continue
            if n == 131:
                lines.extend(BASE["lines"][228:230])
            if 195 <= n <= 208:
                line = line.replace("М01", "М03").replace("М02", "М04")
        if "preview" in changes:
            if n in (297, 298):
                continue
            if n == 300:
                line = line.replace(
                    "STR(САИ03",
                    '"      ",HEX(0A08080808),"  ",STR(СА00,1,6),СА17,STR(СА17,2,9),STR(САИ03',
                )
        if "floor" in changes and n == 262:
            line = line.replace("=17", ">15")
        lines.append(line)
    return dict(
        BASE, lines=lines, contacts=cascade.contacts(lines), edition="experimental"
    )


RELEASE = EDITIONS["cascade-1.2"]
BRACKETS = EDITIONS["cascade-1.3"]


def redraw(lines):
    """Edition 1.3 is 1.2 with different characters in the same places."""
    result = []
    for line in lines:
        if re.search("=>СА2[2-9]$", line):
            line = line.replace("5858", "5B5D")
        line = line.replace("5B5D" + "23" * 20 + "5B5D", "3C21" + "5B5D" * 10 + "213E")
        line = line.replace("HEX(2323)", "HEX(5B5D)")
        line = line.replace(f'"[]{" " * 20}[]"', f'"<!{" " * 20}!>"')
        result.append(line)
    return result


def drop(piece=1, rows=(), *, duration=1100, marker=False, again=False, visible=False):
    keys = cascade.fixture(rows, piece=piece, visible=visible)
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


def floor_cases():
    # A horizontal bar clears row 15 over one survivor. A second
    # survivor in row 14 must fall if present.
    for name, extra, expected in [
        ("floor", [], "    #     "),
        ("above", ["x........."], "#   #     "),
    ]:
        rows = ["....x.....", "xxxx...xxx", *extra]
        gap = drop(5, rows, duration=2500, visible=True)[0]
        frame = drop(5, rows, duration=int(gap + 250), visible=True)[2]
        grid = cascade.board([frame])
        assert grid[-1] == expected and "#" not in "".join(grid[:-1]), grid
        assert int(cascade.screen([frame])[1][37:45]) == 100
        yield name, gap, frame


def previews():
    # Choose seeds by the two successive RNG outputs. Exercise real drops
    # so stale ink from the old preview is visible in the second frame.
    patterns = [["XXXX  ", "  XX  "], ["XXXXXX", "      "], ["XXXX  ", "      "]]
    seen = set()
    for seed in range(97):
        a = (seed * 5 + 1) % 97
        b = (a * 5 + 1) % 97
        pair = tuple(0 if x < 32 else 1 if x < 65 else 2 for x in (a, b))
        if pair in seen:
            continue
        seen.add(pair)
        lines = cascade.GAME["lines"].copy()
        lines[lines.index("#3=>А00")] = f"#{seed}=>А00"
        keys = cascade.contacts(lines)
        for shape, events, end in [(pair[0], [], 80), (pair[1], [(100, 0)], 800)]:
            screen = cascade.screen(cascade.play(events, end, keys))
            assert [r[32:38].replace("[]", "XX") for r in screen[5:7]] == patterns[shape], (
                seed,
                pair,
                screen,
            )
    assert len(seen) == 9


def scenarios(shortcut, *, historical=False):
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
    if not historical:
        for name, gap, frame in floor_cases():
            gaps[name], frames[name] = gap, frame
    return gaps, frames


def failures(m, historical):
    gates = {
        "contacts": m["contacts"] < 4000,
        "loaded": m["freeBytes"]["loaded"] >= 1175,
        "afterExit": m["freeBytes"]["afterExit"] >= 900,
        "drop": m["dropMs"]["piece-1"] < 450,
        "poll": m["maxPollMs"] <= 100,
        "steering": m["p95Ms"] <= 131.60,
        "startup": m["startupMs"] <= 1100,
    }
    if not historical:
        gates.update(
            contacts=m["contacts"] <= 3880,
            loaded=m["freeBytes"]["loaded"] >= 1245,
            afterExit=m["freeBytes"]["afterExit"] >= 965,
            drop=m["dropMs"]["piece-1"] <= 405,
            floor=m["dropMs"]["floor"] <= 650,
            startup=m["startupMs"] <= 950,
        )
    return [k for k, ok in gates.items() if not ok]


def release_tests(shapes):
    """Cover the last edition with three small pieces."""
    geometry.probe(cascade.GAME, shapes)
    previews()
    assert {name: gap for name, gap, _ in floor_cases()}["floor"] <= 650
    # The fourth step is blocked. П1 must validate the restored position
    # and leave И15 clear, just as on entry from a hard drop.
    keys = cascade.fixture([".........."] * 10 + [".....x...."], visible=True)
    steps = [(100 + i * 200, 2) for i in range(4)]
    landed = cascade.board(cascade.play(steps, 1250, keys))
    assert landed[3:6] == ["    ##    ", "     #    ", "     #    "]
    assert landed == cascade.board(cascade.play([(100, 0)], 800, keys))
    assert drop(marker=True)[1] == 0
    assert drop(rows=cascade.CHAIN, duration=3500, marker=True)[1] == 1


def main(target):
    historical = target == "cascade-optimize-1.1"
    variants = HISTORICAL if historical else VARIANTS
    root = ROOT / "1.1" if historical else ROOT
    assert candidate({"merge", "preview", "floor"})["lines"] == RELEASE["lines"]
    assert redraw(RELEASE["lines"]) == BRACKETS["lines"]
    shapes = geometry.orientations()
    assert all(0 <= a[1] <= b[1] for _, a, b in shapes)
    if target == "cascade-optimize-test":
        with geometry.experiment("1.3", root=ROOT, factory=lambda _: BRACKETS):
            release_tests(shapes)
        return
    if target == "cascade-optimize-verify":
        report = json.loads((root / "comparison.json").read_text())
        selected = report["selected"]
        with geometry.experiment(selected, root=root, factory=workload):
            cascade.main("cascade-verify")
        return
    for change in sorted(COMPACT | {"settlement"}) if historical else []:
        with geometry.experiment(
            change, root=root, factory=lambda n: intermediate({n})
        ) as (game, _):
            geometry.probe(game, shapes)
            cascade.tests()
    report = {}
    for name in variants:
        with geometry.experiment(name, root=root, factory=workload) as (game, output):
            print(name, flush=True)
            geometry.probe(game, shapes)
            metrics, frames = geometry.compare(game, output)
            metrics["dropMs"], drops = scenarios(
                name not in ("reference", "compact"), historical=historical
            )
            if name == variants[0]:
                control = frames, drops
            else:
                assert frames == control[0], name
                assert drops == control[1], name
            metrics["failed"] = failures(metrics, historical)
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
        (n for n in variants if not report[n]["failed"]), key=rank, default=None
    )
    (root / "comparison.json").write_text(json.dumps(report, indent=2) + "\n")
    print("Selected", report["selected"])
    assert report["selected"] == variants[-1], report["selected"]


if __name__ == "__main__":
    main(sys.argv[1])
