"""What the trainer does with a word that still looks like a valid count."""

from .reading_cases import TRAINER
from .reading_stops import last_write, ordered_stops, prior_byte
from .trainer_cases import Case
from .trainer_periods import PERIODS


def zero_index():
    from .trainer_prefixes import Prefix

    name = "switchprev-zero"
    src = TRAINER["switchprev-array1"]["source"].replace("A:=1;", "X[1]:=1;A:=1;")
    start, length = PERIODS[name]
    focus = 407659
    return Prefix(
        Case(name, "a", src),
        focus,
        0x3ACA,
        0x3ACD,
        0x3B3F,
        "An array store leaves zero for SWITCH",
        start + 2 * length - focus,
    )


def guide_pending(name, rows, mark):
    count = int(name.split("-")[-1])
    first = 0x463 + (count - 127) * 7
    end = first + 7 * count
    cursor = 0xE01 + 2 * count
    pop = [i for i, t in enumerate(rows) if t[0] == 0x2E59]
    if len(pop) != count + 1:
        raise ValueError(f"{name} changed stack length")
    for pos, i in enumerate(pop):
        pointer = cursor - 2 * pos
        if rows[i][-4] != 0x6D or rows[i][-1] != pointer & 255:
            raise ValueError(f"{name} wrong cursor at step {i + 1}")
        if pointer & 255 == 1:
            if rows[i + 3][-1] != pointer >> 8 or rows[i + 5][1] != (
                0x2E70 if pointer != 0xE01 else 0x2E65
            ):
                raise ValueError(f"{name} wrong page at step {i + 4}")
        elif rows[i + 2][1] != 0x2E70:
            raise ValueError(f"{name} missed a pair")
    mark(
        pop[0],
        "Begin allocation",
        f"{count} pending descriptors take {2 * count} bytes above $0E01. Pointer three is ${cursor:04X}. Pointer eight is ${first:04X}.",
    )
    if count >= 128:
        i = pop[count - 128]
        mark(i + 2, "Low byte matches", "$01 XOR $01 sets W1. Test the page too.")
        mark(
            i + 5,
            "The stack still contains 128 pairs",
            "$0F XOR $0E clears W1. Take the branch to $2E70 and process another descriptor.",
        )
    else:
        mark(
            pop[0] + 2,
            "Skip the page test",
            "The low byte is $FF. Go straight to $2E70.",
        )
    stop = ordered_stops(name, rows, mark, start=pop[0] + 3)
    stop(
        0x2E72,
        "Pop a descriptor",
        "Read the address at the top of the stack and move three back two bytes.",
    )
    stop(
        0x2E74,
        "Patch the last name first",
        f"Write ${first:04X} into the address field two bytes past the descriptor.",
    )
    stop(0x2E78, "Reserve seven bytes", "Move pointer eight to the next free address.")
    mark(
        pop[-1] + 5, "Both bytes match", "Pointer three is now $0E01. Finish at $2E65."
    )
    stop = ordered_stops(name, rows, mark, start=pop[-1] + 6)
    stop(
        0x20AB,
        "Save the end",
        f"Copy the new end ${end:04X} into pointer nine.",
        write=(0x79, end & 255),
    )
    last = end - 7
    stop(
        0x3E55,
        "Assign A0",
        f"A0 occupies the last slot at ${last:04X}. Store the first pair of one.",
        write=(last, 0x10),
    )
    stop(
        0x3E55,
        "Assign the last name",
        f"Store two at the other end, ${first:04X}.",
        write=(first, 0x20),
    )
    stop(0x3E55, "Add the two values", "A0 receives three.", write=(last, 0x30))
    stop(
        0x3E9A,
        "Print the sum",
        "WRITE reads the leading pair of three from A0.",
        read=(last, 0x30),
    )


