"""Follow a live grammar cursor or a saved return from the last TAPE write."""

from .reading_cases import TRAINER
from .reading_stops import last_write, ordered_stops
from .trainer_block import ADDRESSES, input_block, record

# Pair address, original cursor, faulted cursor, and the next bytes read.
# The same two bytes need not be adjacent in ROM on the next step.
CASES = {
    "finish": (0xFF0, 0x0165, 0x0965, 0x88, 0x31),
    "width": (0xFE1, 0x0927, 0x0967, 0x81, 0),
    "array": (0xFEB, 0x097D, 0x09FD, 0x81, 0),
    "text": (0x68, 0x067B, 0x077B, 0x81, 0xB4),
    "rank": (0x68, 0x091E, 0x095E, 0x81, 0xC0),
    "quote": (0x68, 0x016B, 0x096B, 0x3B, 0x11),
}
READERS = (
    0x16C6,
    0x1744,
    0x183A,
    0x192F,
    0x1AC5,
    0x1BDD,
    0x1CA3,
    0x1D20,
    0x1E5E,
    0x1F34,
)


def guide_grammar(name, rows, mark):
    tag, change = name.removeprefix("p12-grammar-").split("-")
    pair, good, fault, normal, other = CASES[tag]
    checksum = change == "sum"
    changed = change == "flip"
    word = fault if changed else good
    high, low = divmod(word, 256)
    addr = pair + ((good ^ fault) < 256)
    offset = ADDRESSES.index(pair)
    source = "p12-record-grammar-" + tag
    item = {"id": name, "image": "trainer", "p12": TRAINER[name]["p12"]}
    original, block = record(source), input_block(item)
    expected = bytearray(original)
    expected[offset : offset + 2] = word.to_bytes(2, "big")
    expected[-1] = (expected[-1] + checksum) % 256
    if (
        item["p12"]["loadFrom"] != source
        or change not in ("sum", "flip", "intact")
        or original[offset : offset + 2] != good.to_bytes(2, "big")
        or (good ^ fault).bit_count() != 1
        or block != expected
    ):
        raise ValueError(f"{name} lost grammar comparison")

    copies = [
        (i, t[-4], t[-1])
        for i, t in enumerate(rows)
        if t[0] == 0x15A5 and t[-4] in (pair, pair + 1)
    ]
    attempts = 3 if checksum or changed else 1
    if [(a, v) for _, a, v in copies] != [(pair, high), (pair + 1, low)] * attempts:
        raise ValueError(f"{name} lost cursor byte or retry")
    last = copies[-2 + addr - pair][0]
    mark(
        last,
        "Last copy of the selected byte",
        f"The pair at ${pair:04X} was ${good:04X} at RECORD. "
        f"TAPE offset ${ADDRESSES.index(addr):02X} supplies ${rows[last][-1]:02X} to ${addr:04X}.",
    )

    def locate(i, title, note):
        stop.index = i
        return mark(i, title, note)

    stop = ordered_stops(name, rows, locate, start=last + 1)
    stop(
        0x15AF,
        "Check the medium",
        (
            "The payload changed."
            if changed
            else "Only the sum changed."
            if checksum
            else "The sum agrees."
        )
        + f" The receiver now has ${word:04X}.",
        dest=0x156C if changed or checksum else 0x15B1,
    )
    if changed or checksum:
        stop(
            0x15CA,
            "Report 0145",
            "Keep the received bytes. The next key uses them.",
            dest=0x0D82,
        )
    stop(
        0x150C,
        "Accept the continuation",
        "The sender supplied RAM. The receiver supplies the next contact.",
        dest=0xF10,
    )

    def verify_copy():
        if last_write(rows, addr, stop.index) != last:
            raise ValueError(f"{name} another store supplied the byte")

    if pair != 0x68:
        value = high if addr == pair else low
        stop(
            0x2133,
            "Pop the saved return",
            f"Read ${value:02X} from ${addr:04X}. The stack holds the position before the next record.",
            read=(addr, value),
        )
        verify_copy()
        stop(
            0x2183,
            "Finish the cursor",
            f"After both stores pointer one is ${word:04X}.",
            write=(0x69, low),
        )
    if tag in ("rank", "text"):
        stop(
            0x250D,
            "Skip the failed alternative",
            "Set $36 to one. The next fetch reads a head without applying its ordinary action.",
            write=(0x36, 1),
        )
    advance = int(tag != "quote")
    if advance:
        stop(
            0x200A, "Read before advancing", f"Add one to ${low:02X}.", read=(0x69, low)
        )
        if addr == 0x69:
            verify_copy()
    stop(
        0x164A,
        "Select a page",
        f"B0 holds ${low + advance:02X}. Read page ${high:02X} from $68.",
        read=(0x68, high),
    )
    if addr == 0x68:
        verify_copy()

    def table(pc, value, title, note):
        stop(READERS[(pc >> 8) - 0x16], title, note, slot=(pc, value))

    slot = 0x1600 + word + advance
    value = other if changed else normal
    skip = tag in ("rank", "text")
    table(
        slot,
        value,
        "First differing lookup",
        f"Read ${value:02X} at ${slot:04X}. "
        + ("Skip mode is set." if skip else "The ordinary decoder will handle it."),
    )
    first = stop.index
    if rows[first + 8][:2] != [0x2392, 0x2394 if skip else 0x2359]:
        raise ValueError(f"{name} wrong decoding mode")
    if not changed:
        if skip:
            stop(
                0x23C6,
                "End the skip",
                "$81 clears $36. Resume at the next byte.",
                write=(0x36, 0),
            )
        elif tag == "finish":
            stop(
                0x2430,
                "Take action eight",
                "Restore an alternative via $2490.",
                dest=0x2490,
            )
        elif tag == "quote":
            stop(
                0x2564,
                "Keep the semicolon",
                "$3B supplies the option with no second byte.",
                read=(24, 0x3B),
            )
        else:
            stop(
                0x2430, "Take action one", "The $81 head needs no second fetch.", acc=1
            )
        return
    if tag == "finish":
        stop(
            0x2564,
            "Read the digit as an option",
            "The X after END reaches $31 in place of $88.",
            read=(24, 0x31),
        )
        return
    if tag == "rank":
        guide_rank(name, rows, stop, first)
        return
    if tag == "text":
        table(
            0x1D80,
            0x26,
            "Pass over $26",
            "Two paired skips have consumed $1D7C…$1D7F. Here one byte suffices.",
        )
        table(
            0x1D81,
            0x3B,
            "Pass over $3B",
            "Again advance once. Neither byte runs as an instruction.",
        )
        table(
            0x1D87,
            0x82,
            "Return while skipping",
            "Mode is one. The stack position matches and depth is zero.",
        )
        stop(
            0x23F0,
            "Pop for the diagnostic",
            "Restore $0679 from $0FED and $0FEE without advancing it.",
            dest=0x2175,
        )
        stop(
            0x23F2,
            "Report the restored cursor",
            "Index zero takes the offset from $23F4.",
            dest=0x26A6,
        )
        position(stop, 0x679)
        return

    # These three recordings all take the two-byte call path. The writes
    # at $258F and $2593 need not imply a matching TABLE fetch.
    page, off = {"array": (0, 0), "width": (0, 0x3B), "quote": (0x11, 0xFE)}[tag]
    stop(
        0x2567, "Recognize a two-byte call", "The page byte is below $20.", dest=0x2587
    )
    table(
        slot + 1,
        off,
        "Read the second byte",
        f"Keep ${off:02X} as the low byte of the new cursor.",
    )
    stop(
        0x258F,
        "Replace the selector",
        f"The page becomes ${page:02X}.",
        write=(0x68, page),
    )
    stop(
        0x2593,
        "Replace the offset",
        "The next fetch starts here without incrementing first.",
        write=(0x69, off),
    )
    if tag == "width":
        table(
            0x163B,
            0x31,
            "Read the BANK opcode as data",
            "Compare $31 with $29 for the closing parenthesis.",
        )
        table(
            0x163C,
            0,
            "Skip a call",
            "The failed match set $36. The call operand is passed over unread.",
        )
        table(
            0x16B5,
            0xE1,
            "Reach the last option",
            "The right parenthesis is still in the source buffer.",
        )
        stop(
            0x26A4,
            "No alternative left",
            "Report pointer one through $26A6.",
            dest=0x26A6,
        )
        position(stop, 0xB5)
        return
    if tag == "quote":
        for byte in (0xFE, 0xFF):
            stop(
                0x164C,
                f"Selector $11 with offset ${byte:02X}",
                "Read $3B at $165F. This RET byte is now an offset to BANK.",
                dispatch=(0x165F, 0x3B),
                dest=0x163B,
            )
            stop(
                0x163C,
                "Copy pointer zero to itself",
                "The dispatch cleared ACC. No $37 selector was loaded at $1639.",
                dest=0x20A2,
                acc=0,
            )
            stop(
                0x163E,
                "Return a zero",
                "No TABLE read supplied this byte.",
                dest=0x238B if byte == 0xFE else 0x21B6,
                acc=0,
            )
        stop(
            0x2593,
            "Install the zero pair",
            "Decode the two returned zeros as a call to page zero, offset zero.",
            write=(0x69, 0),
        )
    table(
        0x1600,
        0x6E,
        "Read the power-on exchange",
        "The same $6E executes as ADDK 3 at startup. Here it is an option passed to the grammar decoder.",
    )
    stop(
        0x2564,
        "Use $6E as an option",
        "No clear-screen command follows this read.",
        read=(24, 0x6E),
    )


