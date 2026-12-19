"""Guide the trainer from identifier lookup to the caller's next read."""

from .reading_stops import ordered_stops

CALLS = {
    "Names in array bounds",
    "Built-in procedures",
    "Procedures without arguments",
    "Returns at END",
    "Chained assignments",
    "Continue after an error",
    "Returning an INTEGER",
}


def guide_calls(name, rows, mark):
    stop = ordered_stops(name, rows, mark)
    family = name.split("-", 1)[0]
    if family == "bound":
        bounds(name, stop)
    elif family == "call":
        intrinsic(name, stop)
    elif family == "chain":
        assignment(name, rows, stop)
    elif family == "nullary":
        value(name, rows, stop)
    elif family in {"explicit", "implicit"}:
        returns(name, rows, stop)
    elif family == "return":
        function_result(name, stop)
    elif family == "resume":
        continue_after_error(name, rows, stop)
    else:
        raise ValueError(f"No reading guide for {name}")


def reject(rows, pc, name, target=None):
    if any(row[0] == pc and (target is None or row[1] == target) for row in rows):
        raise ValueError(f"Unexpected transfer at ${pc:04X} in {name}")


def builtin_entry(stop, sign):
    if sign:
        index, tag, base, control = 13, 4, 0x2D, 13
    else:
        index, tag, base, control = 12, 0x13, 0x2A, 0x1C
    symbol = "SIGN" if sign else "ABS"
    stop(
        0x2B90,
        "Spelling length",
        f"Index {index} selects {symbol}. The low digit is the length and bit four gives the result type.",
        slot=(0x2B37 + index, tag),
    )
    stop(
        0x2BA0,
        "Match the first letter",
        f"Earlier lengths add up to ${base:02X}. Compare {symbol[0]} with the spelling at pointer ten.",
        slot=(0x2B00 + base, ord(symbol[0])),
    )
    stop(
        0x2BBF,
        "Function code",
        f"Add the type bit to {index}. The control byte for {symbol} is ${control:02X}.",
        write=(0x44, control),
    )
    stop(
        0x2BC2,
        "Built-in class",
        "One distinguishes the directory entry from a scalar in class two.",
        write=(81, 1),
    )


