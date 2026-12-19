"""Stops for letter keys, grammar decisions and the execution listing."""

from .reading_stops import ordered_stops

DEBUG = {
    "Trainer letter keys",
    "Name and label lengths",
    "Grammar stack pages",
    "Assignment classes",
    "DEBUG listing",
}


def guide_debug(name, rows, mark):
    family = name.split("-", 1)[0]
    stop = ordered_stops(name, rows, mark)
    if family == "length":
        length(name, rows, stop)
    elif family == "types":
        assignment(name, stop)
    elif family == "nest":
        nesting(name, rows, mark)
    elif family == "keys":
        letters(name, rows, stop, mark)
    elif name in {
        "debug-names",
        "debug-fields",
        "debug-literal",
        "debug-array",
        "debug-vector",
        "debug-write",
    }:
        commas(name, stop)
    else:
        comment(name, stop)


def running(stop):
    stop(
        0x28EC,
        "Start execution",
        "State two selects the program cursor after the keyboard poll.",
        write=(0x31, 2),
    )


def comment(name, stop):
    mode, kind = name.split("-")
    debug = mode == "debug"
    start, end = {
        "fortran": (0xAE, 0xB6),
        "page": (0xBB, 0x118),
        "empty": (0xBA, 0xBA),
        "middle": (0xC4, 0xC9),
    }.get(kind, (0xBB, 0xBD))
    stop(
        0x290E,
        "Comment record",
        "Execution sees $8E. The next two bytes give the end of the comment.",
        write=(0x40, 0x8E),
    )
    stop(
        0x360D,
        "Class eight, selector E",
        "Slot $361D enters the reader for the end address.",
        dispatch=(0x361D, 0xC1),
    )
    stop(
        0x36F9,
        "Low byte first",
        f"Copy the byte at ${start - 2:04X} into the low cell of pointer four.",
        write=(0x6F, end & 255),
    )
    stop(
        0x36C3,
        "End address",
        f"The second byte completes ${end:04X}. Pointer two already points to ${start:04X}.",
        write=(0x6E, end >> 8),
    )
    if debug:
        stop(
            0x36C8,
            "Keep the text",
            "DEBUG mode two sets W1 when $36C7 subtracts two. Leave pointer two in place.",
            dest=0x36CE,
        )
        stop(
            0x36CE,
            "Which cursor comes first?",
            f"Pass $42 to compare the end ${end:04X} with the current position ${start:04X}.",
        )
        why = (
            "The two addresses are equal. An empty comment also returns one."
            if start == end
            else (
                "The page subtraction gives $FF. The end lies on the next page."
                if end > 255
                else f"The end is {end - start} bytes ahead. The same-page comparison returns one."
            )
        )
        stop(
            0x36D2,
            "Resume without copying",
            why + " W1 is clear.",
            dest=0x3651,
            acc=255 if end > 255 else 1,
        )
        stop(
            0x293F,
            "Suppress the record",
            "Class eight itself adds no text. Fetch the byte at pointer two next.",
            dispatch=(0x2949, 0x08),
        )
        first = 0x3B if start == end else 0x20
        stop(
            0x290E,
            "Next byte",
            f"The {'separator' if start == end else 'leading space'} at ${start:04X} now reaches the ordinary execution loop.",
            write=(0x40, first),
        )
        if kind == "twice":
            stop(
                0x36F9,
                "Second comment",
                "The second record points past B to $00CD.",
                write=(0x6F, 0xCD),
            )
            stop(
                0x36D2,
                "Second comparison",
                "Again keep pointer two on the leading space, now at $00CB.",
                dest=0x3651,
                acc=1,
            )
    else:
        stop(
            0x36C8,
            "Skip the text",
            f"{'TRACE mode one' if mode == 'trace' else 'RUN mode zero'} borrows on subtracting two. Copy the end to pointer two.",
            dest=0x36CA,
            acc=255 if mode == "trace" else 254,
        )
        stop(
            0x20A5,
            "Copy the page",
            f"The high byte at $6A becomes ${end >> 8:02X}.",
            write=(0x6A, end >> 8),
        )
        stop(
            0x20AB,
            "Copy the offset",
            f"The low byte finishes the move to ${end:04X}. The add at $20AA cleared W1.",
            write=(0x6B, end & 255),
        )
        stop(
            0x36CC,
            "Resume after the text",
            "The store and returns preserve W1. No comparison at $36CE is needed.",
            dest=0x3651,
        )
        stop(
            0x290E,
            "First byte after the body",
            "The next execution byte is the delimiter.",
            write=(0x40, 0x21 if kind == "fortran" else 0x3B),
        )


