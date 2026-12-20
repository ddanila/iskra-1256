"""Show what survives a FORMAT repeat and how a field reaches the scale packer."""

import re

from .reading_cases import TRAINER
from .reading_stops import last_write, ordered_stops

REPEAT = "Repeating a FORMAT"
SHORT = "The shortest fields"
WIDE = "Wide F fields"
WRAP = "When the width wraps"
GROUPS = {REPEAT, SHORT, WIDE, WRAP}


def guide_format(name, rows, mark):
    example = TRAINER[name]
    start = next(i for i, row in enumerate(rows) if row[0] == 0x3C8E)
    stop = ordered_stops(name, rows, mark, start=start)
    stop(
        0x3C8E,
        "Ask for a descriptor",
        "Start the field count at one. The first call from $3D61 will spend it and read the FORMAT.",
        write=(0x48, 1),
    )
    if example["group"] == REPEAT:
        return repeat(name, rows, stop)

    source = example["source"]
    code, w, d = re.search(r"FORMAT\(([EF])(\d+)\.(\d+)\)", source).groups()
    width, places = int(w), int(d)
    precision = 12 if "<D-RUN>" in example.get("keys", "") else 6
    value = source.split("A=")[1].splitlines()[0]
    negative = int(value.startswith("-"))
    stop(
        0x3466,
        f"Select {code} format",
        "Both codes set the real field bit. Only E sets the exponent flag.",
        write=(0x3F, int(code == "E")),
    )
    stop(
        0x34D4,
        "Read the field width",
        f"Reserve {width} columns for the entire field.",
        write=(0x4B, width),
    )
    stop(
        0x34D4,
        "Read the decimal places",
        f"The separate byte at $4C requests {places} places after the point.",
        write=(0x4C, places),
    )

    short = width <= (6 if code == "E" else 2)
    if code == "E":
        stop(
            0x134C,
            "Compare six with the width",
            f"6 − {width} {'has no borrow' if short else 'borrows'}. The sign has not been counted.",
            dest=0x1357 if short else 0x134E,
        )
    else:
        stop(
            0x1355,
            "Test the fixed minimum",
            f"Width {width} {'falls short of' if short else 'allows'} the required three positions.",
            dest=0x1357 if short else 0x135B,
        )
    if short:
        stop(
            0x12E7,
            "Mark the entire field",
            "Select the currency character. Even a value of zero would have to pass the width test.",
            write=(0x2B, width),
        )
        if any(row[0] == 0x135B for row in rows[start:]):
            raise ValueError(f"{name} short field reached the value test")
        return
    if value == "0.":
        stop(
            0x135D,
            "Recognize zero",
            "Both the $40 exponent code and the leading pair agree. The short form prints 0.0 without E.",
            dest=0x1368,
        )
        return
    power = int(value.partition("E")[2] or 0)
    header = (negative << 7) | (power & 127)
    stop(
        0x135D,
        "Recognize a nonzero value",
        "A header of $40 alone cannot prove zero. The test also examines the leading pair in that case.",
        dest=0x135F,
    )
    if code == "F" and width < power + 2 + negative:
        stop(
            0x13AB,
            "Check only the integer part",
            "The sign, point and integer positions alone exceed the field. The subtraction borrows before the decimal places enter the calculation.",
            dest=0x13AD,
        )
        stop(
            0x13AF,
            "Reject this width",
            "The point distance is positive. Send one currency mark per column.",
            dest=0x1357,
        )
        stop(
            0x12E7,
            "Fill the field",
            f"Width {width} supplies the count.",
            write=(0x2B, width),
        )
        return
    stop(
        0x13E2,
        "Save the original header",
        f"Keep ${header:02X} at $65. The digit pairs have just been copied from $00…07 to $10…17.",
        write=(0x65, header),
    )
    if code == "E":
        show_exponential(stop, width, places, negative, header, power, value)
    elif example["group"] == WRAP:
        show_wrapped(stop, width, places, negative, power, precision, value)
    else:
        show_fixed(stop, width, places, negative, power, precision)
    stop(
        0x148B,
        "Restore the number",
        f"After copying the original eight pairs back, restore B2 to ${header:02X}. Printing has not changed the stored value.",
        write=(0x22, header),
    )
    if example["group"] == WRAP:
        show_screen_wait(name, rows, mark, stop, start)