def bounds(name, stop):
    local = {
        "bound-same": 2,
        "bound-real": 2,
        "bound-lower": 2,
        "bound-shadow": 2,
        "bound-local": 2,
        "bound-self": 3,
        "bound-row": 3,
        "bound-procedure": 4,
    }
    count = 2 if name in {"bound-row", "bound-extern"} else 1
    for _ in range(count):
        stop(
            0x2DF8,
            "Start the bound",
            "Append the $60 marker from the declaration grammar at $17E1.",
            acc=0x60,
            dest=0x2251,
        )
    stop(
        0x2B50,
        "Cross the marker",
        "Keep bit five in BD. Bit six allows the backward scan to continue.",
        write=(45, 32),
    )
    if name in local:
        cls = local[name]
        stop(
            0x3112,
            "Local declaration",
            "BD still holds $20. The subtraction from zero borrows.",
            dest=0x3114,
            acc=0xE0,
        )
        stop(
            0x3117,
            "Class check",
            f"Class {cls} XOR 1 gives {cls ^ 1}. A local declaration cannot supply this bound.",
            dest=0x312F,
            acc=cls ^ 1,
        )
        stop(
            0x3136,
            "Scope error",
            "The ladder supplies $2F, displayed as octal 0057. The final contact completes the name.",
            dest=0x2148,
            acc=0x2F,
        )
        return
    stop(
        0x2B50,
        "End local search",
        "A second boundary clears BD before the spelling matches. The translator can look outside this block.",
        write=(45, 0),
    )
    if name == "bound-undeclared":
        stop(
            0x2B87,
            "Check built-ins",
            "No matching declaration. Begin with the first function length.",
            write=(35, 0),
        )
        stop(
            0x2B8B,
            "Exhaust the directory",
            "Index fifteen plus one carries out of the low digit. There is no sixteenth spelling.",
            dest=0x2BC4,
            acc=16,
        )
        stop(
            0x303A,
            "Name error",
            "No built-in matched M. With B6 zero the error is 0050.",
            dest=0x304A,
        )
        return
    if name in {
        "bound-builtin",
        "bound-comma",
        "bound-sign",
        "bound-double",
        "bound-abs",
    }:
        builtin_entry(stop, name == "bound-sign")
    if name in {"bound-builtin", "bound-comma", "bound-sign"}:
        stop(
            0x2DF8,
            "Another array",
            "Start a new bound after the first spelling has entered the name table.",
            acc=0x60,
        )
        stop(0x2B50, "New marker", "Find the same $60 boundary again.", write=(45, 32))
        stop(
            0x3112,
            "Local declaration",
            "The previous spelling is already in this block. Test the class.",
            dest=0x3114,
            acc=0xE0,
        )
        stop(
            0x3117,
            "Class check",
            "Class one XOR one is zero. This name can be reused across the new bound.",
            acc=0,
            dest=0x3119,
        )
        stop(
            0x3119,
            "Reuse the entry",
            "Restore the workspace and append the reference.",
            dispatch=(0x311B, 0x72),
        )
    elif name == "bound-double":
        stop(
            0x3112,
            "Same bound",
            "The second ABS precedes any new marker in the backward scan. BD is zero.",
            dest=0x3119,
            acc=0,
        )
    elif name == "bound-result":
        stop(
            0x3516,
            "Call the parameter",
            "The bound uses T(2). One argument is required for the supplied ABS.",
            dest=0x3518,
            acc=0,
        )
    if name in {"bound-double", "bound-builtin", "bound-comma", "bound-sign"}:
        stop(
            0x3640,
            "First occurrence",
            "An in-line built-in goes straight to the push.",
            dispatch=(0x3642, 0x1A),
        )
        stop(
            0x3504,
            "Second occurrence",
            "The later reference uses class one and the shared argument check.",
            dispatch=(0x3507, 0x0F),
        )
        stop(
            0x3510,
            "Direct call",
            "BA is zero. No formal count is compared.",
            acc=0,
            dest=0x351A,
        )
    if name != "bound-double":
        element = stop(
            0x3E55,
            "Write seven",
            "A valid bound lets the store reach the chosen element.",
            acc=0x70,
        )
        stop(
            0x3E9A,
            "Read the element",
            "Read its leading digit pair for the later assignment.",
            read=(element[-4], 0x70),
        )
        stop(
            0x3E55,
            "Copy to A",
            "The result retains the same leading digit pair.",
            acc=0x70,
        )


def intrinsic(name, stop):
    function = "SIGN" if "sign" in name else "ABS"
    direct = name.endswith("-direct")
    argc = {"call-abs-empty": 0, "call-abs-two": 2}.get(name, 1)
    builtin_entry(stop, function == "SIGN")
    if not direct:
        stop(
            0x322E,
            "First formal",
            "Save the class-four procedure tag before following its link.",
            write=(81, 4),
        )
        stop(
            0x3234,
            "Save the count",
            f"The low digit of the formal control byte says {argc}. The actual control byte will replace $44.",
            write=(78, argc),
        )
        stop(
            0x3238,
            "Remember the link",
            "A second formal cannot overwrite this count.",
            write=(42, 1),
        )
    if direct:
        stop(
            0x360D,
            "First occurrence",
            "Use the in-line class-one record through $363C.",
            dispatch=(0x3610, 0x3C),
        )
        stop(
            0x3640,
            "Direct call",
            "Go straight to the push without testing a formal count.",
            dispatch=(0x3642, 0x1A),
        )
    else:
        stop(
            0x3504,
            "Call a built-in",
            f"The record for {function} has class one. This slot also handles a second direct occurrence.",
            dispatch=(0x3507, 15),
        )
        stop(
            0x3510,
            "Check the formal",
            "Subtract one from zero. The borrow takes the count path.",
            acc=255,
            dest=0x3512,
        )
        stop(
            0x3516,
            "One argument required",
            f"{argc} XOR 1 gives {argc ^ 1}. Only zero continues to the trace check.",
            acc=argc ^ 1,
            dest=0x3518 if argc == 1 else 0x3552,
        )
        if argc != 1:
            stop(
                0x3555,
                "Report 0063",
                "Both missing and excess arguments name T in the diagnostic.",
                acc=0x33,
                dest=0x2148,
            )
            stop(
                0x3557,
                "Restart RUN",
                "Leave the current call without producing a numeric result.",
                dispatch=(0x3559, 0xD9),
            )
            return
        stop(
            0x36F1,
            "Trace disabled",
            "Only mode one prints the name. Return directly in these runs.",
            dest=0x36F7,
        )
    stop(
        0x351C,
        "Stack the flag",
        "Save the byte at $3A before retreating pointer four by two.",
        dest=0x20BC,
    )
    pair = (
        0x10
        if function == "SIGN"
        else 0x25
        if name in {"call-abs-int", "call-abs-real"}
        else 0x20
        if name == "call-abs-forward"
        else 0x30
    )
    stop(
        0x3E55,
        "Result pair",
        f"The leading digit pair is ${pair:02X}. Check the sign in the separate header.",
        acc=pair,
    )
    stop(
        0x3E83,
        "Sign and scale",
        "SIGN of a negative number has bit seven set. The positive ABS results have a zero header.",
        acc=128 if function == "SIGN" else 0,
    )