def position(stop, cursor):
    stop(
        0x0D7B,
        "Read the diagnostic low byte",
        f"The low byte of ${cursor:04X} goes to BA.",
        read=(0x69, cursor & 255),
    )
    stop(
        0x1117,
        f"Print {cursor:04o} in octal",
        "The high byte of pointer one supplies the upper digits through $41.",
        read=(0x68, cursor >> 8),
    )


def guide_rank(name, rows, stop, first):
    # Reject an intervening operand read, including at the three addresses
    # used by the other RECORDs. A paired skip advances twice without it.
    expected = bytes.fromhex("c0 23 0b c0 3b 80 0c 3b 80 fe 3b 23")
    pos = 0x1F5F
    start = first
    for byte in expected:
        i = next(j for j in range(start, start + 75) if rows[j][2] == 4)
        if (
            rows[i][0] != 0x1F34
            or tuple(rows[i][7:9]) != (pos, byte)
            or rows[i + 8][:2] != [0x2392, 0x2394]
        ):
            raise ValueError(f"{name} changed skip at {pos:04X}")
        pos += 2 if byte in (11, 12, 128) else 1
        start = i + 1
    for addr in (0x1F65, 0x1F6A):
        stop(
            0x1F34,
            f"Skip action zero at ${addr:04X}",
            f"Index zero takes $23BD. Advance twice, leaving ${addr + 1:04X} unread.",
            slot=(addr, 0x80),
        )
        stop(
            0x23AB,
            "Advance past the argument",
            "Then return through $237F.",
            dest=0x23BD,
        )
    stop(
        0x23AB,
        "Skip action seven",
        "Read $7F from $23B4. No alternative is saved.",
        dispatch=(0x23B4, 0x7F),
    )
    stop(
        0x2133,
        "A new page from the stack",
        "The next pair is $0E0A, beyond the ten ordinary pages.",
        read=(0xFED, 14),
    )
    stop(
        0x2183,
        "Restore the offset",
        "Advance $0A to $0B before fetching.",
        write=(0x69, 10),
    )
    stop(
        0x164C,
        "Read the ADD B0 opcode",
        "$165C contains $80. This is now an offset into the grammar itself.",
        dispatch=(0x165C, 128),
    )
    stop(
        0x1680,
        "Execute a descriptor",
        "ADD.L A1 reads nine from $69 in A1.",
        read=(25, 0x69),
    )
    stop(
        0x1681,
        "Enter below the initial load",
        "Mask nine to eight and add $68 from A2.",
        acc=9,
        dest=0xB0,
    )
    stop(
        0x00B3,
        "Start with $70",
        "The high digit is seven. Subtract twice seven.",
        write=(26, 0x70),
    )
    for value in (0x62, 0x5C, 0x56):
        stop(
            0x00CA,
            f"Store ${value:02X} in A2",
            "The low addition finally carries."
            if value == 0x56
            else "Without a low carry subtract another six.",
            write=(26, value),
        )
    stop(
        0x1683,
        "Call the power vector",
        "$1685 is pushed as a return. RAM survives.",
        dest=0,
    )
    stop(
        3,
        "Take the startup dispatch",
        "Clear the screen through the normal keyboard exchange.",
        dest=0x1640,
    )
    t = stop(
        0x0C38,
        "Clear the display",
        "Device five receives $03 after the typed digit.",
        acc=9,
    )
    if t[7:10] != [5, 0, 3]:
        raise ValueError(f"{name} missing clear")