def guide_switch(name, rows, mark):
    zero = name == "switchprev-zero"
    starts = [i for i, t in enumerate(rows) if t[0] == 0x3B3F]
    start = starts[-1]
    if len(starts) > 1:
        mark(
            starts[0],
            "Choose J",
            "Both entries of T lead to J. Keep track of the converted index, which outlives this jump.",
        )
    writer = last_write(rows, 127, start)
    page = last_write(rows, 126, start)
    saved = (rows[page][-1] << 8) | rows[writer][-1]
    scale = prior_byte(rows, 34, start)
    neg = bool(scale & 128)
    small = scale == 0x40 and prior_byte(rows, 7, start) == 0
    failed = not (neg or small) and scale >= 3
    if failed or name == "switchprev-reset":
        source = {
            0x2322: "the earlier selection from T",
            0x20AB: "the ARRAY extent",
            0x2017: "the last name search",
            0x3F77: "clearing the size after indexing X",
        }[rows[writer][0]]
        mark(
            writer,
            "Remember the previous word",
            f"After {source}, $7E:$7F holds ${saved:04X}.",
        )
    stop = ordered_stops(name, rows, mark, start=start - 1)
    stop(
        0x3ACA,
        "Evaluate S",
        "The class dispatch chooses the SWITCH list at $3B3F.",
        dispatch=(0x3ACD, 0x3F),
    )
    stop(
        0x3B41,
        "Take the list length",
        "Pop two into A3. This list contains L and M.",
        write=(27, 2),
    )
    stop(
        0x3B44,
        "Check the sign",
        "The sign bit sends this operand straight to 0103."
        if neg
        else "B2 has its sign bit clear.",
        dest=0x3B58 if neg else 0x3B46,
    )
    if not neg:
        stop(
            0x3B48,
            "Check for zero",
            "Conversion to an integer left the zero code $40 and an empty leading pair."
            if small
            else "The value is nonzero. Convert its leading decimal digits.",
            dest=0x3B58 if small else 0x3B4A,
        )
    value = None
    if not neg and not small:
        stop(
            0x2312,
            "Count the digits",
            f"B2 = {scale}. The converter handles at most three integer digits.",
            read=(34, scale),
        )
        if failed:
            stop(
                0x2354,
                "Report 0013",
                "The converter has not cleared either result byte. The diagnostic returns.",
                acc=11,
            )
            stop(
                0x2356,
                "Keep the old word",
                f"Return to the high-byte test with ${saved:04X} still in $7E:$7F.",
                dest=0x3B4C,
            )
            at = next(i for i in range(start, len(rows)) if rows[i][0] == 0x3B4C)
            if (page, writer) != (last_write(rows, 126, at), last_write(rows, 127, at)):
                raise ValueError(f"{name} changed a retained size byte")
            value = saved
        else:
            pair = prior_byte(rows, 7, start)
            extra = prior_byte(rows, 6, start)
            digits = [pair >> 4, pair & 15, extra >> 4]
            value = int("".join(str(v) for v in digits[: scale + 1]))
            if scale == 2:
                hundreds = 100 * digits[0]
                carry = (hundreds & 255) + value - hundreds > 255
                stop(
                    0x2341,
                    "Read the page",
                    f"Take the high byte of {hundreds} from the second hundreds row.",
                    slot=(0x2308 + digits[0], hundreds >> 8),
                )
                stop(
                    0x2346,
                    "Read the low byte",
                    f"Add ${hundreds & 255:02X} to the binary tens and units ({value - hundreds}).",
                    slot=(0x22FF + digits[0], hundreds & 255),
                )
                stop(
                    0x234B,
                    "Check the carry",
                    "W2 is set. Increment the page before returning."
                    if carry
                    else "The sum fits in one byte. Return with the page from the table.",
                    dest=0x234E if carry else 0x234D,
                )
                stop(
                    0x2351 if carry else 0x234D,
                    "Return the word",
                    f"$7E:$7F now contains ${value:04X}.",
                    dest=0x3B4C,
                )
            else:
                stop(
                    0x2322 if not scale else 0x232F,
                    "Write the index",
                    f"Read the leading {scale + 1} digit{'s' if scale else ''}. The new index is {value}.",
                    write=(127, value),
                )
        stop(
            0x3B4C,
            "Read the high byte",
            f"The converted index is ${value:04X}."
            if not failed
            else f"Test the surviving word ${value:04X}.",
            read=(126, value >> 8),
        )
        stop(
            0x3B4F,
            "Does it fit in a byte?",
            "Subtracting one did not borrow. Report 0103 without reading the low byte."
            if value > 255
            else "The page is zero. Read the low byte.",
            dest=0x3B58 if value > 255 else 0x3B51,
        )
        if value < 256:
            stop(
                0x3B53, "Set the countdown", f"A6 receives {value}.", write=(30, value)
            )
            stop(
                0x3B56,
                "Compare with two",
                "The value exceeds the list length."
                if value > 2
                else "No borrow. The check admits zero too.",
                dest=0x3B58 if value > 2 else 0x3B62,
            )
    if value is None or value > 2:
        stop(
            0x3B5A,
            "Report 0103",
            "Pass $43 to the diagnostic. S identifies the failed selection.",
            acc=0x43,
        )
        stop(
            0x3B5E,
            "Discard the saved address",
            "Advance pointer zero by three. Resume the precedence scan without following either reference.",
            acc=3,
        )
    else:
        stop(
            0x3B64,
            "Recover the list",
            "Pop the saved cursor into pointer two and skip the five-byte heading.",
            acc=0x6A,
        )
        turns = [i for i in range(start, len(rows)) if rows[i][0] == 0x3B74]
        if len(turns) != (value or 256) or any(
            rows[i][1] != (0x3B7A if j + 1 == len(turns) else 0x3B76)
            or rows[i - 2][-1] != (value - j - 1) & 255
            for j, i in enumerate(turns)
        ):
            raise ValueError(f"{name} changed list scan")
        if value != 1:
            mark(
                turns[0] - 2,
                "Count the first reference",
                "A6 wraps from zero to $FF."
                if zero
                else "A6 drops from two to one. Skip the low address byte too.",
            )
        mark(
            turns[-1],
            "Select the reference",
            "A6 has reached zero after 256 decrements."
            if zero
            else f"The address after {'L' if value == 1 else 'M'} brings A6 to zero.",
        )
        stop = ordered_stops(name, rows, mark, start=turns[-1] + 1)
        stop(
            0x3B7A,
            "Save the low-byte cursor",
            "Keep this address in four. Advance two to the byte after the reference.",
        )
        stop(
            0x3B7C,
            "Follow the reference",
            "BF gives the page. Take the offset through four.",
        )
        if zero:
            stop(
                0x2133,
                "Read beyond the list",
                "At $030B the low byte is zero. The page in BF is zero as well.",
                read=(0x30B, 0),
            )
            stop(
                0x2133,
                "Read address zero",
                "The next pair at $0000 is again zero.",
                read=(0, 0),
            )
            base, period = PERIODS[name]
            mark(
                base - 1,
                "Check the loop",
                f"Compare the next {period} instructions, all RAM and all stack slots with the following turn.",
            )
            mark(
                base - 1 + period,
                "Repeat",
                "The machine returns to the same state. There is no keyboard poll in this loop.",
            )
            return
    if TRAINER[name]["output"][-1] == "!0017 STOP":
        expected = int(
            next(s[3] for s in TRAINER[name]["output"] if s.startswith(" A="))
        )
        dest = max(
            i
            for i in range(start, len(rows))
            if rows[i][0] == 0x3E55 and rows[i][-1] != 0
        )
        if rows[dest][-1] != expected << 4:
            raise ValueError(f"{name} final value")
        mark(
            dest,
            "Store A",
            f"The last assignment writes the leading pair of {expected} at ${rows[dest][-4]:04X}.",
        )
