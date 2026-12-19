"""Follow the addresses installed by translation into their later consumers."""

from typing import NamedTuple

from .reading_stops import ordered_stops
from .trainer_calls import body, display, reject

LINKS = {
    "Links in a procedure call",
    "Second DISPLAY in ALGOL",
    "COMMON initialization",
    "Conversion in a sum",
}


def guide_links(name, rows, mark):
    stop = ordered_stops(name, rows, mark)
    family, _, variant = name.partition("-")
    if family in {"formal", "inspect"}:
        formal(name, rows, stop, variant, family == "inspect")
    elif family in {"common", "dimension"}:
        shared(name, rows, mark)
    else:
        addition(name, rows, stop)


class Declaration(NamedTuple):
    scope: int
    formal: int
    body: int
    destination: int
    result: int


# The address to inspect is that of the formal read in the body. For
# P(4,F) this need not be the same formal that receives the bare name.
DECLARATIONS = {
    "shift": Declaration(0xA9, 0xE3, 0xF1, 0x11A, 0x11E),
    "second": Declaration(0xA9, 0xE1, 0xF3, 0x11B, 0x11F),
    "name": Declaration(0xA9, 0xE0, 0xF8, 0x11D, 0x121),
    "inner": Declaration(0xB8, 0xE2, 0xF0, 0x116, 0x11C),
    "after-store": Declaration(0xB7, 0xE8, 0xF6, 0x11C, 0x122),
    "outer": Declaration(0xC0, 0xEA, 0xF8, 0x11E, 0x128),
    "nested": Declaration(0xC6, 0xF0, 0xFE, 0x126, 0x132),
    "local": Declaration(0xB8, 0xEA, 0xF8, 0x11E, 0x128),
    "third": Declaration(0xA9, 0xE7, 0xFD, 0x128, 0x12C),
    "first": Declaration(0xA9, 0xDB, 0xF3, 0x11B, 0x11F),
    "reference": Declaration(0xA9, 0xE1, 0xF1, 0x11A, 0x11E),
    "body": Declaration(0xA9, 0xDB, 0xE9, 0x124, 0x128),
    "keep": Declaration(0xA9, 0xE3, 0xF1, 0x122, 0x126),
    "block": Declaration(0xA9, 0xDB, 0xE9, 0x112, 0x116),
    "final": Declaration(0xA9, 0xDB, 0xE9, 0x107, 0x10B),
    "next": Declaration(0xA9, 0xDB, 0xE9, 0x113, 0x117),
    "action": Declaration(0xB8, 0xE2, 0xF0, 0x11C, 0x122),
    "change": Declaration(0xB8, 0xE2, 0xF0, 0x122, 0x128),
}
DECLARATIONS["swap"] = DECLARATIONS["second"]
DECLARATIONS["separated"] = DECLARATIONS["inner"]


class Evaluated(NamedTuple):
    base: str
    f_body: int
    argument: int
    value: int


# Parentheses add one byte to the translated program for each call.
EVALUATED = {
    "group": Evaluated("second", 0xC3, 0x12D, 3),
    "first-group": Evaluated("first", 0xC3, 0x129, 4),
    "evaluate": Evaluated("inner", 0xCA, 0x126, 3),
    "nested-group": Evaluated("nested", 0xD8, 0x13C, 3),
    "eval-first": Evaluated("first", 0xC3, 0x129, 3),
    "eval-next": Evaluated("second", 0xC3, 0x12D, 4),
    "eval-both": Evaluated("second", 0xC3, 0x12F, 3),
    "block-group": Evaluated("block", 0xC3, 0x120, 3),
    "action-group": Evaluated("action", 0xCA, 0x12C, 3),
}


