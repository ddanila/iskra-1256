"""Follow the matching selector programs from dispatch to assignment."""

from .numerics import decode
from .reading_stops import ordered_stops, prior_byte

# Function names follow the trainer spellings up to LN. ГР and РГ are
# the П7 keys. An identical directory column is not evidence of a trainer key.
COLUMNS = "arcsin arccos arctan sh ch th sqrt exp sin cos tan ln degrees radians".split()
OFFSETS = bytes.fromhex("58 5E 68 A5 A5 A5 00 A5 26 23 27 90 12 1C")
CONTROLS = bytes.fromhex("07 17 07 10 11 13 13 12 0C 1C 08 00 00 10")
# The later A4 lookup may also include the incoming ACC.
CONTINUATIONS = {
    "sh": (0x00, 0xC6),
    "ch": (0x01, 0xC7),
    "sh-negative": (0x10, 0x93),
    "sh-positive": (0x10, 0x93),
    "ch-positive": (0x11, 0x93),
    "ch-negative": (0x12, 0x93),
    "th-positive": (0x13, 0xC0),
    "th-negative": (0x16, 0xBF),
}
HEADERS = {
    "001": 0x7D, "1": 0x7F, "edge": 0x7E, "minus": 0xFE, "01": 0x7E,
    "zero": 0x40, "positive": 0x02, "negative": 0x82, "half": 0x7F,
}


