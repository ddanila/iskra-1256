"""Follow a suspended translation across RECORD, a fresh TAPE and a new key."""

from .reading_cases import TRAINER
from .reading_stops import last_write, ordered_stops
from .trainer_block import ADDRESSES, input_block, record


def guide_pause(name, rows, mark):
    item = dict(TRAINER[name], id=name, image="trainer")
    cfg = item["p12"]
    source = cfg["loadFrom"]
    trial = source == "p12-record-trial"
    key = name.removeprefix("p12-pause-")
    tag = key.partition("-")[0]
    scan = tag in ("common", "finish")
    # Compare copies by physical address. The A group is outside the block.
    changed = {
        "live": (0x3C, 5),
        "class": (0xFE0, 5),
        "low": (0xFE0, 0),
        "reverse": (0xFE0, 5),
        "cursor": (0x68, 0),
        "finish-skip": (0x69, 2),
        "common-skip": (0x69, 0),
    }
    control = 0x69 if scan else 0x68 if trial else 0xFE0
    addr, bit = changed.get(key, (control, None))
    offset = ADDRESSES.index(addr)
    before, copy = record(source), input_block(item)
    checksum = key in ("sum", "check") or key.endswith("-sum")
    failed = checksum or bit is not None
    original = {"finish": 0x9E, "common": 0xC6}.get(tag, 5 if trial else 0)
    received = original if bit is None else original ^ (1 << bit)
    if (
        source
        != (
            "p12-record-" + tag
            if scan
            else "p12-record-trial"
            if key in ("check", "cursor", "heading")
            else "p12-record-false"
            if key == "reverse"
            else "p12-record-true"
        )
        or before[offset] != original
        or copy[offset] != received
        or copy[-1] != (before[-1] + checksum) % 256
        or [i for i in range(len(copy) - 1) if copy[i] != before[i]]
        != ([] if bit is None else [offset])
    ):
        raise ValueError(f"{name} changed cassette control")

    stop = ordered_stops(name, rows, mark)
    stop(
        0x1618,
        "Load an unfinished program",
        f"A fresh receiver gets the bytes from {source}. The sender stopped "
        + {"finish": "after END$.", "common": "after COMMON."}.get(
            tag, "after the heading F(X)." if trial else "after the digit in B:=1."
        ),
        acc=0,
    )
    loads = [i for i, t in enumerate(rows) if t[0] == 0x15A5 and t[-4] == addr]
    if len(loads) != (3 if failed else 1) or any(
        rows[i][-1] != received for i in loads
    ):
        raise ValueError(f"{name} changed payload or retry count")
    mark(
        loads[-1],
        "Last copy into RAM",
        f"Offset ${offset:02X} goes to ${addr:04X}. "
        + (
            f"The copy holds ${received:02X} in place of ${original:02X}."
            if bit is not None
            else f"The byte remains ${original:02X}."
        ),
    )
    last = loads[-1]

    def locate(i, title, note):
        stop.index = i
        return mark(i, title, note)

    stop = ordered_stops(name, rows, locate, start=last + 1)
    stop(
        0x15AF,
        "Compare checksums",
        f"Received ${copy[-1]:02X}, computed ${sum(copy[:-1]) & 255:02X}. "
        + (
            "The sum alone changed."
            if checksum
            else "All three copies failed."
            if failed
            else "The block is intact."
        ),
        dest=0x156C if failed else 0x15B1,
    )
    if failed:
        stop(
            0x15CA,
            "Report 0145",
            "The old RAM contents are gone. The terminal can still accept a new key.",
            dest=0x0D82,
        )
    stop(
        0x150C,
        "Poll with the loaded program",
        "The caller on the hardware stack belongs to the receiver. The grammar stack came from tape.",
        dest=0x0F10,
    )
    if scan:
        guide_skip(name, rows, stop, last, tag, bit is not None, received)
    elif trial:
        guide_trial(name, rows, stop, last, key == "cursor")
    else:
        guide_assignment(name, rows, stop, last, key, received)


