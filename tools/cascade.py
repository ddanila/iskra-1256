"""Cold-load Cascade through keyboard contacts. Inspect only device output and timing."""

import json
from math import ceil
import re
import subprocess
import sys
from pathlib import Path
from statistics import median

from . import realtime
from .console import command, display, encode, screen_text

OUT = Path("build/cascade")
GAME = json.loads(Path("build/workloads.json").read_text())["cascade"]


def contacts(lines):
    return b"".join(map(encode, lines)).decode().split()


def bracketed(lines):
    return "#HEX(5B5D)=>STR(САИ01,И00,2)" in lines


def mark(lines):
    """Tell settled cells from falling ones on the CRT. Only the ink changes.

    Edition 1.3 draws both as []. Earlier listings already settle as ##."""
    full = "3C21{}213E"
    return [
        line.replace(full.format("5B5D" * 10), full.format("23" * 20)).replace(
            "HEX(5B5D)", "HEX(2323)"
        )
        for line in lines
    ]


def sides(lines):
    empty = next(line for line in lines if line.endswith("=>СА32")).split('"')[1]
    return empty[:2], empty[-2:]


def fixture(rows=(), *, piece=1, cleared=0, spare=0, visible=False):
    """Make a test listing. Rows start at the floor, x is occupied."""
    return contacts(
        fixture_lines(mark(GAME["lines"]), rows, piece, cleared, spare, visible)
    )


def fixture_lines(source, rows, piece, cleared, spare=0, visible=True):
    lines = source.copy()
    for before, after in [
        ("#1=>А04", f"#{piece}=>А04"),
        ("#0=>А02", f"#{cleared}=>А02"),
        ("#СЕЛЕКТ(1,24,33)", f"#СЕЛЕКТ(1,24,{33 + spare})"),
    ]:
        lines[lines.index(before)] = after
    start = lines.index("#3=>А00")
    left, right = sides(lines)
    settled = "[]" if bracketed(lines) else "##"
    for j, row in enumerate(rows):
        assert len(row) == 10 and set(row) <= {"x", "."}
        if "x" not in row:
            continue
        cells = left + row.replace(".", "  ").replace("x", settled) + right
        lines.insert(start, f"#HEX({cells.encode().hex().upper()})=>СА{16 - j:02}")
    if visible:
        # Floor-only survivors may never be redrawn by the game.
        start = lines.index("#3=>А00")
        for j, row in enumerate(rows):
            if "x" in row:
                lines[start:start] = [f"#{16 - j}=>И01", "#ПЕРЕХ П6"]
    return lines


def play(events, end, keys=None, *, profile=False, step=50000):
    lines = realtime.run(
        events, end, step, contacts=keys or GAME["contacts"], profile=profile
    )
    assert int(lines[0].split()[2]) == 0x1F3B, lines[0]  # first F08 wait
    assert all(r.endswith(" 1") for r in lines if r.startswith("K ")), events
    assert realtime.snapshot(lines)["ticks"] >= end * 10000
    return lines


def screen(lines):
    text = screen_text(bytes.fromhex(lines[-1]))
    rows = [text[i : i + 64] for i in range(0, 1024, 64)]
    assert {(r[:2], r[22:24]) for r in rows} in ({("<!", "!>")}, {("[]", "[]")}), rows
    return rows


def board(lines):
    grid = []
    for row in screen(lines):
        pairs = [row[x : x + 2] for x in range(2, 22, 2)]
        ink = "[]" if row.startswith("<!") else "XX"
        assert set(pairs) <= {"  ", ink, "##"}, row
        grid.append("".join("X" if p == ink else p[0] for p in pairs))
    return grid


def demo():
    assert GAME["ramKiB"] == realtime.ram == 4
    events, end = GAME["events"], GAME["durationMs"]
    lines = play(events, end)
    assert lines == play(events, end, step=7311)
    profiled = play(events, end, profile=True)
    assert profiled[-3].startswith("R ")
    assert [r for r in profiled if not r.startswith(("P ", "R "))] == lines
    grid = [row.replace("#", "X") for row in board(lines)]
    assert grid[1] == "    XX    " and grid[-2:] == ["   X XX   ", "  XX  X   "]
    assert screen(lines)[5][32:36].replace("[]", "XX") == "XXXX"
    (OUT / "game.json").write_text(json.dumps(realtime.snapshot(lines)) + "\n")
    (OUT / "reconstructed.txt").write_text("\n".join(profiled[-3].split()[1:]) + "\n")
    print("\n".join(row.rstrip() for row in screen(lines)))
    return lines


CHAIN = ["xxxxx.xxxx", "xxx...xxxx", "...x......"]


