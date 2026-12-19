"""An empty diagnostic name makes console expansion read past CALL.

Use the audit for the full power-on runs. This module also compares bus
cycles at the declaration, fault and first lookup beyond the directory.
"""

import subprocess

from . import circuit_library as circuit
from .trainer_cases import Case, algol


def run(token):
    # Each extra space moves the translated formal and the return record
    # one byte. For PR omit the space after each PROCEDURE contact.
    separator = "" if token == 0xDF else " "
    gap = "" if token == 0xDF else " " * (token - 0xE1)
    source = algol(
        "P(F,A)",
        f"REAL A;{gap}REAL PROCEDURE{separator}F;F:=3;"
        f"PROCEDURE{separator}P(T,U);VALUE T,U;REAL T,U;A:=T;",
    )
    suffix = "pr" if token == 0xDF else f"{token:02x}"
    case = Case(f"token-tail-{suffix}", "a", source)
    return {"image": "trainer", "id": case.name, "contacts": case.stream(), "ramKiB": 4}


# Order within the directory overflow is FD, FE, FF. These counts include
# the whole 16-bit walk, even after the byte at $0E1E has been processed.
COUNTS = {0xDF: (0, 0, 3), 0xFD: (1, 0, 3), 0xFE: (1, 1, 3), 0xFF: (0, 1, 4)}
RUNS = {r["id"]: r for r in map(run, COUNTS)}


def validate(name, events):
    token = 0xDF if name.endswith("-pr") else int(name[-2:], 16)
    expected = {
        ("P", 0x2100): 1,
        ("P", 0x2112): 1,
        ("E", 0x2114, 0x2116): 1,
        ("P", 0x211C): 65536,
        ("E", 0x2122, 0x211A): 65535,
        ("E", 0x2122, 0x2124): 1,
        ("E", 0x2126, 0x0DB9): 1,
    }
    if token == 0xDF:
        # PROGRAM also reads the first two letters. Both PR slots matter.
        expected["T", 0x0B71, 0x0B94, 0x94] = 1
        expected["T", 0x0BBB, 0x0BDE, 0xDE] = 1
    for code, count in enumerate(COUNTS[token], 0xFD):
        expected["T", 0x0B71, 0x0B00 | ((code + 0xB5) & 255), (code + 0xB5) & 255] = (
            count
        )
        expected["T", 0x0BBB, 0x0B00 | (code - 1), code - 1] = count
    for pc in (0x0B01, 0x0B02):
        expected["T", 0x0B01, pc, pc & 255] = COUNTS[token][1]
    for event, count in expected.items():
        if events[event] != count:
            raise ValueError(
                f"{name} expected {count} visits to {event}, got {events[event]}"
            )


def window(data, start, end):
    def records(engine):
        args = [1, 0, 0, 4, end, start]
        return subprocess.check_output(
            [circuit.OUT / ("library-" + engine), *map(str, args)],
            input=data,
            timeout=120,
        ).splitlines()

    trace = records("reference")
    if trace != records("edge") or trace[-1] != f"S {end} budget".encode():
        raise ValueError(f"Model disagreement or early exit through step {end}")
    return [
        line.split() for line in trace if line.startswith((b"R ", b"r ", b"w ", b"D "))
    ]


def check(token, write, fault, first):
    data = circuit.image("trainer") + " ".join(run(token)["contacts"]).encode()
    saved = window(data, write - 1, write)
    if [b"w", str(write).encode(), b"0e1e", b"%02x" % token, b"ff"] not in saved:
        raise ValueError("Missing address saved by the declaration")

    # The byte immediately before the popped address is the control
    # byte of F. It cannot be the final letter of an identifier.
    before = 0x0147 + token - 0xFD
    error = window(data, fault - 980, fault + 1140)
    expected = iter(
        [
            (b"w", before, 0x10),
            (b"w", 0x73, (before + 1) & 255),
            (b"R", 0x2A7A, 0x2A7F),
            (b"R", 0x0DB7, 0x2100),
            (b"r", before, 0x10),
            (b"R", 0x2114, 0x2116),
            (b"r", before + 1, 0),
        ]
    )
    event = next(expected)
    for row in error:
        if row[0] == b"D":
            continue
        if (row[0], int(row[2], 16), int(row[5 if row[0] == b"R" else 3], 16)) == event:
            event = next(expected, None)
    if event:
        raise ValueError(f"Unexpected spelling scan, missing {event}")

    lookup = window(data, first - 18, first + 480)
    if [b"r", str(first - 16).encode(), b"0e1e", b"%02x" % token, b"ff"] not in lookup:
        raise ValueError("The diagnostic did not read back the saved address")
    loads = [
        (int(r[2], 16), int(r[6].removeprefix(b"A="), 16))
        for r in lookup
        if r[0] == b"R" and r[2] in (b"0b71", b"0bbb", b"0a07", b"0b01")
    ]
    rom = circuit.image("trainer")
    size = rom[0x0B00 | ((token + 0xB5) & 255)]
    offset = rom[0x0B00 | (token - 1)]
    page, reader = (0x0A00, 0x0A07) if token <= 0xEE else (0x0B00, 0x0B01)
    first_two = [(reader, rom[page | ((offset + n) & 255)]) for n in range(2)]
    if token == 0xDF:
        output = bytes(
            int(row[2], 16) for row in lookup if row[0] == b"D" and int(row[1]) >= first
        )
        if not output.startswith(b"PR"):
            raise ValueError(f"PR characters missing on device five {output!r}")
    if loads[:4] != [(0x0B71, size), (0x0BBB, offset), *first_two]:
        raise ValueError(f"Unexpected table results {loads}")
    print(f"${token:02X} at $0E1E, length {size}, text starts at ${page | offset:04X}")


if __name__ == "__main__":
    check(0xDF, 91138, 264041, 705597)
    check(0xFD, 102495, 277097, 716337)
    check(0xFE, 102818, 277479, 716137)
    check(0xFF, 103193, 277929, 716017)
