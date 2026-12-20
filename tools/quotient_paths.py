"""Trace both selectors of the quotient split and the separate integer conversion."""

from .reading_stops import last_write, ordered_stops


def guide_quotient(name, rows, mark, trainer):
    sample = name.split("-")[1]
    if not trainer:
        return standard(name, sample, rows, mark)
    if sample in ("short", "tiny", "small", "decimal"):
        return assignment(name, sample, rows, mark)

    double = name.endswith("-d")
    copy_end(name, rows, mark, double)

    # Read each pair as (signed exponent header, leading BCD pair).
    expected = {
        "high": [(1, 0x53)],
        "negative": [(0x81, 0x53)],
        "sine": [(0, 0x10)],
        "angle": [(0x80, 0x10)],
        "long": [(3, 0x19)],
        "beyond": [(0x10, 0x15)],
        "whole": [(0, 0x90)],
        "above": [(0, 0x10)],
        "power": [(1, 0x11), (0, 0x50), (0, 0x50)],
        "even": [(1, 0x12), (0, 0x60), (0, 0x50)],
    }.get(sample, [(0x40, 0)])
    entries = [i for i, row in enumerate(rows) if row[0] == 0x0686]
    for j, (entry, (header, pair)) in enumerate(zip(entries, expected, strict=True)):
        power = j == 1
        operation = last_write(rows, 29, entry)
        mode = last_write(rows, 27, entry)
        if (
            rows[operation][0] != (0x04C6 if power else 0x0096)
            or rows[operation][-1] & 15 != 6
        ):
            raise ValueError(f"{name} changed operation selector")
        if rows[mode][0] != 0x020A or rows[mode][-1] & 15:
            raise ValueError(f"{name} changed mode")
        if power:
            mark(
                mode,
                "Keep mode zero",
                "A previous selector stored zero in A3.low. Adding two to A5 will leave this value in place.",
            )
            stop = ordered_stops(name, rows, mark, start=mode + 1)
            stop(
                0x02E4,
                "Read the power subcode",
                "Subcode ten selects the special divisor two. The operation nibble is still four.",
                dispatch=(0x02F0, 0xC5),
            )
            mark(
                operation,
                "Turn four into six",
                "ADDK.ST writes A5 back. The next group now starts with two. Dividing by two separates parity from the integer quotient.",
            )
        else:
            mark(
                operation,
                "Select integer division",
                "The packed selector supplies six. Six plus nine fits in four bits. Keep six in A5.low.",
            )
            mark(
                mode,
                "Select the remainder",
                "The branch and dispatch leave zero for A3.low. The quotient will be stored separately.",
            )
        stop = ordered_stops(name, rows, mark, start=entry - 3)
        stop(
            0x0232,
            "Follow slot six",
            "Slot $023A leads to a second dispatch at $03FA.",
            dispatch=(0x023A, 0xFA),
        )
        stop(
            0x03FA,
            "Enter the split",
            "The dispatch clears ACC. Its only normal slot is $03FC.",
            dispatch=(0x03FC, 0x86),
        )
        stop(
            0x0686,
            "Separate sign and scale",
            "Keep the numerator sign in B4 and extend bit six of both scales before subtracting.",
            dest=0x00DD,
        )
        if sample == "beyond":
            stop(
                0x06BC,
                "Run out of digits",
                "After pair $10 the pointer becomes $0F. The firmware clears the remainder even if the scale still has places left.",
                dest=0x00D1,
            )
        stop(
            0x06C7,
            "Keep the quotient header",
            f"A2 now holds ${header:02X}. The eight pairs are at $10…17, most significant pair last.",
            write=(26, header),
        )
        stop(
            0x06C9,
            "Choose the remainder",
            "Zero minus the mode did not borrow. The branch bypasses the path corresponding to П7 INT.",
            dest=0x06DB,
            acc=0,
        )
        stop(
            0x075C,
            "Write the quotient header",
            f"Save ${header:02X} at $0098 before copying any pairs.",
            write=(0x98, header),
        )
        last = 0x9F if double else 0x9C
        stop(
            0x075C,
            "Save the leading pair",
            f"The last pair saved is ${pair:02X} at ${last:04X}. B1 controls how many pairs precede it.",
            write=(last, pair),
        )
        stop(
            0x06E7,
            "Normalize the remainder",
            "The first group still holds the remainder. Restore its scale before skipping leading zeros.",
            dest=0x0682,
        )


def copy_end(name, rows, mark, double):
    final = 8 if double else 11
    i = next(i for i, row in enumerate(rows) if row[0] == 0x05A0)
    start = next(k for k in range(i - 1, -1, -1) if rows[k][0] == 0x025C)
    stop = ordered_stops(name, rows, mark, start=start)
    stop(
        0x025C,
        "Set the upper limit",
        "The previous store cleared ACC. The long group starts at $0F.",
        dest=0x00CE,
        acc=0,
    )
    stop(
        0x025E,
        "Copy down from pair fifteen",
        f"B1 is {final - 8}. Stop after the copy to ${final:02X}.",
        dest=0x0594,
        acc=0,
    )
    stop(
        0x059C,
        "Match the low three bits",
        "B1 and A0 now agree modulo eight. The test clears ACC.",
        dest=0x059E,
    )
    stop(
        0x05A0,
        "Double the last offset",
        f"Twice ${final:02X} gives ${2 * final:02X}. W1 sees carry out of bit three. Fetch the header instead of filling the group.",
        dest=0x05AA,
        acc=2 * final,
    )
    if [r[-4] for r in rows[start:i] if r[0] == 0x0595] != list(
        range(15, final - 1, -1)
    ):
        raise ValueError(f"{name} changed backwards copy")


