"""Follow the name lookup into statement and formal-parameter checks."""

from .reading_cases import TRAINER
from .reading_stops import ordered_stops, prior_byte


def guide_conflict(name, rows, mark):
    example = TRAINER[name]
    if example["source"].startswith("PROGRAM"):
        statement(name, rows, mark)
    else:
        formal(name, rows, mark)
    if not example.get("partial"):
        return
    code = int(example["output"][0][1:5], 8)
    i = next(i for i, row in enumerate(rows) if row[0] == 0x2148)
    earlier = rows[i - 1]
    if earlier[0] not in (0x304C, 0x3136) or rows[i][3] & 255 != code:
        raise ValueError(f"{name} unexpected diagnostic")
    if earlier[0] == 0x3136:
        bias = code - 0x2A
        if rows[i - 2][0] != 0x3134 or rows[i - 2][3] & 255 != bias:
            raise ValueError(f"{name} diagnostic bias")
        mark(
            i - 2,
            "Add the diagnostic base",
            f"The additions have left {bias} in ACC. Adding $2A gives ${code:02X}.",
        )
    mark(
        i,
        f"Print {code:04o}",
        f"The code is displayed in octal. The editor also prints the name {example['output'][0].split()[-1]}.",
    )


def statement(name, rows, mark):
    branches = {
        0x3163: ("Define FORMAT", "A preceding use without bit four gives 0065."),
        0x31EC: (
            "Look up a format number",
            "WRITE requires bit four. If absent report 0065.",
        ),
        0x31FC: (
            "Look up an executable target",
            "Bit four would make this a format number and give 0066.",
        ),
        0x3180: (
            "Bind a destination",
            "A FORMAT reference cannot be bound to CONTINUE. Bit four gives 0066.",
        ),
        0x31A8: (
            "Check the DO limit",
            "B8 must still be nonzero. A statement that is already bound gives 0067.",
        ),
        0x31AC: (
            "Test the earlier use",
            "Only another loop has set bit five. An ordinary pending jump gives 0071.",
        ),
        0x3184: (
            "Choose a binding",
            "Bit five selects the saved loop information. A plain jump uses the other path.",
        ),
        0x31C0: (
            "Check scope",
            "The earlier CONTINUE is outside a FOR body. Its tag bit four is clear.",
        ),
    }
    # Stop before the output FORMAT used only to display a successful jump.
    for i, row in enumerate(rows):
        pc, dest = row[:2]
        if pc not in branches:
            continue
        if pc == 0x3163 and name in (
            "clash-common-loop",
            "clash-defined",
            "clash-double-jump",
        ):
            break
        title, why = branches[pc]
        source = 40 if pc == 0x31A8 else 62 if pc == 0x31C0 else 68
        field = {40: "B8", 62: "saved tag bit", 68: "control"}[source]
        value = prior_byte(rows, source, i)
        if pc in (0x31A8, 0x31C0):
            expected = (0 - value) & 255 if pc == 0x31A8 else (value - 1) & 255
        else:
            expected = value & (32 if pc in (0x31AC, 0x3184) else 16)
        if row[3] & 255 != expected:
            raise ValueError(f"{name} wrong {field} at {pc:04X}")
        if pc in (0x3163, 0x31EC, 0x31FC):
            j = i - 5
            if rows[j][0] != 0x2E8C:
                raise ValueError(f"{name} action lookup")
            action = rows[j][3] & 255
            mark(
                j,
                "Use the existing record",
                f"Action ${action:02X} selects the handler through ${rows[j][7]:04X}. Inspect the stored control before binding.",
            )
        mark(
            i,
            title,
            f"The {field} byte is ${value:02X}. {why} Continue at ${dest:04X}.",
        )
    if not TRAINER[name].get("partial"):
        ordered_stops(name, rows, mark)(
            0x31EE,
            "Append a reference",
            "A compatible use takes the single slot at $31F0.",
            dispatch=(0x31F0, 0x74),
        )


def formal(name, rows, mark):
    for i, row in enumerate(rows):
        pc, dest = row[:2]
        if pc == 0x3049:
            mark(
                i,
                "No formal with that name",
                "The outer A does not belong to this heading. Add one before the $28 base to report 0051.",
            )
        elif pc == 0x31C6:
            control = prior_byte(rows, 68, i)
            valid = control & 128
            if dest != (0x31C8 if valid else 0x3132):
                raise ValueError(f"{name} VALUE test")
            mark(
                i,
                "Check VALUE",
                f"Control ${control:02X} still has bit seven. Clear it in this record."
                if valid
                else f"Control ${control:02X} has bit seven clear. A repeated X and the procedure name both give 0054.",
            )
        elif pc == 0x31D3:
            cls = prior_byte(rows, 39, i)
            if dest != (0x31D5 if cls & 15 == 15 else 0x3132):
                raise ValueError(f"{name} specification test")
            if rows[i - 3][0] != 0x31D0 or rows[i - 3][-4] != 78:
                raise ValueError(f"{name} formal count")
            mark(
                i - 3,
                "Count before checking",
                f"The specification counter at $4E becomes {rows[i - 3][-1]}, even if this name fails.",
            )
            mark(
                i,
                "Check for an untyped parameter",
                f"Class ${cls:02X} plus one produces a low carry. The specification may proceed."
                if dest == 0x31D5
                else f"Class ${cls:02X} plus one produces no low carry. Take the other route to 0054.",
            )
        elif pc == 0x31DE:
            tag = (prior_byte(rows, 70, i) & 240) + prior_byte(rows, 81, i)
            target = prior_byte(rows, 114, i) * 256 + prior_byte(rows, 115, i)
            ordered_stops(name, rows, mark, start=i)(
                0x223F,
                "Write the parameter class",
                f"The new tag ${tag:02X} replaces the untyped tag at ${target:04X}.",
                write=(target, tag),
            )
        elif pc == 0x31E6:
            control = row[3] & 255
            target = prior_byte(rows, 110, i) * 256 + prior_byte(rows, 111, i)
            note = {
                0: "The next VALUE for this name will fail.",
                16: "The real value is local to this call.",
                144: "The name still refers to the caller’s storage.",
            }[control]
            ordered_stops(name, rows, mark, start=i)(
                0x223F,
                "Save the control",
                f"Write ${control:02X} at ${target:04X}. {note}",
                write=(target, control),
            )