def declaration(stop, scope, formal):
    stop(
        0x223F,
        "Block marker",
        f"Write $8B at ${scope - 1:04X}. Pointer nine will advance to the first byte of the link.",
        write=(scope - 1, 0x8B),
    )
    stop(
        0x20AB,
        "Enclosing block",
        f"The copy at $2C0E sets pointer thirteen to ${scope:04X}.",
        write=(0x81, scope),
    )
    stop(
        0x223F,
        "Initial link",
        "This address initially points to itself. Block entry will install a workspace address here.",
        write=(scope + 1, scope),
    )
    stop(
        0x223F,
        "Untyped formal",
        f"Class fifteen gives tag $8F at ${formal:04X}.",
        write=(formal, 0x8F),
    )
    stop(
        0x223F,
        "Parameter control",
        "Two additions of $40 give $80 in the initial control byte.",
        write=(formal + 1, 0x80),
    )
    stop(
        0x300E,
        "Append a link",
        "The store cleared ACC. Offset zero leads to the scope writer at $2C14.",
        dispatch=(0x3010, 0x14),
    )
    stop(
        0x223F,
        "Link in the formal",
        f"The pair at ${formal + 2:04X} now names the block at ${scope:04X}. Its address came from pointer thirteen.",
        write=(formal + 3, scope),
    )
    stop(
        0x223F,
        "By value",
        "VALUE clears bit seven. The two bytes following the control still contain the original link.",
        write=(formal + 1, 0),
    )
    stop(
        0x223F,
        "Scalar class",
        "REAL changes the tag from $8F to $82 through the class writer.",
        write=(formal, 0x82),
    )
    stop(
        0x223F,
        "Real control",
        "The control becomes $10. The next two bytes are still the link to the block.",
        write=(formal + 1, 0x10),
    )


def binding(stop, formal, argument):
    stop(
        0x3C96,
        "Pop the binding",
        "Take the actual address into seven, then the formal address into five. Advance five past the tag and control.",
    )
    stop(
        0x3CA4,
        "Replace the link",
        f"Selector $75 writes pointer seven through five at ${formal + 2:04X}.",
        acc=0x75,
        dest=0x2817,
    )
    stop(
        0x223F,
        "Actual address",
        f"The address in the formal is now ${argument:04X}.",
        write=(formal + 3, argument & 255),
    )


def read_argument(stop, argument, value, title):
    stop(
        0x2811,
        "Follow the formal",
        f"$321C loads ${argument:04X} into pointer seven. The low byte comes last.",
        write=(0x75, argument & 255),
    )
    stop(
        0x3E9A,
        title,
        f"The packed reader takes its first pair, ${value:02X}, from ${argument:04X}.",
        read=(argument, value),
    )


def store_a(stop, address, value):
    stop(
        0x3E55,
        "Write A",
        f"The first digit pair at ${address:04X} becomes ${value:02X}.",
        write=(address, value),
    )


def formal(name, rows, stop, variant, resume):
    control = EVALUATED.get(variant)
    record = DECLARATIONS[control.base if control else variant]
    scope, parameter, entry, dest, result = record
    declaration(stop, scope, parameter)
    stop(
        0x28EC,
        "Start execution",
        "State two selects the translated program. The formal has a type but no actual value yet.",
        write=(0x31, 2),
    )
    if control:
        reject(rows, 0x3BDC, name)
        calls = 2 if variant == "eval-both" else 1
        shift = 3 if calls == 2 else 1
        for _ in range(calls):
            body(stop, "F", control.f_body)
            stop(
                0x3E55,
                "Result of F",
                "F writes three before the call of P.",
                write=(result + shift, 0x30),
            )
            stop(
                0x3A21,
                "Read F on return",
                "Class four requests the value just stored.",
                dest=0x32BD,
            )
        # Bindings come off the stack last argument first. For an earlier
        # formal the next stop must skip a different destination.
        if variant in {"eval-first", "first-group"}:
            binding(stop, 0xE1, 0x12D)
        binding(stop, parameter, control.argument)
        body(stop, "P", entry)
        read_argument(stop, control.argument, control.value << 4, "Read the actual")
        store_a(stop, dest + shift, control.value << 4)
        if variant == "action-group":
            for place in ("Inside the block", "After END"):
                stop(
                    0x3E9A,
                    place,
                    "Both output operations read the same three from A.",
                    read=(dest + shift, 0x30),
                )
        return
    stop(
        0x3BCB,
        "Named function",
        "The actual has class four. P still has a formal waiting for a value.",
        dest=0x3BDC,
    )
    stop(
        0x3BE3,
        "Use the saved formal",
        "The name flag has just been cleared. The dispatch selects the same call path as a direct call.",
        dispatch=(0x3BE5, 0x3A),
    )
    body(stop, "P", entry)
    if variant == "keep":
        stop(
            0x3E9A,
            "Read Z",
            "The body uses Z plus zero, without reading the pending formal.",
            read=(0x11E, 0x40),
        )
        store_a(stop, dest, 0x40)
    else:
        read_argument(stop, scope, 1, "Read the block header")
        if variant == "body":
            stop(
                0x3E55,
                "Local copy",
                "The first assignment writes the header into C.",
                write=(0x136, 1),
            )
        store_a(stop, dest, 1)
    unset_result(stop, result)
    if resume:
        after_unset(stop, variant, record)


