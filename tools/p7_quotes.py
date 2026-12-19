"""П7 quoted input at a numeric prompt. Keep the final # as a single contact."""

from .console import display, encode
from .reading_stops import ordered_stops

WORDS = {"quote-close": "ТОЧТ", "quote-short": "ТОЧТА", "quote-limit": "ТОЧТАМ"}


def prompt(word):
    return ["Н=>А01", f'#ПЕЧАТЬ("{word}")']


def runs():
    for name, word in WORDS.items():
        keys = b"".join(map(encode, prompt(word))).decode().split()
        yield {
            "id": "p7-" + name,
            "image": "p7",
            "ramKiB": 8,
            "contacts": [*keys, "53"],
            "adc": False,
        }


def validate(name, output):
    accepted, code = {
        "quote-close": ('TOЧT")', 1),
        "quote-short": ('TOЧTA"', 1),
        "quote-limit": ("TOЧTAM", 2),
    }[name]
    expected = (
        f':H=>A01\r\n?1 ПEЧATЬ("{accepted}\r\n' + "\t" * 10 + f"OШИБKA {code}\r\n:1 "
    )
    if display(output) != expected:
        raise ValueError(f"{name} changed input or error display")


def guide(name, rows, mark):
    stop = ordered_stops(name, rows, mark)
    contacts = prompt(WORDS[name])
    stop(
        0x0C1D,
        "Input at the prompt",
        f"On 8 KiB type {contacts[0]} and ПУСК. At ? type {contacts[1]} and ПУСК. The last contact is # alone.",
    )
    dropped = [i for i, row in enumerate(rows) if row[0] == 0x0C28]
    expected = {"quote-close": [], "quote-short": [41], "quote-limit": [34, 41]}[name]
    if [rows[i - 7][-1] for i in dropped] != expected:
        raise ValueError(f"{name} wrong rejected characters")
    for value in expected:
        stop(
            0x0C26,
            "No room for " + chr(value),
            f"The cursor equals the limit at $EF. Do not buffer or echo ${value:02X}.",
            dest=0x0C28,
            acc=255,
        )
    writes = [r for r in rows if r[0] == 0x2C9F]
    size = 180 if name == "quote-limit" else len(WORDS[name])
    if len(writes) != size or any(r[-4] != 0x1E0 - i for i, r in enumerate(writes)):
        raise ValueError(f"{name} wrong descending string span")
    if name == "quote-limit":
        # 21 bytes from the first source at $01F5 down to $01E1. The next
        # source is $01E0, which already holds the first character.
        period = b"TO\xfeTAM=>A01\x1f      \x09\x1f "
        if any(r[-1] != period[i % len(period)] for i, r in enumerate(writes)):
            raise ValueError(f"{name} wrong overlap contents")
        stop(
            0x0376,
            "Expand the assignment arrow",
            "The editor reads $3D from $0302 after refusing the last two characters.",
            slot=(0x302, 61),
        )
        stop(
            0x0A03,
            "Append the equals sign",
            "B2 is zero here. The other writer can still use $01EF.",
            write=(0x1EF, 61),
        )
        stop(
            0x0A03,
            "Finish the arrow",
            "Write $3E in the next lower cell. A01 and $1F follow.",
            write=(0x1EE, 62),
        )
        stop(
            0x0A07,
            "First source byte",
            "The first letter is at $01F5, 21 bytes above the destination.",
            read=(0x1F5, 84),
        )
    stop(
        0x2C9F,
        "First letter",
        "A5 supplies $54. Copy it to $01E0, then retreat BD:A7.",
        write=(480, 84),
    )
    if name != "quote-limit":
        stop(
            0x2C98,
            "Closing quote",
            f"The quote still fits. Finish the string after {size} writes. Error 1 follows.",
            dest=0x2C43,
        )
        return
    stop(
        0x2C9F,
        "Beyond the word",
        "After six letters the reader copies $3D. The closing quote never reached the buffer.",
        write=(0x1DA, 61),
    )
    stop(
        0x0A07,
        "Read the first write",
        "Both cursors descend. On the 22nd read the source is $01E0, where the copy began.",
        read=(0x1E0, 84),
    )
    stop(
        0x2C9F,
        "Repeat every 21 bytes",
        "Copy $54 again, now to $01CB. The 21-byte sequence contains no quote.",
        write=(0x1CB, 84),
    )
    stop(
        0x2A0D,
        "Equal offsets",
        "A7 and A2 are both $2D. No borrow. A write at the destination itself is legal here.",
        acc=0,
        dest=0x2A11,
    )
    stop(
        0x2C9F, "Last byte", "Write $1F at $012D. Retreat once more.", write=(0x12D, 31)
    )
    stop(
        0x2A0D,
        "Below the destination",
        "The pages still agree. $2C minus $2D borrows, leaving $FF in ACC.",
        acc=255,
        dest=0x2A0F,
    )
    stop(
        0x2A0F,
        "Abort the copy",
        "Enter compiler cleanup at $21D8 without writing $012C. The error display is 2.",
        dest=0x21D8,
    )
