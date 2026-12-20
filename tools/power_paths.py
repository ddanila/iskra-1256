"""Follow the guard pair through the power, explicit LN/EXP and П7 paths."""

from decimal import ROUND_HALF_UP, Decimal

from .reading_stops import ordered_stops


def groups(rows, trainer):
    """Capture only the decimal registers before each relevant instruction."""
    from .journeys import stores_of

    ram = bytearray(48)
    pcs = (
        {0x304, 0x306, 0x686, 0x700, 0x3E67, 0x6C9, 0x3A4D, 0x838}
        if trainer
        else {0x1604, 0x1606, 0x105C, 0x17A4, 0x178C, 0x109F}
    )
    for i, t in enumerate(rows):
        if t[0] in pcs:
            yield i, bytes(ram)
        for k, b in stores_of(t):
            if k < len(ram):
                ram[k] = b


def number(ram, other=False):
    """The examples use nonzero normalized decimal groups at these stops."""
    offset = 8 if other else 0
    pairs = ram[offset : offset + 8][::-1].hex()
    exponent = ram[34 + int(other)]
    power = (exponent & 63) - (64 if exponent & 64 else 0)
    return Decimal(("-" if exponent & 128 else "") + pairs).scaleb(power - 15)


def rounded(x, digits):
    return x.quantize(
        Decimal(1).scaleb(x.adjusted() + 1 - digits), rounding=ROUND_HALF_UP
    )


def show(x):
    return format(x.normalize(), "f")


