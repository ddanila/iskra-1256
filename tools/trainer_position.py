"""Reach each execution byte by changing a FORTRAN array bound and literal spaces.

Every case starts at power on. The fast interpreter first locates the
read of pointer three as text. Both machines then run afresh. Compare
the complete output, rolling state and bus checks, final RAM and a detailed
window starting before the computed jump. No forced state or branch input.
"""

import argparse
import csv
import hashlib
import os
import subprocess
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from . import circuit_library as circuit
from .trainer_cases import Case

# The dispatch at $2919 reads offsets in page $29. The last six stores in
# the $38B4 path are also entries 9..E here.
CLASSES = bytes.fromhex("be be bf c0 2b bd 2b 2b c6 c9 ca cb d0 d1 d2 2b")
UNLISTED = {
    0xC0: (0x292A, 0x2B),
    0xC3: (0x3825, 0x34),
    0xC5: (0x292A, 0x2B),
    0xC6: (0x3823, 0x2A),
    0xC7: (0x38F6, 0x32),
}
WAITS = {0x24, 0x86, 0xC8, 0xDC}

# Indirect read address and full surrounding numeric slots. RUN has three
# digit pairs and a header. D-RUN has six pairs and a header. At $83 the
# slots come from a second allocation, after the jump.
SLOTS = {
    0x02: (0x0200, (0x0200, "ff200002"), (0x01FD, "ff000000000001")),
    0x83: (0x0301, (0x02FF, "ff000000"), (0x0301, "ff000000830000")),
    0x88: (0x0201, (0x01FE, "ff000001"), (0x0201, "ff000000000001")),
}

# Distance from $2919, instruction, slot for digit zero, page of the
# destination (None for TABLE), expected offsets including shared opcodes.
SELECTORS = {
    2: (4, 0x3572, 0x3574, 0x35, "29 29 29 95 a2 29 29 84 9e 99 95 95 29 95 29 8e"),
    10: (6, 0x3788, 0x378A, 0x37, "98 98 9b 3f 3f 3f 3f 3f a2 b3 b9 3f b3 10 30 35"),
    11: (6, 0x37C8, 0x37CA, 0x37, "d9 e2 e7 3f 3f f0 f0 f0 3f 3f f7 3f b9 f9 b9 31"),
    12: (12, 0x3816, 0x380E, 0x38, "b4 22 10 25 47 b4 23 f6 30 38 2c 1e 1e 32 43 af"),
    13: (12, 0x394D, 0x3930, None, "01 01 01 01 00 03 04 05 06 07 01 01 08 02 08 00"),
}


@dataclass(frozen=True)
class Selection:
    step: int
    reader: int
    slot: int
    byte: int
    target: int


def selection(code, dispatch):
    high, low = divmod(code, 16)
    if high not in SELECTORS or code == 0xC2:
        # $C2 consumes a repeat count and bypasses $3816.
        return Selection(
            dispatch, 0x2919, 0x291B + high, CLASSES[high], 0x2900 + CLASSES[high]
        )
    delta, pc, base, page, entries = SELECTORS[high]
    byte = bytes.fromhex(entries)[low]
    dest = pc + 1 if page is None else page * 256 + byte
    return Selection(dispatch + delta, pc, base + low, byte, dest)