# Addresses come from the declarations in each program. The assertions
# below check individual memory writes as well as dispatch decisions.
ASSIGNMENTS = {
    # Rightmost destination first, then the leading pair and header.
    "chain-two": ((0xD9, 0xD5), 0x20, 0),
    "chain-plain": ((0xDC, 0xD8), 0x20, 0),
    "chain-show": ((0xE2, 0xDE), 0x20, 0),
    "chain-three": ((0xF2, 0xEE, 0xEA), 0x20, 0),
    "chain-old": ((0xF0, 0xEC), 0x30, 0),
    "chain-array": ((0x10E, 0xFE), 0x30, 0),
    "chain-half": ((0xE7, 0xE3), 0x25, 0),
    "chain-reverse": ((0xE3, 0xE7), 0x25, 0),
    "chain-double": ((0xE8, 0xE1), 0x33, 0x7F),
    "chain-index": ((0x124, 0x118), 0x20, 0),
    "chain-next": ((0x118, 0x124), 0x20, 0),
    "chain-all": ((0xF1, 0xED), 0x25, 0),
    "chain-low": ((0xF3, 0xEF), 0x10, 6),
    "chain-part": ((0xE2, 0xE6), 0x10, 6),
    "chain-part2": ((0xE6, 0xE2), 0x10, 6),
    "chain-spin": ((0xF1, 0xED), 0, 0x40),
}


def assignment(name, rows, stop):
    if name == "chain-plain":
        reject(rows, 0x3BFD, name)
        stop(
            0x394D,
            "Assignment priority",
            "The single assignment reads priority two. There is no second assignment before the value.",
            slot=(0x393D, 2),
        )
    else:
        for _ in range(2 if name == "chain-three" else 1):
            stop(
                0x3BF2,
                "Another destination",
                "The stacked operator is assignment and the next priority is two. Neither destination is written here.",
                dest=0x3BFD,
                acc=0,
            )
            stop(
                0x3BFD,
                "Defer the store",
                "Slot $3BFF leads to the same entry as a lower stack priority.",
                dispatch=(0x3BFF, 0x5B),
            )
            stop(
                0x395B,
                "Undo the pop",
                "The earlier assignment byte is still in RAM. Retreat pointer zero to put it back.",
                dest=0x2064,
            )
            stop(
                0x397A,
                "Accept the new assignment",
                "Selector thirteen follows the tagged assignment to $3888.",
                dispatch=(0x3989, 0x88),
            )
    if name == "chain-bool":
        for who, address in [("C", 0xFD), ("B", 0xFC)]:
            stop(
                0x3F7E,
                "Boolean destination",
                "Control bit five selects a one-byte write.",
                dest=0x3F80,
            )
            stop(
                0x223F,
                f"Write {who}",
                f"Store true at ${address:04X}.",
                write=(address, 1),
            )
        stop(0x3E55, "Both are true", "The AND selects one for A.", write=(0xF8, 0x10))
        return
    addresses, pair, header = ASSIGNMENTS[name]
    for index, address in enumerate(addresses):
        stop(
            0x3BF2,
            "Commit the store",
            "The next priority is no longer two. Recover the address and control byte.",
            dest=0x3BF4,
        )
        if (
            name in {"chain-low", "chain-all", "chain-spin"}
            or name in {"chain-half", "chain-part2"}
            and index == 0
            or name in {"chain-reverse", "chain-part"}
            and index == 1
        ):
            skip = index == 1 and name in {"chain-low", "chain-all", "chain-spin"}
            stop(
                0x3F99,
                "Check pending conversion",
                "The first INTEGER cleared $3D. Skip a second conversion."
                if skip
                else "The pending conversion will clear $3D before entering П10.",
                dest=0x3FA9 if skip else 0x3F9B,
                acc=0 if skip else 16,
            )
            if header == 6 and not skip:
                stop(
                    0x08EC,
                    "Report before writing",
                    "Octal 0104 returns to the store. Wait for input after the pending stores finish.",
                    dest=0x214D,
                    acc=0x44,
                )
        label = f"Write ${address:04X}"
        text = f"Write ${pair:02X} as the leading pair."
        if name in {"chain-index", "chain-next"}:
            text += (
                " This is X[1], selected while I was one. X[2] retains eight."
                if address == 0x124
                else " I changes from one to two."
            )
        stop(0x3E55, label, text, write=(address, pair))
        stop(
            0x3E83,
            "Sign and scale",
            f"The header is ${header:02X}. The typed store is now complete.",
            write=(address + (6 if name == "chain-double" else 3), header),
        )
    if name in {"chain-index", "chain-next"}:
        stop(
            0x3E9A, "Read X[1]", "The saved address now yields two.", read=(0x124, 0x20)
        )
        stop(
            0x3E9A,
            "Read X[2]",
            "The following record still contains eight.",
            read=(0x128, 0x80),
        )
        stop(0x3E83, "Sum", "A receives ten with scale one.", write=(0x117, 1))


