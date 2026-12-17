"""Replay observed decimal loop suffixes and the alternative branch policy."""

import json
import subprocess
from collections import Counter
from itertools import product

from cpu_diff import OUT, sample
from cpu_vectors import PROFILE, check


def digits(a, b, sub, carry, stream):
    value = a - b - carry if sub else a + b + carry
    digit = value % 10
    outgoing = int(value < 0 or value >= 10)
    print(*(f"{int(x):x}" for x in (a, b, sub, carry, digit, outgoing)), file=stream)
    return digit, outgoing


def verify(line, stream):
    before, after, _, _, events = sample(line)
    op = events[0].value
    if op not in (53, 54):
        return None
    if any(max(e.value >> 4, e.value & 15) > 9 for e in events[1:] if e.kind == 3):
        return "nonBCD"
    sub = op == 54
    carry = before.a >> 7
    for i in range(1, len(events), 3):
        src, dst, out = events[i : i + 3]
        lo, c4 = digits(dst.value & 15, src.value & 15, sub, carry, stream)
        hi, carry = digits(dst.value >> 4, src.value >> 4, sub, c4, stream)
        assert out.value == lo + 16 * hi
    w1 = c4 ^ sub
    w2 = w1 if sub and not before.a & 8 else carry ^ sub
    assert (after.w1, after.w2) == (w1, w2)
    return "BCD"


def replay(rows, full_width):
    # Reconstruct only inputs read before first write. The two ROMs use
    # identical loops with different page-relative branch destinations.
    ram = {}
    written = set()
    for _, _, _, _, events in rows:
        for e in events:
            if e.kind == 3 and e.addr not in written:
                ram.setdefault(e.addr, e.value)
            if e.kind == 4:
                written.add(e.addr)
    first = rows[0][0]
    start = first.pc - 5
    assert start in (0x1120, 0x79C) and first.a == ram[25]
    n = 8 - (first.a & 7)
    assert not first.a & 8

    def unpack(address):
        return int(bytes(ram[address + i] for i in reversed(range(n))).hex())

    total = unpack(0)
    source = unpack(24 - n)
    rounding = first.a >> 7
    operand = source + rounding
    limit = 100**n
    route = []
    for _ in range(16):
        # W1 includes propagated borrows through every digit except the
        # most significant. Keep rounding outside the modulus.
        low = total % (limit // 10) >= source % (limit // 10) + rounding
        high = total >= operand
        total = (total - operand) % limit
        take = high if full_width else low
        route.append(start if take else start + 8)
        if not take:
            total = (total + operand) % limit
            break
        ram[35] = (ram[35] + 1) % 256
        if not ram[35] & 15:
            break
    else:
        raise AssertionError("B3 low nibble did not wrap")
    return {
        "branches": route,
        "acc": (0xF9 + ram[35]) % 256,
        "b3": ram[35],
        "result": total,
    }


def loops():
    wanted = {
        (session, line)
        for session, line in json.loads((OUT / "decimal.json").read_text())
    }
    results = []
    for session in sorted({s for s, _ in wanted}):
        for chunk in (PROFILE / (session + ".loops")).read_text().split("@\n")[1:]:
            lines = chunk.splitlines()
            selected = [i for i, line in enumerate(lines) if (session, line) in wanted]
            if not selected:
                continue
            rows = list(map(sample, lines))
            for i in selected:
                if (session, lines[i]) not in wanted:
                    continue
                wanted.remove((session, lines[i]))
                tail = rows[i:]
                memory = {}
                branches = []
                previous = tail[0][0]
                for line, (before, after, _, _, events) in zip(lines[i:], tail):
                    assert before == previous
                    check(line, "loop", session)
                    previous = after
                    if events[0].value == 46:
                        branches.append(after.pc)
                    for e in events:
                        if e.kind == 3:
                            assert memory.setdefault(e.addr, e.value) == e.value
                        elif e.kind == 4:
                            memory[e.addr] = e.value
                assert tail[-1][4][0].value == 59
                actual = replay(tail, False)
                alternative = replay(tail, True)
                n = 8 - (tail[0][0].a & 7)
                result = int(bytes(memory[j] for j in reversed(range(n))).hex())
                assert actual == {
                    "branches": branches,
                    "acc": previous.a,
                    "b3": memory[35],
                    "result": result,
                }
                assert branches[0] != alternative["branches"][0]
                for output in (actual, alternative):
                    output["result"] = str(output["result"]).zfill(n * 2)
                results.append(
                    {
                        "session": session,
                        "pc": tail[0][0].pc,
                        "control": tail[0][0].a,
                        "digits": 2 * n,
                        "manual": actual,
                        "fullWidth": alternative,
                        "returnPC": previous.pc,
                        "steps": len(tail),
                    }
                )
    assert not wanted
    return results


def main():
    sessions = json.loads((PROFILE / "sessions.json").read_text())
    counts = Counter()
    with (OUT / "decimal.vec").open("w") as f:
        for args in product(range(10), range(10), range(2), range(2)):
            digits(*args, f)
        for name in [*sessions, "trainer boot", "p7 boot", "directed"]:
            lines = (
                subprocess.check_output([OUT / "boundary"]).decode().splitlines()
                if name == "directed"
                else (PROFILE / (name + ".samples")).read_text().splitlines()[:-1]
            )
            for line in lines:
                if kind := verify(line, f):
                    counts[kind] += 1
    cases = loops()
    report = {
        "counts": counts,
        "loops": len(cases),
        "byPC": Counter(f"{c['pc']:04x}" for c in cases),
        "differentResults": sum(
            c["manual"]["result"] != c["fullWidth"]["result"] for c in cases
        ),
        "differentAcc": sum(c["manual"]["acc"] != c["fullWidth"]["acc"] for c in cases),
    }
    (OUT / "loops.json").write_text(json.dumps(cases, indent=2))
    (OUT / "decimal-report.json").write_text(json.dumps(report, indent=2))
    print(report)


if __name__ == "__main__":
    main()