def show_exponential(stop, width, places, negative, header, power, value):
    need = 6 + negative + places
    taken = min(places, width - 6 - negative)
    stop(
        0x1417,
        "Allow for the sign",
        f"0. and E±dd require six columns. With the sign and requested digits the total is {need}.",
        dest=0x1420 if need <= width else 0x1419,
    )
    stop(
        0x1425 if need <= width else 0x141D,
        "Count the digits",
        f"BA receives {taken}. The width test permits this even when no digit fits.",
        write=(0x2A, taken),
    )
    if not taken:
        stop(
            0x0962,
            "Clear the rounded group",
            "The leading pair became zero. The dispatch at $097C now clears the remaining digits.",
            dest=0x097C,
        )
        stop(
            0x08C7,
            "Take the shared clear",
            "The clear also sets B2 to $40. The sign was already emitted if required.",
            acc=0,
        )
    digits = value.lstrip("-").split("E")[0].replace(".", "").ljust(taken + 1, "0")
    carry = digits[taken] >= "5" and all(c == "9" for c in digits[:taken])
    rounded = 0x40 if not taken and not carry else (header + carry) & 255
    delta = (header + rounded) & 1
    exponent = power + 1 + delta
    stop(
        0x13F8,
        "Compare the header parity",
        f"The saved header is ${header:02X} and B2 is ${rounded:02X}. The low bit of their sum is {delta}.",
        read=(0x22, rounded),
    )
    stop(
        0x13FC,
        "Adjust the scale",
        f"Add {delta} to the saved point distance. The signed result is {exponent}.",
        write=(0x18, exponent & 255),
    )
    stop(
        0x142D,
        "Choose whether to print digits",
        "0. has been emitted. With no remaining positions go directly to the exponent test."
        if not taken
        else f"0. has been emitted. Print {taken} digit positions before E.",
        dest=0x142F if taken else 0x1457,
    )
    show_scale(stop, exponent & 255)


