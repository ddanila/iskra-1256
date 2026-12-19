"""Cross the translation, execution and listing paths of a declaration."""

from .reading_stops import ordered_stops

DECLARATIONS = {"Repeated initializers", "Statement functions", "Relisting a program"}


def guide_declarations(name, rows, mark):
    stop = ordered_stops(name, rows, mark)

    def position(code):
        stop(
            0x0D7D,
            "Grammar offset",
            f"BA receives the low byte of ${code:04X}.",
            write=(42, code & 255),
        )
        stop(
            0x1119,
            "Grammar page",
            f"$41 supplies the high byte. The displayed position is octal {code:04o}.",
            write=(65, code >> 8),
        )

    if name in {"repeat-empty", "repeat-leading"}:
        stop(
            0x1E5E,
            "First digit",
            "The first interval starts at '1'. Later digits can include zero.",
            slot=(0x1EF4, 49),
        )
        stop(
            0x2696,
            "Read zero",
            "BF is $30. Subtract the lower bound $31.",
            read=(47, 48),
        )
        stop(
            0x2698,
            "Skip the upper bound",
            "The subtraction borrows. Other grammar alternatives still get a turn.",
            dest=0x269A,
            acc=255,
        )
        stop(
            0x26A6,
            "Report the asterisk",
            "The pending count did not take the repetition path.",
            dest=0x213F,
        )
        position(0o2640)
    elif name == "repeat-high":
        stop(
            0x2553,
            "First pass",
            "Adding $EA to the prefix 22 carries. The grammar still looks ahead to the asterisk.",
            acc=0,
            dest=0x25DF,
        )
        stop(
            0x1CA3,
            "Read the count again",
            "Call the same decimal reader at $1EF2.",
            slot=(0x1C2B, 0xF2),
        )
        stop(
            0x255E,
            "Second digit of 220",
            "The new prefix is 22, still small enough for a byte.",
            write=(67, 22),
        )
        stop(
            0x2549,
            "Try appending zero",
            "Subtract $30 from the encoded digit.",
            read=(47, 48),
        )
        stop(
            0x2553,
            "Carry before multiplication",
            "22 + $EA carries. Leave $43 unchanged and report the position of zero.",
            acc=0,
            dest=0x25DF,
        )
        position(0o4375)
    elif name in {"repeat-plain", "repeat-cplain"}:
        if any(row[0] == 0x3C73 for row in rows):
            raise ValueError(f"{name} unexpectedly used the repetition loop")
        start = 0xF5 if name == "repeat-cplain" else 0x103
        stop(
            0x3E55,
            "First explicit value",
            "Write the leading digit pair of three.",
            write=(start, 48),
        )
        stop(
            0x39B7,
            "Single initializer",
            "Subtract $10 from marker $10 to read slot zero. Repetition would use slot seven.",
            dispatch=(0x39B9, 0),
        )
        stop(
            0x3C00,
            "Check the last slot",
            "One slot remains. Store the second three without decrementing $48.",
            dest=0x33C9,
        )
        stop(
            0x3E55,
            "Four-byte stride",
            f"Write $30 at ${start + 4:04X}.",
            write=(start + 4, 48),
        )
        if name == "repeat-cplain":
            common(name, stop, start)
        else:
            stop(
                0x3E9A,
                "Read X(2)",
                "The subscript calculation recovers the address of the second three.",
                read=(start + 4, 48),
            )
    elif name.startswith("repeat-"):
        repeat(name, rows, stop)
    elif name == "statement-int":
        stop(
            0x1D20,
            "Comma in INTEGER F,T",
            "Read $95 for another declaration after the comma.",
            slot=(0x1DA3, 0x95),
        )
        stop(
            0x2ED3,
            "Check the name class",
            "At the later F(, $51 holds two.",
            read=(81, 2),
        )
        stop(
            0x2ED6,
            "Fall outside the accepted class",
            "The low digit of two plus one is nonzero. $2EF5 selects the name diagnostic.",
            dest=0x2EF5,
            acc=3,
        )
        position(0o2362)
        stop(0x211E, "Show F", "The extension to the report prints the name F.", acc=70)
    elif name == "statement-inner":
        stop(
            0x2F7D,
            "Resolve F inside G",
            "Subtract class eight from four.",
            read=(39, 8),
            acc=4,
        )
        stop(
            0x2F7F,
            "Reject the class difference",
            "Subtracting one more gives $FB. W1 is set, so execute both increments.",
            dest=0x2F81,
            acc=0xFB,
        )
        stop(
            0x2F0D,
            "Select the diagnostic",
            "$3C plus two gives $3E, octal 0076.",
            acc=2,
        )
        stop(0x214E, "Cross to П10", "Send $3E for the report.", acc=62, dest=0x0D82)
        stop(0x211E, "Print the offending name", "Print F from the record.", acc=70)
    elif name == "statement-err":
        stop(
            0x1CA3,
            "Formal argument",
            "The definition with T reaches the call to the name reader.",
            slot=(0x1C98, 4),
        )
        stop(
            0x26A6,
            "Empty argument list",
            "F() reaches the grammar report on the closing parenthesis.",
            dest=0x213F,
        )
        position(0o2060)
    elif name.startswith("statement-") or name == "edit-function-short":
        function(name, stop)
    else:
        listing(name, rows, stop, mark)


