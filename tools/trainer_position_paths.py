"""Guide a reader from the saved pointer to each measured execution path."""

from .reading_cases import TRAINER
from .reading_stops import last_write, ordered_stops
from .trainer_position import (
    CLASSES,
    SLOTS,
    UNLISTED,
    case_for,
    layout,
    numeric_slot,
    program,
    selection,
)

GROUP = "The low byte of pointer three"
COMPLETED = {
    "dollar": 0x24,
    "repeat": 0x86,
    "self": 0xC8,
    "priority": 0xDC,
    "add": 0x88,
}


def examples():
    from .trainer_prefixes import Prefix

    # Step of $2919 in a cold run. The later selector and destination
    # follow from the execution byte, independently of the trace.
    for code, step, title in (
        (0xA3, 150225, "Return to the listing for digit three"),
        (0xA4, 150600, "Compare adjacent class A entries"),
        (0xA5, 149617, "Reach the middle of the repeated $3F offsets"),
        (0xA6, 149993, "Index the class A directory with six"),
        (0xA7, 150367, "Use the last $3F before the open parenthesis"),
        (0xA9, 151419, "Advance the expression state after digit nine"),
        (0xAE, 151937, "Execute SUBK inside the ADDI operand"),
        (0xB3, 152453, "Compare digits three in classes A and B"),
        (0xB4, 152828, "Store $24 but index with four"),
        (0xB8, 152970, "Return to the listing after storing $28"),
        (0xB9, 151987, "Follow the next $3F after digit eight"),
        (0xBB, 152737, "Compare the neighbors of the colon entry"),
        (0xC0, 153254, "Call into the class directory through a JMP"),
        (0xC3, 153021, "Select an ADDI operand at $3825"),
        (0xC4, 153396, "Use the address of current_byte as an offset"),
        (0xC5, 152413, "Reach the same CALL through the other ADD"),
        (0xC6, 152789, "Select a CALL operand at $3823"),
        (0xC7, 153163, "Select the unlisted byte at $38F6"),
        (0xC9, 152555, "Execute the last offset in the marker directory"),
        (0xDF, 154015, "Read priority zero from the end of the table"),
        (0x27, 145823, "Print the workspace as a quoted field"),
        (0x02, 154923, "Read a tag at $0200"),
        (0x83, 149089, "Follow a reference to $0301"),
        (0x88, 149606, "Follow a reference to $0201"),
    ):
        other = {0x02: 150385, 0x83: 148964, 0x88: 148407, 0x27: 146080, 0xC9: 150894}
        for double in (False, True):
            if double and code not in other:
                continue
            dispatch = other[code] if double else step
            selected = selection(code, dispatch)
            tail = {
                0xAE: 50,
                0xC9: 520,
                0x27: 19500 if double else 19000,
                0x02: 460,
                0x83: 15500,
                0x88: 1500,
            }.get(code, 12)
            guard = UNLISTED.get(code)
            if guard:
                tail = 7 if selected.target == 0x38B4 else 0
            name = f"place-{code:02x}" + ("-long" if double else "")
            yield Prefix(
                case_for(code, double, name=name),
                selected.step,
                selected.reader,
                selected.slot,
                selected.target,
                f"${code:02X} · {title}" + (" in D-RUN" if double else ""),
                tail,
                table=selected.byte if selected.reader == 0x394D else None,
                guard=guard,
            )


def origin(name, rows, mark, code, goal):
    read = next(i for i, row in enumerate(rows) if row[0] == 0x2133 and row[-4] == 0x6D)
    stop = ordered_stops(name, rows, mark, start=last_write(rows, 0x6D, read))
    stop(
        0x205C,
        "Set the stack end",
        f"Pointer three is now ${goal:04X}. Its low byte will become the next operator after two skips.",
        write=(0x6D, code),
    )
    stop(
        0x2133,
        "Read the jump action",
        "The first byte after the computed jump is $86. Its following control byte is one.",
        read=(0xE5, 0x86),
    )
    stop(
        0x366F,
        "Include the mode",
        "Pass $80 in ACC to the first of two advances. Adding it to $E7 loses the high carry.",
        read=(0x38, 0x80),
    )
    stop(
        0x2002,
        "Lose the page carry",
        "Increment $67. This sets fresh flags, so no carry propagates to the high byte.",
        write=(0x6B, 0x68),
    )
    stop(
        0x2133,
        "Read pointer one",
        "The second advance brought the cursor to $0069. Its byte $87 skips a pair with no mode bias.",
        read=(0x69, 0x87),
    )
    stop(
        0x2133,
        "Read pointer three",
        f"The cursor now reads ${code:02X} from $006D, the byte written when the stack end was set.",
        read=(0x6D, code),
    )
    if rows[read + 24][0] != 0x2919:
        raise ValueError(f"{name} lost the execution class")
    return read + 24, stop


