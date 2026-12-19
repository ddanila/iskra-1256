"""Follow the raw key through BF into text storage or a console dispatch."""

from .reading_stops import last_write, ordered_stops

PAD = "The two keyboard registers"
EXAMPLES = {
    # Raw contact, result, legend, reason for choosing this example.
    "primary": (
        0x00,
        0x30,
        "0",
        "S1 starts the keypad. An input of zero is a digit here.",
    ),
    "same": (
        0x80,
        0x30,
        "0",
        "S1 with bit seven set uses the second copy of the keypad.",
    ),
    "top": (0x1A, 0x30, "0", "The number row puts zero after nine. Compare S1."),
    "ops": (
        0x90,
        0x2B,
        "+",
        "Shift S17 to replace the semicolon by the same plus sign as S13.",
    ),
    "digits": (
        0xA2,
        0x04,
        "D-RUN",
        "The longer display precision survives the change of register.",
    ),
    "loop": (
        0xEA,
        0xD0,
        "STEP",
        "S107 is the final matrix key. STEP follows the initial value.",
    ),
    "ift": (0xE6, 0xDB, "THEN", "The condition A < 2 selects the assignment of seven."),
    "jump": (0xDA, 0xE9, "GO TO", "The jump to 3 skips A=0. and leaves the value two."),
    "rec": (
        0xD4,
        0x0B,
        "RECALL",
        "This is the highest command dispatched directly on page fifteen.",
    ),
    "commands": (
        0xCE,
        0x07,
        "DEBUG",
        "The last mode change enables the listing before DISPLAY.",
    ),
    "prune": (0xD0, 0x0C, "DELETE", "Outside EDIT the handler reports 0026."),
    "line": (0xCF, 0x0E, "LINE", "The mode decoder shares its entry with CHAR."),
    "char": (0xD2, 0x0D, "CHAR", "The mode decoder shares its entry with LINE."),
    "trans": (0xA3, 0x02, "TRAN", "Enter translation a second time after RUN."),
    "tape": (0xA9, 0x11, "RECORD", "The disconnected drive causes a second 0143."),
    "echo": (
        0xA8,
        0x09,
        "SUPPRES",
        "The printer receives the acknowledgement before echo ends.",
    ),
    "comment": (
        0xA1,
        0xEC,
        "COMMENT",
        "The editor takes this as a token. DEBUG later shows the comment.",
    ),
}


def guide_keys(name, rows, mark):
    code, value, legend, effect = EXAMPLES[name.removeprefix("pad-")]
    stop = ordered_stops(name, rows, mark)
    which = (code & 127) + 1
    stop(
        0x0F27,
        f"S{which} supplies ${code:02X}",
        f"BF now holds the raw keyboard reply. Bit seven is {code >> 7}.",
        write=(0x2F, code),
    )
    stop(
        0x0E6C,
        f"Look up {legend}",
        f"Use the whole reply as an offset. ROM[${0xE00 + code:04X}] contains ${value:02X}.",
        slot=(0xE00 + code, value),
    )
    stop(
        0x0F4C,
        "Overwrite the raw contact",
        "Replace BF with the table result. The following comparisons use this translated byte.",
        write=(0x2F, value),
    )
    stop(
        0x0F50,
        "Command or text",
        f"Subtract ${value:02X} from $1F. "
        + ("Borrow leaves W2 clear." if value >= 32 else "No borrow sets W2."),
        dest=0x0F52 if value >= 32 else 0x0F65,
    )
    if value >= 32:
        stop(0x0F61, f"Keep {legend} for the grammar", effect, write=(0x50, value))
    else:
        bias = 12 if value >= 12 else 0
        site = 0x100C if bias else 0x0F6E
        index = value - bias
        stop(
            site,
            f"Dispatch {legend}",
            f"Index {index} selects the byte at ${site + 2 + index:04X}. " + effect,
            acc=index,
        )


SCANS = "Expression readers in the workspace"


