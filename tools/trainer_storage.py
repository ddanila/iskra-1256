"""Checked paths for trainer I/O, argument limits and FORTRAN storage."""

STORAGE = {
    "Keyboard and printer",
    "Parameter limits and names",
    "Array initialization",
    "COMMON storage",
}


def guide_storage(name, rows, mark, result):
    cursor = 0

    def stop(pc, title, note, *, dest=None, acc=None, read=None, write=None):
        nonlocal cursor
        for i in range(cursor, len(rows)):
            r = rows[i]
            if r[0] != pc or dest is not None and r[1] != dest:
                continue
            if acc is not None and r[3] & 255 != acc:
                continue
            if read and (r[-5] != 0 or (r[-4], r[-1]) != read):
                continue
            if write and (r[-5] != 1 or (r[-4], r[-1]) != write):
                continue
            cursor = mark(i, title, note) + 1
            return r
        raise ValueError(f"{name} missing {title} at {pc:04X} after step {cursor}")

    def store(addr, digit):
        nonlocal cursor
        cursor = result(cursor, addr, f"{digit}0 00 00 00") + 1

    def diagnostic(code):
        stop(
            0xD82,
            "Display diagnostic",
            f"П10 receives ${code:02X} in ACC and prints {code:04o} in octal.",
            acc=code,
        )

    if name == "printer-offline":
        for byte, title in [(13, "Carriage return"), (10, "Line feed")]:
            stop(
                0x9F9,
                title,
                "Select the printer before sending the byte.",
                dest=0xC18,
                acc=byte,
            )
            stop(
                0xC20,
                "No reply",
                "Device 12 left W1 clear. Skip the ready poll.",
                dest=0xC3B,
            )
            stop(
                0xC3D,
                "Echo disabled",
                "The diagnostic can now go to the CRT.",
                write=(0x62, 0),
            )
            diagnostic(0x62)
            stop(0xC45, "Resume", "Return to the newline routine.", dest=0x9FB)
        return

    if name.startswith("reset-"):
        result_end = result(0, 0xD0, "12 00 00 01")
        cursor = result_end + 1
        stop(
            0x100,
            "Keyboard Reset",
            "S108 selects page one between instructions. RAM survives and the stack is empty.",
            dest=0xF00,
        )
        stop(
            0xF00,
            "Shared exchange",
            "Call the same routine as power entry at $1642. The CRT clears.",
        )
        stop(
            0xC06,
            "First RUN",
            "The command 4 read waits for a new key. This contact never reaches the poll dispatcher.",
        )
        stop(
            0x1605,
            "Consumed key",
            "B0 receives RUN ($4D). Storing it leaves ACC zero.",
            write=(0x20, 0x4D),
        )
        stop(
            0xF02,
            "Warm return",
            "Clear console_mode and poll. The power-only clearing pass is skipped.",
            dest=0xF0E,
        )
        if name == "reset-rerun":
            stop(
                0xC08,
                "Second RUN",
                "This read comes from the poll loop. RUN selects the saved program.",
                write=(0x21, 0x4D),
            )
            result(cursor, 0xD0, "12 00 00 01")
        elif name == "reset-read":
            stop(
                0xC08,
                "DISPLAY",
                "The next key is DISPLAY ($53). STOP appears without another sum.",
                write=(0x21, 0x53),
            )
            if any(r[0] == 0x3F8E for r in rows[cursor:]):
                raise ValueError("unexpected execution after the first RUN")
        return

    if name.startswith("heading-"):
        stop(
            0x2C7B,
            "Fifteenth name",
            "The low nibble can still hold 15.",
            write=(0x4E, 15),
        )
        if name == "heading-sixteen":
            stop(
                0x2C77,
                "Low carry",
                "$0F + 1 sets W1, so the count stays at 15.",
                dest=0x2C7E,
                acc=16,
            )
            stop(
                0x213F,
                "Grammar position",
                "Report 1070 on the closing parenthesis through П10.",
            )
            stop(0x2C80, "Resume", "Go back to the workspace dispatcher.", dest=0x2C16)
        else:
            store(0x19E, 2)
            store(0x19E, 2)
        return

    if name == "external-dimension":
        stop(
            0x3080,
            "Conflicting class",
            "B7 = 9 gives ten without a low carry.",
            dest=0x3048,
            acc=10,
        )
        stop(
            0x304A,
            "Two increments",
            "The extra instruction at $3048 turns 0051 into 0052.",
            acc=2,
        )
        diagnostic(0x2A)
        return
    if name == "external-call":
        stop(
            0x1D20,
            "CALL argument",
            "Read $0F immediately after the descriptor at $1DD1.",
            acc=0xD2,
        )
        diagnostic(0x3C)
        return
    if name == "external-unresolved":
        stop(
            0x3155,
            "Class nine",
            "B7 equals nine. Skip the argument check at $3157.",
            dest=0x3159,
        )
        stop(
            0x315D,
            "Strip class",
            "The bottom six bits of control_flags give $10.",
            write=(0x44, 0x10),
        )
        diagnostic(0x3C)
        return

    if name in ("array-extra", "array-single", "common-single"):
        if name == "common-single":
            stop(
                0x1CA3,
                "Initializer",
                "Read the second byte of the grammar call at $1C50.",
                acc=0x51,
            )
        address = {"array-extra": 0x103, "array-single": 0xFF, "common-single": 0xF1}[
            name
        ]
        store(address, 1)
        if name == "array-extra":
            stop(
                0x33CD,
                "No free slot",
                "The size pair is zero. W1 is set. Do not store 2.",
                dest=0x33CF,
            )
            stop(
                0x33D1, "Restore count", "Increment $7E:$7F from zero to one.", acc=0x7F
            )
            stop(0x33D4, "Error offset", "$45 minus four selects octal 0101.", acc=0xFC)
            diagnostic(0x41)
        else:
            store(0xF0 if name == "array-single" else address, 1)
        return

    # A two-by-two array uses FORTRAN column order. In COMMON each slot
    # spans seven bytes even when only four are written in this precision.
    family, key = name.split("-", 1)
    if family == "dimension":
        index = ("first", "row", "column", "last").index(key)
        store(0x112 + 4 * index, 3)
        store(0xFB, 3)
        return
    vector = key.startswith("vector")
    if not vector:
        stop(
            0x2CA7,
            "Hold the first extent",
            "Action one saves 2 in the other digit group.",
            dest=0x2CB6,
            acc=1,
        )
        stop(
            0x2CA7,
            "Multiply extents",
            "Action two selects the multiplication path for 2 × 2.",
            dest=0x2CBA,
            acc=2,
        )
    stop(
        0x2CC2,
        "Store size",
        "Write the two-byte element count through pointer five.",
        acc=0xC5,
    )
    stop(
        0x2854,
        "Size in bytes",
        "Advance pointer eight by seven bytes for each element.",
    )
    if family in ("shared", "separate") or key in ("unused-unit", "vector-unit"):
        stop(
            0x2F1C,
            "Save the end",
            "Pointer nine receives the larger end before the next unit.",
            acc=0x89,
        )
    stop(
        0x2E57,
        "Restore the end",
        "The next allocation starts from pointer nine. The temporary end in pointer eight is replaced.",
        acc=0x98,
    )

    if family in ("alias", "separate"):
        # Check both writes, then the actual byte read for the final copy.
        b, x, a = {
            "alias-b": (0x10D, 0x10D, 0x106),
            "alias-x": (0x112, 0x112, 0x10B),
            "separate-b": (0x141, 0x125, 0x13A),
            "separate-x": (0x146, 0x12A, 0x13F),
        }[name]
        assignments = [(b, 9), (x, 3)]
        if key == "x":
            assignments.reverse()
        for address, digit in assignments:
            store(address, digit)
        addr = b if key == "b" else x
        digit = assignments[1 if b == x else 0][1]
        stop(
            0x3E9A,
            "Read " + ("B" if key == "b" else "X(2,1)"),
            f"Read ${digit}0 at ${addr:04X}. "
            + (
                "Both stores used this address."
                if b == x
                else "The stores occupy distinct slots."
            ),
            read=(addr, digit * 16),
        )
        store(a, digit)
        return

    index = ("first", "row", "column", "last")
    if family == "shared":
        addr = 0x140 + 7 * index.index(key)
        store(addr, 3)
        store(addr, 6)
        store(0x15C, 6)
        return
    if key in ("scalar", "unused-unit", "vector-unit"):
        x, a = {
            "scalar": (0x10C, 0x105),
            "unused-unit": (0x11C, 0x131),
            "vector-unit": (0x115, 0x123),
        }[key]
        store(x, 3)
        store(a, 3)
        return
    addr = {"vector": 0xFD, "other": 0x10C}.get(key)
    if addr is None:
        addr = 0xFD + 7 * index.index(key)
    store(addr, 3)
    if key == "first":
        store(addr, 3)
        return
    pc = 0x3EAD if key == "column" else 0x3E9A
    stop(
        pc,
        "Overwritten bound",
        f"The next subscript calculation reads $30 from ${addr:04X}, where the assignment just wrote it.",
        read=(addr, 0x30),
    )
    if key in ("column", "last"):
        stop(
            0x33F1,
            "Scale too large",
            "The masked exponent is at least six. Enter with the −1 bias.",
            dest=0x33F4,
        )
        diagnostic(0x44)
    else:
        stop(
            0x34C4,
            "Negative difference",
            "The lower bound has changed from 1 to 3. Index 2 fails the sign check.",
            dest=0x34C6,
        )
        diagnostic(0x45)
