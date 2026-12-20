"""Follow the name table across two successive procedure or function bodies."""

from .reading_cases import TRAINER
from .reading_stops import last_write, ordered_stops, prior_byte
from .trainer_units import word


def guide_definition(name, rows, mark):
    rejected = False
    bound = {}
    for i, row in enumerate(rows):
        if row[0] == 0x3146:
            top = word(rows, 118, i)
            record = word(rows, 114, i)
            flags = prior_byte(rows, 68, i)
            tag = prior_byte(rows, top, i)
            control = record + 1
            if (
                prior_byte(rows, control, i) != flags
                or word(rows, top + 1, i) != record
                or prior_byte(rows, 40, i) != tag & 128
            ):
                raise ValueError(f"{name} broken binding at {i + 1}")
            initial = last_write(rows, control, i)
            mark(
                initial,
                "Write the control byte",
                f"Store ${flags:02X} at ${control:04X}, just past the reference class.",
            )
            mark(
                i,
                "Find the earlier spelling",
                f"At ${top:04X}, tag ${tag:02X} precedes the word ${record:04X}. Read control ${flags:02X} from ${control:04X}.",
            )
            if tag & 128:
                if rows[i + 2][1] != 0x3150:
                    raise ValueError(f"{name} missing forward use")
                mark(
                    i + 2,
                    "Resolve an inferred name",
                    "B8 has bit seven. Skip the control test and bind the forward use.",
                )
            else:
                if rows[i + 7][0] != 0x314C:
                    raise ValueError(f"{name} missing control test")
                if not flags & 64:
                    if rows[i + 7][1] != 0x3134 or (
                        top in bound and bound[top] != record
                    ):
                        raise ValueError(f"{name} duplicate heading")
                    mark(
                        i + 7,
                        "Test the external bit",
                        f"Bit six of ${flags:02X} is clear. The name already has a body. Take $3134.",
                    )
                    ordered_stops(name, rows, mark, start=i + 8)(
                        0x214D,
                        "Reject the next definition",
                        "The opening parenthesis completes the spelling. Report $2A as 0052 before accepting any new formals.",
                        acc=42,
                    )
                    rejected = True
                    continue
                mark(
                    i + 7,
                    "Test the external bit",
                    f"Bit six of ${flags:02X} is set. Advance four by two before binding this heading.",
                )
            k = next(j for j in range(i, len(rows)) if rows[j][0] == 0x315D)
            new = word(rows, 114, k)
            if new != word(rows, top + 1, k) or rows[k][-1] != (flags & 63):
                raise ValueError(f"{name} wrong control or link")
            link = last_write(rows, top + 2, k)
            mark(
                link,
                "Point to the new heading",
                f"The name record at ${top:04X} now points to ${new:04X}.",
            )
            mark(
                k,
                "Keep the type and arity",
                f"Mask ${flags:02X} with $3F. The new control ${flags & 63:02X} has bit six clear.",
            )
            bound[top] = new
        if row[0] == 0x2ACB and name.startswith(("unit-pair", "unit-use")):
            address = word(rows, 114, i)
            tag = prior_byte(rows, address, i)
            cls = tag & 15
            if (
                cls not in (2, 15)
                or cls != prior_byte(rows, 39, i)
                or row[1] != (0x2AEE if cls == 2 else 0x2ACD)
            ):
                raise ValueError(f"{name} literal class")
            k = last_write(rows, address, i)
            mark(
                k,
                "Classify the formal",
                f"Write ${tag:02X} at ${address:04X}. "
                + (
                    "The expression uses X as a scalar."
                    if cls == 2
                    else "Passing X alone leaves the class unspecified."
                ),
            )
            mark(
                i,
                "Test the formal against a literal",
                f"The class digit is ${cls:X}. "
                + (
                    "Continue through $2AEE."
                    if cls == 2
                    else "Take $2ACD and report 0073 for X."
                ),
            )
    if rejected != TRAINER[name].get("partial", False):
        raise ValueError(f"{name} changed acceptance of the next heading")