def guide_scans(name, rows, mark):
    stop = ordered_stops(name, rows, mark)
    if name == "scan-zero":
        stop(
            0x34D4,
            "Read the overwritten operand",
            "The byte following $88 is $53. Follow what now lies beyond the damaged call.",
            write=(0x44, 0x53),
        )
        stop(
            0x2133,
            "Read a link",
            "The zero at $00D2 pairs with $B8 to point back into the program.",
            read=(0xD2, 0),
        )
        stop(
            0x2133,
            "Follow the next address",
            "The two bytes here are $01 and $5F. Together they point to the area after the translated block.",
            read=(0xB8, 1),
        )
        stop(
            0x2133,
            "A tag with a zero low digit",
            "$40 ends the link search. The following control byte is zero.",
            read=(0x15F, 0x40),
        )
        stop(
            0x324A,
            "Strip the high half",
            "The expression dispatcher gets the low four bits of $40.",
            write=(0x47, 0),
        )
        stop(
            0x3504,
            "Index zero",
            "$3506 returns the offset of $3529. Execution proceeds and eventually reports TOO BIG.",
            dispatch=(0x3506, 0x29),
        )
    elif name in ("scan-arity", "scan-reverse"):
        compare = next(i for i, row in enumerate(rows) if row[0] == 0x35CC)
        stop = ordered_stops(name, rows, mark, start=last_write(rows, 0x2A, compare))
        stop(
            0x0D76,
            "Leave three in BA",
            "The low digit survives until the link flag check at $3FAA.",
            write=(0x2A, 3),
        )
        stop = ordered_stops(name, rows, mark, start=last_write(rows, 0x4E, compare))
        stop(
            0x2CFD,
            "Clear the count",
            "The count of supplied selectors is zero.",
            write=(0x4E, 0),
        )
        stop(
            0x2133,
            "Read the field after GO TO",
            "Use $02 as a control byte. Its low digit will be compared with the cleared count.",
            read=(0xEA, 2),
        )
        stop(
            0x34D4,
            "Keep the control byte",
            "Save two at $44 for the test after the next execution byte.",
            write=(0x44, 2),
        )
        stop(
            0x2133,
            "Use the stack end as text",
            "The low byte of pointer three is $5B. The execution cursor has fallen into the workspace.",
            read=(0x6D, 0x5B),
        )
        stop(
            0x35C8,
            "Action eleven",
            "The low digit of $5B is eleven. XOR gives zero and the count check follows.",
            acc=11,
        )
        stop(
            0x3FAA,
            "Check the link flag",
            "BA still holds three. Its low digit enables the comparison even though this is no array reference.",
            read=(0x2A, 3),
        )
        stop(
            0x29FE,
            "Compare zero with two",
            "Subtracting two left $FE. Subtract one again. Low digit E needs no borrow so W1 is set.",
            acc=0xFE,
        )
        stop(
            0x35CE,
            "Take the mismatch exit",
            "The branch discards $FD. Starting the diagnostic ladder at $3553 gives octal 0062.",
            acc=0xFD,
            dest=0x3553,
        )
        stop(
            0x2100,
            "Recover the last name",
            "Pointer six is still $00E1. Walk backwards to $00E0, then to the delimiter at $00DF.",
        )
        stop(
            0x2133,
            "Find I",
            "This byte supplies the letter after the error number. Neither numbered destination supplies it.",
            read=(0xE0, 0x49),
        )
        stop(0x3557, "Restart RUN", "Index zero uses the return to $28D9.", dest=0x28D9)
    else:
        dispatch = next(i for i, row in enumerate(rows) if row[0] == 0x3504)
        stop = ordered_stops(name, rows, mark, start=last_write(rows, 0x7D, dispatch))
        stop(
            0x20AB,
            "Keep a low byte",
            "The pair $0125 in the workspace will supply both a link byte and a character.",
            write=(0x7D, 0x25),
        )
        stop(
            0x2133,
            "Read through the workspace",
            "Treat $05 at $007B and $01 at $007C as a reference to $0501.",
            read=(0x7B, 5),
        )
        stop(
            0x2133,
            "Read the digit three",
            "A digit from the program supplies tag $33. Its low digit is three.",
            read=(0x501, 0x33),
        )
        stop(
            0x3504,
            "Adjust the expression",
            "Index three selects $3524. The execution cursor is now $007D.",
            dispatch=(0x3509, 0x24),
        )
        stop(
            0x2133,
            "Read a percent",
            "Read the low byte of $0125 as text. DEBUG displays the percent sign here.",
            read=(0x7D, 0x25),
        )
        stop(
            0x3572,
            "Action five",
            "The high digit two selected this table. Index five returns to operand evaluation through $3579.",
            dispatch=(0x3579, 0x29),
        )