def class_stop(stop, code):
    high = code >> 4
    stop(
        0x2919,
        "Select the class",
        f"Use the high digit ${high:X}. A4 keeps the low digit ${code & 15:X}. DISPATCH clears ACC.",
        dispatch=(0x291B + high, CLASSES[high]),
    )


def priority(stop, digit):
    stop(
        0x384D,
        "Save the selector",
        f"Keep the low digit ${digit:X} at $34 until the priority test has finished.",
        write=(0x34, digit),
    )
    stop(
        0x394D,
        "Look up priority eight",
        "The incoming priority is eight. Compare it with the top of the operand stack.",
        slot=(0x3930 + digit, 8),
    )
    stop(
        0x2133,
        "Pop the marker",
        "The byte $29 at $0FFA is the index for the second priority lookup.",
        read=(0xFFA, 0x29),
    )
    stop(
        0x3957,
        "Find the lower priority",
        "One is less than eight. Restore the stack pointer and take continuation one.",
        slot=(0x3929, 1),
    )


def guide_completed(name, rows, mark):
    key = name.split("-")[1]
    code = COMPLETED[key]
    double = name.endswith("-long") or key == "add"
    if key == "add":
        case = program(12, 21, True)
        goal = 0x188
    else:
        case = case_for(code, double)
        goal = layout(code, double)[2]
    if (case.source, case.keys) != (TRAINER[name]["source"], TRAINER[name]["keys"]):
        raise ValueError(f"{name} changed the saved position")
    _, stop = origin(name, rows, mark, code, goal)
    class_stop(stop, code)
    if code == 0x86:
        stop(
            0x366F,
            "Add the bias again",
            "The byte at $006D repeats the earlier action, this time starting the advance at $6F.",
            read=(0x38, 0x80),
        )
        stop(
            0x2002,
            "Enter the program again",
            "Two increments after $6F plus $80 leave the cursor at $00F1.",
            write=(0x6B, 0xF1),
        )
        stop(
            0x2133,
            "Read a comma",
            "$2C selects action twelve, which continues operand evaluation.",
            read=(0xF1, 0x2C),
        )
        stop(
            0x3504,
            "Read the reference after the comma",
            "The pair $00DC leads to $82. Tag two stacks the current byte.",
            dispatch=(0x3508, 0x60),
        )
        stop(
            0x397A,
            "Handle the equals sign",
            "After revisiting the assignment, the saved low digit is thirteen.",
            dispatch=(0x3989, 0x88),
        )
        stop(
            0x28D9,
            "Restart RUN",
            "The terminal reports 0013 TOO BIG before returning here.",
        )
        return
    if code == 0xC8:
        stop(
            0x3816,
            "Read DISPATCH itself",
            "Eight minus ten wraps to $FE. The slot is $3816 itself. Its opcode $30 becomes the offset.",
            dispatch=(0x3816, 0x30),
        )
    if code == 0xDC:
        priority(stop, 12)
        stop(
            0x397A,
            "Choose the same path as $C8",
            "Use digit twelve at $3988. The result is $30 again.",
            dispatch=(0x3988, 0x30),
        )
    if code in (0xC8, 0xDC):
        stop(
            0x3830,
            "Start with zero",
            "Two successive increments give the index for the marker directory.",
            acc=0,
        )
        stop(
            0x3832,
            "Select STOP",
            "Index two reads $A2, entering the stop diagnostic on page $35.",
            dispatch=(0x3836, 0xA2),
        )
    if code == 0x88:
        stop(
            0x2133,
            "Read the low byte of pointer five",
            "$DE saves digit fourteen. Its operand action crosses the end of the directory.",
            read=(0x71, 0xDE),
        )
        priority(stop, 14)
        stop(
            0x397A,
            "Read the ADD opcode",
            "$397C plus fourteen gives $398A. Read $24 and enter $3824.",
            dispatch=(0x398A, 0x24),
        )
        stop(
            0x3824,
            "Start the longer path",
            "Pass $34 to the pair store. The following pushes enter the ladder two steps earlier than $3830.",
            acc=0,
        )
        stop(
            0x3832,
            "Use index four",
            "The high-digit store at $3838 supplies $EC here. The execution cursor is read again.",
            dispatch=(0x3838, 0xEC),
        )
        stop(
            0x2133,
            "Reach a different dollar",
            "Read $24 from $0077, the low byte of pointer eight.",
            read=(0x77, 0x24),
        )
    if code in (0x88, 0x24):
        stop(
            0x3572,
            "Stop on a dollar",
            "Action four reads $A2. Compare the other route to $35A2 through the marker directory.",
            dispatch=(0x3578, 0xA2),
        )
    stop(
        0x35A5,
        "Leave the cursor on the stop byte",
        "Retreat pointer two before displaying octal 0017 STOP.",
        dest=0x2069,
    )


