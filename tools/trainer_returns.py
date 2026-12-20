"""Translation of RETURN before and after the terminal statement of a DO."""

from .reading_cases import TRAINER
from .reading_stops import last_write, ordered_stops, prior_byte
from .trainer_cases import Case
from .trainer_periods import PERIODS
from .trainer_units import word


def open_loops():
    from .trainer_prefixes import Prefix

    # Start with exactly the same unit headings as the completing inputs.
    # Send the keyword contact with no later ENTER, end marker or RUN.
    for suffix, focus, intervening, title in (
        ("main-early", 54896, "", "RETURN in the main program"),
        ("main-inside", 57128, "1", "Number the RETURN itself"),
        ("main-inner", 92197, "DO2J=1,2\n", "Two open DO loops"),
        (
            "main-outer",
            106982,
            "DO2J=1,2\n2CONTINUE\n",
            "Only the outer DO remains open",
        ),
        ("main-back", 91212, "IF(I<2)GO TO1\n", "An extra reference to the DO label"),
        ("sub-early", 94164, "", "An uncalled subroutine"),
        ("call-early", 112340, "", "A subroutine called from the main program"),
        ("call-inside", 114572, "1", "Number the RETURN in the subroutine"),
        ("call-logical", 137496, "IF(I=1)", "A condition true on the first turn"),
        ("call-never", 138679, "IF(I<0)", "A condition false on both turns"),
        ("fun-early", 214442, "", "A function after assigning its result"),
        ("call2-early", 161913, "", "A subroutine with an argument"),
    ):
        name = "route-" + suffix
        control = "route-" + suffix.split("-")[0] + "-after"
        source, end = TRAINER[control]["source"].split("1CONTINUE\n")
        if not source.endswith("DO1I=1,2\n") or not end.startswith("RETURN\n"):
            raise ValueError(f"{name} control changed")
        start, length = PERIODS[name]
        yield Prefix(
            Case(name, "f", "", keys=source + intervening + "RETURN"),
            focus,
            0x2D02,
            0x2D0E,
            0x2D94,
            title,
            start + 2 * length - focus,
        )


def guide_return(name, rows, mark, prefix=None):
    """Check record addresses and tags before following the two exits."""
    action = next(i for i, row in enumerate(rows) if row[0] == 0x2D94)
    if prefix and action != prefix.step:
        raise ValueError(f"{name} RETURN dispatch changed")
    for i, row in enumerate(rows[:action]):
        if row[0] != 0x2DF6 or row[-1] != 0x40:
            continue
        base = word(rows, 108, i)
        link = word(rows, 128, i)
        mark(
            i,
            "Open a DO",
            f"Append $40 and the address ${link:04X} at ${base:04X} through pointer three.",
        )
        writer = next(k for k in range(i, action) if rows[k][0] == 0x223F)
        if rows[writer][-4] != base or rows[writer][-1] != 64:
            raise ValueError(f"{name} missing DO record")
        mark(
            writer,
            "Write the DO marker",
            f"Set the tag at ${base:04X}. Its low digit is zero.",
        )
        finish = next(k for k in range(writer, action) if rows[k][0] == 0x2DFE)
        if word(rows, base + 1, finish) != link:
            raise ValueError(f"{name} DO link changed")
        replacement = last_write(rows, base, action)
        if writer != replacement:
            mark(
                replacement,
                "Replace the marker",
                f"Closing the loop puts ${rows[replacement][-1]:02X} at ${base:04X}. The later scan can go past it.",
            )
    mark(
        action - 1,
        "Translate RETURN",
        "Action ten reads $94 from $2D0E. The trainer is still accepting the program.",
    )
    pos = word(rows, 120, action)
    link = word(rows, 128, action)
    boundary = next(i for i in range(action, len(rows)) if rows[i][0] == 0x2DA4)
    if word(rows, 114, boundary) != link:
        raise ValueError(f"{name} lost address from pointer thirteen")
    stop = ordered_stops(name, rows, mark, start=action)
    stop(
        0x223F,
        "Append a forward reference",
        f"Write $8A through pointer nine at ${pos:04X}. The address is still missing.",
        write=(pos, 138),
    )
    stop(
        0x2D98,
        "Save the current link",
        f"Copy ${link:04X} from pointer thirteen to six.",
        acc=0xD6,
    )
    top = word(rows, 108, action)
    for i in range(action, boundary):
        if rows[i][0] != 0x2BDC:
            continue
        top -= 3
        tag = rows[i][-1]
        if word(rows, 118, i) != top or tag != prior_byte(rows, top, i):
            raise ValueError(f"{name} incorrect name scan")
        if tag == 128 or tag & 15:
            mark(
                i,
                "Pass a name record",
                f"The tag at ${top:04X} is ${tag:02X}. Retreat three more bytes.",
            )
        else:
            mark(
                i,
                "Find the scope boundary",
                f"The tag at ${top:04X} is ${tag:02X}. The low digit is zero, so test bit six.",
            )
            break
    else:
        raise ValueError(f"{name} boundary not found")
    scope = word(rows, top + 1, boundary)
    if word(rows, 110, boundary) != scope or tag != (64 if prefix else 0):
        raise ValueError(f"{name} wrong scope boundary")
    if prefix:
        mark(
            boundary,
            "Test the boundary",
            f"The DO marker gives $40. Take the branch and replace ${link:04X} with ${scope:04X}.",
        )
        mark(
            boundary + 2,
            "Copy the DO link",
            "Pass $46 to copy_pointer. Four supplies the address, six receives it.",
        )
        repeat, length = PERIODS[name]
        digit = boundary + 25
        row = rows[digit]
        if row[0] != 0x2DA0 or row[-3] != 15 or word(rows, 114, digit) != scope:
            raise ValueError(f"{name} unexpected entry through the operand")
        mark(
            digit - 1,
            "Jump into a branch operand",
            "The low byte of the earlier branch is $9C. Execute it as ADD.L [A4].",
        )
        mark(
            digit,
            "Read one low digit",
            f"RAM[${row[-4]:04X}] is ${row[-1]:02X}. Adding its low digit to $40 leaves bit six set.",
        )
        if repeat != boundary + length + 2:
            raise ValueError(f"{name} wrong start of steady loop")
        mark(
            repeat - 1,
            "Repeat the copy",
            f"The saved link is now stable. All {length} instructions repeat with the same RAM and stack.",
        )
        mark(
            repeat - 1 + length,
            "Repeat the same reads",
            "No key, code byte or new name record has been consumed.",
        )
    else:
        mark(
            boundary,
            "Test the boundary",
            f"The unit marker gives zero. Keep ${link:04X} from pointer thirteen.",
        )
        stop = ordered_stops(name, rows, mark, start=boundary)
        stop(
            0x223F,
            "Append the high byte",
            f"Begin the address at ${pos + 1:04X}.",
            write=(pos + 1, link >> 8),
        )
        stop(
            0x223F,
            "Complete the reference",
            f"The three bytes now read $8A ${link >> 8:02X} ${link & 255:02X}.",
            write=(pos + 2, link & 255),
        )
        stop(
            0x2D1C,
            "Resume translation",
            "Advance the grammar cursor. The trainer can accept the rest of the unit.",
            dest=0x237F,
        )
