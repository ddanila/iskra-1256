"""Follow the operands of comparisons and subtraction across the bank switch."""

import operator
import re
from decimal import Decimal

from .reading_cases import TRAINER
from .reading_stops import ordered_stops

# Operation at the keyboard, dispatch slot in П9, destination, arithmetic
# selector in П10 and whether П9 complements the result at $3D1F.
RELATIONS = {
    "<": (operator.lt, 0x39F2, 0x3DF1, 0x40, False),
    ">": (operator.gt, 0x39F4, 0x3DFA, 0x50, False),
    ">=": (operator.ge, 0x39E1, 0x3DA5, 0x40, True),
    "<=": (operator.le, 0x39DF, 0x3D9B, 0x50, True),
    "=": (operator.eq, 0x39E2, 0x3DA9, 0x60, False),
    "#": (operator.ne, 0x39D6, 0x3D1B, 0x60, True),
}


def guide_order(name, rows, mark):
    example = TRAINER[name]
    source = example["source"]
    stop = ordered_stops(name, rows, mark)
    if "IF " not in source:
        guide_sum(name, source, stop)
        return
    clause = source.split("IF ")[1].split(" THEN")[0].replace("(", "").replace(")", "")
    left, relation, right = re.split(r"(<=|>=|[=<>#])", clause)
    op, slot, dest, mode, inverse = RELATIONS[relation]
    value = op(Decimal(left), Decimal(right))
    expected = int(value == inverse)
    if Decimal(example["output"][0].split("=")[1]) != int(value):
        raise ValueError(f"{name} result disagrees with {clause}")
    stop(
        0x39E4 if slot >= 0x39E6 else 0x39D1,
        "Select the relation",
        f"The operator in {clause} uses ${slot:04X} to select ${dest:04X}.",
        dispatch=(slot, dest & 255),
        dest=dest,
    )
    stop(
        0x3FE4,
        "Switch to П10",
        f"Pass ${mode:02X} to $0847. The group at zero holds {right}, the group at eight holds {left}.",
        acc=mode,
    )
    target = {64: 0x33E, 80: 0x33C, 96: 0x370}[mode]
    stop(
        0x854,
        "Choose the comparison",
        {
            64: "Test whether the first group is greater.",
            80: "Exchange the groups before testing whether the first is greater.",
            96: "Replace the least significant pairs with the headers and scan up from zero.",
        }[mode],
        dest=target,
        dispatch=(0x856 + (mode >> 4), target & 255),
    )
    if mode == 80:
        stop(
            0x33C,
            "Exchange both fields",
            "Move the left operand to the first group, including its sign and scale.",
            dest=0x6E9,
        )
    if mode == 96:
        count = sum(row[0] == 0x37B for row in rows)
        stop(
            0x37B,
            "Watch for a difference",
            f"The first subtraction uses the headers. The test runs {count} times. "
            + (
                "A nonzero difference ends the scan."
                if expected
                else "The last increment of A1 carries."
            ),
        )
    elif name in ("order-left", "order-right"):
        stop(
            0x343,
            "Opposite signs",
            "The signs add to $80. Skip both the scale and digit comparisons.",
            dest=0x352,
        )
    else:
        if Decimal(left) < 0 and Decimal(right) < 0:
            stop(
                0x34A,
                "Both negative",
                "Exchange the magnitudes so that a smaller magnitude wins.",
                dest=0x6E9,
            )
        stop(
            0x350,
            "Compare the scales",
            "With the signs stripped, a zero difference sends the comparison to the most significant pair.",
        )
        pairs = [row for row in rows if row[0] == 0x35D]
        if pairs:
            last = pairs[-1][-4] - 8
            stop(
                0x35D,
                "Compare the pairs",
                f"Start at $07 and $0F. The last compared pair uses ${last:02X} and ${last + 8:02X}.",
            )
            if last != 7:
                stop(
                    0x35D,
                    "Last pair",
                    f"The second group supplies ${pairs[-1][-1]:02X}. The next addition checks the first group.",
                    read=(last + 8, pairs[-1][-1]),
                )
        else:
            stop(
                0x354,
                "Test the scale difference",
                "Doubling B4 moves its sign into W2. There is no digit scan.",
            )
    stop(
        0x3FE7,
        "Return to П9",
        f"B4 is {expected}. Subtracting it from zero leaves W1 {'clear' if expected else 'set'}.",
        read=(36, expected),
    )
    stop(
        0x3D1F if inverse else 0x3DAB,
        "Complement the comparison" if inverse else "Use the comparison",
        f"The branch clears ACC. {'Add one' if value else 'Keep zero'} for {clause}.",
        dest=0x3D21 if value else (0x3D22 if inverse else 0x3DAD),
    )
    stop(
        0x3D22,
        "Save the Boolean",
        f"Write {int(value)} at $42 for IF and restore the expression class at $3C.",
        write=(66, int(value)),
    )