def unset_result(stop, result):
    stop(
        0x3A21,
        "Return as F",
        "The restored class is four. The caller requests the result of F even though P ran.",
        dest=0x32BD,
    )
    stop(
        0x3E9A,
        "Result still unset",
        f"The initial $FF at ${result:04X} is intact.",
        read=(result, 0xFF),
    )
    stop(
        0x32DC,
        "Report 0102",
        "Subtract three from the diagnostic base $45. The error handler clears the group.",
        acc=253,
        dest=0x34C6,
    )


def after_unset(stop, variant, record):
    _, parameter, entry, dest, result = record
    first_only = variant in {"first", "second"}
    for lap in range(2 if variant in {"action", "change"} else 1):
        display(stop)
        actual = result + (13 if first_only else 9) + 15 * lap
        stop(
            0x3E55,
            "Keep the cleared group",
            f"After DISPLAY the leading zero goes to ${actual:04X}.",
            write=(actual, 0),
        )
        if variant in {"next", "change"}:
            store_a(stop, dest, 0x10 if variant == "next" else 0x70)
        reentry = variant in {
            "inner",
            "separated",
            "block",
            "after-store",
            "local",
            "nested",
        }
        if not reentry and variant != "final":
            pair = (
                0x70
                if variant == "change"
                else 0x10
                if variant == "next"
                else 0
                if lap
                else 1
            )
            stop(
                0x3E9A,
                "Output before binding",
                "The output statement reads A before END installs the pending address.",
                read=(dest, pair),
            )
        if first_only:
            binding(stop, 0xE1, result + 13)
            binding(stop, 0xDB, result + 9)
        else:
            binding(stop, parameter, actual)
        if reentry:
            body(stop, "P", entry)
            read_argument(stop, actual, 0, "Read the cleared value")
            store_a(stop, dest, 0)
            stop(
                0x3E9A,
                "Output after binding",
                "The second trip through P changed A to zero before the output statement.",
                read=(dest, 0),
            )
        elif variant in {"action", "change"}:
            body(stop, "the inner block", 0xB7)
            stop(
                0x3E55,
                "New result slot",
                "Entry reserves a fresh, unset result for F.",
                write=(result + 15 * (lap + 1), 0xFF),
            )
            body(stop, "P", entry)
            read_argument(stop, actual, 0, "Read the cleared value")
            store_a(stop, dest, 0)
            unset_result(stop, result + 15 * (lap + 1))
        elif variant == "final":
            stop(
                0x290E,
                "End of program",
                "The next byte is the final dollar sign. No second call follows.",
                acc=0x24,
            )


# Array base, first bound and header carried by the unassigned field.
# A separate unit lets the layout pass save its running end before it
# assigns the bound records. A second declaration changes the last tag.
SHARED_FIELDS = {
    "long": (0xF4, 0xFB, 0x80),
    "pad": (0x10C, 0x121, 0x21),
    "align": (0x10C, 0x121, 0x21),
    "split": (0x10D, 0x122, 0x21),
    "once": (0x10C, 0x121, 0x21),
    "scale": (0xF7, 0xFE, 0x80),
    "pad-scale": (0x10F, 0x124, 0x21),
    "align-scale": (0x10F, 0x124, 0x21),
    "sub-call": (0x122, 0x137, 0x80),
    "sub-extra": (0x124, 0x140, 0x80),
    "sub-five": (0x11C, 0x131, 0x80),
    "sub-align": (0x11C, 0x131, 0x80),
    "sub-three": (0x11C, 0x138, 0x80),
}