def returns(name, rows, stop):
    main = name == "implicit-main"
    algol = name == "implicit-algol"
    explicit = name.startswith("explicit-")
    sub = name.endswith("-sub")
    if explicit or main or algol:
        reject(rows, 0x3872, name)
    for _ in range(2 if name == "implicit-twice" else 1):
        if not (main or algol):
            stop(
                0x39A4,
                "Enter the body",
                "The function and subroutine slots share $3A5B. The selector on the stack distinguishes them on return.",
                dispatch=(0x39AB if sub else 0x39AA, 0x5B),
            )
            stop(
                0x3A29,
                "Entry marker",
                "Pass $3C to the trace routine before executing the body.",
                acc=60,
            )
        if explicit:
            stop(
                0x38E2,
                "Explicit RETURN",
                "Follow the RETURN path before the final END can be fetched.",
            )
        else:
            stop(
                0x3852,
                "Recognize END",
                "A4 supplies four. Setting bits four and five gives the precedence index $34.",
                write=(71, 0x34),
            )
            stop(
                0x394D,
                "Priority zero",
                "END can remove even a zero-priority stack marker.",
                slot=(0x3934, 0),
            )
        marker = 0x20 if main else 0x21 if algol else 0x28
        stop(
            0x3957,
            "Stack marker",
            f"Marker ${marker:02X} also has priority zero.",
            slot=(0x3900 + marker, 0),
        )
        if main:
            stop(
                0x39D1,
                "End the program",
                "Selector zero dispatches to $3D00 and then STOP. No call frame is needed.",
                dispatch=(0x39D3, 0),
            )
            break
        if algol:
            stop(
                0x39D1,
                "Recover the workspace",
                "Selector one pops a pair before resuming the pending action.",
                dispatch=(0x39D4, 3),
            )
            stop(
                0x3870,
                "ALGOL block",
                "A zero language byte takes the direct path.",
                acc=0,
                dest=0x380B,
            )
            break
        stop(
            0x39D1,
            "Remove the marker",
            "Selector eight reaches $3D07 without a pair pop.",
            dispatch=(0x39DB, 7),
        )
        if explicit:
            stop(
                0x395F,
                "RETURN continuation",
                "The pending action was five. The dispatch at $3999 selects the common return.",
                dispatch=(0x3966, 0x99),
            )
        else:
            stop(
                0x3870,
                "FORTRAN END",
                "The language byte is $80. The comparison with zero fails.",
                acc=128,
                dest=0x3872,
            )
            stop(
                0x3872,
                "Implicit RETURN",
                "Read $98 from $3874. The next comparison uses priority one.",
                dispatch=(0x3874, 0x98),
            )
        stop(
            0x3599,
            "Common priority",
            "RETURN and END in a subprogram both supply priority one.",
            write=(67, 1),
        )
        stop(
            0x3944,
            "Execution continuation",
            "The previous store cleared ACC. Add two to schedule the next execution action.",
            write=(77, 2),
        )
        stop(
            0x39A4,
            "Restore the caller",
            "Stacked selector zero enters the seven-byte return at $3A00.",
            dispatch=(0x39A6, 0),
        )
        stop(
            0x3A1F,
            "Result required",
            "Selector five skips the result read. The subroutine has already stored through its argument."
            if sub
            else "Selector four reloads the function value through pointer seven.",
            acc=1 if sub else 0,
            dest=0x3A23 if sub else 0x3A21,
        )
        stop(
            0x3A29,
            "Return marker",
            "Pass $3E to the trace routine and continue at the saved cursor.",
            acc=62,
        )
    stop(
        0x35AA,
        "Program stop",
        "Token $0F selects octal 0017 on the CRT.",
        acc=15,
        dest=0x0D89,
    )