def show_wrapped(stop, width, places, negative, power, precision, value):
    integer = power + 1
    requested = integer + negative + 1 + places
    needed = requested & 255
    bound = min(width, needed)
    digits = (bound - negative - 1) & 255
    stop(
        0x14AE,
        "Add the column counts",
        f"The sign, {integer} integer digits, point and {places} places total {requested}. The byte saved in BA is {needed}.",
        write=(0x2A, needed),
    )
    if requested < 256:
        show_fixed(stop, width, places, negative, power, precision)
        return
    stop(
        0x14B9,
        "Pad the wrapped total",
        f"Width {width} minus {needed} gives {width - needed} leading spaces.",
        acc=width - needed,
    )
    stop(
        0x14BE,
        "Subtract the point and sign",
        f"BA receives byte({bound} − {1 + negative}) = {digits}.",
        write=(0x2A, digits),
    )
    if digits == 255:
        stop(
            0x131B,
            "Use full precision",
            f"There are just {precision} significant digits.",
            write=(0x1A, precision),
        )
        stop(
            0x144F,
            "Pad the remaining positions",
            f"After printing those digits, emit {digits - precision} zeros in a single call.",
            acc=digits - precision,
        )
        residue = (integer - digits) & 255
        stop(
            0x1456,
            "Adjust the scale",
            f"The point never appeared. Subtract the padding, leaving {residue}.",
            write=(0x18, residue),
        )
        show_scale(stop, residue)
    elif digits:
        stop(
            0x13FE,
            "Use the small count",
            f"Both A2 and BA are {digits}. The digit loop stops before the point.",
            write=(0x1A, digits),
        )
        show_scale(stop, integer - digits)
    else:
        # A leading digit of five or more rounds up to the next scale.
        # Clearing the group instead also leaves the header at $40 for
        # these probes, but only rounding up leaves the pair $10.
        carry = int(value.lstrip("-")[0]) >= 5
        old = (negative << 7) | power
        header = (old + 1) & 255 if carry else 0x40
        distance = integer + ((old + header) & 1)
        stop(
            0x0962,
            "Inspect the rounded pair",
            "A carry leaves a leading one and bypasses the clear."
            if carry
            else "The leading pair became zero. Clear the group and set B2 to $40.",
            dest=0x0964 if carry else 0x097C,
        )
        stop(
            0x13FC,
            "Locate the point",
            f"The parity test on ${old:02X} and ${header:02X} gives a point distance of {distance}.",
            write=(0x18, distance),
        )
        stop(
            0x13FE,
            "Both counts are zero",
            "A2 and BA are zero. F with the point still ahead enters the digit loop without testing BA.",
            write=(0x1A, 0),
        )
        stop(
            0x12F8,
            "Read the first pair",
            "Rounding left $10 in pair seven."
            if carry
            else "The first pair is zero after rounding.",
            read=(7, 16 if carry else 0),
        )
        stop(
            0x1442,
            "Decrement the request",
            "The first subtraction turns zero into 255 in BA.",
            write=(0x2A, 255),
        )
        stop(
            0x1444,
            "Decrement the available digits",
            "A2 also becomes 255. Both counts now permit another digit.",
            write=(0x1A, 255),
        )
        stop(
            0x12DE,
            "Wrap the index",
            "After the low half of pair zero, the next pair is at $FF on page zero.",
            write=(0x1C, 255),
        )
        stop(
            0x12F8,
            "Leave the number",
            "Digit 17 is the high half of RAM $00FF.",
            read=(255, 0),
        )
        stop(
            0x143F,
            "Insert the point",
            f"The point comes after digit {distance}. The counters keep running.",
            dest=0x13EB,
        )
        address = 0xB5 + negative
        raw = ord(value.lstrip("-")[0])
        stop(
            0x12F8,
            "Read the program text",
            f"The original digit {chr(raw)} survives as ${raw:02X} at ${address:04X}. Its high half supplies 3.",
            read=(address, raw),
        )
        stop(
            0x12DB,
            "Read the other half",
            f"The low half of the same byte supplies {raw & 15}.",
            read=(address, raw),
        )
        stop(
            0x12F8,
            "Read the program header",
            "At $00A8 the byte $E0 supplies fourteen. Adding $30 gives the character >.",
            read=(0xA8, 0xE0),
        )
        stop(
            0x12DB,
            "Read digit 256",
            "The final low half comes from $0088. The next offset would be $87.",
            read=(0x88, 4),
        )
        stop(
            0x1448,
            "Stop at zero",
            "BA has returned to zero. Leave the loop before reading another pair.",
            dest=0x1457,
        )


def show_screen_wait(name, rows, mark, stop, start):
    end = next(i for i in range(start, len(rows)) if rows[i][0] == 0x148B)
    clears = [i for i in range(start, end) if rows[i][0] == 0x0CE3]
    required = TRAINER[name].get("keys", "").count("<DISPLAY>") == 2
    if bool(clears) != (required or TRAINER[name]["output"][-1] != "!0017 STOP"):
        raise ValueError(f"{name} changed DISPLAY boundary")
    if name == "span-w191":
        position = next(i for i in range(end - 1, start, -1) if rows[i][0] == 0x0CD8)
        edge = ordered_stops(name, rows, mark, start=position)
        edge(
            0x0CD8,
            "Stay on row fourteen",
            "The last character leaves the column at 63. DISPLAY can advance execution without another key.",
            read=(0x55, 14),
        )
        stop(
            0x0F16,
            "Continue through the poll",
            "Mode three still permits another execution code.",
            dest=0x0F18,
        )
    if clears:
        pause = ordered_stops(name, rows, mark, start=clears[0] - 6)
        pause(
            0x0CD8,
            "Reach row fifteen",
            "The row test runs after each character. With printer echo off, DISPLAY mode ends here.",
            read=(0x55, 15),
        )
        pause(
            0x0CE3,
            "Clear DISPLAY",
            "Clear console_mode now. The field still has to return before execution can poll again.",
            write=(0x60, 0),
        )
        stop(
            0x0F16,
            "Return to the poll",
            "Mode zero means the next execution code needs another contact.",
            dest=0x0F10,
        )
        if not required:
            return
        stop(
            0x0F11,
            "Accept the second DISPLAY",
            "The new keyboard request can now resume the execution cursor.",
            dest=0x0F25,
        )
        stop(
            0x10F1,
            "Check the last row again",
            "Row 15 and printer echo off select control $03. This time the keyboard handler clears the screen.",
            acc=3,
        )
        clear = stop(
            0x0C38,
            "Erase the field",
            "Device five receives $03 before STOP. Compare the output before and after the second DISPLAY.",
            acc=9,
        )
        if clear[2] != 5 or clear[7] != 5 or clear[9] != 3:
            raise ValueError(f"{name} missing CRT clear before STOP")
    stop(
        0x15FD,
        "Continue execution",
        "Execution reaches the STOP statement.",
        dest=0x290A,
    )
    stop(
        0x35AC,
        "Stop the program",
        "The STOP path clears console_mode after reporting 0017.",
        write=(0x60, 0),
    )