def common(name, stop, start):
    keep = name.startswith("repeat-preserve")
    lower = 16 if keep else 0
    stop(
        0x3E83,
        "Last header",
        f"The second header lands on the lower bound at ${start + 7:04X}. "
        + (
            "Exponent sixteen leaves $10 intact."
            if keep
            else "Exponent zero replaces $10 with zero."
        ),
        write=(start + 7, lower),
    )
    stop(
        0x3E9A,
        "Read the lower bound",
        f"Read ${lower:02X} from the same address during subscripting.",
        read=(start + 7, lower),
    )
    stop(
        0x3E9A,
        "Read the upper bound",
        "The upper bound is still two.",
        read=(start + 11, 32),
    )
    if name in {"repeat-common", "repeat-cplain"}:
        stop(
            0x3A89,
            "Positive difference",
            "Two minus the changed lower bound plus one gives three. Subtracting the upper bound leaves one.",
            dest=0x34C6,
        )
        stop(
            0x34C8,
            "Beyond the end",
            "Report octal 0105. The failed access follows both successful stores.",
            acc=0x45,
        )
    elif name == "repeat-preserve-first":
        stop(
            0x3E9A,
            "Read the first value",
            "Offset zero selects the first copy of 3.E16.",
            read=(start, 48),
        )
    else:
        stop(
            0x3E9A,
            "Seven-byte stride",
            "Offset one selects the lower bound itself. "
            + (
                "X(2) reads one." if keep else "The changed bound makes X(1) read zero."
            ),
            read=(start + 7, lower),
        )


