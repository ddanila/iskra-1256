"""Cold-load Cascade through keyboard contacts. Inspect only device output and timing."""

import json
from math import ceil
import re
import subprocess
import sys
from pathlib import Path
from statistics import median

from . import cascade_pieces, realtime
from .console import command, display, encode, screen_text
from .credits import SCREEN

OUT = Path("build/cascade")
GAME = json.loads(Path("build/workloads.json").read_text())["cascade"]


def contacts(lines):
    return b"".join(map(encode, lines)).decode().split()


def tetrominoes(lines):
    """Edition 2 plays the seven four-cell pieces. Earlier ones use up to three."""
    return "#1=>А04" not in lines


def bracketed(lines):
    return any("5B5D" * 10 in line for line in lines)


def mark(lines):
    """Tell settled cells from falling ones on the CRT. Only the ink changes.

    Editions from 1.3 draw both as []. Earlier listings already settle as ##."""
    if tetrominoes(lines):
        # Pieces and the full row share a string. Draw from a spare one instead.
        lines = [
            line.replace("STR(СА17,3,", "STR(СА31,1,")
            if line.startswith("#ПЕЧАТЬ")
            else line.replace("(1,24,31)", "(1,24,32)")
            for line in lines
        ]
        lines.insert(lines.index("#М00"), f"#HEX({'5B5D' * 4})=>СА31")
    full = "3C21{}213E"
    return [
        line.replace(full.format("5B5D" * 10), full.format("23" * 20)).replace(
            "HEX(5B5D)", "HEX(2323)"
        )
        for line in lines
    ]


def sides(lines):
    empty = next(line for line in lines if " " * 20 in line).split('"')[1]
    return empty[:2], empty[-2:]


def fixture(rows=(), *, piece=None, cleared=0, spare=0, visible=False):
    """Make a test listing. Rows start at the floor, x is occupied."""
    return contacts(
        fixture_lines(mark(GAME["lines"]), rows, piece, cleared, spare, visible)
    )


def fixture_lines(source, rows, piece, cleared, spare=0, visible=True):
    lines = source.copy()
    for before, after in [
        ("#0=>А02", f"#{cleared}=>А02"),
    ]:
        lines[lines.index(before)] = after
    if piece:
        # The first match is the opening piece. Later ones belong to the draw.
        i = next(
            i for i, line in enumerate(lines) if re.fullmatch("#[0-9]+=>А04", line)
        )
        lines[i] = f"#{piece}=>А04"
    if piece == cascade_pieces.UPRIGHT and "#П19" in lines:
        # The game never starts a bar upright, so П14 draws three rows at most.
        i = lines.index("#П14") + 2
        lines[i:i] = [
            f"#А06<{piece}ПЕРЕХ М00",
            "#ПЕЧАТЬ(STR(СА20,5,8),STR(СА19,13,2),,)",
            "#М00",
        ]
        # Make room by leaving out the key hints, which no check reads.
        start = lines.index("#8=>И01")
        del lines[start : lines.index("#14=>И01")]
    if rows:
        # The settled rows need the memory of the credit, which no check reads.
        lines = [line for line in lines if SCREEN not in line]
    allocate(lines, spare)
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


def allocate(lines, spare):
    """Reserve more 24-byte strings in place."""
    (i,) = [i for i, line in enumerate(lines) if line.startswith("#СЕЛЕКТ(1,24,")]
    size = int(lines[i].split(",")[2][:-1])
    lines[i] = f"#СЕЛЕКТ(1,24,{size + spare})"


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
    if tetrominoes(GAME["lines"]):
        assert grid[1] == "    XXXX  "
        assert grid[-3:] == ["   X      ", "  XX XXX  ", "   X   X  "]
    else:
        assert grid[1] == "    XX    " and grid[-2:] == ["   X XX   ", "  XX  X   "]
        assert screen(lines)[5][32:36].replace("[]", "XX") == "XXXX"
    (OUT / "game.json").write_text(json.dumps(realtime.snapshot(lines)) + "\n")
    (OUT / "reconstructed.txt").write_text("\n".join(profiled[-3].split()[1:]) + "\n")
    print("\n".join(row.rstrip() for row in screen(lines)))
    return lines


CHAIN = ["xxxxx.xxxx", "xxx...xxxx", "...x......"]
# The T covers one cell more, so the falling block starts over a wider gap.
CHAIN_T = ["xxxxx.xxxx", "xxx....xxx", "...x......"]


def chain():
    return CHAIN_T if tetrominoes(GAME["lines"]) else CHAIN


def finish():
    drops = [(i * 1000 + 100, 0) for i in range(17)]
    assert "ПУCK" in screen(play(drops, 17500))[-1]
    restarted = play([*drops, (17600, 81)], 18800)
    assert board(restarted) == board(play([], 100))
    assert "ПУCK" not in screen(restarted)[-1]
    assert bytes.fromhex(play([(100, 78)], 500)[-1]).count(b":") == 1
    print("Walls, rotation, settlement, cascades, restart and exit passed.")