def check_end(prefix):
    """Continue one fetch beyond the published trace in both models."""
    from .trainer_position import check_guard, circuit, run

    code = int(prefix.case.name.split("-")[1], 16)
    data = circuit.image("trainer") + " ".join(prefix.case.stream()).encode()
    args = (prefix.end + 1, prefix.step)
    log = run(data, "reference", *args)
    if log != run(data, "edge", *args):
        raise ValueError(f"{prefix.case.name} guard differs")
    rows = [line.split() for line in log.splitlines()]
    check_guard(code, prefix, rows)


def slot_stop(name, rows, mark, code, double, first):
    address, start, contents = numeric_slot(code, double)
    offset = address - start
    value = contents[offset]
    read = next(
        i
        for i in range(first + 1, len(rows))
        if rows[i][0] == 0x2133 and rows[i][-4] == address
    )
    writer = last_write(rows, address, read)
    header = offset == len(contents) - 1
    pc = 0x223F if header else 0x3E55
    if (
        rows[writer][0] != pc
        or rows[writer][-1] != value
        or (writer > first) != (code == 0x83)
    ):
        raise ValueError(f"{name} lost the last write at {address:04X}")
    which = "header" if header else "leading pair" if offset == 0 else "interior pair"
    when = "after the jump" if writer > first else "before the jump"
    mark(
        writer,
        f"Write the {which}",
        f"The numeric slot at ${start:04X} holds {contents.hex(' ').upper()} when complete. "
        f"This store {when} supplies ${value:02X} at ${address:04X} for the read at step {read + 1:,}.",
    )
    return address, value, writer