def commas(name, stop):
    if name in {"debug-names", "debug-fields"}:
        stop(
            0x290E,
            "Declaration separator",
            "The translator put $95 between the declared names A and B.",
            write=(0x40, 0x95),
        )
        stop(
            0x293F,
            "Select the comma",
            "The listing uses just the high digit nine.",
            dispatch=(0x294A, 0x56),
        )
        stop(
            0x2958,
            "Print a comma",
            "Pass $2C to the shared output call.",
            dest=0x2952,
            acc=0x2C,
        )
    stop(
        0x290E,
        "Field separator",
        "The execution code for a separator between fields is $96.",
        write=(0x40, 0x96),
    )
    stop(
        0x2919,
        "Class nine",
        "The first dispatch uses slot $2924 to process the field separator.",
        dispatch=(0x2924, 0xC9),
    )
    stop(
        0x293F,
        "DEBUG dispatch",
        "The second uses slot $294A to choose the punctuation to display.",
        dispatch=(0x294A, 0x56),
    )
    stop(0x2956, "Emit a comma", "Load $2C regardless of the record’s low digit.")
    stop(
        0x2188,
        "Send to П10",
        "The bank switch lets the normal character writer handle the comma.",
        dest=0xCAE,
        acc=0x2C,
    )
    if name in {"debug-array", "debug-fields"}:
        stop(
            0x290E,
            "Output list",
            "The same field code separates the two output arguments.",
            write=(0x40, 0x96),
        )
        stop(
            0x2958,
            "Second list",
            "The output receives another comma."
            + (
                " Both copies of X show the last inputs, 3 and 4."
                if name == "debug-array"
                else ""
            ),
            dest=0x2952,
            acc=0x2C,
        )


def letters(name, rows, stop, mark):
    if name in {"keys-latin", "keys-above", "keys-conflict"}:
        latin = name == "keys-latin"
        stop(
            0xE6C, "Latin X", "The shifted contact $C7 maps to $58.", slot=(0xEC7, 0x58)
        )
        stop(
            0xE6C,
            "First assignment",
            "Use the same shifted X for the destination of 1.",
            slot=(0xEC7, 0x58),
        )
        stop(
            0xE6C,
            "Second assignment",
            "The second X again uses $C7."
            if latin
            else "Cyrillic Х uses contact $36. Its result is also $58.",
            slot=(0xEC7 if latin else 0xE36, 0x58),
        )
        stop(
            0x3E55,
            "First value",
            "The leading pair $10 goes to X at $00E1.",
            write=(0xE1, 0x10),
        )
        stop(
            0x3E55,
            "Same storage",
            "The leading pair $20 replaces it at exactly the same address.",
            write=(0xE1, 0x20),
        )
        stop(
            0x3E55,
            "Read with X",
            "A receives the leading pair of 2 at $00DD.",
            write=(0xDD, 0x20),
        )
        return
    if name == "keys-hard":
        stop(
            0xE6C,
            "Hard sign",
            "The contact at $20 returns $5F. The transcript renders that CRT cell as underscore.",
            slot=(0xE20, 0x5F),
        )
    else:
        stop(
            0xE6C,
            "Unshifted Й",
            "Contact $2C yields $6A, a class-six letter.",
            slot=(0xE2C, 0x6A),
        )
        if name == "keys-single":
            stop(
                0xE6C,
                "Shifted J",
                "The same key with the shift bit returns $4A.",
                slot=(0xEAC, 0x4A),
            )
            stop(
                0x3E55,
                "Store in Й",
                "The leading pair for 1 goes to $00E7.",
                write=(0xE7, 0x10),
            )
            stop(
                0x3E55,
                "Store in J",
                "The leading pair for 2 goes to a different cell at $00EB.",
                write=(0xEB, 0x20),
            )
            stop(
                0x3E55,
                "Read Й",
                "A receives 1 from the first spelling.",
                write=(0xE3, 0x10),
            )
            return
        stop(
            0xE6C,
            "Unshifted У",
            "Contact $2E yields $75, a class-seven letter.",
            slot=(0xE2E, 0x75),
        )
    running(stop)
    if name in {"keys-edit", "keys-restore", "keys-listing"}:
        stop(
            0x27B2,
            "EDIT reads class six",
            "Slot $27BA copies a byte at $27C7.",
            dispatch=(0x27BA, 0xC7),
        )
        stop(
            0x27B2,
            "EDIT reads class seven",
            "Slot $27BB chooses the same copy path.",
            dispatch=(0x27BB, 0xC7),
        )
    elif name in {"keys-pair", "keys-identify", "keys-variable"}:
        stop(
            0x2919,
            "Execute class six",
            "Slot $2921 continues through the DEBUG mode test.",
            dispatch=(0x2921, 0x2B),
        )
        stop(
            0x293F,
            "List class six",
            "Slot $2947 selects the literal byte in A0.",
            dispatch=(0x2947, 0x51),
        )
        stop(
            0x2952,
            "Pass Й to П10",
            "The listing retains the seven-bit $6A code.",
            acc=0x6A,
        )
        stop(
            0x2919,
            "Execute class seven",
            "Slot $2922 has the same destination.",
            dispatch=(0x2922, 0x2B),
        )
        stop(
            0x293F,
            "List class seven",
            "Slot $2948 chooses the same output path.",
            dispatch=(0x2948, 0x51),
        )
        stop(0x2952, "Pass У to П10", "The listing retains $75.", acc=0x75)
    else:
        start = next(i for i, r in enumerate(rows) if r[0] == 0x28EC)
        for tag, glyph in (
            [(0x5F, "Ъ")] if name == "keys-hard" else [(0xEA, "Й"), (0xF5, "У")]
        ):
            start = next(
                i
                for i in range(start + 1, len(rows))
                if rows[i][0] == 0xC38 and rows[i][7:10] == [5, 0, tag]
            )
            mark(
                start,
                "Display " + glyph,
                f"Device 5 receives ${tag:02X} after RUN. The earlier echo used the same cell.",
            )