def guide_sender(name, rows, mark):
    def locate(i, title, note):
        stop.index = i
        return mark(i, title, note)

    stop = ordered_stops(name, rows, locate)
    stop(
        0x1BDD,
        "Start a selector list",
        "COMMON has reached the dimensions of X. $AB enters the depth path.",
        slot=(0x1BEA, 0xAB),
    )
    stop(
        0x2A07,
        "Choose action eleven",
        "Adding $60 to $AB wraps to $0B. The offset at $2A14 selects $2C66.",
        dispatch=(0x2A14, 0x66),
    )
    stop(
        0x2C6C,
        "Point past three bytes",
        "The high digit of $83 chooses pointer eight. The low digit is the advance.",
        acc=0x83,
        dest=0x2038,
    )
    step = stop(
        0x203B,
        "Reach $0E0A",
        "Add three to the low byte at $77. The high byte at $76 stays $0E.",
        write=(0x77, 10),
    )
    if step[-2] != 7:
        raise ValueError(f"{name} lost pointer eight")
    stop(
        0x2C70,
        "Push pointer eight",
        "Use $77 as the address of the low byte. The stack grows downward.",
        acc=0x77,
        dest=0x215B,
    )
    written = {}
    for addr, value in ((0xFEE, 10), (0xFED, 14)):
        stop(
            0x223F,
            f"Save ${value:02X} at ${addr:04X}",
            "This is a workspace address. A later pop may use it as a grammar position.",
            write=(addr, value),
        )
        written[addr] = stop.index
    for addr, value in ((0xFED, 14), (0xFEE, 10)):
        stop(
            0x1541,
            f"Record offset ${ADDRESSES.index(addr):04X}",
            f"Read ${value:02X} from ${addr:04X}. Both copies of this pair survive the experiment.",
            read=(addr, value),
        )
        if last_write(rows, addr, stop.index) != written[addr]:
            raise ValueError(f"{name} replaced saved address byte")
    stop(
        0x159B,
        "Read the saved high byte back",
        "Verification reads the same $0E as the receiver later restores.",
        read=(0xFED, 14),
    )
