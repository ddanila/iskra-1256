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


def check(name, source, retired, pc, base, expected, opcode=0x35):
    language = "f" if source.startswith("PROGRAM") else "a"
    keys = Case(name, language, source).stream()
    data = circuit.image("trainer") + " ".join(keys).encode()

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
