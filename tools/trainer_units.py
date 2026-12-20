"""Follow the definitions after END$ and the links they give the callee."""

from .reading_cases import TRAINER
from .reading_stops import ordered_stops, prior_byte


def word(rows, at, i):
    return prior_byte(rows, at, i) * 256 + prior_byte(rows, at + 1, i)


def guide_unit(name, rows, mark):
    source = TRAINER[name]["source"]
    stop = ordered_stops(name, rows, mark)
    if source.startswith("BEGIN"):
        stop(
            0x1744,
            "Try the special heading",
            "The option at $1714 expects O between K and the Cyrillic Д. The parser can still abandon this attempt.",
            slot=(0x1714, 0x4F),
        )
        if name not in ("bridge-af-late", "bridge-af-code"):
            stop(
                0x2E47,
                "Leave the definition for later",
                "Index one takes the declaration scan back through $2F11. The body of P is still to come.",
                dispatch=(0x2E4A, 0x11),
            )
            stop(
                0x1744,
                "Finish КОД",
                "The second sequence now reaches the Cyrillic letter $64. The next option expects a semicolon.",
                slot=(0x1727, 0x64),
            )
    if "\n" in source and "END$\n" in source:
        unit = source.split("END$\n", 1)[1]
        if unit.startswith(("FUNCTION", "SUBROUTINE")):
            stop(
                0x16C6,
                "Try a FORTRAN heading",
                "The grammar at $16C8 tries SUBROUTINE, then FUNCTION. Follow the spelling of P to the record left by КОД.",
                slot=(0x16C9, 0xB6),
            )
        else:
            stop(
                0x16C6,
                "Try an ALGOL heading",
                "Read the first byte of a call to $1EC6. An optional type and PROCEDURE lead to the heading of the new unit.",
                slot=(0x16D8, 8),
            )
    for i, row in enumerate(rows):
        pc, dest = row[:2]
        if pc == 0x3148:
            unresolved = prior_byte(rows, 40, i)
            if dest != (0x3150 if unresolved else 0x314A):
                raise ValueError(f"{name} wrong external tag")
            mark(
                i,
                "Find P from the earlier unit",
                f"B8 is ${unresolved:02X}. Bind the inferred record directly."
                if unresolved
                else "B8 is zero. Test the existing control byte before stepping over the link.",
            )
        elif pc == 0x314C:
            flags = prior_byte(rows, 68, i)
            if not flags & 64 or dest != 0x314E:
                raise ValueError(f"{name} missing external bit")
            mark(
                i,
                "Skip the external link",
                f"Control ${flags:02X} has bit six. Advance pointer four by two before binding P.",
            )
        elif pc == 0x2FC8 and dest == 0x2F11:
            if prior_byte(rows, 38, i):
                raise ValueError(f"{name} new declaration")
            mark(
                i,
                "Leave the local record alone",
                "B6 is zero in this scan. Skip the class test and go directly to the next declaration.",
            )
        elif pc == 0x2F29:
            flags = prior_byte(rows, 68, i)
            if dest != (0x2F11 if flags & 32 else 0x2F2B):
                raise ValueError(f"{name} wrong storage link")
            mark(
                i,
                "Check the result type",
                f"Control ${flags:02X} has bit five. Skip the extra link for this Boolean result."
                if flags & 32
                else f"Control ${flags:02X} has bit five clear. Append pointer five through pointer three.",
            )
        elif pc == 0x3665:
            flags = prior_byte(rows, 68, i)
            if dest != (0x3667 if flags & 32 else 0x364F):
                raise ValueError(f"{name} unexpected operand binding")
            mark(
                i,
                "Revisit the external record",
                f"Control ${flags:02X} still has bit six. Bit five leads to the indirect address at $3667."
                if flags & 32
                else f"Control ${flags:02X} has bit five clear. Skip the operand pair.",
            )
        elif pc == 0x3B9A:
            bind_argument(name, rows, mark, i)
        elif pc == 0x2148:
            code = int(TRAINER[name]["output"][0][1:5], 8)
            why = {
                0o50: "The accepted prefix did not complete the КОД option. The spelling is now an unknown identifier.",
                0o60: "CALL gave P class five. The typed procedure requires class four.",
                0o73: "The heading calls for a name. The literal has no name to supply here.",
                0o74: "The second dollar ends the input with P still unresolved.",
            }[code]
            if row[3] & 255 != code:
                raise ValueError(f"{name} diagnostic")
            mark(i, f"Report {code:04o}", why)
        elif pc == 0x2EF3:
            if (
                dest != 0x2EF5
                or word(rows, 104, i) != 0x08C4
                or prior_byte(rows, 0x35, i)
            ):
                raise ValueError(f"{name} position report")
            ordered_stops(name, rows, mark, start=i - 8)(
                0x2EEA,
                "Compare the high digits",
                "The argument $07 selects RAM[$38 + 7]. The high digit of $10 differs from zero.",
                read=(0x3F, 16),
            )
            mark(
                i,
                "Report the grammar position",
                "Workspace mode is zero. The cursor is $08C4, or 4304 in octal, at the assignment to X.",
            )