def shared(name, rows, mark):
    stop = ordered_stops(name, rows, mark)
    dimension = name == "dimension-long"
    first = name.endswith("-first")
    variant = name.split("-", 1)[1].removesuffix("-first").removesuffix("-long")
    base, lower, prior = (0x108, 0xFA, 0x80) if dimension else SHARED_FIELDS[variant]
    double = any(r[0] == 0x28E5 for r in rows)
    stride = 7 if double else 4
    single = variant == "once"
    split = variant == "split"
    header = 0x10 if variant.endswith("scale") else 0
    pair = 0x50 if variant in {"sub-five", "sub-align"} else 0x30
    second = 0x50 if split else pair
    if split:
        reject(rows, 0x3C73, name)
    else:
        if sum(r[0] == 0x3C73 for r in rows) != (1 if single else 2):
            raise ValueError(f"{name} repetition count changed")

    if not dimension:
        # Use the final tag, not the first tag with this byte value.
        index = next(i for i in range(len(rows) - 1, -1, -1) if rows[i][0] == 0x2E40)
        if rows[index][3] & 255 != prior:
            raise ValueError(f"{name} last declaration tag changed")
        stop = ordered_stops(name, rows, mark, start=index)
        stop(
            0x2E40,
            "Name tag",
            f"The declaration reader passes ${prior:02X} to B2. RUN will also use this register as a numeric header.",
            write=(0x22, prior),
        )
    stop(
        0x28E5 if double else 0x28DF,
        "Precision",
        f"Select {12 if double else 6} digits. An ordinary numeric copy advances {stride} bytes.",
        write=(0x5B, 12 if double else 6),
    )
    if not dimension:
        stop(
            0x3FC5,
            "Reserve shared storage",
            f"Start at ${base:04X} in pointer fourteen. Pointer nine holds the saved end ${lower:04X}.",
        )
        stop(
            0x3E55,
            "Unset X(1)",
            f"The first marker goes to ${base:04X}.",
            write=(base, 0xFF),
        )
        if not double:
            stop(
                0x3FD8,
                "Skip three bytes",
                "Selector $33 advances pointer three another three bytes. The next slot starts seven bytes after the first.",
            )
        if lower != base + 7:
            stop(
                0x3E55,
                "Unset X(2)",
                f"The leading $FF at ${base + 7:04X} is the only byte tested for an unset number.",
                write=(base + 7, 255),
            )
            stop(
                0x223F,
                "Placeholder header",
                f"The copy from B2 leaves ${prior:02X} at ${base + 6 + stride:04X}.",
                write=(base + 6 + stride, prior),
            )

    stop(
        0x3E55,
        "Lower bound",
        f"The bound starts as one at ${lower:04X}.",
        write=(lower, 0x10),
    )
    stop(
        0x3E55,
        "First initializer",
        f"Store the leading pair ${pair:02X} at ${base:04X}.",
        write=(base, pair),
    )
    if not single:
        if not split:
            stop(
                0x3C81,
                "Repeat the field",
                "A nonzero repetition count advances the array item without reading a new constant.",
                dest=0x3FC0,
            )
        stop(
            0x32EB,
            "Initializer stride",
            f"Use {'seven bytes including six pairs' if double else 'four bytes including three pairs'} for the next field.",
            dest=0x32ED if double else 0x32EE,
        )
        overlap = base + stride == lower
        stop(
            0x3E55,
            "Second initializer",
            f"Store ${second:02X} at ${base + stride:04X}. "
            + (
                "This replaces the lower bound."
                if overlap
                else "The lower bound is elsewhere."
            ),
            write=(base + stride, second),
        )
        stop(
            0x3E83,
            "Last header",
            f"Write ${header:02X} at ${base + 2 * stride - 1:04X}. "
            + (
                "This is also the first byte of X(2)."
                if stride == 4
                else "The copy filled all seven bytes."
            ),
            write=(base + 2 * stride - 1, header),
        )
    if variant == "sub-call":
        stop(
            0x3A63,
            "Run the other unit",
            "The main program calls P before reading X. P declares the same COMMON array.",
            dest=0x20B7,
        )
    stop(
        0x3A6F,
        "Check the index",
        "Restore the pointer to the bound records and subtract the lower bound.",
    )
    collision = lower == base + 7
    stop(
        0x3E9A,
        "Read the lower bound",
        f"The reader obtains ${second if collision else 16:02X} from ${lower:04X}.",
        read=(lower, second if collision else 16),
    )
    if collision:
        if header:
            stop(
                0x33F1,
                "Exponent too large",
                "The masked exponent is sixteen. Subtracting twelve leaves four with full carry, before the sign test.",
                dest=0x33F4,
                acc=4,
            )
            stop(
                0x34C8,
                "Report 0104",
                "The arithmetic check subtracts one from $45.",
                acc=0x44,
            )
        else:
            stop(
                0x34C4,
                "Negative difference",
                "The lower bound became three, greater than the requested subscript. Fall through on W1 set.",
                dest=0x34C6,
            )
            stop(
                0x34C8,
                "Report 0105",
                "Report the negative difference and clear the result.",
                acc=0x45,
            )
        return
    stop(
        0x3E9A,
        "Read the upper bound",
        f"The upper bound starts at ${lower + stride:04X}.",
        read=(lower + stride, 0x30 if variant == "sub-three" else 0x20),
    )
    address = base if first else base + 7
    expected = 0xFF if single else pair if first else second if double else header
    stop(
        0x3E9A,
        "Indexed read",
        f"X({1 if first else 2}) starts at ${address:04X}. The leading pair is ${expected:02X}.",
        read=(address, expected),
    )
    final = header if not single and (double or first) else prior
    stop(
        0x3EAD,
        "Header on readback",
        f"The reader finds ${final:02X} at ${address + stride - 1:04X}. "
        + (
            "This is the original placeholder header."
            if not first and (single or not double)
            else "The initializer wrote this header."
        ),
        read=(address + stride - 1, final),
    )
    if single:
        stop(
            0x32DC,
            "Unset element",
            "The $FF marker was never overwritten. Report 0102 and clear the value.",
            dest=0x34C6,
        )