def body(stop, label, address):
    stop(
        0x3A63,
        "Select the body",
        f"The scanner found the entry for {label}. Copy pointer four to pointer two.",
        dest=0x20B7,
    )
    stop(
        0x20AB,
        f"Enter {label}",
        f"The cursor receives the low byte of ${address:04X}.",
        write=(0x6B, address),
    )


def value(name, rows, stop):
    case = name.removeprefix("nullary-")
    controls = {
        "direct": (0xEA, 0xE6),
        "declared": (0x110, 0x10C),
        "group": (0x113, 0x10F),
        "expr": (0x113, 0x10F),
        "constant": (None, 0x10D),
    }
    if case in controls:
        reject(rows, 0x3BDC, name)
        src, dest = controls[case]
        if case == "declared":
            body(stop, "P", 0xE7)
            stop(
                0x3234,
                "Procedure parameter",
                "The formal is a procedure with no arguments. Save the zero count and follow the link.",
                write=(78, 0),
            )
        if src:
            body(stop, "F", 0xC3)
            stop(
                0x3533,
                "Function assignment",
                "The assignment delimiter suppresses a recursive call to F.",
                acc=0,
                dest=0x3529,
            )
            stop(
                0x3E55,
                "Write the result",
                f"F stores three at ${src:04X}.",
                write=(src, 0x30),
            )
            stop(
                0x3A21,
                "Load the result",
                "Selector four requests the value on return.",
                dest=0x32BD,
            )
            stop(
                0x3E9A,
                "Read three",
                "The read uses the same address as the store.",
                read=(src, 0x30),
            )
        if case in {"group", "expr", "constant"}:
            stop(
                0x3BC5,
                "Evaluated argument",
                "The name flag is clear. No extra call is made for this value.",
                dest=0x3BCF,
            )
            body(stop, "P", 0xE9)
        stop(
            0x3E55,
            "Write A",
            f"The leading digit pair at ${dest:04X} is $30.",
            write=(dest, 0x30),
        )
        return
    boolean = case == "boolean"
    prior = case in {"prior", "state", "stub"}
    unused = case in {"unused", "stub"}
    dest = (
        0x11D
        if boolean
        else 0x11A
        if case == "state"
        else 0x114
        if prior or case == "preset"
        else 0x10E
    )
    src = dest + 4
    stop(
        0x2AEC,
        "No arguments",
        "Subtracting one from zero borrows. Compare type bits without requiring the same class.",
        acc=255,
        dest=0x2AEE,
    )
    if prior:
        body(stop, "F", 0xC3)
        stop(
            0x3E55,
            "Earlier result",
            f"An ordinary call leaves three at ${src:04X}.",
            write=(src, 48),
        )
    stop(
        0x3BCB,
        "Named function",
        "Class four selects call setup instead of an immediate read of the value.",
        dest=0x3BDC,
        acc=0,
    )
    stop(
        0x3BDF,
        "Set evaluation",
        "The stack has moved back one byte. Store one in $33, clearing ACC.",
        write=(51, 1),
    )
    stop(
        0x3BE1,
        "Clear the name flag",
        "The following store writes zero to $3A.",
        write=(58, 0),
    )
    stop(
        0x3BE3,
        "Use the saved formal",
        "Pointer four still addresses T. Slot $3BE5 enters the ordinary call setup.",
        dispatch=(0x3BE5, 0x3A),
    )
    body(stop, "P", 0xE8 if boolean else 0xE9)
    if not unused:
        stop(
            0x2133 if boolean else 0x3E9A,
            "Unbound T",
            "Pointer seven selects the program header at $00A9. The first byte is one.",
            read=(0xA9, 1),
        )
        if not boolean:
            stop(
                0x3E9A,
                "Address low byte",
                f"The second byte is the low byte of A’s address, ${dest & 255:02X}.",
                read=(0xAA, dest & 255),
            )
            stop(
                0x3E9A,
                "Program marker",
                "The third byte is $A2. Its high digit lies outside the decimal alphabet.",
                read=(0xAB, 0xA2),
            )
            stop(
                0x3EAD,
                "Program header",
                "Read $E1 as the sign and scale.",
                read=(0xAC, 0xE1),
            )
    first = 0x70 if unused else 0x10 if boolean else 1
    stop(
        0x3E55,
        "Write A",
        f"P writes the leading pair ${first:02X} at ${dest:04X} before testing the result of F.",
        write=(dest, first),
    )
    stop(
        0x3A21,
        "Function return",
        "The saved selector is still four. Read the result of F even though this call executed P.",
        dest=0x32BD,
    )
    stop(
        0x2133 if boolean else 0x3E9A,
        "Result slot",
        f"The earlier call left three at ${src:04X}."
        if prior
        else f"The byte at ${src:04X} is still $FF.",
        read=(src, 0x30 if prior else 255),
    )
    if prior:
        stop(
            0x3E9A,
            "Display A",
            "The display reads the value already written in P.",
            read=(dest, first),
        )
    else:
        stop(
            0x32DC,
            "Unset result",
            "Pass minus three to the diagnostic routine. Adding $45 gives octal 0102.",
            acc=253,
            dest=0x34C6,
        )