def guide_assignment(name, rows, stop, last, key, received):
    saved = 0 if key == "live" else received
    live = received if key == "live" else 0
    stop(
        0x24DC,
        "Restore a clear marker",
        "After the semicolon, action $0C pops zero from $0FDF into $3B.",
        write=(0x3B, 0),
    )
    stop(
        0x2133,
        "Read the saved class",
        f"Pointer zero now selects $0FE0. Its byte is ${saved:02X}.",
        read=(0xFE0, saved),
    )
    use = stop.index
    restored = stop(
        0x24E0,
        "Replace the live class",
        f"The stack supplies ${saved:02X}. The previous ${live:02X} at $3C no longer matters.",
        write=(0x3C, saved),
    )
    store = stop.index
    if (
        rows[last_write(rows, 0xFE0, use)][0] != 0x15A5
        or restored[-2] != live
        or rows[last_write(rows, 0x3C, store)][0] != 0x15A5
    ):
        raise ValueError(f"{name} changed class provenance")
    stop(
        0x24B6,
        "Check the expression",
        "With no marker at $3B, discard the destination class instead of comparing it.",
        dest=0x24C7,
    )
    stop(
        0x2133,
        "Recover the destination marker",
        "B supplied $80. The old marker in this pair is distinct from the expression marker just restored.",
        read=(0xFE5, 0x80),
    )
    stop(0x24C9, "Restore the marker for B", "Write $80 to $3B.", write=(0x3B, 0x80))
    stop(
        0x24D1,
        "The old marker is set",
        "The test of $3C is now necessary.",
        dest=0x24D3,
    )
    stop(
        0x24D3,
        "Read the restored class",
        "The intervening pushes reused $0FE0 but spared $3C.",
        read=(0x3C, saved),
    )
    branch = stop.index + 2
    if last_write(rows, 0x3C, branch) != store:
        raise ValueError(f"{name} another store supplied $3C")
    difference = (saved - 1) & 255
    after = stop(
        0x24D5,
        "Test the entire byte",
        f"${saved:02X} minus one gives ${difference:02X}. W2 records the absence of a borrow.",
        acc=saved,
    )
    if after[4] & 1023 != difference | ((saved & 15 != 0) << 8) | ((saved != 0) << 9):
        raise ValueError(f"{name} changed class subtraction")
    stop(
        0x24D6,
        "Accept the assignment" if saved else "Reject the assignment",
        "Any nonzero class passes, even $01."
        if saved
        else "W2 is clear. Jump to the grammar failure.",
        dest=0x2411 if saved else 0x24D8,
        acc=difference,
    )
    if not saved:
        stop(
            0x26A6,
            "Report position 1700",
            "Mode and depth are zero. The cursor identifies $19C0, offset $03C0 in the grammar.",
            dest=0x213F,
        )
        return

    c = int(key != "reverse")
    for label, dest, value in (("B", 0xFC, 1 - c), ("C", 0xFD, c)):
        literal = "TRUE" if value else "FALSE"
        stop(
            0x3897,
            f"Evaluate {literal}",
            "Index eight increments ACC before $38D8. Index ten enters with zero.",
            dispatch=(0x38A1 if value else 0x38A3, 0xD7 if value else 0xD8),
        )
        stop(
            0x38D8,
            f"Stage {literal}",
            "Set the byte at $42 for the Boolean store.",
            write=(0x42, value),
        )
        literal_store = stop.index
        stop(
            0x223F,
            f"Initialize {label}",
            f"Write {value} through pointer seven to ${dest:04X}.",
            write=(dest, value),
        )
    stop(
        0x37DC,
        "Read the number one",
        "The number clears the class at $3C. It leaves the previous Boolean value in $42.",
        write=(0x3C, 0),
    )
    stop(
        0x3F7E,
        "Choose by destination",
        "B has control bit five set. The numeric field is never copied to B.",
        dest=0x3F80,
    )
    stop(
        0x3F80,
        "Reuse the last Boolean",
        f"The last writer of $42 was C’s literal. Reuse {c} for B:=1.",
        read=(0x42, c),
    )
    start = stop.index
    write = stop(
        0x223F, "Replace B", f"The old {1 - c} becomes {c} at $00FC.", write=(0xFC, c)
    )
    assignment = stop.index
    stop(
        0x3F87,
        "Return to the assignment",
        "The one-byte store returns directly.",
        dest=0x3BF8,
    )
    stop(
        0x2133,
        "Read B for IF",
        "Pointer seven selects the byte just written.",
        read=(0xFC, c),
    )
    if (
        last_write(rows, 0x42, start) != literal_store
        or last_write(rows, 0xFC, stop.index) != assignment
        or write[-2] != 1 - c
    ):
        raise ValueError(f"{name} changed Boolean data flow")
    stop(
        0x3883,
        "Select THEN" if c else "Select ELSE",
        "Nonzero skips the three-byte jump." if c else "Zero takes the saved jump.",
        dest=0x3885 if c else 0x3869,
    )
    numeric_result(name, rows, stop, 0xF8, c, "A")


