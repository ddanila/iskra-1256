"""Compare complete 4 KiB П7 programs, with the published listing as control."""

from contextlib import contextmanager
import json
import os
from pathlib import Path
import subprocess
import sys

from . import cascade, distribution, physical, realtime
from .console import command
from .credits import listing

ROOT = cascade.OUT / "geometry"
SOURCE = Path("software/cascade-geometry")
REFERENCE = json.loads(Path("build/workloads.json").read_text())["cascade-1.0"]
VARIANTS = ("reference", "packed", "procedural")


def orientations():
    # Order by screen row, then column. The top left occupied cell anchors
    # a turn. In the second corner state the next row extends to its left.
    result = []
    for tail, period in [((1, 1), 4), ((2, 0), 2), ((1, 0), 2)]:
        seed = ((0, 0), (1, 0), tail)
        points = seed
        for _ in range(period):
            assert points not in result
            result.append(points)
            turned = sorted({(-y, x) for x, y in points}, key=lambda p: (p[1], p[0]))
            left, top = turned[0]
            points = tuple((x - left, y - top) for x, y in turned)
            if len(points) == 2:
                points += (points[-1],)
        assert points == seed
    return result


def stream(points, ink):
    """Encode one sprite. ink holds the two characters of a cell."""
    x = y = 0
    data = bytearray()
    for col, row in dict.fromkeys(points):
        if row != y:
            assert row == y + 1
            data.append(10)
            data.extend(b"\x08" * (x - 2 * col))
        else:
            assert x == 2 * col
        data.extend(ink)
        x, y = 2 * col + 2, row
    assert len(data) <= 12
    return data.ljust(12, b"\0")


def boundaries():
    base = REFERENCE["lines"]
    first = base.index("#HEX(0203040106050807)=>СА30")
    start = base.index("#ПМ(И02)", base.index("#П01"))
    stop = base.index("#И04>16ПЕРЕХ М15", start)
    assert base[5].endswith("=>СА22") and base[first - 1].endswith("=>СА29")
    return first, start, stop


def workload(name):
    if name == "reference":
        return REFERENCE
    base = REFERENCE["lines"]
    first, start, stop = boundaries()
    lookup = [
        "#ПЕРЕХ П13",
        "#И00+И03-2=>И03",
        "#И01+И04=>И04",
        "#И00+И05=>И05",
        "#И01+И06=>И06",
    ]
    lines = base[:5] + ["#ПЕРЕХ П12"] + base[first:start] + lookup + base[stop:-1]
    for part in (name, "render"):
        lines.extend(listing(SOURCE / (part + ".txt")).splitlines())
    lines.append("СЧЕТ")
    return dict(REFERENCE, lines=lines, contacts=cascade.contacts(lines))


@contextmanager
def experiment(name, *, root=ROOT, factory=workload):
    # Reuse the release fixtures and benchmark without touching release exports.
    old = cascade.GAME, cascade.OUT
    output = root / name
    output.mkdir(parents=True, exist_ok=True)
    game = factory(name)
    (output / "workload.json").write_text(json.dumps(game, ensure_ascii=False) + "\n")
    (output / "cascade.txt").write_text("\n".join(game["lines"]) + "\n")
    try:
        cascade.GAME, cascade.OUT = game, output
        yield game, output
    finally:
        cascade.GAME, cascade.OUT = old


def probe(game, shapes):
    # Replace the main loop in a test copy. Exercise the unmodified setup
    # and П01 on the firmware and observe device 5 without inspecting RAM.
    lines = game["lines"]
    scan = """#ПЕЧАТЬ(СА22,СА23,СА24,СА25,СА26,СА27,СА28,СА29,STR(СА30,1,8),,)
#1=>И01
#ЦИКЛ(И01,1,16)
#СА32=>САИ01
#ЦИКЛ*
#1=>И02
#ЦИКЛ(И02,1,8)
#1=>И01
#ЦИКЛ(И01,1,16)
#3=>И00
#ЦИКЛ(И00,2,21)
#ПЕРЕХ П01
#ПЕЧАТЬ(И15,И03,И04,И05,И06,)
#ЦИКЛ*
#ЦИКЛ*
#ЦИКЛ*
#СТОП""".splitlines()
    fit = "#П01" if "#П01" in lines else "#П1"
    run = lines[: lines.index("#М00")] + scan + lines[lines.index(fit) :]
    env = {k: v for k, v in os.environ.items() if not k.startswith("ISKRA_")}
    env.update(ISKRA_LONG_RUN="1", ISKRA_RAM_KIB="4")
    raw = subprocess.check_output(
        command(), input=" ".join(cascade.contacts(run)).encode(), env=env
    )
    trace = raw.split(b":")[-2].split(b"\r\n", 1)[1]
    cell = b"[]" if cascade.sides(lines)[0] == "<!" else b"XX"
    sprites = b"".join(stream(s, ink) for s in shapes for ink in (cell, b"  "))
    expected = sprites + bytes([2, 3, 4, 1, 6, 5, 8, 7])
    assert trace.startswith(expected), "sprite, cursor or turn cycle mismatch"
    records = trace[len(expected) :].split(b"\n\r")
    assert len(records) == len(shapes) * 160 + 1
    legal = 0
    for i, record in enumerate(records[:-1]):
        shape, cell = divmod(i, 160)
        y, x = divmod(cell, 10)
        coords = [(x + dx, y + dy) for dx, dy in shapes[shape][1:]]
        invalid = any(not (0 <= col < 10 and 0 <= row < 16) for col, row in coords)
        legal += not invalid
        wanted = [
            int(invalid),
            *(v for col, row in coords for v in (3 + 2 * col, 1 + row)),
        ]
        assert list(map(int, record.split())) == wanted, (shape, x, y, record, wanted)
    return legal