def display(stop):
    stop(
        0x0F4C, "Press DISPLAY", "The keyboard map puts code $0F in BF.", write=(47, 15)
    )
    stop(
        0x100C,
        "Enable output",
        "Subtract twelve. Slot three selects console mode three.",
        dispatch=(0x1011, 0xE2),
    )
    stop(
        0x15F2,
        "Resume execution",
        "State two selects $15FD. No return to $2296 is needed.",
        dispatch=(0x15F6, 0xFD),
    )
    stop(
        0x15FD,
        "Use the current cursor",
        "Fetch the next execution byte through pointer two.",
        dispatch=(0x15FF, 10),
    )


# The stored pair, the next scalar read and the destination of the copy.
READBACK = {
    "resume-single": (0xDD, 0xE1, 3, 6),
    "resume-fortran-limit": (0xEE, 0xE7, 3, 6),
    "resume-count-limit": (0xDE, 0xE5, 6, 3),
    "resume-count-repeat": (0xDE, 0xE5, 6, 0x13),
    "resume-debug": (0xDD, 0xE1, 3, 6),
    "resume-chain-part2": (0xE6, 0xE2, 3, 6),
    "resume-chain-low": (0xF3, 0xE9, 3, 6),
    "resume-restart": (0xDD, 0xE1, 3, 6),
    "resume-precision": (0xDD, 0xE4, 3, 6),
}


