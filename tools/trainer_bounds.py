"""Follow subtraction, first and repeated loop tests through the 0114 table."""

from .reading_stops import ordered_stops, prior_byte


def guide_bounds(name, rows, mark):
    loop = name.startswith("bound-")
    fortran = name.endswith("-f")
    negative = "descend" in name
    overflow = "overflow" in name
    mode = 2 if loop else 1
    visits = [i for i, row in enumerate(rows) if row[0] == 0x328F]
    # The key distinction is the *source* of the subtrahend. In a DO the
    # initial pass compares the limit with the step and the next pass with
    # the updated variable. In a FOR the control value is fetched afresh.
    regular = {
        "bound-one-f": [(0x10, 0x10, 1), (0x10, 0x40, 0)],
        "bound-two-f": [(0x10, 0x20, 0)],
        "bound-descend": [(0x10, 0x20, 1), (0x10, 0x10, 1), (0x10, 0, 0)],
    }
    if loop:
        expected = regular.get(name)
        if expected is None:
            big = 0x90 if overflow else 0x80
            expected = (
                [(big, 0x10, int(overflow))]
                if fortran
                else [(0x10, big, int(overflow and not negative))]
            )
        if len(visits) != len(expected):
            raise ValueError(f"{name} changed the number of limit tests")
        for i, (limit, subtrahend, take) in zip(visits, expected, strict=True):
            if (prior_byte(rows, 7, i), prior_byte(rows, 15, i)) != (limit, subtrahend):
                raise ValueError(f"{name} changed the groups at $328F")
            if prior_byte(rows, 0x42, i) != (0x80 if negative else 0):
                raise ValueError(f"{name} changed the sign of the step")
    else:
        expected = [(0, 0, None)]
        if visits:
            raise ValueError(f"{name} unexpectedly tested a limit")

    for index, (limit, subtrahend, take) in enumerate(expected):
        equal = name in regular and limit == subtrahend
        end = visits[index + 1] if index + 1 < len(visits) else len(rows)
        start = visits[index - 1] if index else 0
        stop = ordered_stops(name, rows[:end], mark, start=start)
        if loop:
            if not index:
                stop(
                    0x3273,
                    "Initial pass",
                    "$42 was one. Leave the counter alone.",
                    dest=0x328A,
                )
            else:
                stop(
                    0x3273, "Next candidate", "$42 was zero. Add the step.", dest=0x3275
                )
                stop(
                    0x3277,
                    "Write the counter",
                    "Store even the first out-of-range value.",
                    dest=0x3F7C,
                )
            if fortran:
                stop(
                    0x3C2F,
                    "Swap the groups",
                    ("The updated counter" if index else "The step")
                    + " moves into the second group. Reload the limit at $3C31.",
                    dest=0x6E9,
                )
            else:
                stop(
                    0x3DB3,
                    "Fetch the counter",
                    "Read the current control variable into the second group.",
                    dest=0x3258,
                )
            stop(
                0x328F,
                "Limit minus operand",
                f"The leading pairs are ${limit:02X} and ${subtrahend:02X}. Enter one ADDI earlier than A−X.",
                dest=0x32F6,
            )
        else:
            stop(
                0x3DA2,
                "Change the right sign",
                "X is negative. B2 loses bit seven before entering the shared adder.",
                write=(0x22, 0x3F),
            )
            stop(
                0x3D97,
                "A minus X",
                "Use the same entry as an ordinary sum.",
                dest=0x32F8,
            )
        stop(
            0x32FB,
            "Enter П10",
            f"Send ${mode}0 across the bank boundary.",
            acc=mode << 4,
            dest=0x847,
        )
        stop(
            0x852,
            "Keep the operation",
            "The high digit will also index the diagnostic row. Low four means direct return.",
            write=(0x1B, mode * 16 + 4),
        )
        stop(
            0x854,
            "Select the sign change" if loop else "Add directly",
            "Flip B3 and join the adder."
            if loop
            else "The sign already changed at $3DA2.",
            dispatch=(0x856 + mode, 0x86 if loop else 0x8A),
        )
        if overflow:
            stop(
                0x3D8,
                "Scale crosses the limit",
                "The carry needs a new leading digit. The scale goes from 63 to 64.",
                write=(0x22, 0x40),
            )
            stop(
                0x66C,
                "Outside the scale range",
                "Adding $C0 and keeping bits six and seven gives zero.",
                dest=0x67F,
            )
            stop(
                0x2F3,
                "Use the operation row",
                "Zero minus A3.low borrows. A function index would use the other row.",
                dest=0x2F8,
            )
            stop(
                0x59,
                "Read the error number",
                f"$0047 + {mode} gives ${0x47 + mode:04X}. Both neighboring bytes are $4C.",
                slot=(0x47 + mode, 0x4C),
            )
            stop(
                0x5B,
                "Report 0114",
                "Print $4C in octal, then set $5E and clear $60.",
                dest=0x214D,
                acc=0x4C,
            )
            stop(
                0x2143,
                "Record the error",
                "The caller will still run.",
                write=(0x5E, 1),
            )
            stop(
                0x2145,
                "Clear the mode",
                "Return through $005D and $02FA.",
                write=(0x60, 0),
            )
            stop(
                0x2FA, "Resume the expression", "Merge the numeric types.", dest=0x32FD
            )
        elif equal:
            stop(
                0x9D6,
                "The difference is zero",
                "After $0678 the mode-four check returns directly.",
                dest=0x32FD,
            )
        else:
            stop(
                0x7F1,
                "Direct return",
                "A3.low was four. Skip the diagnostic.",
                dest=0x32FD,
            )
        stop(
            0x32FF,
            "Back in П9",
            "Test the difference." if loop else "Resume operator precedence.",
            dest=0x3291 if loop else 0x3D99,
        )
        if not loop:
            base = 0xFE if fortran else 0xED
            value = (0x10, 0, 0, 0x40) if overflow else (0x90, 0, 0, 0x3F)
            stop(
                0x3E55,
                "Commit the first pair",
                "The error did not cancel assignment."
                if overflow
                else "The leading digit is nine.",
                write=(base, value[0]),
            )
            stop(
                0x3E83,
                "Commit the header",
                f"A at ${base:04X} now contains {bytes(value).hex(' ').upper()}.",
                write=(base + 3, value[-1]),
            )
            if tuple(prior_byte(rows, base + j, len(rows)) for j in range(4)) != value:
                raise ValueError(f"{name} changed the assignment")
            continue
        if overflow or equal:
            stop(
                0x99A,
                "Check the leading pair",
                "B2 is $40. Only $00 in the leading pair makes this zero.",
                read=(7, 0x10 if overflow else 0),
            )
        stop(
            0x3293,
            "Include equality" if equal else "Check direction",
            "The leading pair was zero. Accept this endpoint."
            if equal
            else "Add the saved step sign to the result header, then test bit seven.",
            dest=0x329C if equal else 0x3295,
        )
        stop(
            0x329D,
            "Replace the saved sign",
            f"Set the loop flag to {take}. A pending diagnostic can still stop execution.",
            write=(0x42, take),
        )
        if fortran:
            stop(
                0x3C42,
                "DO decision",
                "One selects the pointer route. Zero unwinds the stack.",
                dest=0x3CDB if take else 0x3C44,
            )
        else:
            stop(
                0x385F,
                "FOR decision",
                "One advances pointer two. Zero takes the stack route.",
                dest=0x3865 if take else 0x3861,
            )