def numeric_result(name, rows, stop, addr, value, label):
    field = bytes([value << 4, 0, 0, 0 if value else 0x40])
    stop(
        0x3F8E,
        f"Store {label}",
        f"Through pointer seven write {field.hex(' ').upper()} beginning at ${addr:04X}.",
        dest=0x3E67,
    )
    start = stop.index
    stop(
        0x3E84,
        f"Return with {label} = {value}",
        "The last byte is the packed header. The caller resumes at $3F90.",
        dest=0x3F90,
    )
    w = [(t[-4], t[-1]) for t in rows[start : stop.index] if t[0] in (0x3E55, 0x3E83)]
    if w != list(enumerate(field, addr)):
        raise ValueError(f"{name} changed stored {label}")


def guide_trial(name, rows, stop, last, changed):
    page = 4 if changed else 5
    stop(
        0x25A5,
        "Insert the new line",
        "Resume source input with the loaded cursor.",
        read=(0x60, 0),
    )
    stop(
        0x2389,
        "Fetch a grammar byte",
        f"Pointer one is ${page:02X}A8. Add $16 to the page for a ROM read via П10.",
        dest=0x1647,
    )
    use = stop.index
    if (
        last_write(rows, 0x68, use) != last
        or rows[last_write(rows, 0x69, use)][-1] != 0xA8
    ):
        raise ValueError(f"{name} changed grammar cursor provenance")
    if changed:
        stop(
            0x1AC5,
            "Read $B8 instead of $EE",
            "Bit zero of the page changed the grammar rule. $B8 requires an argument.",
            slot=(0x1AA8, 0xB8),
        )
        stop(
            0x1AC5,
            "Read argument six",
            "Use the next column of the same ROM page.",
            slot=(0x1AA9, 6),
        )
        stop(
            0x2EE0,
            "Choose an attribute",
            "The low digit selects $38 + 6. The expected high digit is zero.",
            read=(0x47, 6),
        )
        stop(
            0x2EEA,
            "Read the high digit",
            "The restored $10 at $3E gives one.",
            read=(0x3E, 0x10),
        )
        stop(
            0x2EEE,
            "Digits differ",
            "One minus zero is nonzero. W1 is clear.",
            dest=0x2EF0,
        )
        stop(
            0x2EF0,
            "A trial is still active",
            "The heading left one at $35. Compare bridge-sub-change with zero here.",
            read=(0x35, 1),
        )
        branch = stop(
            0x2EF3,
            "Defer the mismatch",
            "One minus one did not borrow. W2 skips the position report.",
            dest=0x2EF9,
        )
        decision = stop.index
        if not branch[3] & 512 or any(
            rows[last_write(rows, addr, decision)][0] != 0x15A5 for addr in (0x35, 0x3E)
        ):
            raise ValueError(f"{name} changed trial premises")
        stop(
            0x2EFA,
            "Set the failure flag",
            "Store one at $36. The next descriptors use the failed-match route.",
            write=(0x36, 1),
        )
        stop(
            0x23AB,
            "Scan to the alternative",
            "Action five starts a skip. The scan passes the parenthesis rule.",
            dispatch=(0x23B2, 0xF5),
        )
        stop(
            0x23AB,
            "Pop the grammar return",
            "The $82 at $1ABA selects the return handler. The pair on the grammar stack is unchanged.",
            dispatch=(0x23AF, 0xCA),
        )
        stop(0x217A, "Recover page five", "Pop the high byte first.", write=(0x68, 5))
        stop(
            0x2183,
            "Recover offset $98",
            "Advance from $0598 to action four at $1B99.",
            write=(0x69, 0x98),
        )
        stop(
            0x2418,
            "Leave the trial",
            "Reset mode, then clear the failure flag.",
            write=(0x35, 0),
        )
        stop(
            0x241A,
            "Resume normal matching",
            "Continue at $1B9A in the original page.",
            write=(0x36, 0),
        )
    else:
        stop(
            0x1BDD,
            "Read the original option",
            "$1BA8 gives $EE. The next key is F, outside this alternative.",
            slot=(0x1BA8, 0xEE),
        )
        stop(0x250D, "Option mismatch", "Record the failure at $36.", write=(0x36, 1))
        stop(
            0x23C6,
            "Try the next option",
            "Clear the flag to try the following candidate.",
            write=(0x36, 0),
        )
    args = [t[-1] for t in rows[use:] if t[0] == 0x2EE0]
    if args != ([6] if changed else []) + [7, 0x16, 4]:
        raise ValueError(f"{name} changed sequence of grammar checks")
    stop(
        0x2EE0,
        "Check the name",
        "Back on the assignment path, argument seven selects $3F.",
        read=(0x47, 7),
    )
    stop(
        0x2EEE,
        "Agree on the class",
        "W1 now selects the ordinary continuation.",
        dest=0x2E7C,
    )
    numeric_result(name, rows, stop, 0x109, 3, "F")
    stop(
        0x3A00,
        "Return from F",
        "The result of adding one to two becomes the caller’s operand.",
        dest=0x2152,
    )
    numeric_result(name, rows, stop, 0x110, 3, "A")