def continue_after_error(name, rows, stop):
    reject(rows, 0x2296, name)
    if name.startswith("resume-nullary"):
        value(name.removeprefix("resume-"), rows, stop)
        display(stop)
        address, byte = {
            "resume-nullary-number": (0x10E, 1),
            "resume-nullary-boolean": (0x11D, 0x10),
            "resume-nullary-unused": (0x10E, 0x70),
        }[name]
        stop(
            0x3E9A,
            "Display A",
            "The diagnostic cleared the working result. The earlier store in P survives.",
            read=(address, byte),
        )
    elif name == "resume-repeat-common":
        stop(
            0x3E83,
            "Overwrite the bound",
            "The second copy starts at $00F8. Its last byte changes the lower bound.",
            write=(0xFB, 0),
        )
        stop(
            0x3A89,
            "Subscript error",
            "The computed difference is positive. Report 0105 and clear the working value.",
            dest=0x34C6,
        )
        display(stop)
        stop(
            0x3E9A,
            "Read the base",
            "The read selects $00F4, the first copy of three.",
            read=(0xF4, 0x30),
        )
        stop(
            0x3E55,
            "Store A",
            "In this program A shares the base address.",
            write=(0xF4, 0x30),
        )
    else:
        src, dst, pairs, header = READBACK[name]
        if pairs == 6:
            stop(
                0x0928,
                "Count fault",
                "The low digit borrows on the final decrement.",
                dispatch=(0x92A, 0xE6),
            )
        else:
            stop(
                0x08E4,
                "Range fault",
                "With six digits the low nibble of five minus six borrows.",
                dest=0x08E6,
            )
        stop(
            0x08EC,
            "Report 0104",
            "The diagnostic crosses to П9. It clears console mode before returning.",
            dest=0x214D,
            acc=68,
        )
        stop(
            0x08EE,
            "Return to the store",
            "Continue in the assignment routine. No key is required yet.",
        )
        stop(
            0x3E83,
            "Finish the record",
            f"Write ${header:02X} at ${src + pairs:04X}.",
            write=(src + pairs, header),
        )
        if name.startswith("resume-chain-"):
            stop(
                0x3E83,
                "Second destination",
                "The earlier assignment also completes before the wait.",
                write=(0xF2 if name == "resume-chain-low" else 0xE5, 6),
            )
        stop(
            0x0F16,
            "Wait for a key",
            "With console mode zero the next poll loops.",
            acc=255,
            dest=0x0F10,
        )
        if name == "resume-debug":
            stop(
                0x0F4C,
                "Select DEBUG",
                "Code seven turns on the statement listing.",
                write=(47, 7),
            )
        if name in {"resume-restart", "resume-precision"}:
            double = name == "resume-precision"
            stop(
                0x0F4C,
                "New run",
                "Select twelve digits." if double else "Select six digits again.",
                write=(47, 4 if double else 3),
            )
            stop(
                0x28E5 if double else 0x28DF,
                "Set precision",
                "The program will start again at $00A8.",
                write=(91, 12 if double else 6),
            )
            stop(
                0x28E7,
                "Restart the cursor",
                "Initialize pointers two and fifteen before execution.",
                dest=0x228A,
            )
            if not double:
                stop(
                    0x08EC,
                    "Same error",
                    "The six-digit conversion fails again.",
                    dest=0x214D,
                    acc=68,
                )
                return
            pairs = 6
            stop(
                0x3E83,
                "New record",
                "The twelve-digit record has six pairs before its header.",
                write=(src + pairs, header),
            )
        else:
            display(stop)
        if name == "resume-chain-low":
            stop(
                0x3E9A,
                "Read I",
                "Fetch the left destination of I:=J:=1.0E6.",
                read=(0xEF, 16),
            )
            stop(0x3E9A, "Read J", "Fetch the right destination.", read=(0xF3, 16))
            stop(
                0x34C6,
                "Second diagnostic",
                "The sum check passes minus one to $34C6. This is a new 0104.",
                acc=255,
            )
            stop(
                0x3E83,
                "Cleared result",
                "A receives the zero marker after the second diagnostic.",
                write=(0xEE, 64),
            )
            return
        stop(
            0x3E9A,
            "Read the integer",
            f"The first pair at ${src:04X} is $10.",
            read=(src, 16),
        )
        stop(
            0x3EAD,
            "Recover the header",
            f"Read the same ${header:02X} from ${src + pairs:04X}.",
            read=(src + pairs, header),
        )
        stop(
            0x3E83,
            "Copy to A",
            f"Preserve the header in the record at ${dst:04X}.",
            write=(dst + pairs, header),
        )
        stop(
            0x3E9A,
            "Display A",
            "Follow the output statement back to the first pair of A.",
            read=(dst, 16),
        )
    stop(
        0x35AA,
        "Program stop",
        "The continuation reaches the normal STOP diagnostic.",
        acc=15,
        dest=0x0D89,
    )


