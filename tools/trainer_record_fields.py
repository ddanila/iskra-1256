"""One flipped bit in a copy of a real COMMENT or EXTERNAL recording."""

from itertools import pairwise

from .reading_cases import TRAINER
from .reading_stops import last_write, ordered_stops
from .trainer_block import ADDRESSES, record


def guide_field(name, rows, mark):
    cfg = TRAINER[name]["p12"]
    source = cfg["loadFrom"]
    fault = cfg.get("flipBit")
    comment = source == "p12-record-comment"
    original = record(source)
    addr = 0xB9 if comment else 0xAE
    if fault:
        addr = ADDRESSES[fault["offset"]]
    offset = ADDRESSES.index(addr)
    before = original[offset]
    received = before ^ (1 << fault["bit"] if fault else 0)
    stop = ordered_stops(name, rows, mark)
    stop(
        0x1618,
        "Select the drive",
        f"Mount a copy of {source} in a machine at power on.",
        acc=0,
    )
    write = [i for i, t in enumerate(rows) if t[0] == 0x15A5 and t[-4] == addr]
    if len(write) != (3 if fault else 1) or any(rows[i][-1] != received for i in write):
        raise ValueError(f"{name} changed payload or retry count")
    mark(
        write[0],
        "Read the field",
        f"Payload offset ${offset:02X} goes to ${addr:04X}. "
        + (
            f"The copy has ${received:02X} in place of ${before:02X}. Keep the original checksum."
            if fault
            else f"The byte is still ${before:02X}."
        ),
    )
    if fault:
        mark(
            write[-1],
            "Last attempt",
            "The third read stores the same changed byte. Check what remains in RAM after 0145.",
        )
    stop = ordered_stops(name, rows, mark, start=write[-1] + 1)
    stop(
        0x15AF,
        "Test the sum",
        "The changed payload fails the comparison."
        if fault
        else "The recorded and computed sums match.",
        dest=0x156C if fault else 0x15B1,
    )
    use = next(
        i
        for i in range(write[-1] + 1, len(rows))
        if rows[i][0] == 0x2133 and rows[i][-4] == addr
    )
    if last_write(rows, addr, use) != write[-1] or rows[use][-1] != received:
        raise ValueError(f"{name} RAM did not retain the loaded byte")
    mark(
        use,
        "Read the same byte",
        f"The program reads ${received:02X} from ${addr:04X}. No intervening store changed it.",
    )
    if comment:
        guide_comment(name, rows, mark, stop, addr, received)
    else:
        guide_external(name, rows, mark, stop, received, use)


def guide_comment(name, rows, mark, stop, addr, received):
    end = received if addr == 0xB9 else (received << 8) | 0xBD
    stop(
        0x36C1,
        "Read the end word",
        "The tag is $8E. Take the low byte first, then the page.",
    )
    stop(
        0x36C3,
        "Keep the first body byte",
        f"Pointer four becomes ${end:04X}. Pointer two has advanced past the word to $00BB.",
        write=(0x6E, end >> 8),
    )
    stop(
        0x36C8,
        "Keep both cursors",
        "DEBUG sets mode two. The comparison can now reach a second loop.",
        dest=0x36CE,
    )
    points = [i for i, t in enumerate(rows) if t[0] == 0x36D2]
    count = {0xBD: 0, 0xB9: 2, 0xB5: 6, 0x10BD: 67}[end]
    if len(points) != count + 1 or rows[points[-1]][1] != 0x3651:
        raise ValueError(f"{name} changed loop length")
    data = record("p12-record-comment")
    for n, (i, j) in enumerate(pairwise(points)):
        p = end + n
        expected = (
            received if p == addr else data[ADDRESSES.index(p)] if p < 4096 else 0
        )
        out = [t[3] & 255 for t in rows[i:j] if t[0] == 0x3325]
        read = [
            pos for pos in range(i, j) if rows[pos][0] == 0x2133 and rows[pos][-4] == p
        ]
        if (
            rows[i][1] != 0x36D4
            or rows[i + 1][:2] != [0x36D4, 0x2BFA]
            or out != [expected]
            or len(read) != 1
            or rows[read[0]][-5] != (2 if p >= 4096 else 0)
        ):
            raise ValueError(f"{name} changed listing at ${p:04X}")
        if n == 0:
            mark(
                i,
                "Compare the pages" if p >= 4096 else "Compare the offsets",
                "Zero minus $10 borrows in the full byte but the low digits are equal. W1 is set."
                if p >= 4096
                else "Four is below two. The same-page comparison returns zero with W1 set.",
            )
            mark(
                i + 1,
                "Read through pointer four",
                f"Read ${expected:02X} at ${p:04X}, advance four and leave two alone.",
            )
            send = next(pos for pos in range(i, j) if rows[pos][0] == 0x36D6)
            mark(
                send,
                "List one byte",
                "Mode two passes BF to the encoded output helper. The helper can expand a token into several characters.",
            )
        if n == count - 1:
            mark(
                read[0],
                "Final byte before the comparison",
                f"Read ${expected:02X} at ${p:04X}. "
                + (
                    "This is outside the installed 4 KiB."
                    if p >= 4096
                    else "Pointer four will now catch up with pointer two."
                ),
            )
    mark(
        points[-1],
        "Return to the normal listing",
        "The low digit of page $11 exceeds that of page zero. W1 clears after 67 uninstalled reads."
        if end > 4095
        else "Four has reached two."
        if count
        else "The original end is later. The extra loop never starts.",
    )
    stop = ordered_stops(name, rows, mark, start=points[-1] + 1)
    stop(
        0x2133,
        "Read the ordinary body",
        "The first space at $00BB is still the next program byte.",
        read=(0xBB, 0x20),
    )