def bind_argument(name, rows, mark, i):
    flags = prior_byte(rows, 68, i)
    by_name = bool(flags & 128)
    actual = prior_byte(rows, 0x3A, i)
    if rows[i][1] != (0x3B9C if by_name else 0x3BC1):
        raise ValueError(f"{name} passing mode")
    info = (
        "Use the named record."
        if actual
        else "Build a temporary record for the expression."
    )
    mark(
        i,
        "Follow the definition of X",
        f"Control ${flags:02X} has bit seven. {info}"
        if by_name
        else f"Control ${flags:02X} has bit seven clear. Load or evaluate the value for a private copy.",
    )
    j = next(k for k in range(i + 1, len(rows)) if rows[k][0] == 0x3C96)
    top = word(rows, 102, j)
    value = word(rows, top, j)
    formal = word(rows, top + 2, j)
    if formal != word(rows, 114, i):
        raise ValueError(f"{name} wrong formal")
    if by_name and actual and value != word(rows, 112, i):
        raise ValueError(f"{name} lost address")
    mark(
        j,
        "Read both stack words",
        f"The top at ${top:04X} contains ${value:04X}. The next word is the address of X, ${formal:04X}.",
    )
    stop = ordered_stops(name, rows, mark, start=j)
    stop(
        0x223F,
        "Write the high byte",
        f"Store ${value >> 8:02X} two bytes beyond the tag of X.",
        write=(formal + 2, value >> 8),
    )
    stop(
        0x223F,
        "Complete the link",
        f"The link at ${formal + 2:04X} now points to ${value:04X}.",
        write=(formal + 3, value & 255),
    )
    if (
        "X:=X+1" not in TRAINER[name]["source"]
        and "X=X+1" not in TRAINER[name]["source"]
    ):
        return
    original = word(rows, 116, i)
    ordered_stops(name, rows, mark)(
        0x3E55,
        "Start A at two",
        f"Store the leading pair $20 at ${original:04X}.",
        write=(original, 32),
    )
    dest = word(rows, value + 2, j) if by_name else value
    if (dest == original) != by_name:
        raise ValueError(f"{name} unexpected alias")
    if not by_name:
        ordered_stops(name, rows, mark, start=i)(
            0x3E55,
            "Copy the value",
            f"Before the link is installed, write $20 to ${value:04X}.",
            write=(value, 32),
        )
    stop(
        0x3E55,
        "Assign three to X",
        f"Write $30 at ${dest:04X}, the original address of A."
        if by_name
        else f"Write $30 at ${dest:04X}. The original at ${original:04X} still holds $20.",
        write=(dest, 48),
    )