def guide_prefix(prefix, rows, mark):
    name = prefix.case.name
    code = int(name.split("-")[1], 16)
    double = name.endswith("-long")
    goal = layout(code, double)[2]
    first, stop = origin(name, rows, mark, code, goal)
    picked = selection(code, first + 1)
    if (prefix.step, prefix.slot, prefix.target) != (
        picked.step,
        picked.slot,
        picked.target,
    ):
        raise ValueError(f"{name} lost selector timing")
    class_stop(stop, code)
    if code in SLOTS:
        address, value, writer = slot_stop(name, rows, mark, code, double, first)
        if code != 2:
            stop(
                0x2133,
                "Read $DE after the skip",
                "The low byte of pointer five supplies the next action. Follow digit fourteen.",
                read=(0x71, 0xDE),
            )
            stop(
                0x397A,
                "Read the ADD at $398A",
                "The ADD opcode sends the evaluator to $3824. Compare place-add.",
                dispatch=(0x398A, 0x24),
            )
            page = 3 if code == 0x83 else 2
            stop(
                0x2133,
                "Read the page",
                f"The low byte of pointer seven is now ${page:02X}. Combine it with $01 at $0076.",
                read=(0x75, page),
            )
        else:
            stop(
                0x2133,
                "Complete a reference",
                "The byte after $02 is zero. Read through $0200 in either precision.",
                read=(0x6E, 0),
            )
        stop(
            0x2133,
            "Compare the same address",
            f"At ${address:04X} read ${value:02X} from step {writer + 1:,}. The other precision puts a different part of a numeric slot here.",
            read=(address, value),
        )
        if value == 255:
            stop(
                0x3504,
                "Use the low digit of $FF",
                "Fifteen selects the operand inside CALL. The PAGE loop follows.",
                dispatch=(0x3515, 1),
            )
            stop(
                0x3501,
                "Reload page zero",
                "This entry takes no operand. ADD reads the same digit from $47 again.",
                acc=0,
            )
        else:
            if value:
                stop(
                    0x2133,
                    "Follow the extra link",
                    "$01FF and $0200 both supply zero. The next address is zero.",
                    read=(0x1FF, 0),
                )
            stop(
                0x2133,
                "Follow the zero link",
                "The following byte is also zero. The reader repeats the same pair.",
                read=(0, 0),
            )
            stop(
                0x2133,
                "Read zero again",
                "This is the next visit to address zero. Compare the spacing of the reads.",
                read=(0, 0),
            )
        return
    if prefix.table is not None:
        stop(
            0x394D,
            "Look up priority zero",
            "The low digit F combines with $30. TABLE reads the last entry before the increment ladder and falls through.",
            slot=(0x393F, 0),
        )
        stop(
            0x394E,
            "Save the priority",
            "The next instruction stores zero at $43 before the comparison with the stack.",
            write=(0x43, 0),
        )
        return
    note = f"The byte ${picked.byte:02X} selects ${picked.target:04X}."
    if code >> 4 == 12:
        note = (
            f"Subtract ten from {code & 15} modulo 256. The index wraps back into the reader. "
            + note
        )
    if prefix.guard:
        guard, op = prefix.guard
        guard_note = f"Both models stop before ${guard:04X}. The byte ${op:02X} has no listed instruction. It did not retire."
        if not prefix.tail:
            note += " " + guard_note
    stop(
        prefix.reader,
        f"Read ${prefix.slot:04X}",
        note,
        dispatch=(prefix.slot, picked.byte),
    )
    if prefix.guard:
        if prefix.tail:
            stop(
                0x38B4,
                "Call through the JMP operand",
                "$09 followed by the ADD opcode $24 makes CALL13 $0924. Bank one supplies the destination $2924.",
                dest=0x2924,
            )
            stop(
                0x2924,
                "Clear B9",
                "The first three bytes clear whole registers. In the other direction, the high digits nine through eleven use them as offsets.",
                write=(0x29, 0),
            )
            stop(
                0x2927,
                "Clear the low digit of A0",
                "The last three stores preserve the high digits of A0 through A2.",
                dest=0x2928,
            )
            stop(0x2929, "Last store", guard_note, dest=0x292A)
        return
    if code == 0xAE:
        stop(
            0x3730,
            "Subtract inside ADDI",
            "ACC is zero on arrival. The shared byte $6A subtracts three to form $FD.",
            acc=0,
        )
        stop(
            0x3731,
            "Pass the new offset",
            "Copy a pair from the end of page zero into the workspace.",
            acc=0xFD,
        )
        stop(0x2246, "Read the high byte", "The first byte is $87.", read=(0xFD, 0x87))
        stop(0x2250, "Read the low byte", "The second byte is zero.", read=(0xFE, 0))
    elif code == 0xC9:
        stop(
            0x3838,
            "Use a table offset as a store",
            "A4 is nine and the RAM page is zero. Only the high digit at $0009 is written.",
            dest=0x3839,
        )
        stop(
            0x2133,
            "Read the open parenthesis",
            "The stack supplies $2099 for pointer four and $0085 for pointer two. The latter selects $A8.",
            read=(0x85, 0xA8),
        )
        stop(
            0x37A6,
            "Scan for a declaration",
            "Look for a declaration tag using pointer four. The scan starts beyond the installed 4 KiB.",
            dest=0x2A92,
        )
        stop(
            0x2133,
            "Read beyond the installed pages",
            "The absent address supplies zero. The longer comparison follows the scan around to page zero.",
            unmapped_read=(0x2099, 0),
        )
    elif code == 0x27:
        stop(
            0x2133,
            "Find the closing quote",
            "The field reader has crossed the workspace and entered the translated program.",
            read=(0xD9, 0x27),
        )
        stop(
            0x2133,
            "Read the next operator",
            "$A2 follows the closing quote.",
            read=(0xDA, 0xA2),
        )
        stop(
            0x2133,
            "Return to the first skip",
            "The program takes the same jump again.",
            read=(0xE5, 0x86),
        )
        stop(
            0x2133,
            "Open the quote again",
            "The cursor again sees the low byte of the stack end. Each pass moves the hardware stack by four slots.",
            read=(0x6D, 0x27),
        )
    else:
        explanation = {
            0x373F: "The shared destination returns to the listing test on page $29.",
            0x37B3: "Increment ACC from zero and save the expression state.",
            0x3847: "The low address byte of the store at $3811 supplied this destination.",
        }
        stop(
            prefix.target,
            f"Enter ${prefix.target:04X}",
            explanation[prefix.target],
            acc=0,
        )