def guide_skip(name, rows, stop, last, tag, changed, received):
    def first_advance():
        stop(
            0x200A,
            "Advance before reading",
            f"The last TAPE store supplies ${received:02X}. "
            f"The first lookup uses ${received + 1:02X}.",
            read=(0x69, received),
        )
        if last_write(rows, 0x69, stop.index) != last:
            raise ValueError(f"{name} lost the cursor from TAPE")

    def skip_mode():
        stop(
            0x250D,
            "Enter the skip path",
            "Set $36 to one. $2392 will fall through.",
            write=(0x36, 1),
        )

    def dispatch(slot, dest, title, note):
        pc = (
            0x23AB
            if slot < 0x23BD
            else 0x23FB
            if slot < 0x2400
            else 0x2401
            if slot < 0x2409
            else 0x2430
        )
        stop(pc, title, note, dest=dest, dispatch=(slot, dest & 255))

    if tag == "finish":
        first_advance()
        stop(
            0x16C6,
            "Read the lower bound",
            "Treat this byte as data, even when it would be a grammar head on another path.",
            slot=(0x169B, 0x91) if changed else (0x169F, 0xF4),
        )
        stop(
            0x2697,
            "Compare the dollar",
            "BF is $24. Both lower bounds are too high.",
            acc=0x24,
            read=(0x20, 0x91 if changed else 0xF4),
        )
        stop(
            0x2698,
            "Discard the upper bound",
            "W2 is clear. Advance without reading it.",
            dest=0x269A,
        )
        stop(
            0x269F,
            "Choose another alternative",
            "Mode one suppresses a diagnostic.",
            dest=0x26AA,
        )
        skip_mode()
        if changed:
            stop(
                0x16C6,
                "Read $87",
                "$169D now lies ahead of the cursor.",
                slot=(0x169D, 0x87),
            )
            dispatch(
                0x23B4,
                0x237F,
                "Skip $87",
                "Index seven advances one byte. It never reaches the subtraction at $23F6.",
            )
            dispatch(
                0x23AD,
                0x23BD,
                "Skip $80 and its argument",
                "Advance twice, past $169F. The next byte is $F9.",
            )
            stop(
                0x16C6,
                "Pass $F9",
                "This byte takes the one-byte exit at $239E.",
                slot=(0x16A0, 0xF9),
            )
        stop(
            0x16C6,
            "Read $88",
            "All three copies reach the same byte at $16A1.",
            slot=(0x16A1, 0x88),
        )
        dispatch(
            0x23B5,
            0x23F5,
            "Select a second table",
            "Index eight enters the bias calculation with ACC zero.",
        )
        stop(
            0x23F8, "Wrap past $FF", "Keep byte($88 + $7D) = 5 in A0.", write=(0x18, 5)
        )
        dispatch(
            0x23FF,
            0x2400,
            "Take the two increments",
            "$23FB tests the entry route. A0 still holds five.",
        )
        dispatch(
            0x2408,
            0x2428,
            "Use column five",
            "Enter mode one. The preceding column cannot be selected by $87.",
        )
        stop(
            0x16C6,
            "Find the marker",
            "The $84 at $16A4 gives column one.",
            slot=(0x16A4, 0x84),
        )
        dispatch(0x2404, 0x2414, "Drop the saved pair", "Advance the stack twice.")
        stop(
            0x241A,
            "Resume normal decoding",
            "The next grammar byte is a literal dollar.",
            write=(0x36, 0),
        )
        stop(
            0x16C6,
            "Find the second dollar",
            "$16A5 supplies $24 before the return action.",
            slot=(0x16A5, 0x24),
        )
        return

    skip_mode()
    first_advance()
    if changed:
        stop(
            0x1E5E,
            "Miss the $81 marker",
            "Read $89 with $36 still one.",
            slot=(0x1EC8, 0x89),
        )
        dispatch(0x23B6, 0x237F, "Skip the cursor save", "Advance to $1EC9.")
        stop(
            0x1E5E,
            "First reading of $8E",
            "The skip path leaves the count alone.",
            slot=(0x1EC9, 0x8E),
        )
        dispatch(0x23BB, 0x237F, "Skip the clear", "Index fourteen advances by one.")
        dispatch(0x23B0, 0x23F5, "Use $83", "The bias now gives zero.")
        dispatch(
            0x2403, 0x2409, "Scan for $84", "Read records through the next end marker."
        )
        stop(
            0x1E5E,
            "Reach $1ED6",
            "The comparison at $240D ends the scan.",
            slot=(0x1ED6, 0x84),
        )
        dispatch(
            0x23FE, 0x24AA, "Use the single increment", "$8A enters directly at $23FA."
        )
        stop(
            0x24AA,
            "Clear the switch",
            "The next successful cursor save will set $64.",
            write=(0x64, 0),
        )
        dispatch(0x23AF, 0x23CA, "Return from the rule", "Action $82 pops a cursor.")
        stop(0x217A, "Restore the page", "Select page six.", write=(0x68, 6))
        stop(
            0x2183,
            "Restore the offset",
            "The next advance starts from $0657.",
            write=(0x69, 0x57),
        )
        stop(
            0x23C6,
            "Leave the first skip",
            "Mode one allows the $81 exit.",
            write=(0x36, 0),
        )
        skip_mode()
    stop(0x1E5E, "Recognize the marker", "Now read $81 at $1EC7.", slot=(0x1EC7, 0x81))
    dispatch(0x23AE, 0x23C1, "Test the mode", "The subtraction of one succeeds.")
    stop(
        0x23C6,
        "Resume normal decoding",
        "The next $89 will save the cursors.",
        write=(0x36, 0),
    )
    dispatch(
        0x243B, 0x249D, "Save the cursors", "Normal actions use the low five bits."
    )
    stop(
        0x1E5E,
        "Read the count action",
        "$1EC9 supplies $8E with $36 clear.",
        slot=(0x1EC9, 0x8E),
    )
    dispatch(
        0x2440,
        0x24AE,
        "Select the clear",
        "Index fourteen now runs the ordinary handler.",
    )
    stop(
        0x24AE,
        "Clear the count",
        "Start counting name characters at zero.",
        write=(0x43, 0),
    )
    stop(
        0x24F2,
        "Count X",
        "X has one character. The program later prints A = 2.",
        write=(0x43, 1),
    )