def startup(game):
    # Start continuous timing one contact early. This includes compilation,
    # setup and first paint while excluding the time spent typing.
    *before, last = game["contacts"]
    assert last == "51"
    trace = realtime.run([(0, 81)], 5000, contacts=before, profile=True)
    assert trace[1].endswith(" 81 1")
    return next(int(r.split()[1]) / 10000 for r in trace if r.startswith("P "))


def history(game, output):
    # Advance at keyboard waits so a slower interpreter sees the same moves.
    # Turn a full cycle, try the wall, drop until game over and restart.
    moves = ["05"] * 4 + ["04"] * 5 + ["05", "06", "02"] + ["00"] * 17 + ["51", "4e"]
    prefix = physical.run(
        "geometry-" + output.name, " ".join(game["contacts"] + moves).encode()
    )
    waits = [
        row.split()
        for row in prefix.with_suffix(".trace").read_text().splitlines()
        if row.startswith("W ")
    ]
    assert waits[-1][2] == "183a"
    screens = [row[4] for row in waits if row[2] == "1f3b"]
    assert len(screens) == len(moves)
    assert screens[0] == screens[4] == screens[-1]
    assert screens[9] == screens[10]
    return screens


def gates(metrics, base):
    checks = {
        "typing": metrics["contacts"] <= 3829,
        "free": metrics["freeBytes"]["afterExit"] >= 100,
        "poll": metrics["maxPollMs"] <= 100,
        "p95": metrics["p95Ms"] <= 131.60,
        "worst": max(metrics["latenciesMs"]) <= 250,
        "startup": metrics["startupMs"] - base["startupMs"] <= 3000,
        "gravity": all(
            abs(t - b) <= 0.1 * b
            for t, b in zip(metrics["gravityMs"], base["gravityMs"], strict=True)
        ),
    }
    return [key for key, passed in checks.items() if not passed]


def compare(game, output):
    demo = cascade.demo()
    cascade.tests()
    timing = cascade.bench(enforce=False)
    kit = output / "kit"
    kit.mkdir(exist_ok=True)
    # The release writer expects fresh media for each recording.
    for suffix in ("tap", "flux"):
        (kit / ("cascade." + suffix)).unlink(missing_ok=True)
    data = json.loads(
        distribution.generate("cascade", game, kit, listing=output / "cascade.txt")
    )
    count = data["contacts"]
    assert count == len(game["contacts"]) - len(cascade.contacts(["СЧЕТ"]))
    metrics = dict(
        timing,
        contacts=count,
        startupMs=startup(game),
        shifted=data["shifted"],
    )
    return metrics, (
        demo[-1],
        data["verification"]["gameScreens"],
        history(game, output),
    )


def main(target):
    shapes = orientations()
    ROOT.mkdir(exist_ok=True, parents=True)
    (ROOT / "orientations.json").write_text(json.dumps(shapes) + "\n")
    report = {}
    for name in VARIANTS:
        with experiment(name) as (game, output):
            legal = probe(game, shapes)
            print(
                name,
                legal,
                "legal anchors, all orientations and commands matched",
                flush=True,
            )
            if target == "cascade-geometry":
                continue
            if target == "cascade-geometry-verify":
                if name != "reference":
                    cascade.main("cascade-verify")
                continue
            metrics, frames = compare(game, output)
            first, start, stop = boundaries()
            base = REFERENCE["lines"]
            common = base[:5] + base[first + 1 : start] + base[stop:-1]
            metrics["geometryContacts"] = metrics["contacts"] - len(
                cascade.contacts(common)
            )
            metrics["stretch"] = metrics["contacts"] <= 3616
            if name == "reference":
                control = frames
            else:
                assert frames == control, name
                metrics["failed"] = gates(metrics, report["reference"])
            report[name] = metrics
            print(
                name,
                metrics["contacts"],
                metrics["startupMs"],
                metrics.get("failed"),
                flush=True,
            )
    if report:
        eligible = [n for n in VARIANTS[1:] if not report[n]["failed"]]

        def rank(name):
            m = report[name]
            return (
                m["contacts"],
                -m["freeBytes"]["afterExit"],
                m["p95Ms"],
                m["startupMs"],
            )

        report["selected"] = min(eligible, key=rank, default="reference")
        (ROOT / "comparison.json").write_text(json.dumps(report, indent=2) + "\n")
        print("Selected", report["selected"])


if __name__ == "__main__":
    main(sys.argv[1])