def repeat(name, rows, stop):
    start, count = {
        "repeat-two": (0x102, 2),
        "repeat-first": (0x102, 2),
        "repeat-before": (0x10C, 2),
        "repeat-trailing": (0x108, 2),
        "repeat-many": (0x106, 3),
        "repeat-mixed": (0x10C, 2),
        "repeat-single": (0x102, 1),
        "repeat-short": (0x104, 2),
        "repeat-long": (0x102, 2),
        "repeat-common": (0xF4, 2),
        "repeat-cfirst": (0xF4, 2),
        "repeat-preserve": (0xF7, 2),
        "repeat-preserve-first": (0xF7, 2),
        "repeat-limit": (0x10A, 219),
        "repeat-double": (0x108, 2),
    }[name]
    stride = 7 if name == "repeat-double" else 4
    first = {"repeat-many": 0x15, "repeat-limit": 0x60}.get(name, 0x30)
    end = start + (count - 1) * stride
    if sum(r[0] == 0x3C73 for r in rows) != count + (
        3 if name == "repeat-mixed" else 0
    ):
        raise ValueError(f"{name} unexpected number of calls")
    if name == "repeat-limit":
        for purpose in ("first pass", "second pass"):
            stop(
                0x2553,
                f"Prefix 21 for the {purpose}",
                "21 + $EA gives $FF. There is no carry.",
                acc=255,
                dest=0x2555,
            )
            stop(
                0x255E,
                "Append nine",
                "Ten times 21 plus nine is 219.",
                write=(0x43, 219),
            )
    stop(
        0x1CA3,
        "Encode the asterisk",
        "The grammar selects $C2 for repetition.",
        slot=(0x1C2E, 0xC2),
    )
    stop(
        0x2C1B,
        "Replace the source character",
        "Pointer nine has retreated to the character being replaced.",
        dest=0x21EB,
        acc=0xC2,
    )
    stop(
        0x3805,
        "Class C, selector two",
        "Read the binary count following $C2.",
        dest=0x34CE,
    )
    stop(
        0x34D4,
        "Store the count",
        f"Write {count} into $48 through A6. This is separate from the number of array slots.",
        write=(72, count),
    )
    stop(
        0x3809,
        "Push marker $17",
        "The precedence table will select the repeat loop.",
        acc=0x17,
        dest=0x20BC,
    )
    stop(
        0x3957,
        "Read priority one",
        "The marker selects entry $17 of the precedence table.",
        slot=(0x3917, 1),
    )
    stop(
        0x39B7,
        "Enter the loop",
        "The second dispatch uses $17 minus $10.",
        dispatch=(0x39C0, 0x73),
    )
    stop(
        0x3E55,
        "First copy",
        f"Write the leading digits to ${start:04X}.",
        write=(start, first),
    )
    if count > 1:
        stop(
            0x3C77,
            "Consume a repetition",
            f"The count falls to {count - 1}. The number in the digit group stays in place.",
            write=(72, count - 1),
        )
        stop(
            0x3C81,
            "Advance one element",
            f"Move pointer seven by {stride} bytes. Decrement the remaining slots.",
            dest=0x3FC0,
        )
        if name == "repeat-long":
            stop(
                0x33CD,
                "No room",
                "The array has no free slot left. Skip the store and restore the slot count to one.",
                dest=0x33CF,
            )
            stop(
                0x34C8,
                "Too many initializers",
                "Report octal 0101, then return to the loop.",
                acc=0x41,
            )
        else:
            stop(
                0x3E55,
                f"Copy {count}",
                f"The last leading pair lands at ${end:04X}.",
                write=(end, first),
            )
    if name in {
        "repeat-common",
        "repeat-cfirst",
        "repeat-preserve",
        "repeat-preserve-first",
    }:
        common(name, stop, start)
        return
    stop(
        0x3C7B,
        "Finish this group",
        "Zero minus one borrows. Discard one stack byte and leave the cursor in place.",
        acc=255,
        dest=0x3C7D,
    )
    if name == "repeat-mixed":
        stop(
            0x34D4,
            "Second group",
            "Read the repeat count of three for −1.",
            write=(72, 3),
        )
        stop(
            0x3E83,
            "Fifth header",
            "The fifth value has sign bit seven set.",
            write=(start + 19, 128),
        )
    elif name == "repeat-short":
        stop(
            0x3E9A,
            "Third slot",
            "The leading pair is still the unset marker $FF.",
            read=(end + stride, 255),
        )
        stop(0x34C8, "Read an unset value", "Report octal 0102.", acc=0x42)
    elif name == "repeat-trailing":
        stop(
            0x3E55,
            "Trailing four",
            "The single value follows both copies.",
            write=(end + stride, 64),
        )
    elif name != "repeat-long":
        addr = start if name == "repeat-first" else end
        stop(
            0x3E9A,
            "Read back the selected element",
            f"The subscript selects ${addr:04X}.",
            read=(addr, first),
        )


