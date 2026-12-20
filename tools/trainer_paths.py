"""Checked reading stops for the trainer examples with published source."""

from . import trainer_block_paths, trainer_formats, trainer_position_paths, trainer_wait_media, trainer_wait_paths
from .reading_cases import TRAINER
from .trainer_arguments import GROUPS, guide_arguments
from .trainer_calls import CALLS, guide_calls
from .trainer_capacity import CAPACITY, guide_capacity
from .trainer_cursors import CURSORS, guide_cursors
from .trainer_debug import DEBUG, guide_debug
from .trainer_declarations import DECLARATIONS, guide_declarations
from .trainer_editor import EDITOR, guide_editor
from .trainer_devices import DEVICES, guide_devices
from .trainer_keys import BUFFER, PAD, SCANS, guide_buffer, guide_keys, guide_scans
from .trainer_links import LINKS, guide_links
from .trainer_storage import STORAGE, guide_storage
from .trainer_transfers import TRANSFERS, guide_transfers


def guide_trainer(name, rows, visit, mark):
    if name not in TRAINER:
        return

    def edge(pc, dest, title, note, start=0):
        for i in range(start, len(rows)):
            if rows[i][:2] == [pc, dest]:
                return mark(i, title, note)
        raise ValueError(f"{name} missing {pc:04X} → {dest:04X}")

    def slot(pc, address, title, note):
        for i, row in enumerate(rows):
            if row[0] == pc and row[7] == address:
                return mark(i, title, note)
        raise ValueError(f"{name} missing {pc:04X} read of {address:04X}")

    def result(start, address, packed):
        # Check each write, including the final exponent, before labelling
        # the return. A matching final value could predate the assignment.
        start = visit(
            0x3F8E,
            "Numeric store",
            "Pass $74 to select the destination in pointer seven.",
            start,
        )
        end = edge(
            0x3E84,
            0x3F90,
            "Stored value",
            f"Bytes at ${address:04X} are {packed}. The header follows the digit pairs.",
            start,
        )
        writes = [(r[-4], r[-1]) for r in rows[start:end] if r[0] in (0x3E55, 0x3E83)]
        if writes != list(enumerate(bytes.fromhex(packed), address)):
            raise ValueError(f"{name} unexpected writes {writes}")
        return end

    if TRAINER[name]["group"] in trainer_formats.GROUPS:
        return trainer_formats.guide_format(name, rows, mark)
    if TRAINER[name]["group"] == trainer_wait_media.GROUP:
        return trainer_wait_media.guide_media(name, rows, mark)
    if TRAINER[name]["group"] in trainer_wait_paths.GROUPS:
        return trainer_wait_paths.guide_wait(name, rows, mark)
    if TRAINER[name]["group"] == trainer_block_paths.GROUP:
        return trainer_block_paths.guide_block(name, rows, mark)
    if TRAINER[name]["group"] == trainer_position_paths.GROUP:
        return trainer_position_paths.guide_completed(name, rows, mark)
    if TRAINER[name]["group"] == BUFFER:
        return guide_buffer(name,rows,mark)
    if TRAINER[name]["group"] == PAD:
        return guide_keys(name, rows, mark)
    if TRAINER[name]["group"] == SCANS:
        return guide_scans(name, rows, mark)
    if TRAINER[name]["group"] in CURSORS:
        return guide_cursors(name, rows, mark)
    if TRAINER[name]["group"] in DEVICES:
        return guide_devices(name, rows, mark)
    if TRAINER[name]["group"] in LINKS:
        return guide_links(name, rows, mark)
    if TRAINER[name]["group"] in DEBUG:
        return guide_debug(name, rows, mark)
    if TRAINER[name]["group"] in CALLS:
        return guide_calls(name, rows, mark)
    if TRAINER[name]["group"] in DECLARATIONS:
        return guide_declarations(name, rows, mark)
    if TRAINER[name]["group"] in CAPACITY:
        return guide_capacity(name, rows, mark)
    if TRAINER[name]["group"] in TRANSFERS:
        return guide_transfers(name, rows, mark)
    if TRAINER[name]["group"] in EDITOR:
        return guide_editor(name, rows, mark)
    if TRAINER[name]["group"] in STORAGE:
        return guide_storage(name, rows, mark, result)
    if TRAINER[name]["group"] in GROUPS:
        return guide_arguments(name, rows, mark, result)

    conversions = {
        "algol-indexed": (0x00F7, "15 00 00 80"),
        "fortran-indexed": (0x0107, "10 00 00 80"),
        "fortran-even": (0x00ED, "12 00 00 01"),
        "fortran-half": (0x00EC, "00 00 00 40"),
        "fortran-limit": (0x00EE, "10 00 00 06"),
        "count-small": (0x00DD, "10 00 00 00 00 00 02"),
        "count-limit": (0x00DE, "10 00 00 00 00 00 03"),
        "count-pass": (0x00DF, "10 00 00 00 00 00 04"),
        "count-repeat": (0x00DE, "10 00 00 00 00 00 13"),
    }
    if name in conversions:
        fortran = name.startswith("fortran-")
        start = visit(
            0x3F9B,
            "Pending conversion",
            "Clear the marker at $3D. The language byte at $38 selects the entry.",
        )
        if fortran:
            start = edge(
                0x3FA7,
                0x0879,
                "FORTRAN IV",
                "BANK selects the lower ROM. One increment gives mode one.",
                start,
            )
        else:
            start = edge(
                0x3FA3,
                0x0878,
                "ALGOL 60",
                "BANK selects the lower ROM. Two increments give mode two.",
                start,
            )
        if name == "fortran-half":
            start = edge(
                0x8D2,
                0x8C7,
                "Below one",
                "B2 is $7F. Clear the digit group and set B2 to $40.",
                start,
            )
        elif name == "fortran-limit":
            start = edge(
                0x8E4,
                0x8E6,
                "Outside precision",
                "The low nibble of B2 is six. Six digits allow at most five here.",
                start,
            )
        elif fortran:
            if name == "fortran-indexed":
                start = edge(
                    0x916,
                    0x909,
                    "Negative sign",
                    "Mode one takes the same truncation path for either sign.",
                    start,
                )
                start = edge(
                    0x90C,
                    0x90E,
                    "Split a pair",
                    "Keep one digit. Clear the low nibble of $15 and the pairs below it.",
                    start,
                )
            else:
                start = edge(
                    0x90C,
                    0x911,
                    "Whole pairs",
                    "Keep both digits of $12. Clear the following pairs, beginning with $50.",
                    start,
                )
        else:
            start = edge(
                0x902,
                0x950,
                "Shared byte",
                "Enter the operand of the jump at $094F. ORI supplies the bias $57.",
                start,
            )
            count = {
                "algol-indexed": 0xDC,
                "count-small": 0x60,
                "count-limit": 0x5F,
                "count-pass": 0x5E,
                "count-repeat": 0x4F,
            }[name]
            error = name in ("count-limit", "count-repeat")
            start = edge(
                0x926,
                0x928 if error else 0x92B,
                "Low nibble",
                f"ACC is ${count:02X} after $57 + precision − B2 − 1. "
                + (
                    "The last subtraction borrowed from the high nibble."
                    if error
                    else "No nibble borrow. Return with the digits intact."
                ),
                start,
            )
            if error:
                slot(
                    0x928,
                    0x92A,
                    "Dispatch",
                    "The byte $E6 at $092A selects $08E6 in the lower bank.",
                )
        if name in ("count-limit", "count-repeat", "fortran-limit"):
            start = visit(
                0x8EC,
                "Diagnostic",
                "Report octal 0104. The caller still writes the numeric record after the diagnostic.",
                start,
            )
        end = result(start, *conversions[name])
        if name.endswith("-indexed"):
            result(end, 0x00F8 if fortran else 0x00FF, conversions[name][1])

    elif name.startswith("boolean-"):
        if name == "boolean-literal":
            edge(
                0x3D84,
                0x3D86,
                "Unnamed field",
                "The expression has no variable name. Emit a space before its value.",
            )
            visit(
                0x2DB1,
                "Literal",
                "Route the space through $2138 and reset the element count at $7E:$7F.",
            )
        else:
            start = visit(
                0x1142,
                "Read token",
                "Fetch one translated character and echo it. BF retains the token.",
            )
            if name == "boolean-retry":
                edge(
                    0x1153,
                    0x1158,
                    "Reject 1",
                    "The digit $31 matches neither FALSE ($EA) nor TRUE ($E8).",
                )
                start = edge(
                    0x115C,
                    0x1142,
                    "Try again",
                    "After diagnostic 0137 fetch the next token for the same variable.",
                )
            if name == "boolean-false":
                edge(
                    0x1149,
                    0x114B,
                    "FALSE",
                    "The match leaves zero for the store at $42.",
                    start,
                )
            else:
                edge(
                    0x1153,
                    0x1155,
                    "TRUE",
                    "Increment the cleared accumulator to store one at $42.",
                    start,
                )
            visit(
                0x3F85,
                "Store Boolean",
                "Write one byte through pointer seven. This path skips numeric conversion.",
            )
        if name == "boolean-false":
            edge(
                0x132B,
                0x132D,
                "Select FALSE",
                "Zero at $42 selects the two-byte bias from $E8 to $EA.",
            )
        else:
            edge(
                0x132B,
                0x132E,
                "Select TRUE",
                "A nonzero value at $42 skips the bias and selects $E8.",
            )
        visit(
            0x1330,
            "Expand token",
            "Send the token through the character output routine to spell the Boolean.",
        )

    elif name.startswith("quoted-"):
        slot(
            0x1BDD,
            0x1B60 if name == "quoted-prompt" else 0x1B75,
            "Quoted argument",
            "The input and output lists both select the quoted-text grammar at $1EAD.",
        )
        slot(
            0x3572,
            0x357B,
            "Select action",
            "Selector seven picks the handler at $3584.",
        )
        visit(
            0x3586,
            "Copy text",
            "Send each text byte via $2138. The closing quote stops the loop.",
        )
        visit(
            0x3588,
            "Resume list",
            "Adjust the stack once, then fetch the code after the quoted field.",
        )

    elif name in ("array-io", "format-reversion"):
        algol = name == "array-io"
        if algol:
            at = 0
            for addr, value in ((0xE4, 1), (0xE8, 2), (0xE4, 3), (0xE8, 4)):
                at = result(at, addr, f"{value}0 00 00 00")
        at = edge(
            0x3D6A,
            0x3D6C,
            "Another element",
            "The pair at $7E:$7F is nonzero. Call the separator before advancing.",
        )
        edge(
            0xDF9,
            0xDFB if algol else 0xDFF,
            "Field separator",
            "Mode zero inserts a space."
            if algol
            else "Mode $82 leaves spacing to the format.",
            at,
        )
        visit(
            0x3FC0,
            "Advance",
            "Move pointer seven forward by four bytes and decrement the remaining count.",
            at,
        )
        edge(
            0x3D6A,
            0x3D72,
            "End of array",
            "The count has reached zero. Continue with the next part of the list.",
            at,
        )
        if not algol:
            edge(
                0x34B3,
                0x34B5,
                "Reuse FORMAT",
                "Restore the format position from pointer ten into pointer two.",
            )

    elif name.startswith("array-"):
        double = name in ("array-double", "array-long")
        address = {
            "array-subscript": 0xE1,
            "array-double": 0xF6,
            "array-stride": 0x1E7,
            "array-long": 0x2AD,
        }[name]
        n = {"array-subscript": 0, "array-double": 1}.get(name, 64)
        if n == 0:
            at = edge(
                0x3F61,
                0x3F75,
                "First element",
                "The subscript equals the lower bound. The zero result leaves the array base unchanged.",
            )
        else:
            at = edge(
                0x3F6D,
                0x3F73 if double else 0x3F6F,
                "Element size",
                f"The offset from the lower bound is {n}. Precision selects a {7 if double else 4}-byte record.",
            )
            if double:
                visit(
                    0x3E00,
                    "Scale by seven",
                    "Keep n in $7E:$7F. Form 2n, 3n, 6n, then add n again.",
                    at,
                )
                visit(
                    0x3E1C,
                    "Byte offset",
                    f"A3:A4 now holds {7 * n}. Add this to the array base.",
                    at,
                )
            else:
                visit(
                    0x3E2E,
                    "Scale by four",
                    f"Double twice to give a byte offset of {4 * n}. Add the array base.",
                    at,
                )
        end = result(at, address, "20 00 00 00 00 00 00" if double else "20 00 00 00")
        edge(
            0x33A5,
            0x33A7,
            "Print subscript",
            "Emit the opening bracket, the index and the closing bracket.",
            end,
        )

    elif name == "missing-index":
        edge(
            0x23C4,
            0x23FB,
            "Missing index",
            "The closing bracket arrives before the expected subscript.",
        )
        slot(
            0x23FB,
            0x23FD,
            "Syntax error",
            "The byte $4B selects $244B for diagnostic 2060. Entry stops at this key.",
        )
    elif name == "fraction-index":
        visit(
            0x3AC2,
            "Convert subscript",
            "The index expression uses the same conversion helper as assignment.",
        )
        visit(
            0x950,
            "Keep fraction",
            "Mode two keeps 1.1 intact. Subtraction of the lower bound leaves 0.1.",
        )
        edge(
            0x33F1,
            0x33F4,
            "Reject offset",
            "The masked exponent $3F exceeds five. Report diagnostic 0104.",
        )
    elif name.startswith("unset-"):
        boolean = name == "unset-boolean"
        visit(
            0x32CB if boolean else 0x32D9,
            "Unset marker",
            "The Boolean byte is $FF. Clear $42."
            if boolean
            else "The leading digit pair at $07 is $FF.",
        )
        visit(
            0x32DB,
            "Diagnostic offset",
            "Subtract three from the index base $45 to get octal 0102.",
        )
        edge(
            0x34CB,
            0x8C7,
            "Fallback",
            "Clear the digit group and reset the exponent. The display continues.",
        )
    elif name in ("algol-zero-field", "format-zero-field", "format-subunit"):
        plain = name == "algol-zero-field"
        if name == "format-subunit":
            edge(
                0x1366,
                0x1368,
                "Below one",
                "The negative exponent selects the zero integer field.",
            )
        edge(
            0x137A,
            0x1374 if plain else 0x137C,
            "Zero field",
            "Emit a single zero."
            if plain
            else "The I8 field has room for seven leading spaces and one zero.",
        )
        visit(
            0x1374 if plain else 0x137E,
            "Display digit" if plain else "Padding",
            "Pass the character $30 to the output gate."
            if plain
            else "Repeat a space seven times before the zero.",
        )
    elif name == "format-i8-limit":
        edge(
            0x13B8,
            0x13BA,
            "Too many digits",
            "Eight digits exceed the six significant digits available.",
        )
        visit(
            0x13BC,
            "Overflow",
            "Use the precision as the number of currency marks to print.",
        )
    elif name == "format-exp":
        edge(
            0x962,
            0x97C,
            "Clear group",
            "The rounding path selects the shared clear through a dispatch.",
        )
        slot(
            0x97C,
            0x97E,
            "Shared entry",
            "Read $C7 and transfer to $08C7. Return directly to $13F6.",
        )
        edge(
            0x142D,
            0x1457,
            "Exponent field",
            "The stored sign survives clearing the group. The field reads −0.E+01.",
        )
    elif name == "format-no-places":
        edge(
            0x14CA,
            0x1482,
            "No decimal places",
            "Skip fractional digits. The sign and decimal point remain.",
        )
        visit(
            0x1482,
            "Finish field",
            "The printed field ends immediately after the point.",
        )
    elif name == "format-tiny":
        edge(
            0x14CE,
            0x14D9,
            "Leading zero",
            "The requested decimal place precedes the significant digits.",
        )
        visit(0x14DA, "Pad fraction", "Supply the zero for the fractional position.")
    elif name == "format-wide":
        edge(
            0x14B1,
            0x14B3,
            "Field width",
            "A2 is 20 and BA is 23. Limit BA before splitting the field.",
        )
        edge(0x14B5, 0x14BB, "Digit count", "Subtract A3 and one from the new width.")
    elif name == "input-plus":
        edge(0x117E, 0x1188, "Explicit plus", "Accept the plus before the first digit.")
        visit(0x1188, "Next character", "Continue parsing the numeric field.")
    elif name == "input-e":
        edge(
            0x118F,
            0x1191,
            "Missing mantissa",
            "The exponent marker arrived before the first digit.",
        )
        slot(
            0x1193,
            0x1195,
            "Field error",
            "The dispatch selects $1226 for diagnostic 0107.",
        )
    elif name == "input-exponent":
        edge(
            0x123A,
            0x1243,
            "Incomplete exponent",
            "The sign is followed by a space where a digit was expected.",
        )
        visit(
            0x1243,
            "Field error",
            "Report diagnostic 0112 and return to the input loop.",
        )
    else:
        raise ValueError(f"{name} has no guided path")