# Function result, final A, digit pairs, exponent byte.
RESULTS = {
    "return-limit": (0x110, 0x108, 3, 6),
    "return-inferred": (0x108, 0x10F, 3, 6),
    "return-small": (0x117, 0x109, 6, 3),
    "return-high": (0x117, 0x109, 6, 19),
    "return-plus": (0x114, 0x10C, 3, 6),
    "return-left": (0x11B, 0x10D, 6, 3),
    "return-add": (0x11B, 0x10D, 6, 3),
    "return-caller": (0x139, 0x131, 3, 6),
    "return-whole": (0x122, 0x11A, 3, 6),
}


def function_result(name, stop):
    src, dest, pairs, header = RESULTS[name]
    fortran = name == "return-inferred"
    stop(
        0x3FA7 if fortran else 0x3FA3,
        "Result conversion",
        "I selects the FORTRAN INTEGER entry."
        if fortran
        else "P is an INTEGER procedure. Follow mode two into П10.",
        dest=0x879 if fortran else 0x878,
    )
    if pairs == 6:
        stop(
            0x928,
            "Count fault",
            "Borrow at $0925 selects the same diagnostic as the early range check.",
            dispatch=(0x92A, 0xE6),
        )
    else:
        stop(
            0x8E4,
            "Range fault",
            "With six digits the low digit of B2 exceeds five.",
            dest=0x8E6,
        )
    stop(
        0x8EC,
        "Report 0104",
        "The diagnostic returns instead of dropping the call frame.",
        dest=0x214D,
        acc=68,
    )
    stop(
        0x8EE,
        "Return to the store",
        "Resume at the conversion caller in П9.",
        dest=0x3FA9 if fortran else 0x3FA5,
    )
    stop(
        0x3E55,
        "Write the leading pair",
        f"The function writes $10 to ${src:04X}.",
        write=(src, 16),
    )
    stop(
        0x3E83,
        "Write the header",
        f"Complete the function result at ${src + pairs:04X}.",
        write=(src + pairs, header),
    )
    if fortran:
        display(stop)
        stop(
            0x38E2,
            "Explicit RETURN",
            "In this FORTRAN program the poll precedes the RETURN statement.",
        )
    stop(
        0x3A21,
        "Recover the result",
        "Selector four requests the value through pointer seven.",
        dest=0x32BD,
    )
    stop(
        0x3E9A,
        "Read the same pair",
        f"Read the leading $10 at ${src:04X}.",
        read=(src, 16),
    )
    stop(
        0x3EAD,
        "Read the same header",
        f"Recover ${header:02X} at ${src + pairs:04X}.",
        read=(src + pairs, header),
    )
    stop(
        0x3A29,
        "Resume the caller",
        "The function has returned. In ALGOL this happens before the second DISPLAY.",
        acc=62,
    )
    if not fortran:
        display(stop)
    if name == "return-caller":
        stop(
            0x3E83,
            "Store in Q",
            "P supplies the result of Q. Q has a separate slot.",
            write=(0x140, 6),
        )
        stop(
            0x3A21,
            "Return from Q",
            "Selector four requests Q’s value as well.",
            dest=0x32BD,
        )
        stop(0x3E9A, "Read Q", "The second return starts at $013D.", read=(0x13D, 16))
    if name == "return-whole":
        stop(
            0x3F99,
            "Check the caller’s INTEGER",
            "The earlier conversion cleared $3D. There is no second diagnostic.",
            acc=0,
            dest=0x3FA9,
        )
        stop(
            0x3E83,
            "Assign to I",
            "I receives a separate copy of the value.",
            write=(0x119, 6),
        )
        stop(
            0x3E9A,
            "Read I",
            "The statement A:=I reads the new value.",
            read=(0x116, 16),
        )
    stop(
        0x3E55,
        "Store A",
        f"Write the leading digit pair at ${dest:04X}.",
        write=(dest, 16),
    )
    if name in {"return-left", "return-add"}:
        stop(
            0x3E55,
            "Include the unit",
            "The second digit pair is $01. At scale three the value is 1001.",
            write=(dest + 1, 1),
        )
    stop(
        0x3E83,
        "Finish A",
        "The header still carries the original scale.",
        write=(dest + pairs, header),
    )
    stop(
        0x3E9A,
        "Display A",
        "The final read starts at the caller’s destination.",
        read=(dest, 16),
    )
    stop(
        0x35AA,
        "Program stop",
        "The continuation reaches the normal STOP diagnostic.",
        acc=15,
        dest=0x0D89,
    )