def position(stop, offset):
    stop(
        0x26A6,
        "Report this grammar position",
        "Call the cross-bank position reporter with pointer one still on the failed rule.",
        dest=0x213F,
    )
    stop(0x2140, "Call П10", "Format the position at $0D7B.", dest=0xD7B)
    stop(
        0xD7D,
        "Offset in this page",
        f"BA receives ${offset & 255:02X}.",
        write=(0x2A, offset & 255),
    )
    stop(
        0x1119,
        "Grammar address",
        f"Page ${offset >> 8:02X} is relative to $1600. Offset ${offset:04X} prints as {offset:04o} and identifies ${offset + 0x1600:04X}.",
        write=(0x41, offset >> 8),
    )


def length(name, rows, stop):
    accepted = name in {
        "length-fifteen",
        "length-label",
        "length-clear",
        "length-print-x",
        "length-print-mixed",
        "length-goto-fifteen",
    }
    prefix = name in {
        "length-goto-x",
        "length-goto-mixed",
        "length-goto-digit",
        "length-statement",
    }
    number = name in {"length-statement", "length-branch"}
    stop(
        0x24F2,
        "Fifteenth character",
        "Add one to $0E. Neither carry is set.",
        write=(0x43, 15),
    )
    stop(
        0x24F3,
        "Accept fifteen",
        "W1 is clear. Advance the grammar cursor.",
        dest=0x24F5,
    )
    if accepted:
        if any(row[:2] == [0x24F3, 0x24C4] for row in rows):
            raise ValueError(f"{name} crossed the length limit")
        running(stop)
        return
    stop(
        0x24F2,
        "Sixteenth character",
        "Store $10. The low digit overflows even though the full byte does not.",
        write=(0x43, 16),
    )
    stop(0x24F3, "Reject the match", "W1 selects $24C4.", dest=0x24C4)
    if prefix:
        stop(
            0x26A4,
            "Try another grammar path",
            "The low digit of the depth is nonzero. Set workspace_flag and continue without printing an error.",
            dest=0x26AA,
        )
        if name == "length-statement":
            stop(
                0xE6C,
                "Next contact",
                "The first letter of the statement follows the digits. The reported character will still be 6.",
                slot=(0xEBA, 0x41),
            )
        elif name != "length-goto-digit":
            stop(
                0xE6C,
                "Delimiter",
                "The editor accepts the semicolon before the next length test.",
                slot=(0xE10, 0x3B),
            )
        stop(
            0x24F3,
            "Count again",
            "The replay reaches the same low-digit carry while reconsidering this name.",
            dest=0x24C4,
        )
    stop(
        0x26A4,
        "No alternative left",
        "Both mode and depth now have a zero low digit.",
        dest=0x26A6,
    )
    position(stop, 0x090C if number else 0x08D1 if name.endswith("-digit") else 0x08D5)


