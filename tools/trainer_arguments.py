"""Chronological stops for parameter binding, diagnostics and numeric limits.

A stop selects a particular transfer, lookup or write. Searching forward
from the last stop keeps a later use of the same routine from being
confused with the translation pass or a previous assignment.
"""

GROUPS = {
    "Procedure arguments",
    "Names and jumps",
    "Argument errors",
    "FORTRAN program units",
    "Precision limits",
    "Powers and hyperbolic functions",
}


def guide_arguments(name, rows, mark, result):
    cursor = 0

    def stop(pc, title, note, *, dest=None, slot=None, write=None, acc=None):
        nonlocal cursor
        for i in range(cursor, len(rows)):
            r = rows[i]
            if r[0] != pc or dest is not None and r[1] != dest:
                continue
            if slot is not None and (r[2] not in (3, 4) or r[7] != slot):
                continue
            if write is not None and (r[-5] != 1 or (r[-4], r[-1]) != write):
                continue
            if acc is not None and r[3] & 255 != acc:
                continue
            mark(i, title, note)
            cursor = i + 1
            return
        raise ValueError(f"{name} missing {title} at {pc:04X} after step {cursor}")

    def diagnostic(code):
        stop(
            0x214D,
            "Print the diagnostic",
            f"Switch to П10 with ${code:02X} in ACC. The editor prints {code:04o} in octal.",
            acc=code,
        )

    def arithmetic(slot, code):
        stop(
            0x59,
            "Diagnostic table",
            f"Read ${code:02X} at ${slot:04X} before the bank switch.",
            slot=slot,
        )
        stop(
            0x5B,
            "Report the error",
            f"П9 receives ${code:02X}. The display shows {code:04o} in octal.",
            dest=0x214D,
            acc=code,
        )

    def accepted(kind, control):
        stop(
            0x2A7A,
            "Matching classes",
            f"B7 and the low nibble of $51 both give {kind}. Subtracting one from the difference borrows.",
            dest=0x2A7C,
        )
        stop(
            0x2A8C,
            "Matching Boolean flags",
            f"The cached flag and bit five of ${control:02X} agree. Their sum has bit five clear.",
            dest=0x2A91,
        )

    def rejected(actual, formal):
        stop(
            0x2A7A,
            "Class mismatch",
            f"Class {actual} in $51 differs from {formal} in B7. W1 selects the diagnostic before the Boolean test.",
            dest=0x2A7F,
        )
        diagnostic(0o60)

    arrays = {
        "pass-array": (0x1881, 0x91, "ARRAY T", "X[1] supplies 3."),
        "pass-integer-array": (0x1893, 0x81, "INTEGER ARRAY T", "Y[1] supplies 2."),
        "pass-boolean-array": (
            0x1893,
            0xA1,
            "BOOLEAN ARRAY T",
            "C[1] is TRUE. The IF expression supplies 1.",
        ),
    }
    procedures = {
        "pass-procedure": (0x1887, 5, 0x81, "PROCEDURE T"),
        "pass-function": (0x1897, 4, 0x91, "REAL PROCEDURE T"),
        "argument-none": (0x1887, 5, 0x80, "Q with no parameters"),
        "argument-missing": (0x1887, 5, 0x80, "Q with no parameters"),
    }
    if name in arrays:
        address, control, title, explanation = arrays[name]
        stop(
            0x183A,
            title,
            f"Read the ALGOL parameter grammar at ${address:04X}.",
            slot=address,
        )
        accepted(3, control)
        stop(
            0x3B96,
            "Recover the actual argument",
            "Pointer four is nonzero. Continue through the control test.",
            dest=0x3B98,
        )
        stop(0x3FAE, "Check the subscript count", explanation, dest=0x29F8)
    elif name in procedures:
        address, kind, control, title = procedures[name]
        stop(
            0x183A,
            title,
            f"Read the procedure grammar at ${address:04X}.",
            slot=address,
        )
        accepted(kind, control)
        stop(
            0x3FAE,
            "Call through T",
            "Compare the number of selectors with the count in the low nibble of the control byte.",
            dest=0x29F8,
        )
        if name == "argument-missing":
            stop(
                0x3546,
                "One argument too many",
                "T(1) supplies one argument. Q declares none. The nonzero difference sets W1.",
                dest=0x3552,
            )
            diagnostic(0o63)
            stop(
                0x3557,
                "Return to RUN",
                "Slot $3559 selects $28D9 and resets the precision.",
                slot=0x3559,
                dest=0x28D9,
            )
        else:
            stop(
                0x3546,
                "Matching counts",
                "The difference is zero. Continue by saving the operand context.",
                dest=0x3548,
            )
            if name != "argument-none":
                stop(
                    0x2ACB,
                    "Scalar argument",
                    "Class two admits the literal 1 and proceeds to the Boolean test.",
                    dest=0x2AEE,
                )
    elif name in ("value-integer", "parameter-limit"):
        if any(r[0] == 0x3F9B for r in rows):
            raise ValueError(f"{name} unexpectedly converted an assignment")
        if name == "value-integer":
            stop(
                0x2AE1,
                "Named VALUE argument",
                "The flag at $3A is nonzero for R. Test the mode before comparing classes.",
                dest=0x2AE3,
            )
            stop(
                0x3BC5,
                "Recover R",
                "The same flag selects the named argument path during execution.",
                dest=0x3BC7,
            )
            stop(
                0x3BCB,
                "Load 2.5",
                "Class two reaches the typed load. No assignment conversion at $3F9B occurs in this program.",
                dest=0x3BCD,
            )
            result(cursor, 0x107, "35 00 00 00")
        else:
            stop(
                0x2AE1,
                "Literal argument",
                "With $3A clear, test the Boolean flags directly.",
                dest=0x2AEE,
            )
            stop(
                0x3BC5,
                "VALUE in D-RUN",
                "The literal 1000.0 skips the named load and the assignment conversion. Add one with twelve digits.",
                dest=0x3BCF,
            )
            result(cursor, 0xFB, "10 01 00 00 00 00 03")
    elif name == "integer-result":
        stop(
            0x3FA3,
            "Convert the function result",
            "Assignment to P selects the ALGOL entry in П10.",
            dest=0x878,
        )
        stop(
            0x950,
            "Mode two",
            "Interpret the shared byte as ORI $57. It supplies the count bias.",
        )
        stop(
            0x926,
            "Retain the fraction",
            "The low digit of $5C did not borrow. Store 2.5 in the result and then in A.",
            dest=0x92B,
            acc=0x5C,
        )
        end = result(cursor, 0x10E, "25 00 00 00")
        result(end + 1, 0x106, "25 00 00 00")
    elif name == "value-list":
        stop(
            0x183A,
            "Repeated VALUE names",
            "The grammar reads $1864 while parsing the procedure heading.",
            slot=0x1864,
        )
        for k, symbol in enumerate("TUV"):
            stop(
                0x1F95,
                f"Argument {symbol}",
                f"Compare {k} with the declared count of three. A low-digit borrow permits the next argument.",
                dest=0x1F9A,
                acc=253 + k,
            )
        for k, symbol in enumerate("TUV"):
            stop(
                0x3E55,
                f"Save {symbol}",
                f"Store the leading digit of {k + 2} in the argument record.",
                write=(0x11E + k * 4, (k + 2) * 16),
            )
        result(cursor, 0x115, "90 00 00 00")
    elif name in ("pass-label", "label-scalar"):
        stop(
            0x2F57,
            "Formal label",
            "B8 is nonzero and B9 is zero. Prepare the reference span.",
            dest=0x2F76,
        )
        stop(
            0x2F8A,
            "Open the span",
            "Call П10 to copy pointer ten to four. It calls back into П9 at $1F71.",
            dest=0x1F6E,
        )
        stop(
            0x1F75,
            "One marker",
            "The saved count at $43 gives A3 = 1.",
            write=(0x1B, 1),
        )
        stop(
            0x2F95,
            "Commit the reference",
            "After writing $A2, A3 reaches zero and pointer four has advanced by one.",
            dest=0x2F97,
        )
        if name == "label-scalar":
            rejected(2, 7)
        else:
            stop(
                0x3022,
                "Resolve L",
                "The saved pointer and class seven select a label.",
                write=(0x51, 7),
            )
            accepted(7, 0x80)
            stop(
                0x3565,
                "GO TO T",
                "BA is now nonzero. Recover the target via pointer six. Execution at L adds one, then M adds two.",
                dest=0x3567,
            )
    elif name in ("pass-switch", "switch-first", "switch-negative", "switch-zero"):
        if name == "pass-switch":
            stop(
                0x183A,
                "Formal switch",
                "Read the switch grammar through page $18.",
                slot=0x188B,
            )
            stop(
                0x2F57,
                "Switch record",
                "B9 is $40. Search the execution pairs without opening a label span.",
                dest=0x2F59,
            )
            accepted(6, 0x80)
        if name == "switch-negative":
            stop(
                0x3B44,
                "Negative index",
                "The sign test fails before the zero test.",
                dest=0x3B58,
            )
        else:
            stop(
                0x3B44,
                "Nonnegative index",
                "Test the zero representation next.",
                dest=0x3B46,
            )
            if name == "switch-zero":
                stop(
                    0x3B48,
                    "Zero index",
                    "The exponent code identifies zero. Switch indices start at one.",
                    dest=0x3B58,
                )
            else:
                stop(
                    0x3B56,
                    "First destination",
                    "One fits the two-entry switch. Restore the scan pointer to reach L.",
                    dest=0x3B62,
                )
                return
        stop(0x3B58, "Reject the subscript", "Select $43, displayed as 0103 beside S.")
        diagnostic(0o103)
    elif name == "input-multidecl":
        stop(
            0x1744,
            "Shared shape",
            "The ALGOL declaration of X and Y visits $17DE.",
            slot=0x17DE,
        )
        stop(
            0x2A37,
            "Scan the names",
            "An untagged byte is at most $7F. Read the next byte.",
            dest=0x2A32,
        )
        stop(
            0x2A3C,
            "Skip three bytes",
            "The $83 tag selects another three-byte field.",
            dest=0x2A3E,
        )
        stop(
            0x2A3C,
            "End of shape",
            "The next tag is $CB. Recover the pair through pointer four.",
            dest=0x2A44,
        )
    elif name == "two-arrays":
        stop(
            0x1744,
            "Another declaration",
            "Follow the next ARRAY declaration in the grammar.",
            slot=0x17C9,
        )
        stop(
            0x1744,
            "Continue parsing",
            "The next descriptor is read at $17CB.",
            slot=0x17CB,
        )
        stop(
            0x2A3C,
            "Separate shapes",
            "Tag $CB leads directly to the pair read in this run.",
            dest=0x2A44,
        )
    elif name in ("argument-array", "value-array"):
        if name == "value-array":
            stop(
                0x2AE1,
                "VALUE T",
                "Y is a name. Test the mode before comparing classes.",
                dest=0x2AE3,
            )
        else:
            stop(
                0x2AD5, "Pass Y by name", "Keep class three for the array.", dest=0x2ADA
            )
        rejected(3, 2)
    elif name in ("value-function", "argument-sine", "nested-forward"):
        if name == "argument-sine":
            stop(
                0x2AD5,
                "Classify SIN",
                "The intrinsic starts in mode one. The next two instructions replace it with four.",
                dest=0x2AD7,
            )
        elif name == "value-function":
            stop(
                0x2AE7,
                "Function argument",
                "Mode four selects the count test.",
                dest=0x2AE9,
            )
            stop(
                0x2AEC,
                "Nonzero count",
                "At least one selector leads to the class test.",
                dest=0x2ADA,
            )
        else:
            stop(
                0x302B,
                "Saved reference",
                "Pointer four has a nonzero high byte. Inspect bit four of BE.",
                dest=0x3051,
            )
            accepted(2, 0x90)
        rejected(4, 2)
    elif name == "argument-element":
        stop(
            0x2AC6,
            "Subscripted argument",
            "For Y[1], B6 is zero. Zero minus zero leaves W2 set and selects $3B.",
            dest=0x2ACD,
        )
        diagnostic(0o73)
    elif name == "value-boolean":
        stop(
            0x2A86,
            "Boolean element",
            "The cached $20 comes from C[1]. The REAL formal carries $10.",
        )
        stop(
            0x2A8C,
            "Mismatched flags",
            "Bit five of their sum is set. Add one before the $30 bias.",
            dest=0x2A8E,
        )
        diagnostic(0o61)
    elif name in ("argument-forward", "value-unknown"):
        if name == "argument-forward":
            stop(
                0x301E,
                "Unresolved L",
                "The saved record has class two. It cannot supply the class-seven label path.",
                dest=0x3026,
            )
            stop(0x304A, "No bias", "ACC is zero on arrival. Add $28.", acc=0)
            diagnostic(0o50)
        else:
            stop(
                0x2EB1,
                "Unknown VALUE name",
                "Slot $2EC0 selects the one-byte increment at $3049.",
                slot=0x2EC0,
                dest=0x3049,
            )
            stop(
                0x304A,
                "One-step bias",
                "Adding $28 to one selects the next diagnostic.",
                acc=1,
            )
            diagnostic(0o51)
    elif name in ("argument-self", "argument-comma", "real-function", "bad-constant"):
        if name == "argument-self":
            position = 0o2301
            stop(
                0x2D45,
                "Identical pointers",
                "The saved pointer and pointer six both designate P.",
                dest=0x2D47,
            )
            stop(
                0x2D47,
                "Position report",
                "Slot $2D49 selects $2EF5.",
                slot=0x2D49,
                dest=0x2EF5,
            )
        elif name == "argument-comma":
            position = 0o2275
            stop(
                0x1F95,
                "First selector",
                "Zero minus one borrows. Move past the control record.",
                dest=0x1F9A,
                acc=255,
            )
            stop(
                0x1F95,
                "Unexpected comma",
                "One argument already meets the declared count. End the scan.",
                dest=0x1F97,
                acc=0,
            )
            stop(
                0x1F97,
                "Position report",
                "Slot $1F99 selects $2EF5.",
                slot=0x1F99,
                dest=0x2EF5,
            )
        elif name == "real-function":
            position = 0o360
            stop(
                0x16C6,
                "FUNCTION after REAL",
                "The scan reaches $16D7 before rejecting this heading.",
                slot=0x16D7,
            )
        else:
            position = 0o2515
        stop(
            0x2140,
            "Pointer one",
            "Call into П10 to format a position from two bytes.",
            dest=0xD7B,
        )
        stop(
            0xD7D,
            "Low byte",
            f"BA receives ${position & 255:02X} from pointer one.",
            write=(0x2A, position & 255),
        )
        stop(
            0x1119,
            "Position in octal",
            f"Save the high byte in editor_control. The digits of ${position:04X} print as {position:04o}.",
            write=(0x41, position >> 8),
        )
        if name == "bad-constant":
            stop(
                0xDC2,
                "No token suffix",
                "BF is the exclamation mark. Finish the line after ERROR.",
                dest=0xDC8,
            )
    elif name in ("external-array", "external-list"):
        if name == "external-list":
            stop(
                0x1BDD,
                "Another EXTERNAL name",
                "Read the continuation at $1BC8 for P,F.",
                slot=0x1BC8,
            )
        stop(
            0x2E8C,
            "EXTERNAL T",
            "Slot $2E98 enters the diagnostic ladder at its base.",
            slot=0x2E98,
            dest=0x3134,
        )
        diagnostic(0o52)
    elif name == "external-scalar":
        stop(
            0x2F0B,
            "EXTERNAL used as a scalar",
            "The control-bit test selects the $3C diagnostic.",
            dest=0x2F0D,
        )
        diagnostic(0o74)
    elif name == "formal-repeated":
        stop(
            0x3120,
            "Repeated T",
            "The saved console mode is zero. Start one step before the base at $3134.",
            dest=0x3133,
        )
        diagnostic(0o53)
    elif name == "common-parameter":
        stop(
            0x3142,
            "Formal in COMMON",
            "Adding one to the low digit of B7 carries. Enter the ladder three steps above the base.",
            dest=0x3131,
        )
        diagnostic(0o55)
    elif name == "value-array-formal":
        stop(
            0x31DC,
            "Array passed by value",
            "Subtracting three from class three leaves W1 set. Add four to $2A through the ladder.",
            dest=0x3130,
        )
        diagnostic(0o56)
    elif name in ("array-parameter", "short-argument", "array-constant"):
        stop(
            0x2E8C,
            "DIMENSION T(2)",
            "Selector three reads slot $2E91. The target adds one.",
            dest=0x313B,
            slot=0x2E91,
        )
        stop(
            0x313C,
            "Bind T",
            "Selector one reads $313F. Selector zero would restore array pointers at $3094.",
            dest=0x307E,
            slot=0x313F,
        )
        stop(
            0x3080,
            "Tag the formal",
            "B7 is $0F. The nibble carry admits the record update.",
            dest=0x3082,
        )
        if name == "array-constant":
            stop(
                0x2ACB,
                "A constant for an array",
                "Class three fails the scalar test after the nonzero B6 check.",
                dest=0x2ACD,
            )
            diagnostic(0o73)
            stop(
                0x3B96,
                "No pointer",
                "An empty pointer four resumes the RUN dispatcher.",
                dest=0x3B3C,
            )
        else:
            stop(
                0x3B13,
                "Check the supplied extent",
                "The tagged formal keeps two in pointer thirteen. Recover the size of X and add one.",
                dest=0x3B15,
            )
            if name == "array-parameter":
                stop(
                    0x3B23,
                    "Compare extents",
                    "Two is less than three. Copy the required extent back to pointer twelve.",
                    dest=0x3B25,
                )
                stop(
                    0x32B2,
                    "Load through T",
                    "Nonzero BA reloads the argument tag through pointer six. T(1) yields X(1).",
                    dest=0x32B4,
                )
                return
            stop(
                0x3B23,
                "Compare extents",
                "Two equals one plus one. Equality fails the strict comparison.",
                dest=0x3B39,
            )
            stop(
                0x33D3,
                "Adjust by four",
                "Subtract four from $FF. Adding $45 to $FB wraps to $40.",
                acc=255,
            )
            diagnostic(0o100)
        stop(
            0x3B3C,
            "Restart RUN",
            "Slot $3B3E returns to the precision reset at $28D9.",
            dest=0x28D9,
            slot=0x3B3E,
        )
    elif name in ("tiny-product", "tiny-exp"):
        stop(
            0x670,
            "Exponent underflow",
            "The masked value is $40. Doubling leaves $80 without byte carry.",
            dest=0x672,
            acc=0x80,
        )
        stop(
            0x672,
            "Clear the mantissa",
            "Slot $0674 selects $09D7. Clear the first eight pairs.",
            dest=0x9D7,
            slot=0x674,
        )
        stop(
            0x9DD,
            "Represent zero",
            "After the fill, $40 is the zero exponent code.",
            write=(0x22, 0x40),
        )
        if name == "tiny-product":
            stop(
                0x9AB,
                "Underflow mode",
                "A3.low equals four. Report the underflow directly.",
                dest=0x9B0,
            )
            diagnostic(0o127)
        else:
            stop(
                0x9AB,
                "Underflow mode",
                "A3.low is zero. The exponential calculation can continue with the zero intermediate.",
                dest=0x9AD,
            )
            stop(
                0x9AD,
                "Resume EXP",
                "Slot $09AF selects $07D6. The final displayed value is one.",
                slot=0x9AF,
                dest=0x7D6,
            )
    elif name in ("tiny-log", "minimum-log"):
        x = 63 if name == "tiny-log" else 64
        stop(
            0x4D6,
            "Magnitude of the scale",
            f"Pack decimal {x} in A2 for the logarithm calculation.",
            dest=0xAF,
        )
        stop(
            0xB9,
            "Twice the high digit",
            "Seven plus seven fits the low digit."
            if x == 63
            else "Eight plus eight carries. Include an extra subtraction of six.",
            dest=0xC3 if x == 63 else 0xBB,
        )
        stop(
            0xCA,
            "Decimal correction",
            f"The final subtraction of six produces ${x}.",
            write=(0x1A, int(str(x), 16)),
        )
        stop(
            0x4DB,
            "Two digits",
            "A nonzero high digit makes zero minus six borrow. Increase B3 before filling the long group.",
            dest=0x4DD,
        )
    elif name == "large-exp":
        stop(
            0x6B5,
            "Last digit position",
            "Decrementing A2 borrows from the high nibble.",
            dest=0x6BC,
        )
        stop(
            0x6BE,
            "Clear the group",
            "Fill the first eight pairs before the range diagnostic.",
        )
        arithmetic(0x3F, 0o122)
    elif name == "large-arcsin":
        stop(
            0x438,
            "Outside the domain",
            "With exponent bit six clear, masking off the sign still leaves $3F.",
            dest=0x457,
        )
        stop(
            0x457,
            "Select a diagnostic",
            "Slot $0459 leads to the shared arithmetic path.",
            slot=0x459,
            dest=0x2F2,
        )
        arithmetic(0x38, 0o125)
    elif name == "tiny-arcsin":
        stop(
            0x446,
            "Small argument",
            "The biased exponent difference carries at $0444.",
            dest=0x4F6,
        )
        stop(
            0x4F6,
            "Parity test",
            "Slot $04F8 leads to $05AD. The result retains the input to display precision.",
            slot=0x4F8,
            dest=0x5AD,
        )
    elif name == "overflow-sum":
        stop(
            0x3CE,
            "Add the groups",
            "The leading pair becomes zero and the sum requires a larger exponent.",
            write=(7, 0),
        )
        arithmetic(0x48, 0o114)
    elif name in ("odd-power", "even-power"):
        if name == "odd-power":
            stop(
                0x810,
                "Leading nine",
                "The high pair plus $70 carries. Use the lookup at $0842.",
                dest=0x842,
            )
        stop(
            0x2E4,
            "Seed the long group",
            "Selector ten reaches $04C5 in both programs.",
            slot=0x2F0,
            dest=0x4C5,
        )
        stop(
            0x4FC,
            "Leading two",
            "Write two to the high digit at $0F. The low digit is zero.",
            write=(15, 0x20),
        )
        if name == "even-power":
            stop(
                0x4B8,
                "Even exponent",
                "Only the even run clears the counter here. The result is positive.",
                write=(0x37, 0),
            )
    elif name in ("power-index", "power-within"):
        negative = name == "power-index"
        stop(
            0x485,
            "Scale check",
            "$9D plus $10 gives $AD."
            if negative
            else "$9D plus $62 gives $FF. The scale still fits.",
            dest=0x487,
            acc=0xAD if negative else 255,
        )
        stop(
            0x489,
            "Unpack the scale",
            "Subtract six times the high digit to obtain a binary magnitude.",
            dest=0x7AA,
        )
        stop(
            0x48F,
            "Save the magnitude",
            "BE receives decimal ten."
            if negative
            else "BE receives decimal 62, which is $3E.",
            write=(0x2E, 10 if negative else 62),
        )
        if negative:
            stop(
                0x494,
                "Negative scale",
                "B4 holds the sign bit. Store zero minus ten in BE.",
                write=(0x2E, 0xF6),
            )
    elif name in (
        "power-large",
        "power-small",
        "negative-sh",
        "negative-ch",
        "negative-th",
        "positive-sh",
        "positive-ch",
        "positive-th",
    ):
        negative = name.startswith("negative") or name == "power-small"
        stop(
            0x485,
            "Scale check",
            "$9D plus $64 carries."
            if name == "power-small"
            else "$9D plus $63 carries. The normal unpacking path is skipped.",
            dest=0x4EA,
            acc=int(name == "power-small"),
        )
        stop(
            0x770,
            "Sign of the scale",
            "For a negative scale, add A4.low to A4."
            if negative
            else "A zero sign byte selects A4 directly.",
            dest=0x772 if negative else 0x7F9,
        )
        index = {
            "power-large": 0x12,
            "power-small": 0x14,
            "negative-sh": 0x10,
            "positive-sh": 0x10,
            "negative-ch": 0x12,
            "positive-ch": 0x11,
            "negative-th": 0x16,
            "positive-th": 0x13,
        }[name]
        address = 0x400 + index
        stop(
            0x41B,
            "Limit selector",
            f"Read ${address:04X} for this operation and sign.",
            slot=address,
        )
        if name == "power-large":
            arithmetic(0x46, 0o116)
        elif name == "power-small":
            stop(
                0x7F5,
                "Negative limit",
                "Save $BE in B5 before dispatch. The displayed result is zero.",
                write=(0x25, 0xBE),
            )
        elif name.endswith("-th"):
            stop(
                0x7F6 if negative else 0x27D,
                "Limiting value",
                "The negative path yields −1."
                if negative
                else "The positive path yields +1.",
            )
        else:
            arithmetic(0x3B if name.endswith("-sh") else 0x3C, 0o124)
    else:
        raise ValueError(f"No parameter or numeric reading for {name}")