def show_fixed(stop, width, places, negative, power, precision):
    integer = power + 1
    total = integer + negative + 1 + places
    digits = min(total, width) - negative - 1
    stop(
        0x14B1,
        "Size the fixed field",
        f"The sign, {integer} integer digits, point and {places} places need {total} columns. {'Pad to the left.' if total <= width else 'Cap the width.'}",
        dest=0x14B7 if total <= width else 0x14B3,
    )
    stop(
        0x14BE,
        "Reserve the point",
        f"After reserving the point and any sign, BA requests {digits} digit positions.",
        write=(0x2A, digits),
    )
    stop(
        0x1317,
        "Compare precision",
        f"The machine keeps {precision} significant digits. "
        + (
            "Round the saved number."
            if digits < precision
            else "Load the full precision into A2."
        ),
        dest=0x131D if digits < precision else 0x1319,
    )
    if integer <= precision:
        stop(
            0x143F,
            "Reach the point",
            f"The {integer} integer digits fit in the available precision. Emit the point and set A3 to one.",
            dest=0x13EB,
        )
        if digits > precision:
            stop(
                0x1452,
                "Keep the scale",
                "A3 records the point, so zero padding does not change A0.",
                dest=0x1457,
            )
        stop(
            0x1460,
            "Omit the exponent",
            "With F and a zero point distance the original number can be restored.",
            dest=0x1482,
        )
        return
    distance = integer - precision
    padding = digits - precision
    residue = (distance - padding) & 255
    stop(
        0x144F,
        "Pad with zeros",
        f"A2 is exhausted with {distance} positions still to go before the point. Fill all {padding} remaining positions at once.",
        acc=padding,
    )
    stop(
        0x1452,
        "The point never appeared",
        "A3 is still zero, so the branch falls through. BB counted the copies. BA still holds the full padding count.",
        dest=0x1454,
    )
    stop(
        0x1456,
        "Subtract as a byte",
        f"{distance} − {padding} modulo 256 is ${residue:02X}.",
        write=(0x18, residue),
    )
    if not residue:
        stop(
            0x1460,
            "Stop after the zeros",
            "A0 reached zero. No point or exponent is printed.",
            dest=0x1482,
        )
        return
    stop(
        0x1460,
        "Enter the exponent path",
        "A0 is nonzero. Even though the source specifies F, print E and a signed scale.",
        dest=0x1462,
    )
    show_scale(stop, residue)


def show_scale(stop, scale):
    minus = scale >= 0xC0
    arg = 256 - scale if minus else scale
    count = arg & 127
    high, low = divmod(count, 10)
    stop(
        0x1468,
        "Choose the exponent sign",
        f"High digit {scale >> 4} plus four {'carries' if minus else 'fits'}. Only $C0…FF take the minus path.",
        dest=0x146A if minus else 0x1470,
    )
    stop(
        0x1475,
        "Pass the scale",
        f"A2 holds ${arg:02X}. Doubling the masked part discards bit seven, leaving {count}.",
        write=(0x1A, arg),
    )
    if count >= 64:
        extra = count >= 96
        stop(
            0x00BD,
            "Test the extra correction",
            f"The quotient by eight is {count // 8}. Adding four {'carries' if extra else 'fits'} in the low digit.",
            dest=0x00BF if extra else 0x00C1,
        )
        if extra:
            stop(
                0x00BF,
                "Subtract six once more",
                "ACC was cleared by the branch. This addition gives $FA before the correction at $00C1.",
                acc=0,
                dest=0x00C1,
            )
    stop(
        0x147B,
        "Print the tens",
        f"The high digit is {high}. Adding $30 gives ${48 + high:02X}, the character {chr(48 + high)}.",
        acc=48 + high,
    )
    stop(0x1480, "Print the units", f"The low digit supplies {low}.", acc=48 + low)