def check_selection(code, selected, rows):
    reached = {int(r[1]): r for r in rows if r[0] == b"R"}
    row = reached[selected.step]
    table = selected.reader == 0x394D
    index = (selected.slot - (0 if table else selected.reader + 2)) & 255
    if (
        int(row[2], 16) != selected.reader
        or int(row[5], 16) != selected.target
        or int(row[3], 16) != (0x26 if table else 0x30)
        or reached[selected.step - 1][6] != f"A={index:02x}".encode()
        or row[6] != f"A={selected.byte if table else 0:02x}".encode()
    ):
        raise ValueError(f"Changed selector at {code:02X}")
    rows = [r for r in rows if r[0] in (b"R", b"r", b"w", b"S")]
    if code in UNLISTED:
        check_guard(code, selected, rows)
    elif code == 0xC9:
        circuit.expect_events(
            rows,
            ("R", 0x3816, 0x3838),
            ("w", 9, 0),
            ("R", 0x3838, 0x3839),
            ("w", 0x6E, 0x20),
            ("w", 0x6F, 0x99),
            ("r", 0x85, 0xA8),
            ("R", 0x3788, 0x37A2),
        )
        circuit.check_unmapped_pair(rows, 0x2099)
    elif code == 0xAE:
        circuit.expect_events(
            rows,
            ("R", 0x3788, 0x3730),
            ("R", 0x3730, 0x3731),
            ("R", 0x3731, 0x2244),
            ("w", 0x19, 0xFD),
            ("r", 0xFD, 0x87),
            ("r", 0xFE, 0),
        )
    elif code in (0xC8, 0xDC):
        circuit.expect_events(
            rows, ("R", selected.reader, selected.target), ("R", 0x3832, 0x35A2)
        )


def check_guard(code, selected, rows):
    """Prove the precise last retirement, even when it is the dispatch itself."""
    pc, op = UNLISTED[code]
    end = selected.step + (7 if selected.target == 0x38B4 else 0)
    guard = next(r for r in rows if r[0] == b"S")
    if guard[1:] != [
        str(end).encode(),
        f"{pc:04x}".encode(),
        f"{op:02x}".encode(),
        b"unlisted",
    ]:
        raise ValueError(f"Changed guard for {code:02X}")
    retired = [r for r in rows if r[0] == b"R" and int(r[1]) >= selected.step]
    expected = [0x3816]
    if selected.target == 0x38B4:
        expected.extend([0x38B4, *range(0x2924, 0x292A)])
        writes = [
            (int(r[2], 16), int(r[3], 16), int(r[4], 16))
            for r in rows
            if r[0] == b"w" and int(r[1]) > selected.step
        ]
        if writes != [(a, 0, 255 if a >= 32 else 15) for a in (41, 42, 43, 24, 25, 26)]:
            raise ValueError("Unexpected write through the class offsets")
    if [int(r[2], 16) for r in retired] != expected or int(retired[-1][5], 16) != pc:
        raise ValueError("Retirement past the guard")


def layout(code, double):
    """Choose one complete 256-byte interval within the installed RAM."""
    if code not in range(256):
        raise ValueError(f"Bad execution byte {code}")
    base, width = (0x11F, 7) if double else (0x119, 4)
    goal = 0x200 + code
    if goal < base + 256:
        goal += 256
    bound, spaces = divmod(goal - base, width)
    return bound, spaces, goal


def program(bound, spaces, double=False, *, name="position", indent=None):
    if indent is None:
        indent = 30 - len(str(bound))
    source = (
        f"PROGRAM\nDIMENSION X({bound})\n"
        + " " * indent
        + "I=5\nGO TO(2),I\n2STOP\n3STOP"
        + " " * spaces
        + "\nSTOP\nEND"
    )
    keys = ("<D-RUN>" if double else "") + "<DISPLAY>"
    return Case(name, "f", source, keys=keys)


def case_for(code, double=False, *, name="position"):
    bound, spaces, _ = layout(code, double)
    return program(bound, spaces, double, name=name)


def run(data, engine, end, start=0, focus=None):
    env = {k: v for k, v in os.environ.items() if not k.startswith("ISKRA_")}
    if focus is not None:
        env["ISKRA_WATCH_ADDRESS"] = f"{focus:04x}"
    return subprocess.check_output(
        [
            circuit.OUT / ("library-" + engine),
            *map(str, [1, 0, 0, 4, end, start, 1, 0]),
        ],
        input=data,
        timeout=120,
        env=env,
    )


def locate(data):
    """Find the first read of $006D through the byte reader, not pointer arithmetic."""
    log = run(data, "reference", 200000, focus=0x6D)
    lines = log.splitlines()
    for i, line in enumerate(lines):
        if line.startswith(b"R ") and line.split()[2] == b"2133":
            prev = lines[i - 1].split()
            if prev[0] != b"r" or prev[2] != b"006d" or prev[1] != line.split()[1]:
                raise ValueError("Missing address in native selector search")
            return int(prev[1])
    raise ValueError("Missing pointer byte in native selector search")


