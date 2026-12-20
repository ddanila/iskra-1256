"""Build the checked chronological paths included in firmware-report."""

import gzip
import hashlib
import json
from pathlib import Path

from . import p7_keys, p7_printer, p7_quotes
from .console import display
from .firmware_evidence import track_calls
from .firmware_probes import compare_math, contrasts
from .firmware_trace import IMAGES, OUT, run, tests
from .reading_cases import CONVERSIONS, TRAINER
from .trainer_paths import guide_trainer

# Each instruction records pc, successor, event kind, packed state before/after
# and stack slots before/after. The suffix holds a table read or peripheral
# state, then zero or more (access kind, address, mask, old, new) groups.
OPS = {"add": ("+", 12), "sub": ("−", 6), "mul": ("×", 27), "div": ("/", 3)}
OTHER = {
    "zero",
    "fraction",
    "negative",
    "carry",
    "syntax",
    "list-line",
    "tape-save",
    "tape-load",
    "manual-convert",
    "manual-branch",
    "manual-56",
    "library-03",
    "manual-array",
    "manual-strings",
    "manual-errors",
    "manual-input",
    "empty-tape",
    "f-dimension-123",
    "f-dimension-257",
    "sqrt-negative",
    "power",
    "square",
    "exp",
    "product",
    "assignment",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def arithmetic_probe(name):
    # Only the 9 and 3 probes have the fixed results in OPS. Other programs
    # such as statement-mul exercise the same operations on different data.
    return name[2:] if name.startswith(("a-", "f-")) else name


def guide(name, rows, keys, trainer, *, prefix=None):
    checkpoints = []

    def mark(i, title, explanation):
        checkpoints.append([i, title, explanation])
        return i

    def find(pc, start=0):
        return next(i for i in range(start, len(rows)) if rows[i][0] == pc)

    def visit(pc, title, note, start=0):
        return mark(find(pc, start), title, note)

    outputs = [
        i for i, x in enumerate(rows) if x[2] == 5 and x[7] == 5 and x[3] & 255 == 9
    ]
    screen = display(bytes(rows[i][9] for i in outputs))
    mark(0, "Power on", "Start with zero-filled RAM at the reset entry.")
    if keys:
        first = mark(
            keys[0][0],
            "First key",
            "The terminal supplied the first keyboard contact at this boundary.",
        )
        visit(
            0xC0E if trainer else 0x2BA,
            "Keyboard",
            "Device 1 exchanges a command with the keyboard.",
            first,
        )
    if name == "add":
        slots = [x[7] for x in rows if x[0] == 0x376]
        require(
            slots == [0x302, 0x303, *range(0x366, 0x36C), *range(0x33A, 0x33F)],
            "key expansions",
        )
    op = arithmetic_probe(name)
    result = None
    if op in OPS or name == "zero":
        if trainer:
            visit(
                0x1647,
                "Translation",
                "The pair at $68/$69 selects a table page and byte.",
                first,
            )
            visit(
                0x21EB,
                "Append",
                "The translator appends a byte through workspace pointer nine.",
                first,
            )
            visit(
                0x3949,
                "Expression",
                "Both languages use the current byte to look up an expression selector.",
                first,
            )
            i = visit(
                0x854,
                "Arithmetic",
                "A0 high selects a shared decimal routine on page three.",
            )
            target = {"add": 0x38A, "sub": 0x38A, "mul": 0x302, "div": 0x334}[op]
            require(rows[i][1] == target, name + " arithmetic")
            if op in ("add", "sub"):
                visit(
                    0x3CE if op == "add" else 0x3EA,
                    "Packed decimal",
                    "The two signed paths choose a decimal add or subtract here.",
                    i,
                )
            if op != "add":
                visit(
                    0x640,
                    "Normalization",
                    "Skip leading zero pairs and adjust B2 for the remaining significant digits.",
                    i,
                )
        else:
            visit(
                0x376,
                "Key expansion",
                "B4 selects the first character of ⇒, encoded as two glyphs = and >.",
                first,
            )
            visit(
                0x2A20,
                "Grammar",
                "The byte at $37 selects a grammar table. A0 supplies the offset.",
                first,
            )
            n = list(OPS).index(op) if op in OPS else 3
            j = next(j for j, r in enumerate(rows) if r[:2] == [0x2B1F, 0x2BCE - n * 3])
            mark(
                j,
                "Operator",
                "The grammar routes the operator to its own three-byte entry.",
            )
            emitted = [k for k, x in enumerate(rows) if x[0] == 0x2C2B]
            require(
                [(rows[k][-4], rows[k][-1]) for k in emitted[:3]]
                == [
                    (0xFFF, 0x29),
                    (0xFFE, 0x14 + n),
                    (0xFFD, 0x20 if name == "zero" else 0x23),
                ],
                name + " translated expression",
            )
            mark(
                emitted[0],
                "Literal",
                "The translator stores 9 as $29 at the top of 4 KiB RAM.",
            )
            mark(
                emitted[1],
                "Operator token",
                f"The translated operator is ${0x14 + n:02X} at $0FFE. Compare the other three calculations.",
            )
            mark(
                emitted[2],
                "Right operand",
                "The low digit encodes the second literal. The program cursor moves down.",
            )
            visit(
                0xE1B,
                "Program cursor",
                "Save the current position before execution.",
                j,
            )
            i = visit(
                0x1590,
                "Arithmetic",
                "Select addition, subtraction, multiplication or division.",
            )
            require(rows[i][1] == 0x159A + 4 * n, name + " operator")
            if n < 2:
                visit(
                    0x167B if not n else 0x168F,
                    "Packed decimal",
                    "Follow the digit updates in the memory accesses.",
                    i,
                )
        if name == "zero":
            visit(0x13D8, "Zero divisor", "Enter the error ladder at 25.", i)
            require(rows[find(0x13DC, i)][3] & 255 == 4, "ladder partial sum")
        else:
            _, result = OPS[op]
            digits = int(str(result).ljust(2, "0"), 16)
            exponent = int(result >= 10)
            base = (0xDC if name.startswith("f-") else 0xD0) if trainer else 0x49B
            expected = (
                [digits, 0, 0, exponent] if trainer else [exponent, 0, 0, 0, digits]
            )
            stores = [
                j
                for j in range(i, len(rows))
                if rows[j][0] in ((0x3E55, 0x3E83) if trainer else (0x1791,))
                and base <= rows[j][-4] < base + len(expected)
            ]
            require(
                [(rows[j][-4], rows[j][-1]) for j in stores]
                == list(enumerate(expected, base)),
                name + " assignment",
            )
            mark(
                stores[0],
                "Assignment",
                f"Follow writes at ${base:04X}. The stored bytes are "
                + bytes(expected).hex(" ").upper()
                + ".",
            )
            if not trainer:
                visit(
                    0x20ED, "ПЕЧАТЬ", "Transfer to the formatter at $3416.", stores[-1]
                )
            expected_text = str(result) + (
                ".0"
                if name.startswith("f-")
                else "." + "0" * ((6 if trainer else 8) - len(str(result)))
            )
            require(expected_text in screen, name + " CRT")
            start = next(
                k
                for k, j in enumerate(outputs)
                if j > stores[-1] and rows[j][9] == ord(expected_text[0])
            )
            require(
                bytes(
                    rows[j][9] for j in outputs[start : start + len(expected_text)]
                ).decode()
                == expected_text,
                name + " digits",
            )
            mark(
                outputs[start],
                "Display result",
                f"Device 5 receives {expected_text} one character at a time.",
            )
    if name in ("zero", "empty-tape", "syntax"):
        number = {"zero": 25, "empty-tape": 21, "syntax": 1}[name]
        if number == 21:
            visit(
                0xBC,
                "Empty memory",
                "ВЫВОД П requires a stored program. The bounds check failed.",
            )
            require(rows[find(0x13DC)][3] & 255 == 0, "empty memory")
        j = visit(0x715, "Error code", f"Store {number} in BE before rendering ОШИБКА.")
        require(
            rows[j][3] & 255 == number and f"KA {number}" in screen, name + " error"
        )
    if name == "manual-convert":
        a = visit(
            0xC9, "Read count", "A1 moves to B3 while A2 and B3 are saved in $72/$73."
        )
        visit(
            0x3DA0, "Save", "Watch both scratch bytes before the nested count read.", a
        )
        visit(0x3DAD, "Restore", "Reload the saved A2 and B3.", a)
        b = find(0xD7, a)

        def registers(end):
            state = {}
            for r in rows[:end]:
                for addr, value in stores_of(r):
                    if addr in (0x19, 0x1A, 0x23):
                        state[addr] = value
            return state

        require(registers(a) == registers(b), "count clobber")
    if name in ("negative", "fraction", "carry"):
        visit(
            0x1590,
            "Arithmetic",
            "Follow the operator dispatch through the decimal routines.",
        )
        expected = {
            "negative": "80 00 00 00 60",
            "fraction": "01 00 00 10 12",
            "carry": "01 00 00 00 10",
        }[name]
        writes = [j for j, x in enumerate(rows) if x[0] == 0x1791]
        require(
            bytes(rows[j][-1] for j in writes) == bytes.fromhex(expected),
            name + " numeric encoding",
        )
        mark(
            writes[0],
            "Assignment",
            "Compare sign, exponent and packed digits with 9 + 3. Stored bytes "
            + expected
            + ".",
        )
        visit(0x20ED, "ПЕЧАТЬ", "Follow the formatter after assignment.")
    if name in ("square", "power", "exp"):
        reads = [(i, row[7]) for i, row in enumerate(rows) if row[0] == 0x2E39]
        slots = {
            "square": range(7, 20),
            "power": (7, 8, 20, 21, 22),
            "exp": range(40, 45),
        }[name]
        require(
            {addr for _, addr in reads} == {0x2E00 + i for i in slots},
            "grammar selections",
        )
        mark(reads[0][0], "Grammar", "A0 selects a byte of the final grammar page.")
        if name != "exp":
            mark(
                reads[2][0],
                "Exponent",
                "The literal 2 continues into the square rewrite. The exponent 3 skips to $2E14.",
            )
        require(
            {"power": "729.00000", "square": "81.000000", "exp": "8103.0839"}[name]
            in screen,
            "power result",
        )
    if name.startswith("f-dimension-"):
        size = int(name.split("-")[-1])
        visit(0x2312, "Dimension", "B2 is two for a three-digit array bound.")
        visit(
            0x2332, "Packed digits", "Form A1 from the tens and units across two bytes."
        )
        i = visit(
            0x2328, "Convert pair", "Subtract six times the tens digit from packed BCD."
        )
        j = find(0x232F, i)
        require(rows[j][-1] == size % 100, "BCD pair")
        h = visit(
            0x2341, "Hundreds high", "Read the page contribution from the second row."
        )
        l = visit(0x2346, "Hundreds low", "Use the same column of the low-byte row.")
        column = size // 100 - 1
        require(
            rows[h][7] == 0x2309 + column and rows[l][7] == 0x2300 + column,
            "split hundreds",
        )
        b = visit(0x234B, "Carry", "X(257) overflows the low byte. X(123) fits.")
        expected = 0x234E if size == 257 else 0x234D
        require(rows[b][1] == expected, "carry direction")
        end = find(0x2351 if size == 257 else 0x234D, b)
        pair = dict(pair for row in rows[i:end] for pair in stores_of(row))
        require((pair[0x7E] << 8 | pair[0x7F]) == size, "array size")
        mark(
            end,
            "Bound",
            f"Binary bound {size} at $007E and $007F. The program writes and reads X({size}).",
        )
    if name == "sqrt-negative":
        visit(
            0x3AF7,
            "Function failure",
            "The negative square-root probe takes this call.",
        )
        start = visit(
            0x13D5, "Error ladder", "Enter with zero. Each following rung adds one."
        )
        end = visit(0x0715, "Error code", "BE holds 28.", start)
        require(
            rows[start][3] & 255 == 0 and rows[end][3] & 255 == 28, "function error"
        )
    if name == "manual-errors":
        errors = [j for j, r in enumerate(rows) if r[0] == 0x715]
        require(
            [rows[j][3] & 255 for j in errors] == [1, 25, 28, 28], "manual error order"
        )
        for j, description in zip(
            errors, ("Syntax", "Zero divisor", "Square root", "Logarithm")
        ):
            mark(
                j,
                description,
                f"The complete error number in BE is {rows[j][3] & 255}.",
            )
    if name == "manual-strings":
        chars = [j for j, r in enumerate(rows) if r[0] == 0x2C9F]
        word = bytes(rows[j][-1] for j in chars)
        start = word.index(bytes.fromhex("e9 43 4b 50 41"))
        mark(
            chars[start],
            "String literal",
            "Follow the five bytes of ИСКРА at $2C9F. The editor quotes delimit the text.",
        )
    if name == "manual-array":
        writes = [j for j, r in enumerate(rows) if r[0] == 0x1791]
        require(
            [(rows[j][-4], rows[j][-1]) for j in writes]
            == [
                (0x49B - 5 * n + offset, b)
                for n in range(10, 21)
                for offset, b in enumerate(bytes.fromhex("00 26 59 41 31"))
            ],
            "indexed PI assignments",
        )
        for n in (10, 15, 20):
            j = writes[(n - 10) * 5]
            mark(
                j,
                f"Array element {n}",
                f"ЦИКЛ writes PI into five bytes beginning at ${rows[j][-4]:04X}.",
            )
    if prefix:
        from .trainer_prefixes import guide as guide_prefix

        guide_prefix(prefix, rows, mark)
    elif name.startswith(("hyper-", "math-")):
        from .trainer_scientific import guide_scientific

        guide_scientific(name, rows, mark, trainer)
    elif TRAINER.get(name, {}).get("group") == "Two routes to error 0114":
        from .trainer_bounds import guide_bounds

        guide_bounds(name, rows, mark)
    elif name.startswith("order-") and name in TRAINER:
        from .trainer_order import guide_order

        guide_order(name, rows, mark)
    elif not trainer and name in ("library-03", "manual-56"):
        from .trainer_order import guide_standard_order

        guide_standard_order(name, rows, mark)
    elif name.startswith("unit-") and name in TRAINER:
        from .trainer_definitions import guide_definition

        guide_definition(name, rows, mark)
    elif name.startswith("route-") and name in TRAINER:
        from .trainer_returns import guide_return

        guide_return(name, rows, mark)
    elif name.startswith(("init-", "stride-")) and name in TRAINER:
        from .trainer_lists import guide_initial

        guide_initial(name, rows, mark)
    elif name.startswith(("io-", "read-")) and name in TRAINER:
        from .trainer_lists import guide_implied

        guide_implied(name, rows, mark)
    elif name.startswith("sep-") and name in TRAINER:
        from .trainer_delimiters import guide_delimiter

        guide_delimiter(name, rows, mark)
    elif name.startswith("bridge-") and name in TRAINER:
        from .trainer_units import guide_unit

        guide_unit(name, rows, mark)
    elif name.startswith("clash-") and name in TRAINER:
        from .trainer_conflicts import guide_conflict

        guide_conflict(name, rows, mark)
    elif name.startswith("instant-"):
        from .trainer_prompts import guide_prompt

        guide_prompt(name, rows, mark)
    elif name.startswith("choose-"):
        from .trainer_prompts import guide_selection

        guide_selection(name, rows, mark)
    elif name == "p12-record-grammar-rank":
        from .trainer_grammar_faults import guide_sender

        guide_sender(name, rows, mark)
    elif name.startswith("p12-grammar-"):
        from .trainer_grammar_faults import guide_grammar

        guide_grammar(name, rows, mark)
    elif name.startswith("p12-offset-"):
        from .trainer_offsets import guide_offsets

        guide_offsets(name, rows, mark)
    elif name.startswith("p12-pause-"):
        from .trainer_pause import guide_pause

        guide_pause(name, rows, mark)
    elif name.startswith("p12-field-"):
        from .trainer_record_fields import guide_field

        guide_field(name, rows, mark)
    elif name.startswith("pending-"):
        from .trainer_selections import guide_pending

        guide_pending(name, rows, mark)
    elif name.startswith(("switchsize-", "switchafter-", "switchprev-")):
        from .trainer_selections import guide_switch

        guide_switch(name, rows, mark)
    elif name.startswith("operand-") and name in TRAINER:
        from .trainer_operands import guide_operands

        guide_operands(name, rows, mark)
    elif "diagnosticCount" in TRAINER.get(name, {}):
        from .trainer_fraction import guide_products

        guide_products(name, rows, mark)
    elif name.startswith("powerstep-"):
        from .power_paths import guide_power

        guide_power(name, rows, mark, trainer)
    elif name.startswith("split-"):
        from .quotient_paths import guide_quotient

        guide_quotient(name, rows, mark, trainer)
    elif trainer:
        guide_trainer(name, rows, visit, mark)
    elif "p7-" + name in p7_printer.EXAMPLES:
        p7_printer.guide(name, rows, mark)
    elif "p7-" + name in p7_keys.EXAMPLES:
        p7_keys.guide("p7-" + name, rows, mark)
    elif name in p7_quotes.WORDS:
        p7_quotes.guide(name, rows, mark)
    if name in CONVERSIONS:
        if name.startswith("integer-"):
            visit(0x3FA3, "Assignment", "BANK selects $0878. Two increments give mode two.")
        else:
            visit(0x9C2, "ENTIER", "Slot $09C6 enters $087A with zero in ACC.")
        visit(0x8B9, "Exponent", "Bit six selects the subunit path. Otherwise compare against the precision limit.")
        if name == "integer-real":
            visit(0x902, "Mode two", "Two minus two sets W2. Enter the operand of the jump at $094F.")
            visit(0x950, "Shared opcode", "ORI $57 supplies a bias for the count check at $0922.")
            visit(0x926, "Count", "ACC is $5C. W1 returns without clearing the fractional digit.")
        elif name == "integer-half":
            visit(0x8D0, "Subunit", "B2 is $7F. Mode two selects the group clear.")
            visit(0x8CE, "Zero", "Set B2 to $40 after filling the group.")
        else:
            visit(0x8E7, "Range error", "Mode zero selects $58. A nonzero mode selects $44.")
            visit(0x8EC, "Diagnostic", "The upper bank formats the error index in octal.")
    if name.startswith("entier-"):
        visit(0x940, "Fraction", "Test the low digit. Five skips the backward scan. Zero requires a closer look.")
        if name != "entier-half":
            visit(0x944, "Scan", "Retreat A0 and look for a nonzero pair before crossing the group boundary.")
            visit(0x946, "Tail", "W1 set returns immediately. W1 clear calls the shared byte.")
        if name == "entier-tail":
            visit(0x949, "Call", "Bank zero selects $0808. The return address is $094B.")
            visit(0x808, "Alternate entry", "Opcode $42 subtracts B2 ($80) from zero. The same byte selects $0842 at $0807.")
            start = visit(0x822, "Product count", "BE starts at zero. Decrementing before the test wraps it to 255.")
            visit(0x833, "Round product", "The 255 products leave +12.76. The high digit of $76 is seven, so increment $12 and clear the lower pairs.", start)
            end = visit(0x835, "Return", "Resume at $094B after 255 multiplications.", start)
            if (rows[start][-1] != 0 or rows[end][1] != 0x94B
                    or sum(r[0] == 0x836 for r in rows[start:end]) != 255):
                raise ValueError("changed ENTIER product loop")
    if name.startswith("fields-"):
        visit(0x36C6, "Write field", "Copy TEST and its trailing spaces into the tape buffer.")
        visit(0x1F75, "Rewind", "F04(2) returns to the beginning.")
        visit(0x366A, "Read field", "Copy eight bytes into СА05.")
        visit(0x3670, "Count", "Subtract one. A borrow ends the request, otherwise try another field.")
        if name == "fields-short":
            visit(0x3652, "Early marker", "$17 arrives in place of the second field.")
            visit(0x36E6, "Retry", "Set the workspace offset to $FE. Error 46 follows and СА06 still prints OLD.")
            visit(0x33E7, "I/O failure", "Reply zero selected $328A. Command one now returns two, giving diagnostic 44 + 2.")
        if name == "fields-pair":
            visit(0x366A, "Second field", "Copy TWO and its padding into СА06.", find(0x3670))
    for pc, title, note in {
        "manual-branch": [(0x1CDA, "ПМ", "Use А02 to choose a computed transfer.")],
        "manual-input": [
            (0x3757, "ВВОД М", "Read three strings into СА00 through СА02."),
            (0x30DC, "Buffer", "Follow the incoming byte into the buffer."),
        ],
        "tape-save": [
            (0x28E0, "Tape output", "Select the write direction."),
            (0x3361, "Tape command", "Inspect the command and data byte."),
        ],
        "tape-load": [
            (0x28E4, "Tape input", "Read the TAP produced by the save probe."),
            (0x2197, "Restore program", "Copy the saved bytes back into program RAM."),
            (0x1791, "Assignment", "The loaded program computes 12."),
        ],
        "product": [
            (
                0x302,
                "Multiplication",
                "The stock program reaches the same arithmetic path as 9 × 3.",
            ),
            (0x3E83, "Result", "Write the trailing numeric byte."),
        ],
        "assignment": [
            (
                0x3E83,
                "Assignment",
                "Store the final numeric byte at the destination pointer.",
            )
        ],
        "string-rewind": [
            (0x20E4, "Write string", "The reconstructed call selects $3677 for ВЫВОД А."),
            (0x1F75, "Rewind", "F04(2) selects slot $1F74. Send $0F through OUT and issue command $0B."),
            (0x1F7D, "Rewind status", "Save reply 2 in A0. W1 still comes from IO."),
            (0x3600, "Read string", "ВВОД А enters from $20DE. A5 will select the string path."),
            (0x364D, "Record marker", "The first payload byte is $54 (T), distinct from $17."),
            (0x366A, "Copy field", "BANK selects $03F2. Copy eight bytes, including four spaces."),
            (0x3670, "Field count", "Zero minus one borrows. Leave the loop at $3673."),
        ],
        "list-line": [
            (0x2C2B, "Insert", "Write the first byte of 9+3=>А00."),
            (
                0x1A50,
                "ЛИСТ",
                "Convert remaining memory to packed decimal for the display.",
            ),
        ],
    }.get(name, []):
        visit(pc, title, note)
    if outputs and not result:
        mark(outputs[-1], "Output", "Last recorded display command.")
    if not prefix or not prefix.guard:
        mark(
            len(rows) - 1,
            "End of recording",
            "Recording stopped at the selected instruction limit. The terminal has not returned to a keyboard wait."
            if prefix else "Last retired instruction before the terminal stopped.",
        )
    return sorted(checkpoints), screen


def stores_of(row):
    pos = 7 + (0 if row[2] < 3 else 2 if row[2] < 5 else 3)
    for k in range(pos, len(row), 5):
        if row[k] == 1:
            yield row[k + 1], row[k + 4]


def capture(job, data, ref):
    image, item, _group = job
    name = item["id"]
    path = OUT / (image + "-" + name + ".trace")
    session = run(job, path)
    require(ref == session, name + " changed")
    rows, keys = [], []
    with path.open() as stream:
        for line in stream:
            if line.startswith("K "):
                keys.append([len(rows), int(line[2:])])
                continue
            row = list(map(int, line.split()))
            require(
                data["roles"][row[0]] in "1357", name + " unobserved PC " + hex(row[0])
            )
            rows.append(row)
    require(len(keys) == len(item["contacts"]), name + " keyboard")
    require(len(rows) == session["steps"], name + " incomplete trace")
    # Check every published link against the independent aggregate run.
    sid = str(data["sessions"].index(ref))
    for address, rec in data["records"].items():
        if sid not in rec.get("first", {}):
            continue
        step, prev, dest, before, after, sp = rec["first"][sid]
        actual = rows[step - 1]
        require(
            actual[:2] == [int(address), dest]
            and actual[3:6] == [before, after, sp]
            and (prev == 16384 if step == 1 else prev == rows[step - 2][0]),
            name + " entry " + address,
        )
    track_calls(rows, data, name)
    return pack(image, name, session["name"], rows, keys)


def pack(image, name, session_name, rows, keys, *, prefix=None):
    checkpoints, screen = guide(name, rows, keys, image == "trainer", prefix=prefix)
    # A cassette delay or repeated editor shift can run the same instruction with
    # identical machine and bus state thousands of times. Store one index
    # per retirement. Do not elide repetitions or shift any event numbers.
    steps = rows
    pool = {}
    if name.startswith(("p12-", "wait-", "pending-")) or name in ("operand-name", "sep-close", "sep-naked"):
        steps = [pool.setdefault(tuple(row), len(pool)) for row in rows]
        dictionary = list(pool)
        require(all(dictionary[i] == tuple(row) for i, row in zip(steps, rows, strict=True)), name)
    raw = json.dumps(
        {
            "image": image,
            "session": session_name,
            "steps": steps,
            **({"rowPool": dictionary} if pool else {}),
            "keys": keys,
            "guide": checkpoints,
            "screen": screen[-300:],
        },
        separators=(",", ":"),
    ).encode()
    packed = gzip.compress(raw, compresslevel=5, mtime=0)
    filename = f"path-{image}-{name}.bin"
    (OUT / filename).write_bytes(packed)
    print(image, name, len(rows), len(packed), flush=True)
    return {
        "name": name,
        "session": session_name,
        "file": filename,
        "sha256": hashlib.sha256(packed).hexdigest(),
    }


def main():
    jobs = list(tests(json.loads(Path("build/workloads.json").read_text())))
    images = {}
    for image in IMAGES:
        source = OUT / (image + ".json")
        d = json.loads(source.read_text())
        paths = []
        d["witness"], d["tableWitness"] = {}, {}
        for rec in d["records"].values():
            rec.pop("registers", None)
        for job in jobs:
            mode, item, group = job
            name = item["id"]
            if mode != image or not (
                name in OTHER or group == "probe" and arithmetic_probe(name) in OPS
            ):
                continue
            ref = next(
                (x for x in d["sessions"] if x["name"] == group + "-" + name), None
            )
            paths.append(capture(job, d, ref))
        d["contrasts"] = contrasts(d)
        images[image] = d
        d["paths"] = sorted(
            paths, key=lambda r: (r["name"] not in ("add", "f-add"), r["name"])
        )
        source.write_text(
            json.dumps(d, ensure_ascii=False, separators=(",", ":")) + "\n"
        )

    compare_math(images)


if __name__ == "__main__":
    main()