# Address of A's header. D-RUN allocates seven bytes per field in the
# order A, optional I, R, optional S and the temporary result of P.
class Expression(NamedTuple):
    header: int
    terms: tuple[str, ...]
    integer: bool = True


EXPRESSIONS = {
    "recover-sum": Expression(0x117, ("P(R)", "P(R)"), False),
    "recover-sum-integer": Expression(0x125, ("P(R)", "P(R)")),
    "recover-right": Expression(0x127, ("P(R)", "P(S)"), False),
    "recover-left": Expression(0x127, ("P(S)", "P(R)"), False),
    "recover-assigned": Expression(0x135, ("P(R)", "P(S)")),
    "recover-both": Expression(0x135, ("P(S)", "P(S)")),
    "recover-difference": Expression(0x127, ("P(R)", "-P(S)"), False),
    "add-one": Expression(0x12F, ("P(R)", "1")),
    "add-real": Expression(0x132, ("P(R)", "1.0")),
    "add-before": Expression(0x12F, ("1", "P(R)")),
    "add-restore": Expression(0x132, ("1.0", "P(R)")),
    "add-safe": Expression(0x12F, ("P(S)", "1")),
    "add-safe-real": Expression(0x132, ("P(S)", "1.0")),
    "add-triple": Expression(0x13D, ("P(R)", "P(R)", "-P(R)")),
    "add-bridge": Expression(0x138, ("P(R)", "S", "P(S)")),
    "add-million": Expression(0x134, ("1.0E6", "P(S)")),
}


def convert(stop, destination, exponent):
    stop(
        0x3F99,
        f"Convert for {destination}",
        "The real bit is still set. W1 is clear after XOR with zero.",
        acc=16,
        dest=0x3F9B,
    )
    stop(
        0x3F9B,
        "Clear the real bit",
        "The branch cleared ACC. This store precedes the call into П10.",
        write=(61, 0),
    )
    # These are the counts for the three observed exponents only.
    count = {2: 0x60, 3: 0x5F, 6: 0x5C}[exponent]
    fault = count == 0x5F
    stop(
        0x926,
        "Test the last subtraction",
        f"Exponent {exponent} leaves ${count:02X}. "
        + (
            "The low digit borrowed. Take the diagnostic."
            if fault
            else "The low digit did not borrow. Return normally."
        ),
        acc=count,
        dest=0x928 if fault else 0x92B,
    )
    if fault:
        stop(
            0x8EC,
            "Report 0104",
            f"The store to {destination} is still pending.",
            dest=0x214D,
            acc=0x44,
        )
        stop(
            0x8EE,
            "Return to П9",
            "The hardware return address is $3FA5. Continue the assignment.",
            dest=0x3FA5,
        )
    return fault