def guide_power(name, rows, mark, trainer):
    run = dict(groups(rows, trainer))
    sample = name.split("-")[1]
    double = name.endswith("-d")
    precision = 12 if double else 6 if trainer else 8
    stop = ordered_stops(name, rows, mark)

    def sites(pc):
        return [i for i in run if rows[i][0] == pc]

    if trainer:
        if sample in ("base", "direct", "arg"):
            for i in sites(0x3A4D):
                operation = rows[i][3] & 255
                mark(
                    i,
                    "Call LN" if operation == 11 else "Call EXP",
                    f"Selector {operation} goes to the arithmetic interpreter. This is a separate operation with its own rounding.",
                )
        elif sample == "frac":
            stop(
                0x3A98,
                "Check the type",
                "The exponent is real. Enter the general sequence before the single-digit tests.",
                dest=0x3AAA,
            )
            stop(
                0x3A4D,
                "Choose power",
                "Selector fourteen starts the same arithmetic operation as a large integer exponent.",
                acc=14,
            )
            if any(t[0] in (0x810, 0x800) for t in rows):
                raise ValueError(f"{name} entered the integer path")
        else:
            guide_integer(name, rows, stop)
    else:
        stop(
            0x2E39,
            "Read the exponent test",
            "The translator first tests for a literal two.",
            slot=(0x2E07, 0x8D),
        )
        stop(
            0x2E39,
            "Translate a general power",
            "These expressions all continue to the general alternative.",
            slot=(0x2E14, 0x83),
        )
        stop(
            0x3EF8,
            "Save the sign",
            "The calculator takes the scientific power path even for exponent eight.",
            dest=0x3AB6,
        )

    # A negative base runs the integral and parity checks before LN.
    split = 0x686 if trainer else 0x105C
    divisions = sites(split)
    if sample in ("minus", "double") and (not trainer or sample == "double"):
        for n, divisor in enumerate((1, 2)):
            i = divisions[n]
            if number(run[i]) != 12 or number(run[i], True) != divisor:
                raise ValueError(f"{name} changed parity test")
            mark(
                i,
                "Test for an integer" if n == 0 else "Test for an even integer",
                f"Divide twelve by {divisor} and keep the remainder. Zero lets the negative base proceed.",
            )
    if not trainer and sample == "minus":
        from .reading_stops import prior_byte

        stop = ordered_stops(name, rows, mark, start=divisions[1])
        stop(
            0x3E6A,
            "Select the even power",
            "Selector eight reads $FA from $3E74. Follow the CALL at $3EFA.",
            dispatch=(0x3E74, 0xFA),
            dest=0x3EFA,
        )
        clear = stop(
            0x3AD7,
            "Discard the negative sign",
            "The base supplied $80. An even exponent allows a positive result.",
            write=(0x37, 0),
        )
        if clear[-2] != 0x80 or prior_byte(rows, 0x37, divisions[1]) != 0x80:
            raise ValueError(f"{name} lost the saved base sign")
        stop(
            0x3E6A,
            "Resume at selector nine",
            "This time the next CALL is at $3EFC. It enters the increment at $3ADB.",
            dispatch=(0x3E75, 0xFC),
            dest=0x3EFC,
        )
        stop(
            0x3ADD,
            "Advance the sign byte",
            "Increment zero to one before clearing the sign of B2.",
            write=(0x37, 1),
        )
    guards = [i for i in sites(0x304 if trainer else 0x1604) if run[i][37] == 0xA5]
    if sample in ("base", "arg") or (
        trainer and sample in ("eight", "below", "minus", "multiply")
    ):
        expected = 0
    else:
        expected = 2 if sample == "twice" else 1
    if len(guards) != expected:
        raise ValueError(
            f"{name} expected {expected} logarithm products, got {len(guards)}"
        )
    for guard in guards:
        before = run[guard]
        keep = 14 - 2 * before[33]
        logarithm = number(before)
        y = number(before, True)
        signed = -y if before[36] & 128 else y
        after = next(i for i in sites(0x306 if trainer else 0x1606) if i > guard)
        adjusted = number(run[after])
        if adjusted != rounded(logarithm, keep):
            raise ValueError(f"{name} logarithm precision")
        mark(
            guard,
            "Round before multiplying",
            f"Group zero holds {show(logarithm)}. B1 = {before[33]} keeps {keep} digits. The other group holds {show(y)}.",
        )
        mark(
            after,
            "Use the adjusted value",
            f"The product uses {format(rounded(logarithm, keep), 'f')} × {show(signed)}."
            + (" B4 holds the sign of the product." if signed < 0 else ""),
        )
        div = next(i for i in divisions if i > after)
        product = adjusted * signed
        if sample == "direct":
            product = rounded(product, precision)
        if number(run[div]) != product:
            raise ValueError(f"{name} changed exponential argument")
    for i in divisions:
        divisor = number(run[i], True)
        if divisor in (1, 2):
            continue
        if divisor != Decimal("2.302585092994050"):
            raise ValueError(f"{name} unexpected divisor")
        x = number(run[i])
        mark(
            i,
            "Reduce the exponential argument",
            f"Divide {show(x)} by the stored ln(10). The quotient sets the decimal scale. The series uses the remainder.",
        )
        j = next(j for j in sites(0x6C9 if trainer else 0x109F) if j > i)
        if rows[j][1] != (0x6DB if trainer else 0x10B5):
            raise ValueError(f"{name} did not retain the remainder")
        mark(
            j, "Keep the remainder", f"Group zero now contains {show(number(run[j]))}."
        )
        quotient = int(x / divisor)
        if abs(x) % divisor != number(run[j]):
            raise ValueError(f"{name} changed remainder")
        base = 0x98 if trainer else run[j][43] * 256 + run[j][39]
        place = base + 1 + precision // 2
        prefix = ordered_stops(name, rows, mark, start=j + 1)
        prefix(
            0x75C if trainer else 0x10C4,
            "Save the quotient sign",
            "The quotient is negative."
            if quotient < 0
            else "The quotient is nonnegative.",
            write=(base, 128 if quotient < 0 else 0),
        )
        prefix(
            0x75C if trainer else 0x124B,
            "Store the scale",
            f"The leading pair of the saved quotient gives {quotient} with that sign.",
            write=(place, abs(quotient) * 16),
        )
    for i in sites(0x838):
        count = run[i][46]
        total = {"below": 7, "minus": 8, "eight": 8, "multiply": 6}[sample]
        if number(run[i]) != 3 ** (total - count + 1):
            raise ValueError(f"{name} intermediate product at step {i + 1}")
    final = sites(0x700 if trainer else 0x17A4)[-1]
    store = sites(0x3E67 if trainer else 0x178C)[0]
    before = run[final]
    # Before normalization B2 can still contain the extended scale.
    # All results in these power, LN and EXP programs are positive.
    value = abs(number(before))
    expected = rounded(value, precision)
    after = run[store]
    if final >= store or number(after) != expected or before[33] * 2 + precision != 14:
        raise ValueError(f"{name} final rounding {value} into {number(after)}")
    mark(
        final,
        "Round for assignment",
        f"B1 = {before[33]}. Rounding {show(value)} to {precision} significant digits gives {format(expected, 'f')}.",
    )
    if not trainer and sample in ("twelve", "minus"):
        stop = ordered_stops(name, rows, mark, start=final)
        stop(
            0x17A9,
            "Round up",
            "The first discarded pair is $56. Five plus eleven sets W1.",
            dest=0x17AB,
        )
        stop(
            0x17B4,
            "Pass the nines",
            "$99 + $67 sets W2. Advance to the pair $40.",
            dest=0x17AB,
        )
        stop(
            0x17CB,
            "Correct the pair",
            "Write $41 and clear the pairs below it.",
            write=(5, 0x41),
        )
    mark(
        store,
        "Store the number",
        f"Group zero now holds {show(expected)}. "
        + (
            "Write the leading pair first and append the scale."
            if trainer
            else "Copy the header first, then the retained pairs in ascending address order."
        ),
    )
    end = next(
        i
        for i in range(store, len(rows))
        if rows[i][0] == (0x3E83 if trainer else 0x17A0)
    )
    stores = [
        (r[-4], r[-1])
        for r in rows[store : end + 1]
        if r[0] in ((0x3E55, 0x3E83) if trainer else (0x1791,))
    ]
    pairs = after[8 - precision // 2 : 8]
    block = pairs[::-1] + bytes([after[34]]) if trainer else bytes([after[34]]) + pairs
    dest = stores[0][0]
    if stores != list(enumerate(block, dest)):
        raise ValueError(f"{name} stored field")
    mark(
        end,
        "Check the complete field",
        f"At ${dest:04X} the bytes are {block.hex(' ').upper()}.",
    )


def guide_integer(name, rows, stop):
    sample = name.split("-")[1]
    exponent = {
        "below": 7,
        "eight": 8,
        "nine": 9,
        "ten": 10,
        "minus": -8,
        "negative": -9,
        "multiply": 6,
        "positive": 12,
        "double": 12,
    }[sample]
    for _ in range(2 if sample == "multiply" else 1):
        stop(
            0x3A98,
            "Check the type",
            "The integer exponent enters the sign test.",
            dest=0x3A9A,
        )
        stop(
            0x3AA6,
            "Enter П10",
            f"Base in the first group, exponent {exponent} in the second.",
            dest=0x800,
        )
        large = abs(exponent) >= 10
        stop(
            0x807,
            "Check the scale",
            "The exponent needs two digits. Skip the leading-pair test."
            if large
            else "Mask the sign. A scale of zero lets one digit through.",
            dest=0x842 if large else 0x809,
        )
        if not large:
            stop(
                0x810,
                "Compare with nine",
                f"The pair ${abs(exponent)}0 plus $70 "
                + (
                    "carries. Use the general sequence."
                    if abs(exponent) == 9
                    else "fits. Start the product counter."
                ),
                dest=0x842 if abs(exponent) == 9 else 0x812,
            )
        if abs(exponent) >= 9:
            stop(
                0x844,
                "Enter the general sequence",
                "Selector fourteen begins the power calculation.",
                acc=14,
                dest=0x05F,
            )
        else:
            stop(
                0x0813,
                "Load BE",
                "Count the copies of the base including the one already present.",
                write=(46, abs(exponent)),
            )
            for n in range(1, abs(exponent)):
                if n in (1, abs(exponent) - 1):
                    stop(
                        0x0836,
                        f"Multiply {n} of {abs(exponent) - 1}",
                        f"The counter now holds {abs(exponent) - n}. The product will be {3 ** (n + 1)}.",
                        dest=0x302,
                    )
                elif n == 2:
                    stop(
                        0x0823,
                        "Count down",
                        f"BE becomes {abs(exponent) - n}. Follow the remaining products to the last call.",
                        write=(46, abs(exponent) - n),
                    )
            stop(
                0x0826,
                "Leave the product loop",
                "The count has fallen to zero. Test the saved exponent sign.",
                dest=0x828,
            )
            if exponent < 0:
                stop(
                    0x082F,
                    "Take the reciprocal",
                    "The stored exponent was negative. Divide one by the product.",
                    dest=0x332,
                )
    if abs(exponent) <= 8:
        products = [i for i, r in enumerate(rows) if r[0] == 0x836]
        if len(products) != (abs(exponent) - 1) * (2 if sample == "multiply" else 1):
            raise ValueError(f"{name} wrong product count")
        for k, i in enumerate(products):
            j = next(j for j in range(i - 1, -1, -1) if rows[j][0] == 0x823)
            x = abs(exponent) - 1 - (k % (abs(exponent) - 1))
            if rows[j][-1] != x:
                raise ValueError(f"{name} changed BE")
