"""Trace a comma or a spelled separator through translation and execution."""

from .reading_cases import TRAINER
from .reading_stops import ordered_stops


def guide_delimiter(name, rows, mark):
    source = TRAINER[name]["source"]
    if name in {"sep-word", "sep-blank", "sep-digit", "sep-missing"}:
        stop = ordered_stops(name, rows, mark)
        stop(
            0x183A,
            "Try a separator",
            "A closing parenthesis may start a word delimiter.",
            slot=(0x1842, 0x29),
        )
        pos = int(TRAINER[name]["output"][0][1:5], 8)
        if pos == 0x252:
            stop(
                0x183A,
                "Require a colon",
                "The next nonletter must be a colon. A digit or an opening parenthesis fails here.",
                slot=(0x1852, 58),
            )
        else:
            stop(
                0x183A,
                "Try a letter",
                "A keyword and a colon both fail the initial letter test. The caller resumes with a different cursor.",
                slot=(0x1843, 9),
            )
        stop(
            0xD7B,
            f"Print {pos:04o}",
            f"The cursor ${pos:04X} selects ${0x1600 + pos:04X}. The position is printed in octal.",
            read=(105, pos & 255),
        )
        return
    # In all programs here P has precisely two actuals. $2D29 is
    # the translation pass. $37A6 later reads the actual heading.
    scans = [i for i, r in enumerate(rows) if r[0] == 0x2D29]
    if len(scans) != 2:
        raise ValueError(f"{name} wrong number of formal scans")
    first, second = scans

    def read_slot(pos, begin, end):
        return next(
            i for i in range(begin, end) if rows[i][2] == 4 and rows[i][7] == pos
        )

    # The final parenthesis has no following colon.
    word_at_call = ":(" in source.split("\n")[2]
    for begin, end, place, word in (
        (0, first, "heading", ":(" in source.split("\n")[1]),
        (first, second, "call", word_at_call),
    ):
        if not word:
            continue
        colon = read_slot(0x1852, begin, end)
        patch = read_slot(0x1854, colon, end)
        if rows[colon][8] != 58 or rows[patch][8] != 0xA5:
            raise ValueError(f"{name} separator")
        mark(
            colon,
            f"Finish the word in the {place}",
            "The letter loop has stopped. Expect a colon and then an opening parenthesis.",
        )
        mark(
            patch,
            "Close the forward reference",
            "The action $A5 will copy pointer nine into ten, then patch the translated text through pointer four.",
        )
    start = next(i for i in range(second, len(rows)) if rows[i][0] == 0x2133)
    initial = rows[start][-4]
    if word_at_call:
        patch = read_slot(0x1854, first, second)
        low = next(i for i in range(patch, second) if rows[i][0] == 0x223F)
        high = next(i for i in range(low + 1, second) if rows[i][0] == 0x223F)
        dest = rows[low][-4]
        target = rows[high][-1] * 256 + rows[low][-1]
        if initial != dest + 4 or rows[high][-4] != dest + 1:
            raise ValueError(f"{name} patch")
        mark(
            high,
            "Leave four on the patch",
            f"The little-endian address ${target:04X} starts at ${dest:04X}. Pointer four remains at ${dest + 1:04X}.",
        )
    mark(
        second,
        "Search for the second tag",
        f"The three-byte advance has put pointer four at ${initial:04X} in the translated call."
        if word_at_call
        else f"After a comma the advance reaches ${initial:04X} in the formal list.",
    )
    finish = next(i for i in range(start, len(rows)) if rows[i][0] == 0x2AB1)
    last = next(i for i in range(finish, start - 1, -1) if rows[i][0] == 0x2133)
    formal = rows[last][-4]
    if rows[last][-1] != (0x85 if word_at_call else 0x82):
        raise ValueError(f"{name} second tag")
    if word_at_call:
        if formal != 0xFFE:
            raise ValueError(f"{name} misplaced tag")
        mark(
            last,
            "Read a stack byte as a tag",
            "The first qualifying tag is $85 at $0FFE. This gives class five. The following zero has bit seven clear.",
        )
        bare = name in ("sep-close", "sep-naked")
        stop = ordered_stops(name, rows, mark, start=finish)
        stop(
            0x2A68,
            "Restore the scanned tag",
            "Pop $0FFE. Load $85 as if it described Y.",
            write=(70, 0x85),
        )
        stop(
            0x2AE1,
            "Test for a bare name",
            "W is named. The class comparison still has to run."
            if bare
            else "An expression skips the class comparison. Only the Boolean check remains.",
            dest=0x2AE3 if bare else 0x2AEE,
        )
        if bare:
            stop(
                0x2A7A,
                "Compare two with five",
                "The bare W is a scalar. Its class differs from the stack tag.",
                dest=0x2A7F,
            )
            stop(
                0x2148,
                "Report 0060",
                "Print $30 in octal, then try to print the offending spelling.",
                acc=0x30,
            )
            empty_name(name, rows, mark, stop)
            return
    else:
        mark(
            last,
            "Find Y",
            f"The second formal at ${formal:04X} has tag $82. The scan finishes in the heading.",
        )
    ordered_stops(name, rows, mark, start=finish)(
        0x2AB1,
        "Read the heading at execution",
        "The execution scan starts from the actual declaration. Follow the return to $37A8 before evaluating X.",
        dest=0x37A8,
    )
    ordered_stops(name, rows, mark, start=finish)(
        0x3E55,
        "Write the sum",
        "X and Y contributed one and two. The first pair of A is $30.",
        acc=0x30,
    )


def empty_name(name, rows, mark, stop):
    stop(
        0x2100,
        "Look behind the tag",
        "Pointer six is $0FFE. Decrement a copy to find the start of a spelling.",
    )
    stop(
        0x2133,
        "No preceding letter",
        "The zero before the tag ends the backward search immediately.",
        read=(0xFFD, 0),
    )
    stop(
        0x2133,
        "Read before testing",
        "The initial address equals the end. Emit the tag anyway and advance.",
        read=(0xFFE, 0x85),
    )
    stop(
        0x2133,
        "Leave installed RAM",
        "The first uninstalled address reads as zero.",
        unmapped_read=(0x1000, 0),
    )
    stop(
        0x2133,
        "Run out of addresses",
        "The next increment wraps the pointer to page zero.",
        unmapped_read=(0xFFFF, 0),
    )
    stop(
        0x2133,
        "Finish a full lap",
        "The final read is the zero that stopped the backward scan.",
        read=(0xFFD, 0),
    )
    stop(
        0x2122,
        "Restore the spelling cursor",
        "After 65,536 emissions the advanced address once again equals $0FFE.",
        dest=0x2124,
    )
    output = [
        i for i, r in enumerate(rows) if r[2] == 5 and r[7] == 5 and r[3] & 255 == 9
    ]
    data = bytes(rows[i][9] for i in output)
    home = data.rindex(1)
    width = data.rindex(14)
    clear = data.rindex(3)
    if not (
        b"!0060 ERROR  \x05" in data
        and width < clear < home
        and data[home + 1 :] == bytes([10]) * 255 + bytes([9]) * 19
    ):
        raise ValueError(f"{name} console suffix")
    mark(
        output[width],
        "Change the screen geometry",
        "A byte from the scan sends $0E. The display switches to 32 columns and eight rows.",
    )
    mark(
        output[clear],
        "Erase the diagnostic",
        "The scan also emits $03. Later characters can still reach the screen.",
    )
    mark(
        output[home],
        "Reposition after the diagnostic",
        "Home is followed by 255 line feeds and 19 tabs. Scrolling leaves every row blank.",
    )