def repeat(name, rows, stop):
    tag = name.removeprefix("editfield-")
    original = 0x10 if tag in {"real", "integer"} else 0
    first = 0 if tag == "integer" else 0x10
    read_again = tag in {"copy", "repeat", "revert"}
    second = first if read_again else original
    exponent = tag not in {"integer", "fixed"}
    stop(
        0x340B,
        "Read the first code",
        "The count has fallen to zero. Save the list position and scan the format.",
        dest=0x340D,
    )
    if tag == "repeat":
        stop(
            0x34D4,
            "Save a group count",
            "The count at $49 belongs to the parentheses. It is separate from the field count at $48.",
            write=(0x49, 2),
        )
    stop(
        0x346A if first else 0x3491,
        "Apply the descriptor",
        "E and F request a real field. I clears the real bit. This store overrides the type of the loaded value.",
        write=(0x3D, first),
    )
    stop(
        0x34D4,
        "Save the field count",
        "One use requires another scan for the next value."
        if read_again
        else "Two uses let the second value bypass the format reader.",
        write=(0x48, 1 if read_again else 2),
    )
    stop(
        0x1335,
        "Print the first value",
        "The first call takes its type from the descriptor.",
        write=(0x1D, first),
    )
    if tag == "point":
        stop(
            0x134C,
            "Mark the short E field",
            "Width six fails before examining the value. The field receives six currency marks.",
            dest=0x1357,
        )
    elif exponent:
        stop(
            0x13A2,
            "First E field",
            "A5 is $10. Subtracting one does not borrow, so bypass the integer width test.",
            dest=0x13B1,
        )
    stop(
        0x3D5F,
        "Load the next value",
        "The next element goes through the value loader before the format count is spent.",
        dest=0x32BD,
    )
    stop(
        0x2CFA,
        "Reload the type",
        f"Control bit four replaces the previous real flag with ${original:02X}.",
        write=(0x3D, original),
    )
    stop(
        0x3407,
        "Spend a repetition",
        "The field count becomes zero."
        if read_again
        else "The field count becomes one.",
        write=(0x48, int(not read_again)),
    )
    stop(
        0x340B,
        "Read another code" if read_again else "Reuse the field",
        "Scan again and replace the type."
        if read_again
        else "Return without changing the new type. The old width, places and exponent flag survive.",
        dest=0x340D if read_again else 0x34A1,
    )
    if tag == "repeat":
        stop(
            0x344B,
            "Repeat the parenthesized group",
            "The group count is still one. Restore pointer two from ten and step over the header.",
            dest=0x344D,
        )
    if read_again:
        stop(
            0x346A,
            "Reapply E",
            "The next E code writes $10 over the type loaded with the second integer.",
            write=(0x3D, 0x10),
        )
    stop(
        0x1335,
        "Print the second value",
        f"The format path now receives ${second:02X} in A5.",
        write=(0x1D, second),
    )
    if exponent:
        stop(
            0x13A2,
            "Retest the real flag",
            "E and the real flag agree. Print the fraction and exponent."
            if second
            else "The E flag is still one, but A5 is zero. The subtraction borrows. Test the integer width instead.",
            dest=0x13B1 if second else 0x13A4,
        )
    stop(
        0x13B3,
        "Choose real or integer output",
        "Save a copy for real formatting."
        if second
        else "Compare the integer digit count with precision.",
        dest=0x13DA if second else 0x13B5,
    )
    entries = [i for i, r in enumerate(rows) if r[0] == 0x1335]
    if len(entries) != 2:
        raise ValueError(f"{name} field count")
    for pos, source in zip(
        entries,
        [0x346A if first else 0x3491, 0x346A if read_again else 0x2CFA],
        strict=True,
    ):
        if rows[last_write(rows, 0x3D, pos)][0] != source:
            raise ValueError(f"{name} stale field type")
