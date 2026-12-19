"""Check address-zero scans outside the audit, including computed GO TO."""

import subprocess

from . import circuit_library as circuit
from .reading_cases import TRAINER
from .trainer_cases import Case
from .trainer_prefixes import check_loop, examples


def check_scan(case, first):
    """Compare each scan with both neighbors and the circuit, including RAM."""
    keys = case.stream()
    data = circuit.image("trainer") + " ".join(keys).encode()

    def run(engine, limit):
        args = [1, 0, 0, 4, limit, first - 570]
        return subprocess.check_output(
            [circuit.OUT / ("library-" + engine), *map(str, args)],
            input=data,
            timeout=120,
        ).splitlines()

    period = 87
    previous = None
    for lap in range(4):
        stop = first + lap * period
        trace = run("reference", stop)
        if trace != run("edge", stop) or trace[-1] != f"S {stop} budget".encode():
            raise ValueError(f"{case.name} model disagreement or early exit at {stop}")
        memory = [line.split()[2:] for line in trace if line.startswith(b"M ")]
        if len(memory) != 64 or not bytes.fromhex(memory[0][1].decode()).startswith(
            b"\0\0"
        ):
            raise ValueError("Expected a complete 4 KiB snapshot with a zero link")
        if previous is not None and memory != previous:
            raise ValueError("The scan changed memory between iterations")
        previous = memory

    # Compare complete per-instruction records including writes and the
    # machine state reported by the harness. Only the step numbers move.
    cycles = [[] for _ in range(3)]
    writes = {addr: [] for addr in [0x66, 0x67, 0x6B, 0x6F]}
    for line in trace:
        kind, step, *fields = line.split()
        n = int(step)
        if kind == b"w" and n <= first:
            address = int(fields[0], 16)
            if address in writes:
                writes[address].append(int(fields[1], 16))
        if n <= first or kind in (b"H", b"M", b"S"):
            continue
        lap, phase = divmod(n - first - 1, period)
        cycles[lap].append((phase, kind, fields))
    if not cycles[0] == cycles[1] == cycles[2]:
        raise ValueError("Different events in successive iterations")
    pcs = [v for _, k, v in cycles[0] if k == b"R"]
    links = [
        (v[0], v[1])
        for _, k, v in cycles[0]
        if k == b"r" and v[0] in (b"0000", b"0001")
    ]
    if (
        len(pcs) != period
        or pcs[0][0] != b"3202"
        or pcs[-1][0:4] != [b"323d", b"2f", b"->", b"3202"]
        or links != [(b"0001", b"00"), (b"0000", b"00")]
    ):
        raise ValueError("Missing address-zero scan")
    print(f"{case.name} after {first} steps, three matching {period}-instruction scans")
    return writes


def check(index, first):
    original = TRAINER["index-one" if index == 1 else "index-two"]["source"]
    assert original.count("INTEGER I\n") == 1
    source = original.replace("INTEGER I\n", "")
    writes = check_scan(Case(f"I={index}", "f", source), first)
    if writes[0x6B][:3] != [0xB9, 0x3A, 0x3B]:
        raise ValueError(f"Unexpected pointer path {writes}")


def shifted(index, spaces, first):
    original = TRAINER["index-one" if index == 1 else "index-two"]["source"]
    source = original.replace("INTEGER I\n", " " * spaces)
    case = Case(f"I={index}, {spaces} spaces", "f", source)
    rows = circuit.trainer_window(case, first - 740, first)
    destination = 0x3B + spaces
    circuit.expect_events(
        rows,
        ("r", 0x38, 0x80),
        ("w", 0x6B, destination - 1),
        ("w", 0x6B, destination),
        ("r", destination, 0x00 if spaces == 14 else 0x1D),
    )
    if spaces == 14:
        circuit.expect_events(
            rows,
            ("r", 0x4A, 0xB1),
            ("r", 0xB1, 0x20),
            ("r", 0xB2, 0x20),
            ("w", 0x47, 0),
            ("r", 0x47, 0),
            ("R", 0x3504, 0x3529),
            ("r", 0x4B, 0),
            ("r", 0x4C, 0),
        )
    else:
        circuit.expect_events(
            rows,
            ("w", 0x40, 0x1D),
            ("R", 0x2919, 0x29BE),
            ("r", 0x80, 0),
            ("w", 0x6E, 0x1D),
            ("w", 0x6F, 0),
        )
        circuit.check_unmapped_pair(rows, 0x1D00)
    check_scan(case, first)


def page_variants():
    """Verify entry through a CALL operand at three more stack depths or sites."""
    catalog = {p.case.name: p.case for p in examples()}
    shorter = catalog["scan-page"].source.replace("2A=1", "2A=I")
    longer = TRAINER["index-one"]["source"].replace("INTEGER I", "B=1+2")
    for case, step in (
        (Case("copy-I", "f", shorter), 129163),
        (Case("sum-B", "f", longer, keys="<DISPLAY><DISPLAY>"), 282257),
        (catalog["scan-tag-b"], 144392),
    ):
        rows = circuit.trainer_window(case, step - 600, step + 18)
        if case.name == "scan-tag-b":
            circuit.expect_events(rows, ("R", 0x3504, 0x351A))
        circuit.expect_events(
            rows, ("w", 0x47, 15), ("r", 0x47, 15), ("R", 0x3504, 0x3501)
        )
        check_loop(rows, step, via_name=False)
        print(f"{case.name} after {step} steps, six matching turns through PAGE")


if __name__ == "__main__":
    page_variants()
    for index in (1, 2):
        delta = 2 * (index - 1)
        check(index, 245064 + delta)
        shifted(index, 14, 251213 + delta)
        shifted(index, 68, 274420 + delta)
