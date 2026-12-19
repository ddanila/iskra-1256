"""Follow retained keyboard edits and the two directions of source recovery."""

EDITOR = {"Editing keys", "Rebuilding the listing"}


def guide_editor(name, rows, mark):
    cursor = 0

    def stop(pc, title, note, *, dest=None, acc=None, write=None, slot=None):
        nonlocal cursor
        for i in range(cursor, len(rows)):
            r = rows[i]
            if r[0] != pc or dest is not None and r[1] != dest:
                continue
            if acc is not None and r[3] & 255 != acc:
                continue
            if write and (r[-5] != 1 or (r[-4], r[-1]) != write):
                continue
            if slot and (r[2] != 4 or tuple(r[7:9]) != slot):
                continue
            cursor = mark(i, title, note) + 1
            return
        raise ValueError(f"{name} missing {title} at {pc:04X} after step {cursor}")

    def length(code, size, purpose):
        index = (code & 15) + (16 if code >= 0xC0 else 0)
        stop(
            0x2832,
            f"${code:02X} · {size} byte" + ("s" if size != 1 else ""),
            f"{purpose} Read ${0x2834 + index:04X} to advance the encoded cursor.",
            slot=(0x2834 + index, size),
        )

    def character(code, size, char, purpose):
        length(code, size, purpose)
        stop(
            0x2981,
            f"Restore {char}",
            f"Select character {code & 15} with the low nibble. Write one source byte.",
            slot=(0x2983 + (code & 15), ord(char)),
        )

    if name == "format-slash":
        for address, byte, title, note in [
            (0x1E38, 0x2F, "Leading slash", "Match / after the opening parenthesis."),
            (
                0x1E39,
                0xB5,
                "Argument and depth",
                "Fetch the operand before testing depth.",
            ),
            (
                0x1E3A,
                0xC3,
                "Slash code",
                "EDIT maps this code back to / in edit-format.",
            ),
            (
                0x1E3B,
                0x84,
                "Continue parsing",
                "Closing here leaves a 4075 diagnostic at ).",
            ),
        ]:
            stop(0x1E5E, title, note, slot=(address, byte))
        return

    stop(
        0x22F6,
        "EDIT after STOP",
        "State two differs from one. The editor must first reconstruct source.",
        dest=0x22F8,
    )
    if name == "edit-copy":
        stop(
            0x26BF,
            "Source end on page one",
            "The original upper bound is $010C. Copy backwards from there towards $00A8.",
            dest=0x26C8,
            acc=1,
        )
        stop(
            0x26C5,
            "Reached page zero",
            "The high byte now matches. The low byte $FF still differs from $A8.",
            dest=0x26C8,
            acc=0x57,
        )
    stop(
        0x26C7,
        "Encoded copy ready",
        "Pointer nine now starts at $00A8. Pointer two reads the relocated copy.",
    )
    if name in {"edit-label", "edit-label-pair"}:
        stop(
            0x274A,
            "Scan digits leftwards",
            "No letter yet. Move the start of the numeric label left.",
            dest=0x274C,
        )
        length(0x87, 4, "The label has its own record.")
        stop(
            0x2743,
            "Found A",
            "The next spelling begins with a letter. Remember this before crossing the digits.",
            write=(0x64, 1),
        )
        stop(
            0x274A,
            "Keep A separate",
            "Skip the digit without moving the spelling start.",
            dest=0x2750,
        )
        stop(
            0x2879,
            "First row differs",
            "The IF expression refers to A. Skip the label’s spelling address.",
            dest=0x287B,
        )
        stop(
            0x2879,
            "Second row matches",
            "Read the pointer to A and copy the name forwards.",
            dest=0x2889,
        )
        stop(
            0x28B7,
            "GO TO target",
            "The first copied character is 2. Remember a numeric spelling.",
            write=(0x25, 1),
        )
        if name == "edit-label-pair":
            stop(
                0x28B4,
                "Second digit",
                "Keep the numeric flag and copy 3.",
                dest=0x28A2,
            )
        stop(
            0x28A0,
            "End the label",
            "The next character is A. Leave it out of the GO TO operand.",
            dest=0x2883,
        )
    elif name == "edit-format":
        character(0xC0, 2, "(", "Start the inner group.")
        character(0xC9, 3, "I", "Recover the integer field.")
        character(0xC1, 1, ")", "Finish the group.")
        character(0xC8, 2, "H", "Recover the literal prefix for XY.")
        character(0xC7, 2, "X", "Recover the space descriptor.")
        character(0xC3, 1, "/", "The slash follows I4.")
        character(0xC6, 3, "F", "The next descriptor is F6.2.")
        character(0xC4, 2, ".", "Separate width from fractional places.")
        character(0xC5, 3, "E", "Recover E before 14.6.")
    elif name == "edit-if":
        character(
            0xCE, 1, "(", "The IF condition uses a single-byte opening parenthesis."
        )
        stop(
            0x286F,
            "No earlier entry",
            "The map ends before a match. Register the first 2 in the target list.",
            dest=0x2881,
        )
        for field in ("second", "third"):
            stop(
                0x27C6,
                "Restore comma",
                f"Class nine supplies a comma before the {field} target.",
                write=(0x2F, 0x2C),
            )
            stop(
                0x28B7,
                "Reuse target",
                "Copy the digit 2 from the recorded spelling.",
                write=(0x25, 1),
            )
    elif name == "edit-sine":
        for char in "NIS":
            stop(0x2734, f"Read {char}", "Scan SIN from right to left.", acc=ord(char))
        length(0x81, 2, "Skip the built-in function record after the name.")
    elif name == "edit-dimension":
        length(0x83, 4, "Record the name X.")
        character(0xCC, 5, "(", "The dimension contains an extent.")
        character(0xCD, 1, "(", "The subscript on X uses a different code.")
    elif name == "edit-comment":
        length(0x8E, 3, "Skip the record after COMMENT.")
        stop(
            0x28A0,
            "Resume with A",
            "After the semicolon a reference recovers A for the assignment.",
            dest=0x28A2,
        )
    elif name in {"edit-array", "edit-switch"}:
        if name == "edit-array":
            length(0x83, 4, "Record the array name X.")
            character(0xCB, 5, "[", "The declaration contains a bound.")
        else:
            length(0x86, 4, "Record the switch name S.")
            character(0xCA, 1, "[", "Select an element of the switch.")
    elif name in {"edit-procedure", "edit-function"}:
        if name == "edit-procedure":
            length(0x85, 4, "Record the name of procedure P.")
        else:
            length(0x84, 4, "Record the name of function F.")
        stop(
            0x28C9,
            "Call site",
            "Code $80 skips the name registration needed at the declaration.",
            dest=0x28CD,
        )
        length(0x80, 2, "Consume the call record.")

    stop(
        0x27A7,
        "Source ready",
        "Pointer fourteen is the new end. Return to set state one and announce EDIT.",
        dest=0x22FA,
    )
    if name == "repeat-edit":
        stop(
            0x22F6,
            "Already editing",
            "W1 now indicates equality. Keep the inserted A and skip the rebuild.",
            dest=0x22FA,
        )
    elif name == "edit-recall":
        stop(0xFE2, "Recover line start", "Copy the saved $04AA into pointer fifteen.")
        stop(
            0xFE7,
            "П10 to П9",
            "Copy pointer fifteen into pointer two.",
            dest=0x20A2,
            acc=0xF2,
        )
        stop(
            0xFFB,
            "Back in П10",
            "The returning zero clears pointer_flag.",
            write=(0x5E, 0),
        )
        stop(0xF21, "RECALL", "The selector $0C prints octal 0014.", acc=12)
    elif name in {"edit-line", "edit-break", "delete-break", "edit-display"}:
        if name == "edit-display":
            stop(0x10E3, "DISPLAY", "Set mode three.", write=(0x60, 3))
        else:
            stop(
                0x10C9,
                "LINE",
                "Key $0E minus twelve selects mode two.",
                write=(0x60, 2),
            )
        stop(
            0x10DD,
            "More source",
            "Pointer two is below the end. Continue with the stored text.",
            dest=0x10DF,
        )
        stop(0x25AD, "Read BEGIN", "Fetch token $E1 through pointer two.")
        stop(
            0x2664,
            "After BEGIN",
            "The next byte is the line break. The two pointers still differ.",
            dest=0x2668,
        )
        if name == "edit-display":
            stop(
                0x2666,
                "After the second $",
                "The pointers match. Clear DISPLAY and wait for input.",
                write=(0x60, 0),
            )

    if not name.startswith("delete-"):
        return
    stop(0x1038, "DELETE", "Step back one source byte through pointer fifteen.")
    if name == "delete-break":
        stop(0x1045, "Line break", "The deleted byte is $21.", dest=0x1072)
        stop(0x1074, "Saved column", "Recover column eight.", write=(0x53, 8))
        stop(
            0x1078,
            "Previous row",
            "Return to row seven without blanking any cells.",
            write=(0x55, 7),
        )
    else:
        token = name == "delete-assign"
        wrap = name == "delete-empty"
        if wrap:
            stop(
                0x104A,
                "Left margin",
                "Borrow one row and start at column 64.",
                dest=0x104C,
            )
        stop(
            0x1056,
            "Spelling width",
            "Token $DD plus $30 carries."
            if token
            else "No full carry. Erase one column.",
            dest=0x105C if token else 0x1058,
        )
        if token:
            stop(
                0xB71,
                "Dictionary",
                "The := spelling occupies two columns.",
                slot=(0xB92, 2),
            )
        column = 63 if wrap else int(token)
        stop(
            0x1063,
            "Erase position",
            f"Start writing spaces at column {column}.",
            write=(0x53, column),
        )
        for remaining in reversed(range(1 + int(token))):
            stop(
                0x106F,
                "Blank a cell",
                f"Write one space. Columns remaining = {remaining}.",
                write=(0x26, remaining),
            )
    stop(
        0x1079, "Restore cursor", "Move back with SOH, line feeds and tabs.", dest=0xD27
    )
    stop(0x1092, "Retreat source", "Decrement pointer two once in П9.", dest=0x2069)
    if name == "delete-empty":
        stop(
            0xD23,
            "LINE wraps",
            "BEGIN cannot fit at column 63. Clear mode two.",
            write=(0x60, 0),
        )
