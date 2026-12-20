"""Follow the first use of a cassette byte into a console or FORMAT dispatch."""

from .reading_cases import TRAINER
from .reading_stops import last_write, ordered_stops
from .trainer_block import ADDRESSES, input_block, record


def guide_offsets(name, rows, mark):
    tag = name.removeprefix("p12-offset-")
    keyboard = tag in ("state", "empty", "sum")
    item = dict(TRAINER[name], id=name, image="trainer")
    source = "p12-record-cold" if keyboard else "p12-record-lines"
    before, after = record(source), input_block(item)
    fault = {
        "state": (0x31, 2),
        "slash": (0xD7, 0),
        "second": (0xD8, 2),
        "first": (0xD0, 2),
    }
    addr, bit = fault.get(tag, (0x31 if keyboard else 0xD7, None))
    offset = ADDRESSES.index(addr)
    checksum = tag in ("sum", "check")
    damaged = checksum or bit is not None
    expected = bytearray(before)
    if bit is not None:
        expected[offset] ^= 1 << bit
    if checksum:
        expected[-1] = (expected[-1] + 1) & 255
    if item["p12"]["loadFrom"] != source or after != expected:
        raise ValueError(f"{name} lost its control")
    loaded = after[offset]
    copies = [i for i, t in enumerate(rows) if t[0] == 0x15A5 and t[-4] == addr]
    if len(copies) != (3 if damaged else 1) or any(
        rows[i][-1] != loaded for i in copies
    ):
        raise ValueError(f"{name} payload store changed")
    last = copies[-1]
    mark(
        last,
        "Last copy from TAPE",
        f"Offset ${offset:02X} supplies ${loaded:02X} to ${addr:04X}. "
        + (
            f"The original held ${before[offset]:02X}."
            if bit is not None
            else "Only the checksum differs."
            if checksum
            else "This copy is intact."
        ),
    )

    def locate(i, title, note):
        stop.index = i
        return mark(i, title, note)

    stop = ordered_stops(name, rows, locate, start=last + 1)
    stop(
        0x15AF,
        "Check the sum",
        "After three attempts report 0145." if damaged else "Report 0022.",
        dest=0x156C if damaged else 0x15B1,
    )
    stop(
        0x150C,
        "Accept another key",
        "A fresh receiver resumes its own keyboard poll.",
        dest=0xF10,
    )

    def verify_copy():
        if last_write(rows, addr, stop.index) != last:
            raise ValueError(f"{name} lost the last TAPE store at {addr:04X}")

    if keyboard:
        stop(
            0x0F52,
            "Select a state for A",
            f"Read ${loaded:02X} from $31 after rejecting the command path.",
            read=(0x31, loaded),
        )
        verify_copy()
        if tag == "state":
            stop(
                0x0F54,
                "Reject A in state four",
                "Index four selects the same handler as state two.",
                dispatch=(0x0F5A, 7),
                dest=0x0F07,
            )
            stop(
                0x0F0C,
                "Print 0032",
                "The three increments added five to the diagnostic base.",
                dest=0x0D82,
                acc=0x1A,
            )
            if any(r[0] in (0xF61, 0x15F2) for r in rows[last:]):
                raise ValueError(f"{name} unexpectedly accepted the key")
        else:
            stop(
                0x0F54,
                "Check the flag in state zero",
                "The first offset is $5B.",
                dispatch=(0x0F56, 0x5B),
                dest=0x0F5B,
            )
            stop(
                0x0F61,
                "Accept A",
                "The flag was zero. Save the translated character.",
                write=(0x50, 0x41),
            )
            stop(
                0x15F2,
                "Use the second state table",
                "Resume source input at $15FA.",
                dispatch=(0x15F4, 0xFA),
                dest=0x15FA,
            )
        return

    # A missing F must not write a width at all. Merely checking the last
    # value would accept an intervening store of the same number.
    stores = [
        i for i, r in enumerate(rows) if i > last and r[0] == 0x34D4 and r[-4] == 0x4B
    ]
    widths = [] if tag == "first" else [6] if tag == "second" else [6, 9]
    if [rows[i][-1] for i in stores] != widths:
        raise ValueError(f"{name} unexpected field widths")
    stop(
        0x3FEE,
        "Write the first value",
        "Here state four belongs to output.",
        write=(0x31, 4),
    )
    if tag != "first":
        stop(
            0x34D4,
            "Keep six columns",
            "The first F reads its binary width into $4B.",
            write=(0x4B, 6),
        )
        stop(
            0x133B,
            "Print the first field",
            "Six columns include the two leading spaces.",
            read=(0x4B, 6),
        )
        stop(
            0x3D4C,
            "Return to execution",
            "Restore state two between the two transfers.",
            write=(0x31, 2),
        )
        stop(
            0x3FEE,
            "Write the second value",
            "The selector is four again.",
            write=(0x31, 4),
        )
    if tag == "second":
        stop(
            0x342A,
            "Keep the slash",
            "$C3 still emits CR and LF.",
            dispatch=(0x342F, 0x55),
        )
    stop(
        0x2133,
        "Read the recorded token",
        f"Pointer two selects ${addr:04X}. The loaded byte is ${loaded:02X}.",
        read=(addr, loaded),
    )
    verify_copy()
    if loaded == 0xC2:
        stop(
            0x342A,
            "Resume immediately",
            "Adding $40 gives two. $342E returns to the scanner.",
            dispatch=(0x342E, 0x15),
            dest=0x3415,
        )
        if tag != "slash":
            digit = 6 if tag == "first" else 9
            for i, value in enumerate([1, digit, 48 + digit], 1):
                stop(
                    0x2133,
                    "Pass a former field byte",
                    f"${value:02X} is below $80. Only a right parenthesis would stop this scan.",
                    read=(addr + i, value),
                )
                stop(
                    0x34AE,
                    "Continue scanning",
                    "This byte never goes to the width store.",
                    dest=0x3415,
                )
    else:
        stop(
            0x342A,
            "Start a new line",
            "Adding $40 gives three. $342F selects $3455.",
            dispatch=(0x342F, 0x55),
            dest=0x3455,
        )
        stop(0x3457, "Carriage return", "Send $0D across banks.", dest=0x2138, acc=13)
        stop(0x345B, "Line feed", "Send $0A before reading F.", dest=0x2138, acc=10)
    if tag not in ("first", "second"):
        stop(
            0x34D4,
            "Read nine columns",
            "The new F replaces six with nine.",
            write=(0x4B, 9),
        )
    stop(
        0x342A,
        "Read the places",
        "The point is still $C4. The following byte gives two places.",
        dispatch=(0x3430, 0x5F),
        dest=0x345F,
    )
    stop(
        0x34D4,
        "Store two places",
        "Only the fractional part is selected here.",
        write=(0x4C, 2),
    )
    stop(
        0x133B,
        "Check the width",
        (
            "Use the previous width of six."
            if tag == "second"
            else "The field still has zero width."
            if tag == "first"
            else "Nine columns leave five leading spaces."
        ),
        read=(0x4B, widths[-1] if widths else 0),
    )
    if widths and last_write(rows, 0x4B, stop.index) != stores[-1]:
        raise ValueError(f"{name} width overwritten")
    if tag == "first":
        stop(
            0x3407,
            "Wrap the field count",
            "No F reloaded $48. Subtract one from zero.",
            write=(0x48, 255),
        )
        stop(
            0x340B,
            "Reuse the field",
            "Skip the second descriptor and its slash.",
            dest=0x34A1,
        )
        stop(0x133B, "Still zero", "Neither value occupies a column.", read=(0x4B, 0))
    stop(
        0x3D4C, "Return to execution", "Restore state two before STOP.", write=(0x31, 2)
    )