def combine(stop, left, right):
    stop(
        0x21C5,
        "Restore the left operand’s flags",
        f"The stack supplies ${left:02X} to the control byte.",
        write=(0x44, left),
    )
    if right:
        stop(
            0x33DD,
            "Keep the right operand’s type",
            "The subtraction from $10 produces full carry. Leave the real bit set.",
            dest=0x33F3,
            acc=15,
        )
        return right
    stop(
        0x33DD,
        "Check the left operand",
        "The right operand is integer. Zero minus one has no full carry.",
        dest=0x33DF,
        acc=255,
    )
    stop(
        0x33E3,
        "Merge the types",
        "Keep bit four of the saved left operand."
        if left
        else "Both operands are integer. The result still needs an exponent check.",
        write=(0x3D, left),
    )
    if not left:
        stop(
            0x33F1,
            "In range as integer",
            "The result exponent is smaller than twelve. Return without a range fault.",
            dest=0x33F3,
        )
    return left


def addition(name, rows, stop):
    a, terms, integer = EXPRESSIONS[name]
    r = a + (14 if integer else 7)
    has_s = not name.startswith("recover-sum")
    result = r + (14 if has_s else 7)
    stop(0x3E83, "Store R", "The header of 1000.0 is three.", write=(r, 3))
    if has_s:
        stop(0x3E83, "Store S", "The header of 100.0 is two.", write=(r + 7, 2))
    total = left = faults = 0
    for index, signed in enumerate(terms):
        term = signed.removeprefix("-")
        right = 0
        if term.startswith("P("):
            arg = term[2]
            exponent = 3 if arg == "R" else 2
            value = 10**exponent
            stop(
                0x3A63, "Enter P", f"Follow the procedure link for {term}.", dest=0x20B7
            )
            stop(
                0x3EAD,
                f"Read {arg}",
                f"The actual has exponent {exponent}.",
                read=(r if arg == "R" else r + 7, exponent),
            )
            stop(
                0x2CFA,
                "Read the formal’s type",
                "T is REAL. Its control byte sets the real bit.",
                write=(61, 16),
            )
            fault = convert(stop, "P", exponent)
            stop(
                0x3E83,
                "Store the function result",
                f"The exponent reaches ${result:04X} before any keyboard wait.",
                write=(result, exponent),
            )
            stop(
                0x3A21,
                "Return from P",
                "The caller requests the stored result.",
                dest=0x32BD,
            )
            stop(
                0x3EAD,
                "Read back the result",
                "The exponent is unchanged.",
                read=(result, exponent),
            )
            stop(
                0x2CFA,
                "Recover the result type",
                "P returns an INTEGER. Clear the real bit.",
                write=(61, 0),
            )
            stop(
                0x3A29,
                "Resume the caller",
                "The caller continues with selector $3E.",
                acc=0x3E,
            )
            if fault:
                display(stop)
                faults += 1
        elif term == "S":
            value, right = 100, 16
            stop(
                0x3EAD,
                "Read S directly",
                "Use the same exponent as in P(S).",
                read=(r + 7, 2),
            )
            stop(
                0x2CFA,
                "Use S as REAL",
                "No call converts S. The result of this addition will be real.",
                write=(61, right),
            )
        else:
            value = 1000000 if term == "1.0E6" else 1
            right = 16 if "." in term else 0
            stop(
                0x129B if right else 0x37DE,
                "Literal type",
                f"The literal {term} sets the type byte to ${right:02X}.",
                write=(61, right),
            )
        total += -value if signed.startswith("-") else value
        left = combine(stop, left, right) if index else right
    exponent = len(str(total)) - 1
    if integer:
        if left:
            fault = convert(stop, "I", exponent)
        else:
            stop(
                0x3F99,
                "Skip conversion for I",
                "The sum has no real bit. Branch straight to the return.",
                dest=0x3FA9,
                acc=0,
            )
            fault = False
        stop(
            0x3E83,
            "Store I",
            "Write the integer destination before the next statement.",
            write=(a + 7, exponent),
        )
        if fault:
            display(stop)
            faults += 1
        stop(
            0x3EAD,
            "Read I",
            "The assignment to A reads this same header.",
            read=(a + 7, exponent),
        )
    if sum(row[0] == 0x8EC for row in rows) != faults:
        raise ValueError(f"{name} unexpected conversion diagnostic count")
    stop(
        0x3E83,
        "Store A",
        f"The value {total} has exponent {exponent}.",
        write=(a, exponent),
    )
    stop(0x3EAD, "Display A", "Output reads the same exponent.", read=(a, exponent))