def guide_sum(name, source, stop):
    expr = source.split("A:=")[1].split(";")[0]
    subtract = "-" in expr.split("(")[0]
    negative = "(-" in expr
    stop(
        0x39D1,
        "Select subtraction" if subtract else "Select addition",
        f"The operator in {expr} selects the {'sign change' if subtract else 'shared adder'}.",
        dispatch=(0x39E0, 0x9F) if subtract else (0x39DE, 0x97),
        dest=0x3D9F if subtract else 0x3D97,
    )
    if subtract:
        stop(
            0x3D9F,
            "Read the right operand",
            f"The right operand is {'negative' if negative else 'positive'}. Its header is in B2.",
            read=(34, 128 if negative else 0),
        )
        stop(
            0x3DA2,
            "Reverse its sign",
            "An exclusive OR with $80 changes just the sign bit.",
            write=(34, 0 if negative else 128),
        )
    stop(
        0x3D97,
        "Join the adder",
        "B2 now describes the operand to add to the left side.",
        dest=0x32F8,
    )
    stop(
        0x854,
        "Add in П10",
        "Select the signed adder with one. Both operations use the same slot.",
        dispatch=(0x857, 0x8A),
        dest=0x38A,
    )
    stop(
        0x3D99,
        "Resume in П9",
        "Return to the precedence test with the arithmetic result.",
        dest=0x3D28,
    )


def guide_standard_order(name, rows, mark):
    """П7 takes a program branch when the returned byte is zero."""
    if name == "library-03":
        tests = [("<", f"И00 = {n}, И02 = 7", n < 7) for n in range(2, 8)]
    else:
        tests = [
            (">", "А01 > 6", False),
            ("<", "А00 + А01 < 4", False),
            (">", "А01 − А00 > 2", False),
            ("<", "3 × А01 − А00 < 3", False),
            (">", "А01 > 6", False),
            ("<", "А00 + А01 < 4", True),
        ]
    actual = [i for i, row in enumerate(rows) if row[0] in (0x15B2, 0x15AE)]
    for j, (i, (op, clause, success)) in enumerate(zip(actual, tests, strict=True)):
        swap = op == "<"
        if rows[i][1] != (0x1163 if swap else 0x1165):
            raise ValueError(f"{name} comparison changed at {i + 1}")
        keep = name != "library-03" or j in (0, len(tests) - 1)

        def record(at, title, note, keep=keep):
            if keep:
                mark(at, title, note)
            return at

        stop = ordered_stops(name, rows, record, start=i)
        record(
            i,
            clause,
            "Exchange the two fields before $1165."
            if swap
            else "The left operand is already in the first field.",
        )
        stop(
            0x1165,
            "Compare the groups",
            "Test whether the group at zero exceeds the group at eight.",
        )
        stop(
            0x1510,
            "Save the result",
            f"Copy {int(not success)} from ACC to B4.",
            write=(36, int(not success)),
        )
        stop(
            0x1ECE,
            "Take ПЕРЕХ" if success else "Continue in order",
            "Look up the target."
            if success
            else "W1 is clear. Skip the target lookup.",
            dest=0x1ED0 if success else 0x1ED7,
        )