def tests():
    for key, x in [(4, 0), (6, 8)]:
        events = [(80 + i * 130, key) for i in range(5)]
        if key == 4:
            events.append((740, 5))  # rotation across the left border
        grid = board(play(events, 1100))
        assert any(row.find("XX") == x for row in grid)
        assert "".join(grid).count("X") == 3

    for shape, height in [(1, 2), (5, 3), (7, 2)]:
        grid = board(play([(100, 5), (300, 0)], 1300, fixture(piece=shape)))
        assert [r.count("#") for r in grid[-height:]] == (
            [1, 2] if shape == 1 else [1] * height
        )
    # A rotated corner cannot cover a fixed cell at row 2, column 4.
    blocked = fixture([".........."] * 14 + ["...x......"])
    assert board(play([(100, 5), (300, 0)], 1200, blocked))[-1][5] == "#"
    for rows, points in [
        (["xxxxx.xxxx"], 100),
        (["xxxxx.xxxx", "xxxx..xxxx"], 200),
        (CHAIN, 300),
    ]:
        result = play([(100, 0)], 2500, fixture(rows, cleared=9, spare=5))
        assert int(screen(result)[1][37:45]) == points
        assert int(screen(result)[2][40:45]) == 2
        grid = board(result)
        assert "".join(grid).count("#") == (2 if points == 100 else 0)
        if points == 100:
            assert grid[-1][4:6] == "##"

    drops = [(i * 1000 + 100, 0) for i in range(17)]
    assert "ПУCK" in screen(play(drops, 17500))[-1]
    restarted = play([*drops, (17600, 81)], 18400)
    assert board(restarted) == board(play([], 100))
    assert "ПУCK" not in screen(restarted)[-1]
    assert bytes.fromhex(play([(100, 78)], 500)[-1]).count(b":") == 1
    print("Walls, rotation, settlement, cascades, restart and exit passed.")


def memory():
    def free(lines):
        raw = subprocess.check_output(command(), input=b"".join(map(encode, lines)))
        text = display(raw)
        assert "OШИБKA" not in text
        return int(re.findall(r"ПAMЯTЬ=(\d+)", text)[-1])

    source = GAME["lines"]
    before = free([*source[:-1], "ЛИСТ"])
    after = free([*source, "@4e", *(["ЛИСТ"] * (len(source) // 15 + 3))])
    assert after >= 100
    return {"loaded": before, "afterExit": after}


def bench(*, enforce=True):
    events = [
        (100, 6),
        (300, 4),
        (500, 5),
        (1050, 5),
        (2000, 5),
        (3000, 6),
        (4000, 5),
        (7000, 4),
        (9500, 6),
        (10100, 5),
    ]
    lines = play(events, 11600, profile=True)
    # The last character of a falling cell is ] in 1.3 and X before it.
    ink = "93" if sides(GAME["lines"])[0] == "<!" else "88"
    polls = [int(r.split()[1]) / 10000 for r in lines if r.startswith("P ")]
    gap = max(b - a for a, b in zip(polls, polls[1:]))
    if enforce:
        assert gap <= 100, gap
    times = []
    # Sweep through a gravity period near the top, middle and floor.
    for offset in [
        start + dt for start in (0, 5500, 10200) for dt in range(0, 800, 40)
    ]:
        trace = play([(offset, 6)], offset + 300, profile=True)
        # Rightmost pair at columns 14 and 15 is absent before steering.
        tick = next(
            int(r.split()[1])
            for r in trace
            if r.startswith("D ") and r.split()[3:5] == [ink, "16"]
        )
        times.append(tick / 10000 - offset)
    p95 = sorted(times)[ceil(0.95 * len(times)) - 1]
    if enforce:
        assert p95 <= 150 and max(times) <= 250, times
    gravity = []
    for cleared, target in zip(
        [0, 9, 19, 29, 39], [800, 650, 500, 375, 250], strict=True
    ):
        trace = play([(100, 0)], 4500, fixture(["xxxxx.xxxx"], cleared=cleared))
        ticks = [
            int(r.split()[1]) / 10000
            for r in trace
            if r.startswith("D ") and r.split()[3:5] == [ink, "12"]
        ]
        period = median(b - a for a, b in zip(ticks, ticks[1:]))
        assert abs(period - target) <= 0.2 * target, period
        gravity.append(round(period, 2))
    result = dict(
        freeBytes=memory(),
        maxPollMs=round(gap, 2),
        gravityMs=gravity,
        p95Ms=round(p95, 2),
        latenciesMs=[round(t, 2) for t in times],
    )
    print({k: v for k, v in result.items() if k != "latenciesMs"}, flush=True)
    (OUT / "timing.json").write_text(json.dumps(result, indent=2) + "\n")
    assert "ПУCK" in screen(play([], 600000))[-1]
    print("Ten modeled minutes without input reached the restart prompt.")
    return result


def main(target):
    OUT.mkdir(exist_ok=True, parents=True)
    lines = demo()
    if target == "cascade-test":
        tests()
    elif target == "cascade-bench":
        bench()
    elif target == "cascade-verify":
        realtime.circuit(lines, GAME["contacts"], OUT / "game")
        keys = fixture(CHAIN)
        chain = play([(100, 0)], 2500, keys, profile=True)
        (OUT / "chain-reconstructed.txt").write_text(
            "\n".join(chain[-3].split()[1:]) + "\n"
        )
        assert int(screen(chain)[1][37:45]) == 300
        realtime.circuit(chain, keys, OUT / "chain")
        print("Circuit replay matched the release game and two-stage clear.")


if __name__ == "__main__":
    main(sys.argv[1])
