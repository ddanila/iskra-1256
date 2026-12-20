"""Guide the alternate arrivals inside CALL operands and decimal tables."""

from .reading_stops import last_write
from .trainer_fraction import enter_tail


def guide_operands(name, rows, mark):
    label = name == "operand-label"
    pair = name == "operand-pair"
    stop = enter_tail(name, rows, mark, 4, count=1, high=16)
    clear = next(i for i, row in enumerate(rows) if row[0] == 0x094C)
    origin = last_write(rows, 255, clear)
    if name in ("operand-name", "operand-link", "operand-one", "operand-sum"):
        guide_flags(name, rows, mark)
    if name in ("operand-one", "operand-sum"):
        return guide_control(name, rows, mark, stop, origin)
    low = 0xB0 if label else 0xE0
    if rows[origin][0] != 0x223F or rows[origin][-1] != (0xB7 if label else 0xEE):
        raise ValueError(f"{name} lost the last write at $FF")
    mark(
        origin,
        "Save a reference",
        "The byte at $00FF will later supply the low part of a reference. Watch the digit that rounding changes.",
    )
    stop(
        0x094C,
        "Clear a digit in the reference",
        "Change $B7 to $B0. In this layout the saved assignment destination is elsewhere."
        if label
        else "A0 is $FF. Clearing that low digit changes the destination from $00EE to $00E0.",
        write=(255, low),
    )
    if label:
        stop(
            0x3E55,
            "Write the leading pair",
            "This destination is $0110. The number remains intact for the later output.",
            write=(0x110, 0x12),
        )
        stop(
            0x2133,
            "Read the changed reference",
            "The next byte after $00 at $00FE is the altered $B0.",
            read=(255, 0xB0),
        )
        stop(
            0x2133,
            "Read the name",
            "The two bytes here are $41 and $82. Follow the address $1001 at $B2.",
            read=(0xB0, 0x41),
        )
        stop(
            0x2133,
            "Leave installed RAM",
            "The read at $1001 supplies zero. The next one also supplies zero.",
            unmapped_read=(0x1001, 0),
        )
        stop(
            0x2133,
            "Follow the carry",
            "Read $01 and $00 at the bottom of RAM. This link leads to $0100.",
            read=(0, 1),
        )
        stop(
            0x2133,
            "Find the assignment token",
            "$DD supplies digit thirteen to $3504.",
            read=(0x100, 0xDD),
        )
        stop(
            0x3504,
            "Read the operand check",
            "Index thirteen reads $4E from $3513 and selects the CALL at $354E.",
            dispatch=(0x3513, 0x4E),
        )
        stop(
            0x354E,
            "Push a pair",
            "A zero argument makes the second read wrap from $00 to $FF.",
            dest=0x215B,
            acc=0,
        )
        stop(
            0x216C,
            "Return to $FF",
            "Copy the altered reference byte into B0.",
            read=(255, 0xB0),
        )
        stop(
            0x223F,
            "Save an operator",
            "Push $B0 at $0FF7. Its high digit lies above the usual classes.",
            write=(0xFF7, 0xB0),
        )
        stop(
            0x3957,
            "Use priority $93",
            "Read a dispatch offset as priority. It exceeds the incoming priority two.",
            slot=(0x39B0, 0x93),
        )
        stop(
            0x399D,
            "Retreat instead of entering a body",
            "Class eleven reads $5B from $39AA. The page here is $39, so the destination is $395B.",
            dispatch=(0x39AA, 0x5B),
        )
        stop(
            0x3E55,
            "Write outside installed RAM",
            "The store at $B13B cannot change the number saved earlier at $0110.",
            unmapped_write=(0xB13B, 0x12),
        )
        return
    stop(
        0x2133,
        "Use the new address",
        "Take the destination low byte from $00FF.",
        read=(255, 0xE0),
    )
    code = {
        "operand-link": 0x81,
        "operand-name": 0x81,
        "operand-pair": 0x82,
        "operand-direct": 0x85,
    }[name]
    stop(
        0x3E55,
        "Overwrite the next action",
        "Store the third pair in the program at $00E2.",
        write=(0xE2, 0x50),
    )
    stop(
        0x3E55,
        "Write the fourth pair",
        f"The digits following the zero give ${code:02X} at $00E3.",
        write=(0xE3, code),
    )
    stop(
        0x3E83,
        "End with the signed scale",
        "The exponent byte $84 at $00E6 is followed by the unmodified program.",
        write=(0xE6, 0x84),
    )
    stop(
        0x2133,
        "Enter class eight",
        "Read the pair just written as the next action.",
        read=(0xE3, code),
    )
    if code == 0x81:
        stop(
            0x2133,
            "Follow the header",
            "A zero byte and the scale form $0084. Pointer fifteen there holds $00A8.",
            read=(0xE6, 0x84),
        )
        stop(
            0x2133,
            "Read the program header",
            "BEGIN supplies the low digit eleven.",
            read=(0xA8, 0x8B),
        )
        stop(
            0x3504,
            "Use tag eleven",
            "The following operand check supplies the offset $1A.",
            dispatch=(0x3511, 0x1A),
        )
        if name == "operand-name":
            guide_names(rows, mark, stop)
        else:
            stop(
                0x351A,
                "Push a zero",
                "Here $3A holds zero. Compare the program ending in A:=1 where the same read gives $80.",
                read=(0x3A, 0),
            )
            stop(
                0x3957,
                "Look up priority one",
                "This zero operator will not select class eight.",
                slot=(0x3900, 1),
            )
            stop(
                0x3504,
                "Repeat tag eleven",
                "The next scan reaches BEGIN again. This run reports TOO BIG and returns to RUN.",
                dispatch=(0x3511, 0x1A),
            )
        return
    if pair:
        stop(
            0x3E55,
            "Cross a page",
            "The extra copy crosses $FF. Its final post-increment leaves A2 at $04.",
            write=(0x100, 0x50),
        )
        stop(
            0x3E57,
            "Leave four in A2",
            "The final store used offset three. A later alternate instruction reads the new low digit.",
            write=(26, 4),
        )
    stop(
        0x2133,
        "Read END",
        "After the overwritten portion the program still has $D4 at $00E9.",
        read=(0xE9, 0xD4),
    )
    pop = next(i for i, r in enumerate(rows) if r[0] == 0x3951)
    writer = last_write(rows, 0xFFC, pop)
    if (
        rows[writer][0] != 0x223F
        or rows[writer][-1] != 0x99
        or rows[writer - 16][-4:] != [0x69, 255, 0x99, 0x99]
    ):
        raise ValueError("Missing origin of stacked byte $99")
    mark(
        writer - 16,
        "Read pointer one",
        "The low byte of pointer one was $99 at this earlier push.",
    )
    mark(
        writer,
        "Save $99",
        "Write the low byte to $0FFC. It survives the numeric assignment.",
    )
    stop(
        0x2133,
        "Pop $99",
        "After the closing marker and an address, pointer zero reaches the earlier push.",
        read=(0xFFC, 0x99),
    )
    stop(
        0x3957,
        "Use the DISPATCH opcode",
        "Priority at $3999 is $30. The incoming priority is zero.",
        slot=(0x3999, 0x30),
    )
    stop(
        0x399D,
        "Read an offset on a different page",
        "Class nine reads $51 from $39A8. This selects $3951 instead of the $3A51 entry reached through $39A4.",
        dispatch=(0x39A8, 0x51),
    )
    operand, token, priority = (4, 0xFC, 0xC3) if pair else (0xE6, 0xFA, 0x3B)
    stop(
        0x3951,
        "Execute the CALL operand",
        f"Subtract A2.low from zero. The result is ${token:02X}. No CALL has taken place here.",
        read=(26, operand),
    )
    stop(
        0x3952,
        "Supply a new operator",
        "Repeat the precedence comparison without popping the stack.",
        write=(29, token),
    )
    stop(
        0x3957,
        "Look up the new priority",
        "The operand of CALL gives $C3." if pair else "The RET opcode gives $3B.",
        slot=(0x3900 + token, priority),
    )
    stop(
        0x399D,
        "Select class fifteen",
        "$39AE gives $5B. Restore the stack pointer through $395B despite the higher priority.",
        dispatch=(0x39AE, 0x5B),
    )
    stop(
        0x2133,
        "Reach the dollar",
        "The execution reader finds $24. No value was printed before STOP.",
        read=(0xEA, 0x24),
    )


