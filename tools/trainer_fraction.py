"""Follow the arithmetic continuation reached by a negative fractional tail.

DECIMAL_GUARD is the first retirement not covered by the paired traces.
The three loop cases include two full periods each. They do not end at a
keyboard wait and therefore do not belong in the completed-session audit.
"""

from .reading_stops import last_write, ordered_stops
from .trainer_cases import Case, algol

DECIMAL_GUARD = (0x03EA, 0x36)
PERIODS = {
    # One-based first step, length in retirements.
    "tail-columns": (134420, 71869),
    "tail-zero": (193680, 242),
    "tail-link": (190213, 261),
}


def examples():
    from .trainer_prefixes import Prefix

    def case(name, value, before=""):
        source = algol(
            before + f"A:=ENTIER(-{value}.01)", "REAL A,X;" if before else "REAL A;"
        )
        return Case(name, "a", source, keys="<D-RUN><DISPLAY>")

    def limit(name, focus):
        start, length = PERIODS[name]
        return start + 2 * length - focus

    yield Prefix(
        case("tail-shift", 100),
        139675,
        0x05E6,
        0x0523,
        0x05E7,
        "Shift the table digit A into the subtraction",
        139934 - 139675,
        table=10,
        guard=DECIMAL_GUARD,
    )
    yield Prefix(
        case("tail-columns", 10000),
        134485,
        0x05E6,
        0x059B,
        0x05E7,
        "Read instructions down the constant columns",
        limit("tail-columns", 134485),
        table=7,
    )
    yield Prefix(
        case("tail-zero", 10000, "X:=2.*3.;"),
        193438,
        0x01F5,
        0x0102,
        0x01F6,
        "Wrap the selector before the first packed pair",
        limit("tail-zero", 193438),
        table=0,
    )
    yield Prefix(
        case("tail-link", 1234567, "X:=1+2;"),
        190023,
        0x2919,
        0x291C,
        0x29BE,
        "Read the fifth saved pair as a class",
        limit("tail-link", 190023),
    )


def verify_period(name, rows):
    """Compare every retirement, access, return slot and RAM byte across two turns."""
    start, length = PERIODS[name]
    a = start - 1
    b = a + length
    if len(rows) != b + length + 1 or rows[a:b] != rows[b:-1] or rows[-1] != rows[a]:
        raise ValueError(f"{name} changed the period of the trace")
    ram = bytearray(4096)
    stack = [None] * 16
    initial = None
    for i, row in enumerate(rows):
        if i in (a, b, b + length):
            state = bytes(ram), tuple(stack), row[0], row[3], row[5]
            if initial is None:
                initial = state
            elif initial != state:
                raise ValueError(f"{name} changed state at step {i + 1}")
        kind = row[2]
        if i >= a and kind > 4:
            raise ValueError(f"{name} performs I/O inside the loop")
        if kind == 1:
            stack[row[5]] = row[0] + 2
        k = 7 if kind < 3 else 9 if kind < 5 else 10
        for j in range(k, len(row), 5):
            if row[j] == 1:
                ram[row[j + 1]] = row[j + 4]


def enter_tail(name, rows, mark, scale, count=0, high=0):
    stop = ordered_stops(name, rows, mark)
    header = 128 + scale
    mode = high | ((4 - header) & 15)
    stop(
        0x0949,
        "Enter the branch operand",
        f"The first fractional digit is zero. A later pair is nonzero. Call $0808 with B2 = ${header:02X}.",
        dest=0x0808,
        acc=0,
    )
    stop(
        0x0808,
        "Negate the header",
        "This byte also gives the destination of the branch at $0807. Here it subtracts B2 from zero.",
        read=(34, header),
    )
    stop(
        0x080A,
        "Select a continuation",
        f"Add four and store only the low digit. A3 becomes ${mode:02X}. Its high digit survives.",
        write=(27, mode),
    )
    stop(
        0x0813,
        "Read the old leading digit",
        "The previous calculation left one in the high digit at $0F. The first decrement will give zero."
        if count
        else "The leading digit at $0F is zero. The first decrement wraps to $FF.",
        write=(46, count),
    )
    stop(
        0x0826,
        "Skip multiplication" if count else "Begin multiplication",
        "The count is already zero."
        if count
        else "BE is $FF. The call at $0836 begins the first product.",
        dest=0x0828 if count else 0x0836,
    )
    return stop