def function(name, stop):
    stop(
        0x360D,
        "Recognize the definition",
        "Class eight uses slot $3617 in the execution dispatch.",
        dispatch=(0x3617, 0x4F),
    )
    for j in range(2 if name == "statement-twice" else 1):
        stop(
            0x3504,
            f"Evaluate call {j + 1}",
            "Class eight enters the operand path at $353A.",
            dispatch=(0x350E, 0x3A),
        )
        stop(
            0x3957,
            "Priority twelve",
            "Marker eight has precedence twelve.",
            slot=(0x3908, 12),
        )
        stop(
            0x39A4,
            "Enter the definition",
            "Save the caller cursor in pointer five and find the declaration.",
            dispatch=(0x39AE, 0x5B),
        )
        stop(
            0x3A29,
            "Start the body",
            "Pointer two now names the body. Supply $3C.",
            acc=0x3C,
        )
        stop(
            0x3A0C,
            "Restore the selector",
            "The fourth byte popped is eight.",
            write=(29, 8),
        )
        stop(
            0x3A1A,
            "Keep the computed result",
            "Skip the reload at $3A21 and test for a pending conversion.",
            dest=0x3A2E,
        )
        stop(0x3F93, "No conversion", "Control bit four is set.", dest=0x3FA9, acc=16)
        stop(
            0x3A31,
            "Resume evaluation",
            "Set $33 and clear ACC. The shared store will clear $3B.",
            write=(51, 1),
        )
        stop(
            0x3A29, "Return to the caller", "Supply $3E for the matching exit.", acc=62
        )
    addr, digits = {
        "statement-id": (0xF4, "30"),
        "statement-in": (0xFD, "25"),
        "statement-half": (0xF5, "25"),
        "statement-twice": (0xFF, "25"),
        "statement-value": (0xFC, "40"),
        "statement-mul": (0x101, "60"),
        "statement-square": (0xF7, "16"),
        "edit-function-short": (0xD6, "30"),
    }[name]
    header = int(name in {"statement-square", "statement-twice"})
    stop(
        0x3E55,
        "Store A",
        f"The leading digit pair is ${digits}.",
        write=(addr, int(digits, 16)),
    )
    stop(
        0x3E83,
        "Append the exponent",
        f"Complete the value with header ${header:02X}.",
        write=(addr + 3, header),
    )
    if name == "edit-function-short":
        stop(
            0x2832,
            "List F after STOP",
            "Record $88 takes four bytes in the listing pass.",
            slot=(0x283C, 4),
        )
        stop(
            0x2832,
            "List T",
            "The next reference uses a three-byte record.",
            slot=(0x283E, 3),
        )


