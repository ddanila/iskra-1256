"""Checked points in the name search, diagnostic and transfer recordings."""

from .reading_stops import ordered_stops

TRANSFERS = {
    "Label scope",
    "Loop boundaries",
    "Procedure headings",
    "External references",
    "Computed GO TO",
}


def guide_transfers(name, rows, mark):
    stop = ordered_stops(name, rows, mark)

    def diagnostic(code):
        stop(
            0xD82,
            "Display diagnostic",
            f"П10 receives ${code:02X} in ACC and prints {code:04o} in octal.",
            acc=code,
        )

    def bind():
        stop(
            0x2A23,
            "Same loop depth",
            "No intervening loop marker. Zero minus BC sets W2.",
            acc=0,
            dest=0x2A2D,
        )
        stop(
            0x30BC,
            "Bind this label",
            "Strip bit seven of the one-letter name tag. The new record can supply a jump destination.",
            write=(0x2E, 1),
        )

    def restore(depth):
        stop(
            0x375F,
            "Depth at the destination",
            f"Only the low nibble of $44 counts. It requests {depth} stack frames.",
            write=(0x1E, depth),
        )
        for level in range(depth):
            stop(
                0x3767,
                f"Saved pair {level + 1}",
                "Push the low byte of pointer three, then the high byte.",
                acc=0x6D,
            )
            stop(
                0x376B,
                f"Frame marker {level + 1}",
                "Push $21 below this pair on the descending stack.",
                acc=0x21,
            )
        stop(
            0x3761,
            "All levels present",
            "A6 is zero. Copy the destination from pointer six to pointer two.",
            acc=0,
            dest=0x376F,
        )

    def crossing(depth, switch):
        stop(
            0x2A23,
            "Loop boundary",
            f"Zero minus {depth} wraps. BC counts intervening loop markers.",
            acc=256 - depth,
            dest=0x2A25,
        )
        if switch:
            stop(
                0x2A27,
                "SWITCH reference",
                "Bit four in $44 clears W1 after the AND. Continue to binding.",
                acc=0x10,
                dest=0x2A2D,
            )
        else:
            stop(
                0x2A27,
                "Direct reference",
                "Bit four is clear. W1 is set, so report the crossing.",
                acc=0,
                dest=0x2A29,
            )
            stop(
                0x2A2B,
                "Jump into a loop",
                "The target definition triggers the error during translation.",
                acc=0x39,
            )
            diagnostic(0x39)
        stop(
            0x2A2D,
            "Bind the reference",
            "Even the diagnostic returns here to finish processing the name.",
            dest=0x30B9,
        )

    if name.startswith("index-"):
        third = name in {"index-tail", "index-middle"}
        reversed_list = name in {"index-reverse", "index-reversed-two"}
        stop(
            0x366F,
            "Mode enters the pointer sum",
            "Class six loads $80 into ACC. The jump and calls preserve it.",
            read=(0x38, 0x80),
        )
        stop(
            0x2002,
            "Discard the first carry",
            "$BE + $80 wraps to $3E. Increment that low byte before testing carry.",
            acc=0x3E,
            write=(0x6B, 0x3F),
        )
        stop(
            0x2002,
            "Point at execution_code",
            "The next increment starts with zero in ACC and reaches $0040.",
            write=(0x6B, 0x40),
        )
        stop(
            0x2133,
            "Read the same class",
            "The saved $86 at $0040 selects class six again.",
            read=(0x40, 0x86),
        )
        stop(
            0x366F,
            "Apply mode again",
            "$80 is still the expression mode. This time pointer two starts at $0042.",
            read=(0x38, 0x80),
        )
        stop(
            0x2002,
            "Return to the list",
            "The increments reach $00C4, past the GO TO opcode and opening parenthesis.",
            write=(0x6B, 0xC4),
        )
        for j, label in enumerate("32" if reversed_list else "23"):
            stop(
                0x2133,
                f"Target {j + 1}",
                "Read the spelling of statement " + label + " in the list.",
                read=(0xC4 + j * 4, ord(label)),
            )
        if third:
            stop(
                0x2133,
                "Repeated label",
                "The third entry is a pointer to $00C5, where the first entry holds its address.",
                read=(0xCD, 0xC5),
            )
            stop(
                0x2133,
                "Follow the link",
                "Use the second byte of the address at $00C5.",
                read=(0xC6, 0xE3),
            )
        address = 0xE3 if third else 0xE0 if reversed_list else 0xF0
        stop(
            0x20AB,
            "Use the last address",
            f"Pointer six supplies $00{address:02X} to pointer two. Compare the same list with another value of I.",
            write=(0x6B, address),
        )
        return
    if name.startswith("computed-"):
        stop(
            0x1D20,
            "Target list",
            "The first comma leads into the next target.",
            slot=(0x1D73, 0x2C),
        )
        stop(
            0x1D20,
            "Call the label rule",
            "Page seven is relative to $1600.",
            slot=(0x1D74, 7),
        )
        stop(
            0x1D20,
            "Offset $82",
            "Set the grammar cursor to $1D82.",
            slot=(0x1D75, 0x82),
        )
        stop(
            0x1D20,
            "Return to the list",
            "Fetch the argument $02, then test grammar depth.",
            slot=(0x1D7D, 0xB7),
        )

    if name in {"jump-in", "jump-in-two", "computed-jump"}:
        depth = 2 if name == "jump-in-two" else 1
        stop(
            0x2B58,
            "Count a loop",
            "Skip the zero-length record tagged $40 and increment BC.",
            write=(0x2C, depth),
        )
        crossing(depth, False)
        return
    if name in {"jump-end", "computed-end", "goto-for", "goto-after"}:
        if name == "goto-after":
            stop(
                0x31BD,
                "Ordinary target",
                "Bit four is clear in the tag saved from the name search.",
                read=(0x3E, 0),
            )
            stop(
                0x31C0,
                "Valid reference",
                "Subtracting one wraps. Continue without a diagnostic.",
                acc=0xFF,
                dest=0x31C2,
            )
            return
        if name == "goto-for":
            stop(
                0x31BD,
                "Label in the FOR body",
                "The earlier tag left bit four set at $3E.",
                read=(0x3E, 0x10),
            )
            stop(
                0x31C0,
                "Check during translation",
                "The branch rejects the reference before evaluation of IF.",
                acc=15,
                dest=0x3128,
            )
            code = 0x3A
        else:
            stop(
                0x31AC,
                "Target of DO",
                "The earlier jump refers to the same statement number. Reject it as soon as I terminates the digits.",
                dest=0x3129,
            )
            code = 0x39
        stop(
            0x3136,
            "Sum the increments",
            f"Add the remaining increments and the $2A base to reach ${code:02X}.",
            acc=code,
        )
        diagnostic(code)
        return
    if name in {"jump-out", "jump-out-two", "jump-past", "jump-within"}:
        if name.startswith("jump-out"):
            stop(
                0x2FF3,
                "Set bit four",
                "A resolved class seven record gains the loop attribute.",
                dest=0x2FF5,
            )
            stop(
                0x2FEE,
                "Keep the forward reference",
                "The unresolved tag takes the ordinary append.",
                dest=0x2F66,
            )
        bind()
        restore(0)
        if name == "jump-within":
            restore(0)
        return
    if name in {"switch-loop", "switch-direct", "switch-escape"}:
        if name == "switch-direct":
            crossing(1, False)
        crossing(1, True)
        if name == "switch-escape":
            restore(1)
            restore(0)
        return
    if name == "switch-heading":
        stop(
            0x2EB1,
            "Unexpected declaration",
            "Action fourteen selects the $49 offset on page $30.",
            dispatch=(0x2EC1, 0x49),
        )
        stop(
            0x304C,
            "Unknown formal",
            "Add one to the $28 base for SWITCH S at this position.",
            acc=0x29,
        )
        diagnostic(0x29)
        return
    if name in {"plain-heading", "comment-heading", "comment-pair"}:
        stop(
            0x3A61,
            "Scan the heading",
            "Find the next declaration tag through pointer four.",
            dest=0x2A92,
        )
        for k in range(
            {"plain-heading": 0, "comment-heading": 1, "comment-pair": 2}[name]
        ):
            stop(
                0x2AA5,
                f"COMMENT {k + 1}",
                "Class $0E matches. Skip the tag and both link bytes.",
                dest=0x2AA7,
            )
            stop(
                0x2AAB,
                f"Scan comment text {k + 1}",
                "The pointer has advanced by three. Scan for another tag.",
                dest=0x2A92,
            )
        stop(
            0x2AA5,
            "Class zero",
            "The next tag is $80. Return with the pointer on the tag.",
            acc=14,
            dest=0x2AB1,
        )
        stop(
            0x2AB1,
            "Resume the call",
            "The same caller receives the same class in all three headings.",
            dest=0x3A63,
        )
        return
    if name in {"define-real", "switch-real", "label-twice"}:
        if name == "label-twice":
            stop(
                0x316F,
                "Second definition",
                "B8 is zero because the earlier label already has a destination.",
                dest=0x312D,
            )
            code = 0x34
        else:
            pc = 0x316C if name == "define-real" else 0x31B3
            stop(
                pc,
                "Class conflict",
                "Class two for REAL differs from seven for LABEL. XOR leaves five.",
                acc=5,
                dest=0x312E,
            )
            code = 0x30
        stop(
            0x3136,
            "Shared diagnostic",
            "The two class tests share 0060. A duplicate definition adds four for 0064.",
            acc=code,
        )
        diagnostic(code)
        return
    if name == "goto-real":
        stop(
            0x2F7F,
            "Wrong class",
            "Seven minus two minus one leaves four, with W1 set by the final subtraction.",
            acc=4,
            dest=0x2F81,
        )
        stop(
            0x2F0F,
            "Illegal label reference",
            "Two plus $3C selects 0076 for T.",
            acc=0x3E,
        )
        diagnostic(0x3E)
        return
    if name in {"absent-label", "present-label", "long-formal", "long-label"}:
        count = 6 if name == "long-formal" else 1
        stop(
            0x2F7F,
            "Formal LABEL",
            "Both classes are seven. The second subtraction wraps and clears W1.",
            acc=0xFF,
            dest=0x2F85,
        )
        stop(
            0x1F75,
            "Formal spelling length",
            "П10 copies $43 into A3. This counts the name in the heading.",
            write=(0x1B, count),
        )
        if count > 1:
            stop(
                0x2F95,
                "More letters",
                "One marker has been written and five name bytes remain.",
                acc=0xFB,
                dest=0x2F8C,
            )
        stop(
            0x2F95,
            "End of spelling",
            f"After {count} marker writes, A3 is zero.",
            acc=0,
            dest=0x2F97,
        )
        if name == "absent-label":
            stop(
                0x2F79,
                "Still no target",
                "F remains unresolved when the block closes.",
                dest=0x2F66,
            )
            diagnostic(0x3E)
        else:
            stop(
                0x3565,
                "Use the actual label",
                "Follow the argument to the assignment of four.",
                dest=0x3567,
            )
        return
    if name in {"goto-then", "if-false"}:
        if name == "goto-then":
            bind()
        stop(
            0x183A,
            "Label colon",
            "The grammar encounters the colon in L after THEN.",
            slot=(0x18EC, 0x3A),
        )
        stop(
            0x183A,
            "Read the offset",
            "The call at $18ED selects page $18, offset $EA.",
            slot=(0x18EE, 0xEA),
        )
        if name == "goto-then":
            restore(0)
        return
    if name in {
        "enter-compound",
        "enter-two",
        "leave-compound",
        "enter-block",
        "leave-block",
        "leave-blocks",
        "switch-compound",
        "switch-outer",
    }:
        if name in {"enter-block", "leave-block", "leave-blocks"}:
            for k in range(2 if name == "leave-blocks" else 1):
                stop(
                    0x2F79,
                    f"Search enclosing scope {k + 1}",
                    "No earlier matching name. Append the reference for the enclosing scope.",
                    dest=0x2F66,
                )
            if name == "enter-block":
                stop(
                    0x2F0F,
                    "Unresolved outer label",
                    "The definition inside the block did not resolve the outer jump.",
                    acc=0x3E,
                )
                diagnostic(0x3E)
                return
        if name == "switch-outer":
            stop(
                0x2F87,
                "Earlier switch entry",
                "The matched tag is unresolved. Keep the reference instead of writing formal markers.",
                dest=0x2F66,
            )
        bind()
        restore(
            {"enter-compound": 1, "enter-two": 2, "switch-compound": 1}.get(name, 0)
        )
        return
    if name in {"named-external", "used-external"}:
        stop(
            0x2FDE,
            "Earlier declaration",
            "Find F across the unit boundary. Advance pointer five by two.",
            dest=0x2FE0,
        )
        if name == "named-external":
            stop(
                0x2FE8,
                "Only EXTERNAL",
                "Class nine takes the plain append.",
                dest=0x2F66,
            )
        else:
            stop(
                0x2FE8,
                "Function use",
                "The call gives class four. Check the signature.",
                dest=0x2FEA,
            )
    else:
        stop(
            0x2FAD,
            "Name found",
            "The second unit has another reference to F.",
            acc=0x80,
            dest=0x2FAF,
        )
    if name == "formal-forward":
        stop(
            0x2FB2,
            "Earlier EXTERNAL",
            "Class nine accepts a more specific use.",
            dest=0x2FBD,
        )
        stop(
            0x223F,
            "Write function class",
            "Keep the high nibble of $89 and replace nine by four.",
            write=(0xAD, 0x84),
        )
        stop(
            0x2AF5,
            "One argument",
            "Add one to $D0 before updating the adjacent byte.",
            write=(0x44, 0xD1),
        )
        stop(
            0x223F,
            "Write arity",
            "The adjacent byte now holds $D1.",
            write=(0xAE, 0xD1),
        )
    elif name != "named-external":
        stop(
            0x2FB2,
            "Earlier function",
            "Class four needs both class and count checks.",
            dest=0x2FB4,
        )
        if name == "other-arity":
            stop(
                0x2FB8,
                "Argument count differs",
                "Two minus one minus one gives zero, with W1 set.",
                acc=0,
                dest=0x2FBA,
            )
            stop(
                0x2F0F,
                "Inconsistent calls",
                "Add three to the $3C base before checking for an unresolved function.",
                acc=0x3F,
            )
            diagnostic(0x3F)
            return
        stop(
            0x2FB8,
            "Matching count",
            "One minus one minus one wraps to $FF. Commit this pair.",
            acc=0xFF,
            dest=0x2F97,
        )
    if name == "external-function":
        stop(
            0x360D,
            "Skip the EXTERNAL record",
            "Class nine selects the same advance as class eight. P calls F and returns two through T.",
            dispatch=(0x3618, 0x4F),
        )
    else:
        stop(
            0x2F0F,
            "Definition still missing",
            "The count checks passed or F was only declared. The closing dollar sign still finds no definition.",
            acc=0x3C,
        )
        diagnostic(0x3C)