def guide_names(rows, mark, stop):
    stop(
        0x351A,
        "Push the expression flag",
        "The saved flag at $3A is $80. Compare the zero in operand-link.",
        read=(0x3A, 0x80),
    )
    stop(
        0x223F,
        "Leave a new stack byte",
        "The flag goes to $0FF6. Later reductions expose this byte.",
        write=(0xFF6, 0x80),
    )
    stop(
        0x2133,
        "Read the flag as an operator",
        "Use the entire byte $80 as the priority index.",
        read=(0xFF6, 0x80),
    )
    stop(
        0x3957,
        "Read priority $6C",
        "This slot also gives an offset for the operand classes.",
        slot=(0x3980, 0x6C),
    )
    stop(
        0x399D,
        "Select class eight",
        "Slot $39A7 gives $35. Use page $39 to enter the priority table.",
        dispatch=(0x39A7, 0x35),
    )
    stop(
        0x3935,
        "Execute two priorities",
        "The priorities three and four form CALL $2304 in bank one.",
        dest=0x2304,
    )
    stop(
        0x2304,
        "Enter the hundreds table",
        "The low byte of 500 is $F4. With ACC zero this sets A4 to zero.",
        write=(28, 0),
    )
    stop(
        0x2305,
        "Wrap A4",
        "The low byte of 600 decrements the same register. The next read uses $FF.",
        write=(28, 255),
    )
    stop(
        0x2306,
        "Recover the changed address",
        "Use the byte just changed by the fractional clear.",
        read=(255, 0xE0),
    )
    stop(
        0x2309,
        "Enter the high bytes",
        "$E0 XOR $84 gives $64. The first two high bytes form CALL $2000 with this nonzero argument.",
        acc=0x64,
        dest=0x2000,
    )
    stop(
        0x2002,
        "Move the execution cursor",
        "The low byte $EA plus $64 plus one becomes $4F. Only the last increment supplies the carry test.",
        write=(0x6B, 0x4F),
    )
    stop(
        0x230B,
        "Enter the name printer",
        "The high bytes of 300 and 400 supply CALL $2101. Enter one byte after the ordinary start.",
        dest=0x2101,
    )
    stop(
        0x2101,
        "Execute the pointer operand",
        "$84 reads B4 here. Zero becomes the saved page of pointer fifteen.",
        read=(36, 0),
    )
    stop(
        0x2114,
        "Find an empty spelling",
        "The previous byte was already a delimiter. The following increment brings pointer fifteen back to six.",
        dest=0x2116,
    )

    # Both scans use the same starting address. Check the source of each
    # character, including unmapped locations, before describing the wrap.
    count = 0
    reads = []
    for i, row in enumerate(rows):
        if row[0] != 0x211C:
            continue
        read = rows[i + 12]
        n = count & 65535
        address = (0xA8 + n) & 65535
        if (
            read[0] != 0x2133
            or read[-4] != address
            or read[-5] != (2 if address >= 4096 else 0)
        ):
            raise ValueError(f"name walk changed at step {i + 13}")
        if address in (0xA8, 0x1000, 0, 0xA7):
            reads.append((i + 12, address, count // 65536 + 1))
        count += 1
    if count != 2 * 65536:
        raise ValueError(f"{count} name bytes")
    for step, address, turn in reads:
        mark(
            step,
            f"Name scan {turn} at ${address:04X}",
            {
                0xA8: "Start with BEGIN. The equality check runs only after emitting and advancing.",
                0x1000: "The address has left installed RAM. Each unavailable byte reads as zero.",
                0: "The source has wrapped into the digit workspace.",
                0xA7: "After this byte the source will equal $00A8 and the scan will finish.",
            }[address],
        )
    stop(
        0x2126,
        "Finish the first walk",
        "Return into the high row of the hundreds table.",
        dest=0x230D,
    )
    stop(
        0x230D,
        "Print again",
        "CALL $2102 enters after the read of B4. The restored cursor produces another empty spelling.",
        dest=0x2102,
    )
    stop(
        0x2126,
        "Finish the second walk",
        "This time the return address is $230F.",
        dest=0x230F,
    )
    stop(
        0x230F,
        "Compare the pages",
        "The high bytes of 700 and 800 call the second half of a page comparison.",
        dest=0x2203,
    )
    stop(
        0x220D,
        "Keep the difference",
        "Pointer three has high byte zero. Subtracting $73 in A0 gives $8D.",
        acc=0x8D,
        dest=0x2311,
    )
    stop(
        0x2311,
        "Call across the table boundary",
        "The high byte of 900 and the first instruction of the dimension decoder form CALL $2382.",
        dest=0x2382,
    )
    stop(
        0x2382,
        "Add three to the difference",
        "The shared $5E writes $90 to the most recently read register A0. ACC clears.",
        write=(24, 0x90),
    )
    stop(
        0x2384,
        "Skip the keyboard poll",
        "Subtracting one from zero borrowed. Begin reading the grammar at pointer one.",
        dest=0x2388,
    )
    stop(
        0x16C6,
        "Start in the argument",
        "Read $00 at $1687 and $3F at $1688 as a call to $163F.",
        slot=(0x1687, 0),
    )
    stop(
        0x16C6,
        "Read an option",
        "$38 is the same byte reached after the altered TAPE load. This program used only keyboard input.",
        slot=(0x163F, 0x38),
    )
    stop(
        0x16C6,
        "Read a startup CALL",
        "The skip scan reads $16 and advances by two. The next head is $1642.",
        slot=(0x1640, 0x16),
    )
    stop(
        0x16C6,
        "Read a DISPATCH opcode",
        "$30 advances the cursor by one. The page number follows as a separate head.",
        slot=(0x1644, 0x30),
    )
    stop(
        0x16C6,
        "Skip the CALL opcode",
        "ADD B0 gives $80 here, which takes a second byte. The next head is $165A, the operand of the CALL at $1659.",
        slot=(0x1658, 0x80),
    )
    stop(
        0x16C6,
        "Reach the final RET",
        "The last startup instruction is also a grammar head here. The next read is back among the descriptors at $1680.",
        slot=(0x167F, 0x3B),
    )


def guide_flags(name, rows, mark):
    # The last tag written during translation is still in RAM on entry
    # to ENTIER. It is also pushed and restored around this call.
    assign = name in ("operand-name", "operand-one")
    flag = 128 if assign else 0
    slot = 0x1EC0 if assign else 0x1ED9
    entered = next(i for i, t in enumerate(rows) if t[0] == 0x949)
    restore = last_write(rows, 58, entered)
    save = last_write(rows, 0xFF7, restore)
    read = next(i for i in range(save - 1, -1, -1) if rows[i][0] == 0x351A)
    tag = last_write(rows, 58, read)
    table = next(i for i in range(tag - 1, -1, -1) if rows[i][0] == 0x1E5E)
    if rows[table][7:9] != [slot, flag | 2] or rows[read][-4:] != [58, 255, flag, flag]:
        raise ValueError(f"{name} lost the last grammar tag")
    mark(
        table,
        "Follow the final statement",
        f"Page $1E supplies ${flag | 2:02X} at ${slot:04X} for "
        + ("A:=1." if assign else "ВЫВОД(A)."),
    )
    for i, pc, note in [
        (tag, 0x251C, "Index $38 by two and write the high digit at $3A."),
        (save, 0x223F, "Push that same byte at $0FF7 before the ENTIER call."),
        (restore, 0x3A37, "Pop it back to $3A before the decimal work begins."),
    ]:
        if rows[i][0] != pc or rows[i][-1] != flag:
            raise ValueError(f"{name} changed flag at step {i + 1}")
        mark(i, f"Keep ${flag:02X}", note)


def guide_control(name, rows, mark, stop, origin):
    one = name == "operand-one"
    base = 0xFD if one else 0xFF
    first = 0x10 if one else 0
    new = first + 16
    if rows[origin][0] != 0x223F or rows[origin][-1] != first:
        raise ValueError(f"{name} changed pending word")
    mark(
        origin,
        "Place the address and type",
        f"The three bytes beginning at ${base:04X} are "
        + (
            "$00 $ED $10. The type lands at $FF."
            if one
            else "$00 $EF $10. The page lands at $FF."
        ),
    )
    stop(
        0x094C,
        "Clear an empty digit",
        f"$FF already has ${first:02X}. Removing its low digit makes no change.",
        write=(255, first),
    )
    stop(
        0x0975,
        "Increment the high digit",
        "$10 becomes $20, the Boolean flag."
        if one
        else "$00 becomes $10, a page outside the installed memory.",
        write=(255, new),
    )
    stop(
        0x0725,
        "Clear the preceding byte",
        "The saved address now points at zero."
        if one
        else "The saved offset at $0100 escapes the downward fill.",
        write=(254, 0),
    )
    stop(
        0x2133,
        "Read the changed byte",
        "Read the new type." if one else "Read the new page.",
        read=(255, new),
    )
    if one:
        stop(
            0x3F7E,
            "Take the Boolean store",
            "Bit five of $20 selects the single-byte result.",
            dest=0x3F80,
        )
        stop(
            0x223F,
            "Store zero at zero",
            "The byte comes from $42. The first pair of the computed number is lost.",
            write=(0, 0),
        )
        stop(
            0x3E55,
            "Reach the next assignment",
            "A:=1 executes normally. Store its first pair at $00ED.",
            write=(0xED, 0x10),
        )
        stop(0xD76, "Stop", "The diagnostic argument $0F is octal 0017.", acc=15)
    else:
        stop(
            0x3F7E,
            "Take the numeric store",
            "The unchanged type $10 selects the full numeric transfer.",
            dest=0x3F88,
        )
        stop(
            0x3E55,
            "Miss installed memory",
            "The first pair is written to $10EF. A is at $00EF.",
            unmapped_write=(0x10EF, 0x12),
        )
        stop(
            0x3E83,
            "Discard the scale too",
            "The seventh write sends $84 to $10F5.",
            unmapped_write=(0x10F5, 0x84),
        )
        stop(0x3E9A, "Read A", "ВЫВОД finds the original $FF marker.", read=(0xEF, 255))
        stop(
            0xD76,
            "Report 0102",
            "Argument $42 prints octal 0102. The following field shows zero.",
            acc=0x42,
        )