def guide_scientific(name, rows, mark, trainer):
    sample = name.split("-", 1)[1].removesuffix("-f")
    function, _, value = sample.partition("-")
    index = COLUMNS.index(function)
    offset, control = OFFSETS[index], CONTROLS[index]
    header = HEADERS[value] if value else 0
    scale = header & 127
    small = 64 <= scale < 127
    stop = ordered_stops(name, rows, mark)
    if trainer:
        stop(0x3A4D, "Function number",
             f"П9 sends {index} to П10. The argument header is ${header:02X}.",
             dest=0x0847, acc=index)
        stop(0x085E, "Directory call",
             "The unsigned index fits through fourteen. Return here via $0860.",
             dest=0x005F, acc=index)
    else:
        stop(0x1BF1, "Enter bank one",
             f"Subtract A3.low from A5.low to select column {index}.",
             dest=0x3A6B, acc=0)
    stop(0x64 if trainer else 0x3A70, "Stream offset",
         f"B5 will receive ${offset:02X} relative to " + ("$0103." if trainer else "$3900."),
         slot=((0x18 if trainer else 0x3A00) + index, offset))
    stop(0x69 if trainer else 0x3B1F, "Starting half",
         f"Control ${control:02X} selects the {'low' if control & 16 else 'high'} half unless the scale test replaces it.",
         slot=((0x28 if trainer else 0x3B00) + index, control))
    stop(0x6D if trainer else 0x3B23, "Argument header",
         f"Mask the sign of ${header:02X} to get ${scale:02X}. The next two additions wrap separately.",
         read=(34, header))
    join = 0x87 if trainer else 0x3B3D
    replace = 0x81 if trainer else 0x3B37
    stop(0x74 if trainer else 0x3B2A, "Second carry",
         "No carry. Check for SH and TH." if small else "Carry. Keep the directory values.",
         dest=(0x76 if trainer else 0x3B2C) if small else join)
    if small:
        stop(0x79 if trainer else 0x3B2F, "Compare with three",
             "SH starts with zero in ACC." if index == 3 else "Test for TH next.",
             dest=replace if index == 3 else (0x7B if trainer else 0x3B31))
        if index != 3:
            stop(0x7E if trainer else 0x3B34, "Compare with five",
                 "TH adds one to the bias." if index == 5 else "CH keeps its original pair.",
                 dest=replace - 1 if index == 5 else join)
        if index in (3, 5):
            control = 0x19 if index == 3 else 0x1A
            offset = 0xCA
            stop(replace + 2, "Replace the control",
                 f"Save ${control:02X} in A4. The store clears ACC, so ORI produces $CA for both functions.",
                 write=(28, control))
            stop(replace + 5, "Replace the offset",
                 "Use byte $CA of the stream. Its low digit comes first.",
                 write=(37, offset))

    # Check that the selected pair survived the different prologues.
    first = next(i for i, r in enumerate(rows) if r[0] == (0x1F5 if trainer else 0x39F1))
    if prior_byte(rows, 28, first) != control or prior_byte(rows, 37, first) != offset:
        raise ValueError(f"{name} changed selector setup")
    slot = (0x103 if trainer else 0x3900) + offset
    pair = rows[first][8]
    low = bool(control & 16)
    digit = pair & 15 if low else pair >> 4
    stop(0x1F5 if trainer else 0x39F1, "First selector pair",
         f"Read ${pair:02X} at ${slot:04X}. Take the {'low' if low else 'high'} digit and "
         + ("advance B5." if low else "leave B5 unchanged."), slot=(slot, pair))
    stop(0x96 if trainer else 0x3B54, "First operation",
         f"Replace the function number with ${digit:X}. Adding nine "
         + ("carries through bit three." if digit >= 7 else "keeps mode zero."), acc=digit)

    if name.startswith("hyper-"):
        if small and index in (3, 5):
            continuation = (control, 0xD1 if index == 3 else 0xD2)
        else:
            continuation = CONTINUATIONS[sample if value in ("negative", "positive") else function]
        column, result = continuation
        stop(0x41B if trainer else 0x3EB8, "Select a continuation",
             f"Offset ${column:02X} supplies ${result:02X} to B5. Clear the high digit of A4.",
             slot=((0x400 if trainer else 0x3E00) + column, result))
    if name == "math-radians":
        # The second dividend contains the minutes and the seconds
        # separated by a decimal point. Verify all pairs before rounding.
        splits = [i for i, row in enumerate(rows) if row[0] == 0x105C]
        exits = [i for i, row in enumerate(rows) if row[0] == 0x109D]

        def pairs(end, i):
            return bytes(prior_byte(rows, a, i) for a in range(end, end - 8, -1)).hex()

        parts = [
            ("2062648062000000", 5, "3437", "448062", "arcseconds"),
            ("3437448062000000", 3, "57", "17448062", "minutes and seconds"),
        ]
        for i, j, (number, scale, integer, remainder, unit) in zip(splits, exits, parts, strict=True):
            if (prior_byte(rows, 34, i) != scale or prior_byte(rows, 35, i) != 1
                    or pairs(7, i) != number or pairs(15, i) != "6000000000000000"
                    or pairs(23, j) != integer.ljust(16, "0")
                    or pairs(7, j) != remainder.ljust(16, "0")):
                raise ValueError(f"{name} changed the division of {unit}")
            stop(0x15BE, "Divide by 60", f"Split the {unit} with B3 = 1.", dest=0x105C)
            stop(0x109D, f"Keep {integer}",
                 "Save the quotient separately at $04A0. The first group holds the remainder.",
                 write=(26, len(integer) - 1))
            stop(0x10D1, "Restore the scale",
                 f"Adding back one gives {remainder[:2]}.{remainder[2:]}.",
                 write=(34, 1))
    if value in ("negative", "positive") and index != 5:
        stop(0x13DC, "Scale failure",
             "Enter with seven already accumulated. The remaining increments add 21.", acc=7)
        stop(0x715, "Error 28", "Report the failure without assigning А00.", write=(46, 28))
        if any(row[0] == 0x1791 for row in rows):
            raise ValueError(f"{name} assigned after a range failure")
        return

    exit_pc = 0x7F0 if trainer else 0x3AB1
    end = next(i for i, r in enumerate(rows[first:], first) if r[0] == exit_pc)
    digits = bytes(prior_byte(rows, a, end) for a in range(7, 4 if trainer else 3, -1))
    header = prior_byte(rows, 34, end)
    stored = digits + bytes([header]) if trainer else bytes([header]) + digits[::-1]
    result = decode("trainer" if trainer else "p7", stored)
    stop(exit_pc, "Leave the selector loop",
         f"Group zero begins {digits.hex(' ').upper()} with B2 = ${header:02X}. "
         + ("Pop the first return address." if trainer else "Send $C0 to BF through $151F."),
         dest=0x860 if trainer else 0x3AB3, acc=0)
    if trainer:
        stop(0x860, "Back to П9", "Return to the expression dispatch.", dest=0x3A4F)
    else:
        stop(0x151F, "Statement flags", "Clear A3.low and reset the page.", write=(47, 192))
        stop(0x152A, "Resume by dispatch",
             "The next statement byte selects $1B56. There is no return to $1BF3.", dest=0x1B56)
        if any(r[1] == 0x1BF3 for r in rows[first:]):
            raise ValueError(f"{name} changed evaluator exit")
    sites = (0x3E55, 0x3E83) if trainer else (0x1791,)
    writes = [(i, row) for i, row in enumerate(rows) if i > end and row[0] in sites]
    base = writes[0][1][-4]
    for j, ((_, row), byte) in enumerate(zip(writes, stored, strict=True)):
        if row[-5] != 1 or row[-4] != base + j or row[-1] != byte:
            raise ValueError(f"{name} changed assignment at ${base+j:04X}")
    mark(writes[-1][0], "Finish the assignment",
         f"At ${base:04X} the bytes {stored.hex(' ').upper()} represent {result:f}. "
         + ("The header comes last." if trainer else "The header came first. Compare the display precision."))