def listing(name, rows, stop, mark):
    if name in {"edit-loop", "edit-stride", "edit-initializer"}:
        star = name == "edit-initializer"
        token = 0xC2 if star else 0xCF
        length = 2 if star else 1
        stop(
            0x27E7,
            "Read the translated record",
            f"BF holds ${token:02X}. Add $50 modulo 256 to select the length.",
            read=(47, token),
        )
        stop(
            0x2832,
            "Advance pointer two",
            "Skip the marker and binary count."
            if star
            else "The loop marker takes just one byte.",
            slot=(0x2846 if star else 0x2853, length),
        )
        stop(
            0x2981,
            "Restore the source character",
            "Return $2A for the asterisk."
            if star
            else "Return $28 for the opening parenthesis of the READ loop.",
            slot=(0x2985, 42) if star else (0x2992, 40),
        )
    elif name == "edit-header":
        stop(
            0x2832,
            "Function name",
            "The $88 record for X has four bytes.",
            slot=(0x283C, 4),
        )
        stop(
            0x28BA,
            "Pending argument",
            "The input stops after X(I). Read $8F for I before an equals sign is supplied.",
            read=(24, 143),
        )
        stop(
            0x28BD,
            "Explicit exception",
            "XOR $8F sets W1. Remember this spelling even though the code exceeds $89.",
            dest=0x28CB,
        )
        stop(
            0x2832,
            "Argument length",
            "Advance four bytes past the pending record.",
            slot=(0x2843, 4),
        )
    elif name == "edit-pending":
        stop(0x28BA, "External name", "The entry for F uses $89.", read=(24, 137))
        stop(
            0x28C2,
            "Upper end of the range",
            "Subtracting $89 from $89 leaves W2 set. Continue to the test for $80.",
            dest=0x28C6,
            acc=0,
        )
        stop(
            0x28CB,
            "Remember the spelling",
            "Include F in the address map.",
            dest=0x270D,
        )
        stop(
            0x2832, "Skip the record", "The length entry gives four.", slot=(0x283D, 4)
        )
    elif name in {"edit-direct", "edit-cross-before"}:
        if any(row[0] == 0x27B2 and row[7] == 0x27B5 for row in rows):
            raise ValueError(f"{name} high nibble one in control")
        if name == "edit-direct":
            stop(
                0x28EB,
                "Ordinary entry",
                "Run the FOR loop without a jump into the body.",
            )
            stop(
                0x223F,
                "Save the stack",
                "The block entry saves $0FF3 at $012E.",
                write=(0x12F, 0xF3),
            )
            stop(
                0x223F,
                "Save the workspace",
                "The word at $00EB now contains $0130 in place of its own address.",
                write=(0xEC, 0x30),
            )
        stop(
            0x2133,
            "Read the original marker",
            "The relocated record at $0DD0 starts with $A2.",
            read=(0xDD0, 0xA2),
        )
        stop(
            0x27B2,
            "Class A",
            "Remove bit seven before testing for a double quote.",
            dispatch=(0x27BE, 0xD1),
        )
        stop(
            0x27D8,
            "Skip the marker",
            "XOR $22 sets W1. Advance without emitting this byte.",
            dest=0x27DA,
        )
        stop(
            0x2133,
            "Read BEGIN",
            "$E1 is still present. Compare $10 at $0DD0 after the SWITCH entry.",
            read=(0xDD2, 0xE1),
        )
    elif name == "edit-cross":
        run = next(i for i, row in enumerate(rows) if row[0] == 0x28EB)
        stop(
            0x28EB,
            "Run the program",
            "A SWITCH jumps straight to L inside the FOR body.",
        )
        stop(
            0x2133,
            "Link from L",
            "The label record contains $00F3 at $00FC.",
            read=(0xFD, 0xF3),
        )
        stop(
            0x375A,
            "Restore a skipped block",
            "The link at $00F3 has never been updated by $3698.",
            dest=0x38ED,
        )
        stop(
            0x2811,
            "Workspace points into code",
            "Load $00F3 from $00F3 into pointer three.",
            write=(0x6D, 0xF3),
        )
        stop(
            0x221C,
            "Read BEGIN as data",
            "Read $8B from $00F2 as the low byte of a saved stack pointer.",
            write=(0x67, 0x8B),
        )
        stop(
            0x2225,
            "Finish the stack pointer",
            "The preceding $01 completes $018B. Now push a $21 frame there.",
            write=(0x66, 1),
        )
        writes = [
            i
            for i in range(run, len(rows))
            if len(rows[i]) >= 12 and rows[i][-5] == 1 and 0xF3 <= rows[i][-4] <= 0xFA
        ]
        old = bytes.fromhex("00 f3 a2 20 e1 20 4c 87")
        new = bytes.fromhex("01 27 10 10 00 00 00 10")
        for j, (before, after) in enumerate(zip(old, new)):
            row = rows[writes[j]]
            if row[-4:] != [0xF3 + j, 255, before, after]:
                raise ValueError(f"{name} unexpected write at step {writes[j] + 1}")
        mark(
            writes[0],
            "Append a pointer",
            "The workspace writes $0127 over the first two bytes at $00F3.",
        )
        mark(writes[2], "Replace the marker", "Appending $10 replaces $A2 at $00F5.")
        mark(
            writes[4],
            "Overwrite BEGIN",
            "The second digit pair of one overwrites $E1 at $00F7 with zero.",
        )
        mark(
            writes[7],
            "Last changed byte",
            "The $10 at $00FA replaces $87. The following $11 00 F3 survives.",
        )
        stop(
            0x2133,
            "Read the moved marker",
            "After relocation $0DD0 holds $10.",
            read=(0xDD0, 16),
        )
        stop(
            0x27B2,
            "Class one",
            "$27B5 selects the two-byte reference reader. The original source has no such reference here.",
            dispatch=(0x27B5, 0xF6),
        )
        stop(
            0x2133,
            "A second reference",
            "Read $11 six bytes later. Pairwise advances change the record boundaries.",
            read=(0xDD6, 17),
        )
        stop(
            0x27B2,
            "Consume $11 00",
            "The reference scan leaves $F3 in the character stream.",
            dispatch=(0x27B5, 0xF6),
        )
        stop(
            0x2133,
            "Surviving byte",
            "The old low address byte now looks like the token ARRAY.",
            read=(0xDD8, 0xF3),
        )
        stop(
            0x0B71,
            "Token length",
            "The lower bank reads length seven for $F3.",
            slot=(0xBA8, 7),
        )
        stop(
            0x0BBB,
            "Print ARRAY",
            "The dictionary offset leads to the spelling of ARRAY.",
            slot=(0xBF2, 0x1D),
        )
    else:
        raise ValueError(f"Unknown listing case {name}")