def tetromino_tests():
    """Keep the timed checks here. cascade_differential compares the rules."""
    for key, x in [(4, 0), (6, 7)]:
        grid = board(play([(80 + i * 130, key) for i in range(5)], 780))
        assert any(row.find("XXX") == x for row in grid), grid
    # The upright bar has four rows. Drop it to the floor.
    grid = board(play([(100, 0)], 1300, fixture(piece=cascade_pieces.UPRIGHT)))
    assert [r.count("#") for r in grid[-5:]] == [0, 1, 1, 1, 1]
    for rows, points, left in [
        (["xxxxx.xxxx"], 100, 3),
        (["xxxxx.xxxx", "xxxx...xxx"], 200, 0),
        (CHAIN_T, 300, 0),
    ]:
        result = play([(100, 0)], 3000, fixture(rows, cleared=9))
        assert int(screen(result)[1][37:45]) == points
        assert int(screen(result)[2][40:45]) == 2
        assert "".join(board(result)).count("#") == left
    finish()


def tests():
    if tetrominoes(GAME["lines"]):
        return tetromino_tests()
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

    finish()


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


def turns():
    """Longest pause between polls for each piece turning and stepping aside."""
    keys = [2, 5, 5, 5, 5, 4, 6, 6, 2, 5, 4, 5]
    events = [(400 + 330 * i, key) for i, key in enumerate(keys)]
    spawn, _ = cascade_pieces.listing()
    result = {}
    for name, piece in zip("TJLSZIO", spawn, strict=True):
        trace = play(events, 4400, fixture(piece=piece), profile=True)
        polls = [int(r.split()[1]) / 10000 for r in trace if r.startswith("P ")]
        contacts = [int(r.split()[1]) / 10000 for r in trace if r.startswith("K ")]
        gaps = {"turn": 0, "move": 0}
        for key, tick in zip(keys, contacts, strict=True):
            i = next(i for i, poll in enumerate(polls) if poll > tick)
            # Collecting the contact ends one pause. Its work fills the next.
            pause = max(b - a for a, b in zip(polls[i - 1 : i + 2], polls[i : i + 3]))
            if key != 2:
                kind = "turn" if key == 5 else "move"
                gaps[kind] = max(gaps[kind], round(pause, 2))
        result[name] = gaps
    return result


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
    seven = tetrominoes(GAME["lines"])
    polls = [int(r.split()[1]) / 10000 for r in lines if r.startswith("P ")]
    gap = max(b - a for a, b in zip(polls, polls[1:]))
    if enforce:
        assert gap <= (110 if seven else 100), gap
    times = []
    # Sweep through a gravity period near the top, middle and floor.
    for offset in [
        start + dt for start in (0, 5500, 10200) for dt in range(0, 800, 40)
    ]:
        trace = play([(offset, 6)], offset + 300, profile=True)
        # The new rightmost pair is absent before steering.
        tick = next(
            int(r.split()[1])
            for r in trace
            if r.startswith("D ") and r.split()[3:5] == [ink, "18" if seven else "16"]
        )
        times.append(tick / 10000 - offset)
    p95 = sorted(times)[ceil(0.95 * len(times)) - 1]
    if enforce:
        assert p95 <= 150 and max(times) <= 250, times
    gravity = []
    for cleared, target in zip(
        [0, 9, 19, 29, 39], [800, 650, 500, 375, 250], strict=True
    ):
        trace = play([(100, 0)], 5000, fixture(["xxxxx.xxxx"], cleared=cleared))
        ticks = [
            int(r.split()[1]) / 10000
            for r in trace
            if r.startswith("D ") and r.split()[3:5] == [ink, "12"]
        ]
        period = median(b - a for a, b in zip(ticks, ticks[1:]))
        assert abs(period - target) <= 0.2 * target, period
        gravity.append(round(period, 2))
    steering = turns() if seven else {}
    if enforce:
        assert all(max(g.values()) <= 110 for g in steering.values()), steering
    result = dict(
        freeBytes=memory(),
        maxPollMs=round(gap, 2),
        steeringPollMs=steering,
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
        keys = fixture(chain())
        trace = play([(100, 0)], 3000, keys, profile=True)
        (OUT / "chain-reconstructed.txt").write_text(
            "\n".join(trace[-3].split()[1:]) + "\n"
        )
        assert int(screen(trace)[1][37:45]) == 300
        realtime.circuit(trace, keys, OUT / "chain")
        print("Circuit replay matched the release game and two-stage clear.")


if __name__ == "__main__":
    main(sys.argv[1])