def assignment(name, sample, rows, mark):
    stop = ordered_stops(name, rows, mark)
    algol = name.endswith("-a")
    mode = 2 if algol else 1
    stop(
        0x087A,
        "Set the conversion mode",
        f"Store {mode} in A3.low. This conversion does not divide by one.",
        acc=mode,
    )
    if sample == "decimal":
        stop(
            0x08BC,
            "Choose the precision check",
            "The scale is two. Check its low digit against the available precision.",
            dest=0x08E0,
        )
        stop(
            0x0902,
            "Compare the two assignments",
            "Mode two takes the alternate entry at $0950 and leaves the fraction."
            if algol
            else "Mode one continues to the fractional digit clear.",
            dest=0x0950 if algol else 0x0904,
        )
        return
    stop(
        0x08BF,
        "Exclude mode zero",
        "Subtracting a nonzero mode from zero borrows. Only that outcome reaches the scale test.",
        dest=0x08C1,
    )
    tiny = sample == "tiny"
    stop(
        0x08C5,
        "Test the scale",
        "Scale −2 goes straight to the clear."
        if tiny
        else "Adding one to the scale and masking the sign gives zero. Test the mode again.",
        dest=0x08C7 if tiny else 0x08D0,
    )
    if not tiny:
        stop(
            0x08D2,
            "Test the unchanged mode",
            f"{mode} minus one cannot borrow. W2 selects the same clear as the smaller magnitude.",
            dest=0x08C7,
            acc=mode - 1,
        )
    stop(
        0x08CE,
        "Make zero",
        "The first group has been cleared. Set its header to $40.",
        write=(34, 0x40),
    )


def standard(name, sample, rows, mark):
    stop = ordered_stops(name, rows, mark)
    if sample in ("exp", "sine", "angle"):
        header, pair = {"exp": (1, 0x53), "sine": (0, 0x10), "angle": (0x80, 0x10)}[
            sample
        ]
        stop(
            0x15BE,
            "Use the supplied divisor",
            "Selector six skips the INT setup. EXP divides by the stored ln(10). SIN uses the stored π after halving the angle.",
            dest=0x105C,
        )
        stop(
            0x109D,
            "Keep the quotient header",
            f"The sign and scale give ${header:02X}.",
            write=(26, header),
        )
        stop(
            0x109F,
            "Keep the remainder",
            "A3.low is zero. W2 chooses a paged copy.",
            dest=0x10B5,
            acc=0,
        )
        stop(
            0x10C4,
            "Save the header on page four",
            "BB supplies page four and B7 supplies $A0.",
            write=(0x4A0, header),
        )
        stop(
            0x124B,
            "Save the leading pair",
            f"The last pair is ${pair:02X}. The trainer uses page zero for this work.",
            write=(0x4A5, pair),
        )
        stop(
            0x10CF,
            "Continue with the remainder",
            "The first group is still available for the rest of the function.",
            acc=0,
        )
        return
    header = {
        "manual": 2,
        "minus": 0x82,
        "half": 0x80,
        "integer": 1,
        "unit": 0,
        "empty": 0x40,
        "small": 0x40,
        "below": 0x40,
        "end": 15,
        "large": 16,
        "square": 17,
    }[sample]
    stop(
        0x15C2,
        "Apply INT",
        "Call the special prefix before the common quotient routine.",
        dest=0x1055,
    )
    stop(
        0x1057,
        "Divide by one",
        "Fill the second group with $10 at $0F followed by zeros. Clear B3 for an exponent of zero.",
    )
    stop(
        0x105B,
        "Change the result mode",
        "Adding two to $14 selects mode six. The trainer has no identified equivalent of this prefix.",
        write=(27, 0x16),
    )
    stop(
        0x105C,
        "Start the common division",
        "With a divisor of one the integer quotient is the magnitude without its fraction. Save the original sign in B4.",
        dest=0x1C08,
    )
    if header in (15, 16, 17):
        stop(
            0x1092,
            "Exhaust all eight pairs",
            "After digit sixteen, clear the remainder. Any places left in B2 still count toward the quotient scale.",
            dest=0x1C20,
        )
    stop(
        0x109D,
        "Build the quotient header",
        f"A2 receives ${header:02X}. $40 represents an empty quotient.",
        write=(26, header),
    )
    stop(
        0x109F,
        "Keep the quotient",
        "Zero minus six gives $FA and clears W2. Continue into the whole-group copy.",
        dest=0x10A1,
        acc=0xFA,
    )
    stop(
        0x10A3,
        "Save the header",
        "The copy routine will use A2 as a page. Keep the header separately in RAM.",
        write=(0x5A, header),
    )
    stop(
        0x10A7,
        "Overwrite the remainder",
        "Copy $10…17 to $00…07. The most significant pair goes to $07.",
        acc=0x10,
        dest=0x1241,
    )
    stop(
        0x10AB,
        "Restore the header",
        f"Set B2 to ${header:02X} before returning directly to $15C4.",
        write=(34, header),
    )
    stop(
        0x10AC,
        "Return the integer",
        "The result has the original sign unless its magnitude was below one.",
        dest=0x15C4,
    )