def guide_external(name, rows, mark, stop, flags, use):
    indirect = flags == 0xF1
    stop(
        0x3659,
        "Test bit six",
        f"The control byte ${flags:02X} has bit six set. Pointer two is at $00AF.",
    )
    stop(
        0x3665,
        "Test bit five",
        "ANDI $20 left W1 clear. Enter the indirect binding."
        if indirect
        else "W1 set skips the link at $00AF without rewriting its target.",
        dest=0x3667 if indirect else 0x364F,
    )
    if indirect:
        stop(
            0x3669,
            "Load the link",
            "Selector $42 loads four from the two bytes at pointer two, then restores two.",
            acc=0x42,
            dest=0x2964,
        )
        stop(
            0x2811,
            "Recover $00EA",
            "The low byte of four receives $EA.",
            write=(0x6F, 0xEA),
        )
        stop(
            0x203B,
            "Skip the tag and control",
            "Four now points to the payload at $00EC.",
            write=(0x6F, 0xEC),
        )
        stop(
            0x366D,
            "Join the ordinary binder",
            "Enter at $365F, keeping the indirect address in four.",
            dest=0x365F,
        )
        stop(
            0x223F,
            "Replace the result link",
            "Write page one at $00EC.",
            write=(0xEC, 1),
        )
        stop(
            0x223F,
            "Select $011D",
            "The link to $0116 is now $011D.",
            write=(0xED, 0x1D),
        )
        stop(
            0x223F,
            "Reserve one byte",
            "Bit five allocates the single marker $FF. The caller saves its own words immediately after it.",
            write=(0x11D, 255),
        )
        stop(
            0x223F,
            "Save the destination",
            "The page of A is one. Save it at $0120. The low byte $0F follows.",
            write=(0x120, 1),
        )
    value = 0x11D if indirect else 0x116
    stop(
        0x3E55,
        "Square two",
        f"F writes the leading pair $40 at ${value:04X}. Both recordings compute four.",
        write=(value, 0x40),
    )
    stop(
        0x3E83,
        "Store the signed scale",
        "The fourth byte replaces page one of the saved destination with zero."
        if indirect
        else "The fourth byte at $0119 is still inside the result area.",
        write=(value + 3, 0),
    )
    stop(0x3E9A, "Read the result", "The first pair is intact.", read=(value, 0x40))
    target = 0x0F if indirect else 0x10F
    stop(
        0x3E55,
        "Assign the result",
        f"The saved address directs the write to ${target:04X}. A is at $010F.",
        write=(target, 0x40),
    )
    stop(
        0x3E9A,
        "Read A",
        "The unassigned marker survives. WRITE will report 0102."
        if indirect
        else "The stored pair gives the expected four.",
        read=(0x10F, 0xFF if indirect else 0x40),
    )
    if indirect:
        stop(
            0xD76,
            "Report the missing value",
            "The diagnostic argument $42 gives octal 0102. The following field displays zero.",
            acc=0x42,
        )
    if "cursorOutput" in TRAINER[name]:
        clear = [
            i
            for i in range(use, len(rows))
            if rows[i][0] == 0xC38
            and rows[i][3] & 255 == 9
            and rows[i][7:10] == [5, 0, 3]
        ]
        if len(clear) != 1:
            raise ValueError(f"{name} expected one clear during the listing")
        mark(
            clear[0],
            "Clear the listing",
            "The extra error row brings the clear forward. The next line is FORMAT."
            if indirect
            else "The first STOP is already on the screen. Only the next STOP survives the clear.",
        )
