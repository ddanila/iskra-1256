"""Check Cascade using keyboard contacts and observable CRT cells only."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, replace
import hashlib
import json
from pathlib import Path
import random
import subprocess
import time

from . import cascade, realtime
from . import cascade_pieces as pieces
from . import cascade_reference as ref
from .console import screen_text

OUT = cascade.OUT / "verification"
RELEASE = cascade.GAME["lines"]
# The next piece shrinks from two rows to one, so a stale row would show.
PREVIEW = 3
# The second contact arrives while the first is being drawn. The automatic step
# falls due at that poll and must happen before the move.
DEFERRED = ((690, 6), (740, 6))
# A copy with ## for settled cells. The CRT then shows which cells are fixed.
SOURCE = cascade.mark(RELEASE)


SHAPES = tuple(cells for cells, _ in pieces.orientations())


@dataclass(frozen=True)
class Case:
    name: str
    actions: tuple = ()
    rows: tuple = ()
    piece: int = 1
    seed: int = 3
    cleared: int = 0
    random_seed: int | None = None
    # For continuous tests, actions are the expected logical moves, including gravity.
    events: tuple = ()
    end: int = 0

    def initial(self):
        board = frozenset(
            (x, 15 - j)
            for j, row in enumerate(self.rows)
            for x, v in enumerate(row)
            if v == "x"
        )
        return ref.spawn(board, SHAPES[self.piece - 1], self.seed, cleared=self.cleared)

    def listing(self, source):
        piece = pieces.code(self.piece - 1)
        lines = cascade.fixture_lines(source, self.rows, piece, self.cleared)
        lines[lines.index("#3=>А00")] = f"#{self.seed}=>А00"
        lines[lines.index("#1=>А03")] = f"#{1 + self.cleared // 10}=>А03"
        return lines


def generated(seed, limit):
    rng = random.Random(seed)
    rows = ()
    opening = []
    if seed % 4 == 1:
        rows = tuple(
            "".join("x" if rng.random() < 0.45 else "." for _ in range(10)).replace(
                "xxxxxxxxxx", "xxxxx.xxxx"
            )
            for _ in range(rng.randint(1, 4))
        )
    elif seed % 4 in (2, 3):
        # Translate the gap and approach it from the spawn column.
        dx = rng.randint(-3, 4)
        opening = [ref.LEFT if dx < 0 else ref.RIGHT] * abs(dx) + [ref.DROP]

        def shifted(row):
            return row[-dx:] + row[:-dx]

        rows = tuple(
            shifted(r) for r in (cascade.CHAIN_T if seed % 4 == 3 else ["xxxxx.xxxx"])
        )
    case = Case(f"game-{seed}", rows=rows, random_seed=seed)
    state = case.initial()
    actions = []
    steering = 0
    for _ in range(limit):
        if state.over:
            key = ref.STOP if rows else ref.START
        elif len(actions) < len(opening):
            key = opening[len(actions)]
        elif steering == 5:
            key = ref.DOWN
        else:
            key = rng.choice((4, 4, 5, 5, 6, 6, 2, 2, 0))
        actions.append(key)
        steering = steering + 1 if key in (4, 5, 6) else 0
        state = ref.step(state, key)
        if state.exited:
            break
    return replace(case, actions=tuple(actions))


def picture(state):
    if state.exited:
        return {"exit": True}
    # The panel aligns the left edge, not the first cell.
    left = min(x for x, _ in state.preview)
    return dict(
        board=[
            "".join(
                "X" if (x, y) in state.active else "#" if (x, y) in state.board else " "
                for x in range(10)
            )
            for y in range(16)
        ],
        preview=[
            "".join("XX" if (x + left, y) in state.preview else "  " for x in range(4))
            for y in range(2)
        ],
        score=state.score,
        level=state.level,
        over=state.over,
    )


def decode(pc, frame):
    raw = bytes.fromhex(frame)
    if len(raw) != 1024 or pc not in ("183a", "1f3b"):
        raise ValueError(f"invalid firmware wait {pc}")
    if pc == "183a":
        return {"exit": True}
    text = screen_text(raw)
    rows = [text[i : i + 64] for i in range(0, 1024, 64)]
    if not all(row.startswith("<!") and row[22:24] == "!>" for row in rows):
        raise ValueError("invalid playfield")

    def number(field):
        return int(field) if field.strip().isdigit() else field

    return dict(
        board=[
            "".join(
                {"[]": "X", "##": "#", "  ": " "}.get(pair, "?")
                for pair in (row[x : x + 2] for x in range(2, 22, 2))
            )
            for row in rows
        ],
        preview=[row[32:40].replace("[]", "XX") for row in rows[5:7]],
        score=number(rows[1][37:45]),
        level=number(rows[2][40:45]),
        over="KOHEЦ   ПУCK" in rows[-1],
    )


def snapshots(keys, actions):
    args = [4, len(keys), 1, 0, len(actions), *keys, *actions]
    res = subprocess.run(
        [realtime.root / "realtime", "--wait-frames"],
        input=realtime.rom + " ".join(map(str, args)).encode(),
        capture_output=True,
        check=True,
        timeout=60,
    )
    trace = res.stdout.decode().splitlines()
    if len(trace) != 1 + len(actions):
        raise ValueError("missing wait")
    return trace


def compare(case, source=SOURCE):
    keys = cascade.contacts(case.listing(source))
    state = case.initial()
    if case.end:
        trace = cascade.play(case.events, case.end, keys, profile=True)
        frames = [(len(case.actions), "1f3b", trace[-1])]
    else:
        trace = snapshots(keys, case.actions)
        frames = [(i, r.split()[2], r.split()[-1]) for i, r in enumerate(trace)]
    counts = Counter()
    pos = 0
    for i, pc, frame in frames:
        while pos < i:
            key = case.actions[pos]
            prev = state
            state = ref.step(state, key)
            pos += 1
            counts[f"key-{key}"] += 1
            if prev == state:
                counts["blocked-or-ignored"] += 1
            if state.cleared > prev.cleared:
                counts["rows-cleared"] += state.cleared - prev.cleared
            if state.over and not prev.over:
                counts["game-over"] += 1
        expected, actual = picture(state), decode(pc, frame)
        if cascade.bracketed(source) and "board" in expected:
            # The release draws settled and falling cells alike.
            expected["board"] = [r.replace("#", "X") for r in expected["board"]]
        counts["frames"] += 1
        if actual != expected:
            return counts, dict(
                index=i, expected=expected, observed=actual, screen=frame, trace=trace
            )
    return counts, None


def headroom():
    """Play into a two-stage clear with five more 24-byte strings allocated.

    Preset rows cost program memory, so this uses the release and moves alone."""
    case = Case("headroom", tuple(map(int, "5540556055544056660666660560544440")))
    lines = RELEASE.copy()
    cascade.allocate(lines, 5)
    state = case.initial()
    for key in case.actions:
        state = ref.step(state, key)
    assert state.cleared == 2 and state.score == 300
    ends = [
        snapshots(cascade.contacts(source), case.actions)[-1].split()
        for source in (lines, RELEASE)
    ]
    assert ends[0][-1] == ends[1][-1]
    assert decode(ends[0][2], ends[0][-1])["score"] == 300


def regressions():
    """Orientations count from 1: T 1-4, J 5-8, L 9-12, S 13, Z 15, I 17, O 19."""
    yield Case("middle", (0,), (".....x....",))
    yield Case("deferred", (6, 2, 6), events=DEFERRED, end=1170)
    yield Case("before-gravity", end=700)
    yield Case("after-gravity", (2,), end=950)
    yield Case("ignored", (1, 3, 7, 9, 81, 78))
    for i in (1, 5, 9, 13, 15, 17, 19):
        yield Case(f"turn-{i}", (2, 5, 5, 5, 5), piece=i)
        yield Case(f"left-{i}", (2, *(4,) * 5, 2, *(4, 4, 5, 5, 5), 2, 5, 6), piece=i)
        yield Case(f"right-{i}", (2, *(6,) * 5, 2, *(6, 6, 5, 5, 5), 2, 5, 4), piece=i)
    for i in (2, 4, 6, 8, 10, 12, 14, 16, 18):
        yield Case(f"upright-left-{i}", (*(4,) * 5, 2, 4, 4, 5, 6), piece=i)
        yield Case(f"upright-right-{i}", (*(6,) * 5, 2, 6, 6, 5, 4), piece=i)
    yield Case("turn", (5, 0))
    yield Case("offset", (0,), piece=4)
    yield Case("floor", (2,) * 16)
    yield Case("rollback", (2,) * 4 + (4,) * 5 + (6,))
    yield Case("blocked-turn", (5, 0), ("..........",) * 13 + ("....x.....",))
    yield Case("immediate", (0,), ("..........",) * 13 + (".....x....",))
    yield Case("overhang", (2, 2, 6, 0), ("....x.....", "..........", "......x..."))
    yield Case("uneven", (0,), ("...x.x....", "...x......", "...x......"), 13)
    yield Case("double", (0,), ("xxxxx.xxxx", "xxxx...xxx"))
    yield Case("quadruple", (0,), ("xxxx.xxxxx",) * 4, 18)
    yield Case("separated", (0,), ("xxxx.xxxxx", "..........", "xxxx.xxxxx"), 18)
    yield Case("floor-only", (0,), ("....x.....", "xxxx....xx"), 17)
    yield Case("above", (0,), ("....x.....", "xxxx....xx", "x........."), 17)
    yield Case("chain", (0,), tuple(cascade.CHAIN_T))
    yield Case(
        "reset-multiplier",
        (0, 0),
        ("xxxxx.xxxx", "xxx....xxx", "xxxx....xx", "...x......"),
        seed=16,
    )
    yield Case("holes", (0,), ("xxxxx.xxxx", "x........x", "..x....x..", "x........x"))
    for n in (9, 19, 29, 39, 49):
        yield Case(f"level-{n}", (0,), ("xxxxx.xxxx",), cleared=n)
    yield Case("upright", (0,), piece=18)
    yield Case("preview", (0,), seed=PREVIEW)
    yield Case("exit", (78,))
    yield Case("restart", ((0,) * 13 + (5, 81)) * 2 + (78,))
    yield Case("blocked-spawn", (78,), ("..........",) * 15 + ("....x.....",))
    for i, shape in enumerate(SHAPES, 1):
        for x in sorted({4 + dx for dx, _ in shape}):
            yield Case(f"obstacle-{i}-{x}", (0,), ("." * x + "x" + "." * (9 - x),), i)
    # Start immediately before each draw so a tall stack cannot end the cycle.
    seed = 3
    for i in range(1, 97):
        yield Case(f"draw-{i}", seed=seed)
        seed, _ = ref.draw(seed)


# Each mutant must be detected in a specific observable field.
MUTATIONS = {
    "draw-1": ("#(А00*7/97)INT+1=>И03", "*7", "*6", "preview"),
    "deferred": ("#А07=>И09", "И09", "И10", "board"),
    "middle": ('#STR(САИ04,И05,И03)>"  "ПЕРЕХ М15', "И05,И03", "И00,2", "board"),
    "obstacle-18-4": ('#STR(САИ04,И00,2)>"  "ПЕРЕХ М15', '"  "', '"]]"', "board"),
    "turn": ("=>СА29", "0C0103", "0C0203", "board"),
    "blocked-turn": ('#STR(САИ04,И05,И07)>"  "ПЕРЕХ М01', '"  "', '"]]"', "board"),
    "offset": ("#И05-52=>А13", "-52", "-50", "board"),
    "rollback": ("#И10=>И00", "И10", "И11", "board"),
    "chain": ("#А06+1=>А06", "+1", "+2", "score"),
    "above": ("#И05>15ПЕРЕХ М04", ">15", ">13", "board"),
    "level-9": ("#(А02/10)INT+1=>А03", "/10", "/11", "level"),
    "preview": ("#И04>51ПЕРЕХ М01", ">51", ">57", "preview"),
}


def mutate(name):
    needle, old, new, field = MUTATIONS[name]
    lines = SOURCE.copy()
    (i,) = [i for i, line in enumerate(lines) if needle in line]
    assert lines[i].count(old) == 1
    lines[i] = lines[i].replace(old, new)
    return lines, field


def fields(diff):
    return {
        k
        for k in diff["expected"].keys() | diff["observed"].keys()
        if diff["expected"].get(k) != diff["observed"].get(k)
    }


def minimize(case, source, diff):
    """Remove chunks, then individual contacts, retaining the same discrepancy."""
    wanted = fields(diff)
    if case.end:
        # Keep the fixed observation time and its independently expected gravity.
        best = case
        for event in case.events:
            events = tuple(e for e in best.events if e != event)
            actions = list(best.actions)
            actions.remove(event[1])
            trial = replace(best, events=events, actions=tuple(actions))
            _, d = compare(trial, source)
            if d and fields(d) == wanted:
                best, diff = trial, d
        return best, diff
    best = replace(case, actions=case.actions[: diff["index"]])
    size = len(best.actions)
    while size:
        for i in range(len(best.actions) - size + 1):
            actions = best.actions[:i] + best.actions[i + size :]
            # Removing a descent can introduce an unintended gravity poll.
            run = 0
            for key in actions:
                run = run + 1 if key in (4, 5, 6) else 0
                if run > 5:
                    break
            else:
                trial = replace(best, actions=actions)
                _, d = compare(trial, source)
                if d and fields(d) == wanted:
                    best, diff = trial, d
                    break
        else:
            size //= 2
    return best, compare(best, source)[1]


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def digest(lines):
    return hashlib.sha256(("\n".join(lines) + "\n").encode()).hexdigest()


def evidence(folder, case, source, diff):
    best, small = minimize(case, source, diff)
    path = folder / case.name
    path.mkdir(parents=True, exist_ok=True)
    listing = case.listing(source)
    (path / "listing.txt").write_text("\n".join(listing) + "\n")
    save(
        path / "failure.json",
        dict(
            source=source,
            sourceHash=digest(source),
            listingHash=digest(listing),
            original=asdict(case),
            first=diff,
            minimized=asdict(best),
            failure=small,
            replay=f"python3 -m tools.cascade_differential replay {path}/failure.json",
        ),
    )
    return str(path)


def replay(path):
    data = json.loads(path.read_text())
    case = Case(**data["minimized"])
    source = data["source"]
    assert digest(source) == data["sourceHash"]
    assert digest(case.listing(source)) == data["listingHash"]
    _, diff = compare(case, source)
    if not diff or diff != data["failure"]:
        raise AssertionError("saved divergence did not reproduce exactly")
    print(case.name, "reproduced", diff["index"], sorted(fields(diff)))


def report(folder, results):
    save(folder / "report.json", results)
    rows = [
        "# Cascade " + folder.name,
        "",
        f"Listing `{results['sourceHash']}`",
        "",
        f"Result {results['status']} in {results['seconds']} seconds.",
        "",
        "| Measure | Count |",
        "|---|---:|",
    ]
    rows.extend(f"| {k} | {v} |" for k, v in sorted(results["counts"].items()))
    rows += ["", "## Cases", "", ", ".join(results["cases"])]
    if results["evidence"]:
        rows += ["", "## Replays", ""]
        for path in results["evidence"]:
            rows.append(
                f"- `python3 -m tools.cascade_differential replay {path}/failure.json`"
            )
    if results.get("error"):
        rows += ["", results["error"]]
    (folder / "report.md").write_text("\n".join(rows) + "\n")


def circuit():
    folder = OUT / "circuit"
    folder.mkdir(parents=True, exist_ok=True)
    for case in regressions():
        if case.name == "middle":
            case = replace(case, events=((100, 0),), end=800)
        elif case.name != "deferred":
            continue
        keys = cascade.contacts(case.listing(SOURCE))
        _, diff = compare(case)
        assert not diff, case.name
        trace = cascade.play(case.events, case.end, keys, profile=True)
        realtime.circuit(trace, keys, folder / case.name)
        print(case.name, "native and circuit traces matched")


def checked(cases):
    # Bound speculative work and report the first divergence in seed order.
    with ThreadPoolExecutor(max_workers=4) as pool:
        for i in range(0, len(cases), 8):
            batch = cases[i : i + 8]
            yield from zip(batch, pool.map(compare, batch), strict=True)


def run(mode):
    start = time.monotonic()
    folder = OUT / mode
    folder.mkdir(parents=True, exist_ok=True)
    counts = Counter()
    results = dict(
        sourceHash=digest(RELEASE),
        cases=[],
        counts=counts,
        evidence=[],
        status="failed",
    )
    try:
        cases = []
        if mode in ("mutation", "regression"):
            cases = [
                c for c in regressions() if mode == "regression" or c.name in MUTATIONS
            ]
        n, limit = {
            "regression": (10, 100),
            "differential": (100, 100),
            "stress": (1000, 200),
            "mutation": (0, 0),
        }[mode]
        cases.extend(generated(i, limit) for i in range(n))
        for case, (stats, diff) in checked(cases):
            results["cases"].append(case.name)
            counts.update(stats)
            counts["scenarios"] += 1
            if diff:
                path = evidence(folder, case, SOURCE, diff)
                results["evidence"].append(path)
                counts["discrepancies"] += 1
                raise AssertionError(
                    f"{case.name} at action {diff['index']}, see {path}"
                )
            if mode == "regression" and case.random_seed is None:
                stats, diff = compare(case, RELEASE)
                counts["release-frames"] += stats["frames"]
                assert not diff, f"{case.name} differs in the release listing"
            if mode == "mutation":
                source, field = mutate(case.name)
                _, d = compare(case, source)
                if not d or field not in fields(d):
                    raise AssertionError(f"{case.name} mutation escaped {field} check")
                path = evidence(folder, case, source, d)
                results["evidence"].append(path)
                replay(Path(path) / "failure.json")
                counts["mutations-detected"] += 1
        if mode == "regression":
            headroom()
        if mode == "mutation":
            assert set(results["cases"]) == set(MUTATIONS)
        results["status"] = "passed"
    except Exception as exc:
        results["error"] = str(exc)
        raise
    finally:
        results["seconds"] = round(time.monotonic() - start, 2)
        report(folder, results)
        print(mode, results["status"], dict(counts), folder)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "mode",
        choices=(
            "regression",
            "differential",
            "stress",
            "mutation",
            "replay",
            "circuit",
        ),
    )
    parser.add_argument("path", type=Path, nargs="?")
    args = parser.parse_args()
    if args.mode == "circuit":
        circuit()
    elif args.mode == "replay":
        if not args.path:
            parser.error("replay needs a failure.json path")
        replay(args.path)
    else:
        run(args.mode)
