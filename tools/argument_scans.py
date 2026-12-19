"""Bound the scan after passing a bare ALGOL function as the first argument."""

from . import circuit_library as circuit
from .computed_goto import check_scan
from .reading_cases import TRAINER
from .trainer_cases import Case


def read_sequence(address, hex_bytes):
    return [("r", address + k, v) for k, v in enumerate(bytes.fromhex(hex_bytes))]


def first_argument(case, first):
    # The binding writes through a pair of identical pointers. Two zero
    # class digits then admit complete seven-byte returns from unrelated data.
    trace = circuit.trainer_window(case, first - 7700, first)
    circuit.expect_events(
        trace,
        ("w", 0xFFB, 0x1B),
        ("w", 0xFFA, 1),
        ("w", 0xFF9, 0x21),
        ("w", 0xFF8, 0),
        ("R", 0x3BDC, 0x2064),
        ("w", 0xFF0, 0),
        ("w", 0xFEF, 0x2B),
        ("w", 0xFEE, 1),
        ("w", 0xFED, 0x0C),
        ("w", 0xFED, 0x2B),
        ("w", 0xFEC, 1),
        ("R", 0x3C96, 0x3C98),
        *read_sequence(0xFEC, "01 2B 01 2B 00"),
        ("R", 0x39A4, 0x3A00),
        *read_sequence(0xFF1, "0C 00 DB 28 05 01 28"),
        ("r", 0xDA, ord("T")),
        ("r", 0xDF, 0xAC),
        ("r", 0xFF8, 0),
        ("R", 0x39A4, 0x3A00),
        *read_sequence(0xFF9, "21 01 1B 99 00 85 00"),
        *read_sequence(0x11A, "FC FF 00 00"),
    )


def both_arguments(case, first):
    # Check that the grammar address survives. A distant matching $84
    # alone would not tell us who put it there.
    early = circuit.trainer_window(case, 246978, 264850)
    circuit.expect_events(
        early,
        ("R", 0x258B, 0x215B),
        ("w", 0xFE8, 0x84),
        ("w", 0xFE7, 5),
        ("R", 0x3BDC, 0x2064),
        ("w", 0xFED, 0x0C),
        ("R", 0x3BDC, 0x2064),
        ("w", 0xFEC, 0),
        ("w", 0xFEB, 0x2F),
        ("w", 0xFEA, 1),
        ("w", 0xFE9, 4),
        ("R", 0x3A61, 0x2A92),
        ("r", 0x132, 0),
    )
    if [r[3] for r in early if r[0] == b"w" and r[2] == b"0fe8"] != [b"84"]:
        raise ValueError("The saved grammar offset did not survive")
    search = circuit.trainer_window(case, 264850, first)
    if any(row[0] == b"w" and row[2] == b"0fe8" for row in search):
        raise ValueError("The scanner overwrote the grammar offset")
    circuit.expect_events(
        search,
        ("r", 0xFE7, 5),
        ("r", 0xFE8, 0x84),
        ("R", 0x3A63, 0x20B7),
        *read_sequence(0xFE8, "84 04"),
        ("w", 0xFEA, 1),
        ("w", 0xFEB, 0x2F),
        *read_sequence(0xFEC, "00 0C"),
        *read_sequence(12, "00 00"),
    )


def class_one():
    # Keep both the extra declaration and the semicolon before END.
    base = TRAINER["revisit-two"]
    source = (
        base["source"]
        .replace("REAL W;", "REAL W,X;")
        .replace("ВЫВОД(Z,W) END", "ВЫВОД(Z,W); END")
    )
    case = Case("revisit-with-X", "a", source, keys=base["keys"])
    first = 444691
    trace = circuit.trainer_window(case, 443800, first)
    circuit.expect_events(
        trace,
        ("w", 0xCB, 0x88),
        ("r", 0xCB, 0x88),
        ("R", 0x3A63, 0x20B7),
        ("r", 0xCB, 0x88),
        ("r", 0xCC, 0x95),
        ("R", 0x360D, 0x364F),
        ("r", 0xCF, 0x10),
        ("R", 0x2919, 0x29BE),
        ("r", 0xD0, 1),
        ("w", 0x6E, 0x10),
        ("w", 0x6F, 1),
    )
    circuit.check_unmapped_pair(trace, 0x1001)
    check_scan(case, first)


def check(variant, first):
    control = TRAINER["formal-eval-" + variant]["source"]
    both = variant == "both"
    if control.count("(F)") != (2 if both else 1):
        raise ValueError("The parenthesized control changed")
    source = control.replace("(F)", "F")
    case = Case(variant, "a", source)
    if both:
        both_arguments(case, first)
    else:
        first_argument(case, first)
    writes = check_scan(case, first)

    # Look back from the first stable cycle. After P(F,F) the preceding
    # cycle still changes RAM. It reads a link through $000C first.
    if both:
        expected = {0x6B: [0xEC, 0xED, 0xEE], 0x6F: [0xED, 0x0C, 0x0D, 0, 1]}
    else:
        expected = {
            0x66: [0x10],
            0x67: [0xFE, 0xFF, 0],
            0x6B: [0x1C, 0x1D, 0x1E],
            0x6F: [0x1D, 0, 1],
        }
    for offset, tail in expected.items():
        if writes[offset][-len(tail) :] != tail:
            raise ValueError(f"{variant} unexpected pointer writes at ${offset:02X}")


if __name__ == "__main__":
    check("first", 282433)
    check("next", 282059)
    check("both", 404999)
    class_one()