def guide_products(name, rows, mark):
    from .reading_cases import TRAINER

    scale, first, final = {
        "fraction-million": (6, 10, 252),
        "fraction-seven": (6, 9, 251),
        "fraction-hundred-million": (8, 7, 255),
        "fraction-nine": (8, 7, 254),
    }[name]
    stop = enter_tail(name, rows, mark, scale)
    add = scale == 6
    slot, target = (0x07E8, 0x0730) if add else (0x07E6, 0x0702)
    stop(
        0x07D8,
        "Read the DISPATCH opcode" if add else "Read the DISPATCH page",
        "Index fourteen reads $30 from $07E8. Enter the addition after ADDK 3."
        if add
        else "Index twelve reads $02 from $07E6. Enter the test after the instruction that would set A0 from B1.",
        dispatch=(slot, target & 255),
        dest=target,
    )
    if add:
        stop(
            0x0730,
            "Enter with zero",
            "Clear A1.high. The XOR at $0732 now selects group $08.",
            acc=0,
        )
        stop(
            0x0738,
            "Add the second group",
            "B3 started at $FF. Add $08…0F to $00…07 two hundred and fifty-five times, dropping each overflow.",
            acc=8,
        )
        stop(
            0x073D,
            "Finish the additions",
            "The last decrement borrowed. B3 is back at $FF.",
            dest=0x0838,
        )
    else:
        stop(
            0x0704,
            "Inspect offset $FF",
            "A0 still holds $FF. The byte here gives no carry when its high digit is added to eleven.",
            read=(255, 0),
        )
        stop(
            0x0725,
            "Start a fill at $FF",
            "Clear $FF down through $F8. This copy leaves the product at $00…07 alone.",
            write=(255, 0),
        )
        stop(
            0x072E,
            "Leave the fill",
            "A0 stops at $F7. The caller immediately replaces it.",
            dest=0x0838,
        )
    stop(
        0x066C,
        f"Report product {first}",
        "Adding $C0 to B2 and masking with $C0 gave zero. B2 was in $40…7F. This bypasses the mode dispatch.",
        dest=0x067F,
    )
    stop(
        0x0059,
        "Select error 0115",
        "A3.low was nonzero. A3.high was zero, so the power diagnostic reads the very first slot. $4D is octal 115.",
        slot=(0x47, 0x4D),
    )
    stop(
        0x2143,
        "Flag the error",
        "Set $5E to one. The firmware still has to return through the arithmetic calls.",
        write=(0x5E, 1),
    )
    stop(
        0x02FA,
        "Resume inside the loop",
        "The error path returns to exactly the same instruction as the arithmetic continuation.",
        dest=0x0838,
    )
    stop(
        0x083F,
        "Replace the saved scale",
        "A4 now holds $10, so the next product uses that value in B3.",
        write=(35, 16),
    )
    errors = [i for i, r in enumerate(rows) if r[0] == 0x0059]
    products = [i for i, r in enumerate(rows) if r[0] == 0x0836]
    returns = [i for i, r in enumerate(rows) if r[1] == 0x0838]
    if (
        len(errors) != TRAINER[name]["diagnosticCount"]
        or len(products) != 255
        or len(returns) != len(products)
        or not products[first - 1] < errors[0] < returns[first - 1]
        or not products[final - 1] < errors[-1] < returns[final - 1]
    ):
        raise ValueError(f"{name} changed product count or diagnostic position")
    mark(
        errors[-1],
        f"Last error on product {final}",
        f"This is the last of {len(errors)} reports. The CRT retains only the last eight.",
    )
    stop = ordered_stops(name, rows, mark, start=returns[-1])
    stop(
        0x0826,
        "Finish the product count",
        "The test borrows after the final decrement to zero.",
        dest=0x0828,
    )
    stop(
        0x0835,
        "Return through the original call",
        "Resume after the alternate call. A0 now holds $FF.",
        dest=0x094B,
    )
    stop(
        0x092B,
        "Leave the conversion",
        "Return to the execution reader. The error flag survives.",
        dest=0x3A48,
    )