BUFFER = "Tags in the input buffer"


def guide_buffer(name, rows, mark):
    key = name.split("-")[1]
    char = (
        key.upper()
        if name.startswith("letter-")
        else {
            "dot": ".",
            "nine": "9",
            "six": "L",
            "n": "N",
            "p": "P",
        }[key]
    )
    tag = ord(char)
    dispatch = next(i for i, row in enumerate(rows) if row[0] == 0x3504)
    stop = ordered_stops(name, rows, mark, start=last_write(rows, 0x501, dispatch))
    stop(
        0x223F,
        f"Store {char} at $0501",
        "This is the last character of the assignment in the keyboard buffer.",
        write=(0x501, tag),
    )
    stop = ordered_stops(name, rows, mark, start=last_write(rows, 0x7C, dispatch))
    stop(
        0x20A5,
        "Save the translated position",
        "Copy the high byte of pointer nine into $7C. This is the first half of pointer eleven.",
        write=(0x7C, 1),
    )
    stop = ordered_stops(name, rows, mark, start=last_write(rows, 0x7B, dispatch))
    stop(
        0x20AB,
        "Save the source position",
        "Copy the low byte of pointer two into $7B. The two adjacent bytes now read 05 01.",
        write=(0x7B, 5),
    )
    stop(
        0x2133,
        "Read across two saved pointers",
        "The GO TO has moved the cursor to $007B. Start a reference with $05.",
        read=(0x7B, 5),
    )
    stop(
        0x2133,
        "Finish the reference",
        "Take $01 from the following pointer. Neither saved pointer has value $0501.",
        read=(0x7C, 1),
    )
    stop(
        0x2133,
        f"Read {char} again",
        f"The reference resolves to $0501. Its value ${tag:02X} is large enough to end the link scan.",
        read=(0x501, tag),
    )
    digit = tag & 15
    stop(
        0x324A,
        "Get a tag",
        f"The low four bits are ${digit:X}. No check limits the tag to the ordinary range zero through eight.",
        write=(0x47, digit),
    )
    if name.startswith("letter-") and char not in "ILS":
        # The bounded guide checks the target and supplies the next stop.
        return
    offset = {0: 0x29, 3: 0x24, 9: 0x4A, 12: 0x24, 14: 0x20}[digit]
    explanation = {
        0: "Start another evaluation. The next byte is the low half of pointer eleven.",
        3: "Follow the ordinary third offset to $3524. Compare the letter L.",
        9: "The SUB instruction at $350F supplies the offset. This path eventually reports 0105.",
        12: "Read the ADD opcode at $3512 as an offset. This gives the same destination as tag three.",
        14: "Use the XORI opcode at $3514 as an offset. Enter the pointer retreat at $3520.",
    }[digit]
    stop(
        0x3504, f"Enter $35{offset:02X}", explanation, dispatch=(0x3506 + digit, offset)
    )
    if name == "letter-i":
        stop(
            0x3E9A,
            "Read the last installed byte",
            "The packed field begins at $0FFF. The low byte of its address is about to wrap.",
            read=(0xFFF, 0),
        )
        stop(
            0x3E9A,
            "Carry into the next page",
            "The next pair comes from $1000. This zero is supplied by an absent memory location.",
            unmapped_read=(0x1000, 0),
        )
    if key == "six":
        stop(
            0x3572,
            "Read action six",
            "The low byte of pointer eleven is $26. It selects the offset at $357A.",
            dispatch=(0x357A, 0x29),
        )
    if key == "dot":
        stop(
            0x223F,
            "Wrap the stack below zero",
            "The first frame byte goes to $FFFF. The pointer moved, but the write has no backing RAM.",
            unmapped_write=(0xFFFF, 0),
        )
        stop(
            0x223F,
            "Try to store the frame marker",
            "The last of the three writes sends $21 to $FFFD. All three are outside the installed memory.",
            unmapped_write=(0xFFFD, 0x21),
        )
        stop(
            0x376F,
            "Return to the keyboard buffer",
            "Copy pointer six to two. At $0501 the period will now be read as punctuation.",
        )
        stop(
            0x3572,
            "Encounter the point as text",
            "At $0501 again, high digit two now selects the action table and the low digit is fourteen.",
            dispatch=(0x3582, 0x29),
        )