def recurring(rows, first, period):
    """Compare every event, including RAM, live stack mask, top, flags and I/O."""
    cycles = [hashlib.sha256() for _ in range(3)]
    counts = [0, 0, 0]
    for row in rows:
        kind, step, *fields = row
        if kind not in (b"A", b"R", b"r", b"w", b"D", b"P"):
            continue
        lap, phase = divmod(int(step) - first, period)
        if 0 <= lap < 3:
            cycles[lap].update(b" ".join((kind, str(phase).encode(), *fields)) + b"\n")
            counts[lap] += kind == b"R"
    return counts == [period] * 3 and len({c.digest() for c in cycles}) == 1


def long_tail(code, double, data, dispatch, digest):
    """Reboot and compare the much later repeat without storing millions of rows."""
    if code == 0x27:
        # One pass leaves SP four slots ahead. Match four passes at a
        # time so we compare the same slots on the circular stack.
        period = (19411 if double else 18946) * 4
        start = dispatch + period
        end = start + period * 3
    else:
        start = dispatch + 2115000
        end = dispatch + 2120800
    trace = run(data, "edge", end, start)
    if trace != run(data, "reference", end, start) or not trace.endswith(
        f"S {end} budget\n".encode()
    ):
        raise ValueError(f"Unmatched long scan at {code:02X}")
    digest.update(trace)
    if code == 0x27:
        lines = trace.splitlines()
        if not recurring((line.split() for line in lines), start, period):
            raise ValueError("The quote did not repeat after four passages")
        for i in range(12):
            step = start + i * (period // 4)
            if f"R {step} 2919 30 -> 29bf ".encode() not in trace:
                raise ValueError("Changed return to quote class")
        circuit.expect_events(
            (line.split() for line in lines if line.startswith((b"r ", b"R "))),
            ("R", 0x3572, 0x3584),
            ("r", 0xD9, 0x27),
            ("r", 0xDA, 0xA2),
            ("R", 0x3788, 0x379B),
            ("r", 0xE5, 0x86),
            ("r", 0x69, 0x87),
            ("r", 0x6D, 0x27),
            ("R", 0x2919, 0x29BF),
        )
        return f"2919 quote period {period}", end
    rows = [line.split() for line in trace.splitlines()]
    # Observe the transition through the absent last page, the first tag
    # found in page zero, and the next reference through address zero.
    circuit.check_unmapped_pair(rows, 0xFFFE)
    bus = [row for row in rows if row[0] in (b"R", b"r", b"w")]
    circuit.expect_events(
        bus,
        ("w", 0x6F, 0),
        ("w", 0x6E, 0),
        ("r", 0, 0),
        ("r", 0x38, 0x80),
        ("R", 0x2AA5, 0x2AB1),
        ("r", 0x86, 0),
        ("r", 0x87, 0),
        ("r", 0, 0),
        ("r", 1, 0),
    )
    visits = [int(r[1]) for r in rows if r[0] == b"R" and r[2] == b"3202"]
    if not recurring(rows, visits[-4], 87):
        raise ValueError("No link cycle after the wrap")
    return "3202 period 87 after wrap", end


def numeric_slot(code, double):
    address, single, extended = SLOTS[code]
    start, contents = extended if double else single
    digits = bytes.fromhex(contents)
    if len(digits) != (7 if double else 4) or digits[0] != 255:
        raise ValueError(f"Incorrect slot at {start:04X}")
    return address, start, digits


def supplying_slot(code, double, data, dispatch, read, digest):
    """Prove which write supplied the read and check the whole slot around it."""
    address, start, contents = numeric_slot(code, double)
    # Watch the address from power on. Never infer the writer from another
    # write of the same value or from the final contents of RAM.
    trace = run(data, "reference", read, focus=address)
    if trace != run(data, "edge", read, focus=address):
        raise ValueError(f"Unmatched accesses to {address:04X}")
    digest.update(trace)
    accesses = [
        row.split() for row in trace.splitlines() if row.startswith((b"r ", b"w "))
    ]
    observed = [a for a in accesses if int(a[2], 16) == address]
    store = next(a for a in reversed(observed) if a[0] == b"w")
    written = int(store[1])
    if (
        observed[-1][:2] != [b"r", str(read).encode()]
        or int(store[3], 16) != contents[address - start]
        or store[4] != b"ff"
        or (written > dispatch) != (code == 0x83)
    ):
        raise ValueError(f"Changed allocation at {address:04X}")
    window = run(data, "edge", written + 160, written - 220)
    if window != run(data, "reference", written + 160, written - 220):
        raise ValueError(f"Unmatched full slot at {start:04X}")
    digest.update(window)
    events = [line.split() for line in window.splitlines()]
    pcs = {int(r[1]): int(r[2], 16) for r in events if r[0] == b"R"}
    writes = [
        (int(r[1]), int(r[2], 16), int(r[3], 16))
        for r in events
        if r[0] == b"w" and int(r[2], 16) >= 0x100
    ]
    offset = writes.index((written, address, contents[address - start])) - (
        address - start
    )
    slot = writes[offset : offset + len(contents)]
    if offset < 0 or [(addr, value, pcs[step]) for step, addr, value in slot] != [
        (start + i, value, 0x223F if i == len(contents) - 1 else 0x3E55)
        for i, value in enumerate(contents)
    ]:
        raise ValueError(f"Changed numeric slot at {start:04X}")
    return [
        f"{start:04X}",
        contents.hex().upper(),
        written,
        f"{pcs[written]:04X}",
        read,
    ]


def check_precision(code, double, rows, dispatch, data, digest):
    if code not in SLOTS:
        return [""] * 5
    if code == 2:
        expected = [(0x6E, 0), (0x200, 255 if not double else 0)]
    else:
        page = 3 if code == 0x83 else 2
        value = 255 if double else (0 if page == 3 else 1)
        expected = [
            (0x71, 0xDE),
            (0xFFA, 0x29),
            (0x75, page),
            (0x76, 1),
            (page * 256 + 1, value),
        ]
        if code == 0x88 and not double:
            expected += [(0x202, 255), (0x1FF, 0), (0x200, 0)]
    reads = [
        (int(r[1]), int(r[2], 16), int(r[3], 16))
        for i, r in enumerate(rows)
        if r[0] == b"r"
        and int(r[1]) > dispatch
        and rows[i + 2][:3] == [b"R", r[1], b"2133"]
    ]
    it = iter(reads)
    steps = [next((n for n, a, v in it if (a, v) == e), None) for e in expected]
    if None in steps:
        raise ValueError(f"Unexpected precision-dependent scan at {code:02X}")
    return supplying_slot(
        code, double, data, dispatch, steps[1 if code == 2 else 4], digest
    )


def result(code, rows, end, visits):
    if code in WAITS:
        if rows[-1][:1] != [b"M"] or int(rows[-1][1]) >= end:
            raise ValueError("Expected a complete keyboard session")
        last = next(r for r in reversed(rows) if r[0] == b"W")
        if last[1] != rows[-1][1] or last[2] != b"0f10":
            raise ValueError("No matching final keyboard poll")
        text = bytes(int(r[2], 16) for r in rows if r[0] == b"D")
        stop = b"!0013 TOO BIG" if code == 0x86 else b"!0017 STOP"
        if stop not in text:
            raise ValueError("Changed terminal result")
        return stop.decode(), int(last[1])
    if code in UNLISTED:
        pc, op = UNLISTED[code]
        guard = next(r for r in rows if r[0] == b"S")
        return f"unlisted {op:02X} at {pc:04X}", int(guard[1])
    if rows[-1] != [b"S", str(end).encode(), b"budget"]:
        raise ValueError(f"Unexpected stop at {code:02X}")
    for pc, period in ((0x3501, 3), (0x3202, 87)):
        starts = visits[pc]
        if len(starts) < 4:
            continue
        if starts[-1] - starts[-4] == 3 * period and recurring(
            rows, starts[-4], period
        ):
            return f"{pc:04X} period {period}", end
    raise ValueError(f"Unmatched cycle for {code:02X}")


def check(inputs):
    code, double = inputs
    bound, pad, goal = layout(code, double)
    case = case_for(code, double)
    data = circuit.image("trainer") + " ".join(case.stream()).encode()
    read = locate(data)
    dispatch = read + 24
    end = dispatch + {0x83: 16000, 0x86: 4500}.get(code, 2600)
    actual = run(data, "edge", end, read - 760)
    if actual != run(data, "reference", end, read - 760):
        raise ValueError(f"Model disagreement at {code:02X}, double={double}")
    rows = [line.split() for line in actual.splitlines()]
    events = [
        row for row in rows if row[0] in (b"R", b"r", b"w") and int(row[1]) <= dispatch
    ]
    target = 0x2900 + CLASSES[code >> 4]
    circuit.expect_events(
        events,
        ("r", 0x6C, goal >> 8),
        ("w", 0x40, 0x86),
        ("r", 0x38, 0x80),
        ("r", 0x6B, 0xE7),
        ("w", 0x6B, 0x68),
        ("w", 0x6B, 0x69),
        ("r", 0x69, 0x87),
        ("R", 0x2919, 0x29C6),
        ("r", 0x6A, 0),
        ("w", 0x44, 0),
        ("w", 0x6B, 0x6D),
        ("r", 0x6D, code),
        ("w", 0x40, code),
        ("w", 0x1C, code & 15),
        ("w", 0x6B, 0x6E),
        ("R", 0x2919, target),
    )
    visits = defaultdict(list)
    for r in rows:
        if r[0] == b"R":
            visits[int(r[2], 16)].append(int(r[1]))
    if read not in visits[0x2133] or dispatch not in visits[0x2919]:
        raise ValueError("Changed timing of execution byte")
    selected = selection(code, dispatch)
    check_selection(code, selected, rows)
    digest = hashlib.sha256(actual)
    supplied = check_precision(code, double, rows, dispatch, data, digest)
    if code in (0x27, 0xC9):
        outcome, last = long_tail(code, double, data, dispatch, digest)
    else:
        outcome, last = result(code, rows, end, visits)
    return [
        f"{code:02X}",
        "D-RUN" if double else "RUN",
        bound,
        pad,
        f"{goal:04X}",
        read,
        dispatch,
        f"{0x291B + (code >> 4):04X}",
        f"{target:04X}",
        selected.step,
        f"{selected.reader:04X}",
        f"{selected.slot:04X}",
        f"{selected.byte:02X}",
        f"{selected.target:04X}",
        *supplied,
        outcome,
        last,
        digest.hexdigest(),
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=6)
    args = parser.parse_args()
    output = Path("build/firmware-audit/trainer/positions.csv")
    output.parent.mkdir(exist_ok=True, parents=True)
    inputs = [(code, double) for code in range(256) for double in (False, True)]
    with ThreadPoolExecutor(args.jobs) as pool:
        rows = list(pool.map(check, inputs))
    changes = {
        int(a[0], 16)
        for a, b in zip(rows[::2], rows[1::2], strict=True)
        if a[-3] != b[-3]
    }
    if changes != {2, 0x83, 0x88, 0x27}:
        raise ValueError(f"Changed precision comparison at {changes}")
    with output.open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(
            [
                "code",
                "mode",
                "bound",
                "trailing_spaces",
                "pointer_three",
                "read",
                "dispatch",
                "slot",
                "target",
                "selected_step",
                "reader",
                "selected_slot",
                "byte",
                "next",
                "numeric_start",
                "numeric_bytes",
                "writer_step",
                "writer_pc",
                "indirect_read_step",
                "outcome",
                "last",
                "sha256",
            ]
        )
        writer.writerows(rows)
    print(f"Checked every execution byte in both precisions. See {output}")


if __name__ == "__main__":
    main()