def guide_prefix(prefix, rows, mark):
    name = prefix.case.name
    if name == "tail-link":
        stop = enter_tail(name, rows, mark, 6, 1, 0x10)
        before = last_write(rows, 0xFF, 189454 - 1)
        if rows[before][0] != 0x223F or rows[before][-1] != 0xEE:
            raise ValueError(f"{name} lost the original destination")
        mark(
            before,
            "Save the destination",
            "The assignment expects to store the number at $00EE. This low byte of its destination is at $00FF.",
        )
        stop(
            0x094C,
            "Redirect the store",
            "Rounding left A0 at $FF. Clearing the low digit there changes $EE to $E0.",
            write=(255, 0xE0),
        )
        stop(
            0x0725,
            "Wrap to zero",
            "The high digit E triggered a carry past offset $FF. Store one at $00.",
            write=(0, 1),
        )
        stop(
            0x2133,
            "Use the changed address",
            "Read $E0 from the saved reference. Pointer seven will take the modified low byte.",
            read=(255, 0xE0),
        )
        stop(
            0x221C,
            "Set the destination",
            "The address at $74…75 is now $00E0.",
            write=(0x75, 0xE0),
        )
        for index, value in enumerate((0x12, 0x34, 0x56, 0x70, 0x10, 0)):
            stop(
                0x3E55,
                f"Store pair {index + 1}",
                f"Write ${value:02X} at ${0xE0 + index:04X} over program text. The next execution scan starts at $E2.",
                write=(0xE0 + index, value),
            )
        stop(
            0x3E83,
            "Save the header",
            "Write the signed exponent after the six pairs.",
            write=(0xE6, 0x86),
        )
        stop(
            0x2133,
            "Read the fifth pair",
            "The execution cursor has advanced to $00E4. The fifth pair now supplies a class and low digit.",
            read=(0xE4, 0x10),
        )
        stop(
            0x2919,
            "Enter class one",
            "The reference is $1000. Both bytes are beyond 4 KiB.",
            dispatch=(0x291C, 0xBE),
        )
        stop(
            0x2133,
            "Read outside installed RAM",
            "The uninstalled byte at $1000 reads as zero.",
            unmapped_read=(0x1000, 0),
        )
        stop(
            0x2133,
            "Form address zero",
            "The next byte also reads as zero.",
            unmapped_read=(0x1001, 0),
        )
        stop(
            0x2133,
            "Read the carry",
            "One at offset zero gives $0100. Read $1010 there and follow another unmapped link to zero.",
            read=(0, 1),
        )
        stop(
            0x2133,
            "Read $0100",
            "Each byte is $10. They lead outside installed RAM again.",
            read=(256, 16),
        )
        stop(
            0x2133,
            "Read $1010",
            "This pair reads as zero. The next address is $0000.",
            unmapped_read=(0x1010, 0),
        )
    elif name == "tail-shift":
        stop = enter_tail(name, rows, mark, 2)
        stop(
            0x07D8,
            "Return in mode two",
            "Index two continues through the sign check.",
            dispatch=(0x07DC, 0xE5),
        )
        stop(
            0x05E6,
            "Read the nondecimal pair",
            "A1 is $23. Read $0A from the short columns.",
            slot=(0x523, 10),
        )
        stop(
            0x05E7,
            "Write the marker",
            "The byte goes into $0F. The following column reads use stride eleven.",
            write=(15, 10),
        )
        stop(
            0x05E7,
            "Supply the other digit",
            "Column $44 gives $15. The low digit five will survive in $0C.",
            write=(12, 0x15),
        )
        stop(
            0x0784,
            "Fetch digit A",
            "Take the low digit of $0A at offset $0F.",
            read=(15, 10),
        )
        stop(
            0x0785,
            "Combine A and five",
            "Replace the high digit at $0C. The new pair is $A5.",
            write=(12, 0xA5),
        )
        mark(
            prefix.end - 1,
            "Last matching retirement",
            "ORI selects group $08. The next decimal subtraction at $03EA needs digit A. The circuit model stops before it retires.",
        )
        return
    else:
        zero = name == "tail-zero"
        stop = enter_tail(name, rows, mark, 4, high=0x30 if zero else 0)
        stop(
            0x07D8,
            "Read slot zero",
            "The product returns through the decimal selector at $0094.",
            dispatch=(0x07DA, 0xE2),
        )
        if zero:
            stop(
                0x01F3,
                "Start with $FF",
                "B5 holds $FF. Adding three in a byte gives two.",
                read=(37, 255),
            )
            stop(
                0x01F5,
                "Read the byte before the pairs",
                "TABLE reads zero from $0102. The selector has wrapped below the usual first pair.",
                slot=(0x102, 0),
            )
            stop(
                0x0096,
                "Use the high digit",
                "A5.low becomes zero. A4.high alternates between eight and nine. Neither value can select the low digit.",
                acc=0,
            )
        else:
            stop(
                0x05E6,
                "Begin at column $64",
                "A2 holds eleven. Advance the source by that much for each descending destination.",
                slot=(0x564, 0x26),
            )
            stop(
                0x05E6,
                "Read a mask as data",
                "After $64, $6F, $7A, $85 and $90 comes $9B. Here the operand of ANDI supplies $07.",
                slot=(0x59B, 7),
            )
            stop(0x05E7, "Store the mask", "Save $07 as a pair at $0A.", write=(10, 7))
            stop(
                0x05E6,
                "Read the BW1 opcode as data",
                "A later sweep reaches the end of the range at $05CC. The next byte is not used by this reader here.",
                slot=(0x5CC, 0x2D),
            )
    start, length = PERIODS[name]
    if name != "tail-link":
        mark(
            start - 1,
            "Start of the repeated state",
            "The following full period repeats with the same registers, RAM and return stack.",
        )
    mark(
        start + length - 1,
        "Repeat the state",
        f"The same state has returned after {length:,} instructions. Compare the next turn through the end of the recording.",
    )
