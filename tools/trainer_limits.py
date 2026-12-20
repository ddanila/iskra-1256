"""Reproduce the first unsupported decimal operation in trainer programs.

These cold starts do not contribute any evidence to firmware-audit. Compare
the entire observable prefix and the RAM snapshot before the bad operation.
The reference engine can continue, but there is no verified result past it.
"""

import subprocess

from . import circuit_library as circuit
from .trainer_cases import Case

# Name, source, number of completed instructions, next PC, group base,
# expected input pairs in increasing address order, opcode (default BCDADD).
LIMITS = (
    (
        "buffer-count",
        "PROGRAM\nX=0.375\n" + " " * 38 +
        "I=3\nGO TO(2,3,2),I\n2CONTINUE\n3CONTINUE\nSTOP\nEND",
        182526,
        0x07A1,
        0x00,
        "000000000000fb0f",
        0x36,
    ),
    (
        "procedure-sine",
        "BEGIN\nREAL A;PROCEDURE P(T);REAL PROCEDURE T;A:=T(1);\nP(SIN);\nВЫВОД(A)\nEND",
        210771,
        0x0738,
        0x10,
        "000000000000f00f",
    ),
    (
        "function-sine",
        (
            "PROGRAM\nA=P(SIN)\nWRITE(7,1)A\n1FORMAT(E14.6)\nSTOP\nEND$\n"
            "FUNCTION P(T)\nP=T\nRETURN\nEND$"
        ),
        198877,
        0x0738,
        0x10,
        "000000000000f00f",
    ),
    (
        "array-scalar",
        (
            "PROGRAM\nA=P(B)\nWRITE(7,1)A\n1FORMAT(E14.6)\nSTOP\nEND$\n"
            "FUNCTION P(T)\nDIMENSION T(2)\nP=T(1)\nRETURN\nEND$"
        ),
        236654,
        0x03CE,
        0x08,
        "00000000000000ff",
    ),
    (
        "repeat-below",
        (
            "PROGRAM\nCOMMON X(2)=2*3.E15\nA=X(2)\n"
            "WRITE(7,1)A\n1FORMAT(E14.6)\nSTOP\nEND"
        ),
        153461,
        0x03EA,
        0x08,
        "000000000000000f",
        0x36,
    ),
)


def verify_origin(case, retired):
    """Trace the marker to the exact pair(s) present at the guard."""
    rows = circuit.trainer_window(case, retired - 4500, retired)
    if case.name == "tail-shift":
        circuit.expect_events(
            rows,
            ("R", 0x05E6, 0x05E7), ("w", 15, 10),
            ("w", 12, 0x15), ("r", 15, 10),
            # Only the high digit crosses the write bus. The final RAM
            # snapshot below must also contain the retained low five.
            ("R", 0x0784, 0x0785), ("w", 12, 0xA0),
            ("R", 0x03E8, 0x03EA),
        )
        return
    if case.name == "buffer-count":
        entry = circuit.trainer_window(case, 162500, 162530)
        circuit.expect_events(entry, ("r", 0x47, 10), ("R", 0x3504, 0x352E))
        circuit.expect_events(
            rows,
            ("w", 0x9B, 0xFB),
            ("r", 0x9B, 0xFB),
            ("w", 14, 0xFB),
            ("r", 14, 0xFB),
            ("w", 6, 0xFB),
            ("r", 15, 0x0F),
            ("w", 7, 0x0F),
        )
        return
    if case.name in ("repeat-below", "array-scalar"):
        address, byte = (0xFE, 15) if case.name == "repeat-below" else (0x11A, 255)
        circuit.expect_events(
            rows,
            ("r", address, byte),
            ("R", 0x3E9A, 0x3E9B),
            ("w", 15, byte),
            ("R", 0x3E9E, 0x3E9F),
        )
        return
    if case.name.startswith("revisit-"):
        low = 0xC9 if case.name == "revisit-moved-one" else 0xCB
        circuit.expect_events(
            rows,
            ("w", low, 0x81),
            ("r", low, 0x81),
            ("r", low, 0x81),
            ("R", 0x360D, 0x363C),
            ("w", 7, 255),
            ("R", 0x3303, 0x3305),
            ("r", 7, 255),
            ("w", 0xA1, 255),
            ("R", 0x075C, 0x075D),
            ("r", 0xA1, 255),
            ("w", 15, 255),
            ("R", 0x0595, 0x0596),
            ("r", 15, 255),
            ("w", 7, 255),
            ("R", 0x075C, 0x075D),
            ("r", 0xA1, 255),
            ("w", 15, 255),
            ("R", 0x0595, 0x0596),
        )
    else:
        circuit.expect_events(
            rows,
            ("w", 7, 255),
            ("R", 0x3303, 0x3305),
            ("R", 0x0300, 0x06EF),
            ("r", 7, 255),
            ("w", 15, 255),
            ("R", 0x06F6, 0x06F7),
        )
    circuit.expect_events(
        rows,
        ("R", 0x0310, 0x000F),
        ("r", 15, 255),
        ("w", 14, 255),
        ("R", 8, 9),
        ("r", 15, 15),
        ("w", 22, 0xF0),
        ("R", 12, 13),
        ("r", 15, 0xF0),
        ("w", 23, 15),
        ("R", 16, 17),
    )


def resumed_inputs():
    from .reading_cases import TRAINER

    for name, base, retired in (
        ("revisit-one", "revisit-zero", 425283),
        ("revisit-moved-one", "revisit-moved-zero", 421709),
        ("revisit-alone", "revisit-two", 413525),
    ):
        control = TRAINER[base]
        s = control["source"]
        source = (
            s.replace("ВЫВОД(Z,W)", "ВЫВОД(W)")
            if name == "revisit-alone"
            else s.replace("ВЫВОД(A)", " ВЫВОД(A)")
        )
        check(
            name,
            source,
            retired,
            0x0738,
            0x10,
            "000000000000f00f",
            keys=control["keys"],
        )


def check(name, source, retired, pc, base, expected, opcode=0x35, *, keys="<DISPLAY>"):
    language = "f" if source.startswith("PROGRAM") else "a"
    case = Case(name, language, source, keys=keys)
    verify_origin(case, retired)
    data = circuit.image("trainer") + " ".join(case.stream()).encode()

    def run(engine, limit):
        return subprocess.check_output(
            [circuit.OUT / ("library-" + engine), "1", "0", "0", "4", str(limit), "0"],
            input=data,
            timeout=120,
        ).splitlines()

    prefix = run("edge", retired)
    if (
        prefix != run("reference", retired)
        or prefix[-1] != f"S {retired} budget".encode()
    ):
        raise ValueError(f"{name} divergence before the decimal operation")
    snapshot = next(line for line in prefix if line.startswith(b"M ")).split()
    if snapshot[1:3] != [str(retired).encode(), b"0000"]:
        raise ValueError(f"{name} missing RAM at the instruction boundary")
    group = bytes.fromhex(snapshot[3].decode())[base : base + 8]
    if group.hex() != expected or not any(b > 0x99 or b & 15 > 9 for b in group):
        raise ValueError(f"{name} expected invalid packed digits, got {group.hex()}")
    stop = f"S {retired} {pc:04x} {opcode:02x} P3_D12_D13_inputs".encode()
    if [r for r in run("edge", retired + 1) if r.startswith(b"S ")] != [stop]:
        raise ValueError(f"{name} changed guard, review the new circuit behavior")
    print(
        f"{name} matched {retired} instructions, ${pc:04X} blocked with {group.hex()}"
    )


if __name__ == "__main__":
    for case in LIMITS:
        check(*case)
    resumed_inputs()