def assignment(name, stop):
    numeric_first = name in {
        "types-numeric",
        "types-mixed",
        "types-integer",
        "types-stack2",
        "types-to-real",
        "types-eq",
    }
    stop(
        0x24E4,
        "Save the class",
        "Push the class first. The marker goes on top and is cleared for the next destination.",
    )
    if numeric_first:
        stop(
            0x24C9,
            "First numeric destination",
            "A zero marker selects $24C7. Pop the old marker and skip the stored class.",
            write=(0x3B, 0),
        )
        stop(0x24D1, "Accept the first name", "The popped marker is zero.", dest=0x2411)
    else:
        stop(
            0x2DEA,
            "Boolean name",
            "Bit five of the resolved class is set. Mark the current expression.",
            write=(0x3B, 0x80),
        )
        stop(
            0x24C2,
            "Accept the first name",
            "The saved class and $3C are both $20. The zero difference sets W1.",
            dest=0x2411,
        )
    if name in {"types-mixed", "types-integer", "types-stack2"}:
        stop(
            0x2DEA,
            "Boolean after numeric",
            "The final destination sets the marker to $80.",
            write=(0x3B, 0x80),
        )
        stop(
            0x24C2,
            "Classes differ",
            "The difference $20 − $00 is nonzero. Reject at the assignment sign.",
            dest=0x24C4,
            acc=0x20,
        )
        position(stop, 0o1571)
    elif name in {"types-reverse", "types-r-integer", "types-stack", "types-to-bool"}:
        stop(
            0x24C9,
            "Recover the earlier marker",
            "This numeric expression has no marker. Pop $80 from the preceding Boolean context.",
            write=(0x3B, 0x80),
        )
        stop(
            0x24D6,
            "Borrow on zero",
            "The class byte is zero. Subtracting one yields $FF and clears W2.",
            acc=0xFF,
            dest=0x24D8,
        )
        position(stop, 0o1700 if name == "types-to-bool" else 0o1571)
    elif name == "types-to-real":
        stop(
            0x23F2,
            "Unexpected TRUE",
            "The grammar return has exhausted its alternatives. Report the position of the unexpected value.",
            dispatch=(0x23F4, 0xA6),
        )
        position(stop, 0o2060)
    elif name == "types-numeric":
        stop(
            0x24D1,
            "Accept the next name",
            "Both destinations use the unmarked path, even though their numeric types differ.",
            dest=0x2411,
        )
        running(stop)
        stop(
            0x3E83,
            "Write I first",
            "The first numeric header is at $00F5.",
            write=(0xF5, 0),
        )
        stop(
            0x3E83,
            "Write A second",
            "The next header is at $00F1. Adding A and I gives 2.",
            write=(0xF1, 0),
        )
    else:
        stop(
            0x24C2,
            "Accept a Boolean class",
            "The saved class agrees with the current one.",
            dest=0x2411,
        )
        running(stop)
        stop(0x3F80, "Boolean store", "At execution the result needs one byte.")
        if name == "types-pair":
            stop(
                0x3F80,
                "Another destination",
                "The second Boolean receives the same result.",
            )


def nesting(name, rows, mark):
    # Reconstruct the two addresses at each comparison. The shorter
    # subscript program can use page $0E for BOTH addresses.
    _, kind, count = name.split("-")
    limit = {"self": 28, "fortran": 29, "bracket": 37, "function": 19, "element": 16}[
        kind
    ]
    crossed = int(count) == limit
    cells = {}
    comparisons = []
    for i, r in enumerate(rows):
        if r[0] == 0x23D6:
            saved = cells[0x8C] * 256 + cells[0x8D]
            top = cells[0x66] * 256 + cells[0x67]
            if top != saved:
                comparisons.append((top, saved, i))
        if len(r) >= 12 and r[-5] == 1 and r[-4] in (0x8C, 0x8D, 0x66, 0x67):
            cells[r[-4]] = r[-1]
    different = [row for row in comparisons if row[0] >> 8 != row[1] >> 8]
    if bool(different) != crossed:
        raise ValueError(f"{name} changed stack comparison")
    top, saved, i = different[0] if crossed else min(comparisons)
    if (
        rows[i - 5][0] != 0x23CF
        or rows[i - 3][0] != 0x23D2
        or rows[i][1] != (0x23E8 if crossed else 0x23D8)
    ):
        raise ValueError(f"{name} changed page test")
    mark(i - 5, "Saved position", f"The grammar saved ${saved:04X} at $8C and $8D.")
    mark(
        i - 3,
        "Current stack",
        f"Pointer zero is ${top:04X}. Compare the high bytes first.",
    )
    if crossed:
        mark(
            i,
            "Different pages",
            "$0E − $0F wraps to $FF. Subtracting one gives $FE without a borrow. Skip the low-byte comparison.",
        )
    else:
        mark(
            i,
            "Same page",
            "Equal pages give zero. Subtracting one borrows, so compare the low bytes.",
        )
        if rows[i + 6][:2] != [0x23DF, 0x23E8]:
            raise ValueError(f"{name} changed low-byte test")
        mark(
            i + 6,
            "Different offsets",
            "The low bytes differ. Pop the return cursor without resetting the mode.",
        )
    stop = ordered_stops(name, rows, mark, start=i + 1)
    stop(
        0x23EA,
        "Read the return address",
        "Pop the high and low bytes into pointer one and advance pointer zero twice.",
        dest=0x2175,
    )
    running(stop)
