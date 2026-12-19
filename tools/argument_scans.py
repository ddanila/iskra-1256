"""Bound the scan after passing a bare ALGOL function as the first argument."""

from .computed_goto import check_scan
from .reading_cases import TRAINER
from .trainer_cases import Case


def check(variant, first):
    control = TRAINER["formal-eval-" + variant]["source"]
    both = variant == "both"
    if control.count("(F)") != (2 if both else 1):
        raise ValueError("The parenthesized control changed")
    source = control.replace("(F)", "F")
    writes = check_scan(Case(variant, "a", source), first)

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
