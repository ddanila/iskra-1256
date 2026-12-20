"""ALGOL initializers and indexed FORTRAN lists in the trainer."""

from .reading_cases import TRAINER
from .reading_stops import last_write, ordered_stops, prior_byte


def pair(rows, i, reg):
    start = 102 + reg * 2
    return prior_byte(rows, start, i) * 256 + prior_byte(rows, start + 1, i)


def guide_initial(name, rows, mark):
    source = TRAINER[name]["source"]
    stop = ordered_stops(name, rows, mark)
    stop(
        0x1744,
        "Choose an initializer",
        "After the ALGOL bounds, $DD stands for the assignment sign.",
        slot=(0x17CE, 0xDD),
    )
    stop(
        0x1744,
        "Complete the call",
        "The pair $06 $1B selects the initializer grammar also used by FORTRAN.",
        slot=(0x17D0, 0x1B),
    )
    stop(
        0x1CA3,
        "Start the shared list",
        "The first call begins at $1C1B. Follow the item through the return to the ALGOL grammar.",
        slot=(0x1C1B, 6),
    )
    if name == "init-empty":
        stop(
            0xD7B,
            "An empty list fails during translation",
            "The grammar cursor is $063E. Print the octal position 3076 before the semicolon.",
            read=(105, 62),
        )
        return
    if "BOOLEAN ARRAY" in source:
        boolean_initial(name, rows, mark, source, stop)
        return
    repeat = name == "init-repeat"
    if repeat:
        stop(
            0x3C73,
            "Enter the repeat loop",
            "The count two from $48 sends the same packed three to both cells.",
        )
    else:
        stop(
            0x3BF6,
            "Store the first number",
            "The first item uses the assignment path. More items use $3C00.",
        )
    k = next(i for i, x in enumerate(rows) if x[0] == (0x3C73 if repeat else 0x3BF6))
    base = pair(rows, k, 7)
    stop(
        0x3E55,
        "Write the leading pair",
        f"The array begins at ${base:04X}.",
        write=(base, 48 if repeat else 16),
    )
    if name != "init-short":
        stop(
            0x3FC0,
            "Advance to the second cell",
            "The numeric stride is four bytes. Decrement the remaining count.",
        )
        stop(
            0x33CD,
            "One slot remains",
            "A nonzero count allows the store.",
            dest=0x33D7,
            acc=1,
        )
        stop(
            0x3E55,
            "Fill the second cell",
            f"Write at ${base + 4:04X}.",
            write=(base + 4, 48 if repeat else 32),
        )
    if name == "init-long":
        stop(
            0x33CD,
            "Reject the third initializer",
            "Restore the count to one before reporting the extra item.",
            dest=0x33CF,
            acc=0,
        )
        stop(
            0x34C6,
            "Report 0101 now",
            "Subtract four from $45. DISPLAY resumes without replacing the second cell.",
            acc=252,
        )
    first = name in ("init-first", "init-lower")
    value = 16 if first else 255 if name == "init-short" else 48 if repeat else 32
    at = base if first else base + 4
    stop(
        0x3E9A,
        "Index X",
        f"Read the leading pair ${value:02X} at ${at:04X}. The lower bound corresponds to offset zero.",
        read=(at, value),
    )
    if name == "init-short":
        stop(
            0x34C6,
            "Report 0102 on use",
            "The missing item is still marked $FF. Subtract three from $45. DISPLAY resumes with a cleared result.",
            acc=253,
        )
    stop(
        0x3E55,
        "Assign A",
        "Copy the leading pair of the selected value.",
        acc=0 if value == 255 else value,
    )


def boolean_initial(name, rows, mark, source, stop):
    parts = source.split("]:=")[1].split(";")[0]
    count = int(source.split("[1:")[1].split("]")[0])
    index = int(source.split("IF X[")[1].split("]")[0])
    repeat = "*" in parts
    values = (
        parts.split(",")
        if not repeat
        else [parts.split("*")[1]] * int(parts.split("*")[0])
    )
    if len(values) != count:
        raise ValueError(f"{name} initial length")
    stop(
        0x1CA3,
        "Accept a Boolean item",
        "The Boolean option reaches $1C42 and returns to the list.",
        slot=(0x1C42, 130),
    )
    stores = [i for i, x in enumerate(rows) if x[0] == 0x3F80]
    if len(stores) != count:
        raise ValueError(f"{name} initializer count")
    base = pair(rows, stores[0], 7)
    for k in range(count):
        stop(
            0x223F,
            f"Reserve byte {k + 1}",
            f"Pointer three puts an unset marker at ${base + k:04X}.",
            write=(base + k, 255),
        )
    if repeat:
        stop(
            0x3C73,
            "Use a repeat count",
            "The saved address and control still occupy three bytes beyond the reserved cells.",
        )
    else:
        stop(
            0x3BF6,
            "Use the assignment path",
            "The first assignment has already popped the saved address and control from pointer three.",
        )
    for k, v in enumerate(values):
        at = base + 4 * k
        if k:
            stop(
                0x3FC0,
                "Advance by a numeric stride",
                "The six-digit setting advances four bytes even for a Boolean.",
            )
        stop(
            0x223F,
            f"Store {v} for X[{k + 1}]",
            f"The single-byte store goes to ${at:04X}.",
            write=(at, int(v == "TRUE")),
        )
    saved = next(i for i, x in enumerate(rows) if x[0] == 0x3694 and i > stores[-1])
    start = base + count + 3 * repeat
    if pair(rows, saved, 3) != start:
        raise ValueError(f"{name} wrong block start")
    mark(
        saved,
        "Start the block record",
        f"Pointer three is ${start:04X}. Append the stack address from pointer zero here.",
    )
    indexed = next(i for i, x in enumerate(rows) if x[0] == 0x3F75)
    addr = base + 4 * (index - 1)
    if pair(rows, indexed, 7) != addr:
        raise ValueError(f"{name} index stride")
    mark(
        indexed,
        "Finish indexing",
        f"Stride four selects ${addr:04X} for X[{index}]. The next two stores clear the index.",
    )
    read = next(
        i
        for i in range(indexed, len(rows))
        if rows[i][0] == 0x2133 and rows[i][-4] == addr
    )
    writer = last_write(rows, addr, read)
    byte = rows[read][-1]
    if rows[writer][-1] != byte:
        raise ValueError(f"{name} wrong last writer")
    if writer > saved:
        offset = addr - start
        if offset < 2:
            what = "stack address"
            site = 0x3694
        elif offset < 4:
            what = "address of A"
            site = 0x388C
        else:
            if offset != 5:
                raise ValueError(f"{name} unknown collision")
            what = "expression flag"
            site = 0x38BC
        source_step = next(
            i for i in range(writer - 1, saved - 1, -1) if rows[i][0] == site
        )
        if offset < 4:
            pointer = pair(rows, source_step, 0 if offset < 2 else 7)
            if byte != (pointer >> 8 if not offset % 2 else pointer & 255):
                raise ValueError(f"{name} unexpected pointer byte")
            what += f" (${pointer:04X})"
        elif byte != 128:
            raise ValueError(f"{name} expression flag")
        mark(
            writer,
            "Overwrite the initializer",
            f"The {what} now supplies ${byte:02X} at ${addr:04X}.",
        )
    elif rows[writer][0] != 0x223F or byte != int(values[index - 1] == "TRUE"):
        raise ValueError(f"{name} unexpected surviving value")
    mark(
        read,
        "Read X for IF",
        f"The last store at step {writer + 1} supplies ${byte:02X}.",
    )
    follow = ordered_stops(name, rows, mark, start=read)
    if byte == 255:
        follow(
            0x32CD,
            "Clear the unset Boolean",
            "$FF reports 0102 even though a value was supplied. DISPLAY resumes with zero.",
            write=(66, 0),
        )
    else:
        follow(
            0x32CB,
            "Accept the Boolean",
            "Every byte except $FF survives this test. IF selects its first arm for any nonzero value.",
            dest=0x32DE,
        )
    follow(
        0x3E55,
        "Assign the selected arm",
        "Write one for true or two for false.",
        acc=32 if byte in (0, 255) else 16,
    )


def iterations(shape):
    # Item codes are the values in X, Y and Z in the output examples.
    # A final item in an inner list still meets $97 on each inner turn.
    for i in (1, 2):
        if shape in ("single", "pair", "three"):
            columns = {"single": 1, "pair": 2, "three": 3}[shape]
            for j in range(columns):
                yield i + 2 * j, j + 1 == columns
        else:
            if shape == "inner":
                yield i, False
            if shape == "double":
                yield from [(1, True), (2, True)]
            yield from [(3, True), (4, True)]
            if shape == "first":
                yield i, True


def guide_implied(name, rows, mark):
    direction, shape = name.split("-")
    loading = direction == "read"
    for i, row in enumerate(rows):
        if row[2] != 4:
            continue
        pos, code = row[7:9]
        info = {
            0x1E0B: (
                0xCF,
                "Start an implied DO",
                "Emit $CF before parsing the first item.",
            ),
            0x1E2C: (
                0xED,
                "Read another expression",
                "The successful trial calls $1DED for another item.",
            ),
            0x1E21: (
                10,
                "Start a nested list",
                "Call $1E0A recursively before looking for the closing parenthesis.",
            ),
            0x1E17: (
                0x96,
                "Translate a further comma",
                "The list can continue after this item.",
            ),
            0x1E1A: (
                0x97,
                "Finish this list",
                "Emit $97 before parsing the index control at $1D46.",
            ),
        }.get(pos)
        if info:
            expected, title, note = info
            if expected != code:
                raise ValueError(f"{name} grammar byte")
            mark(i, title, note)
    entries = [i for i, x in enumerate(rows) if x[0] == (0x3D39 if loading else 0x3D5D)]
    order = list(iterations(shape))
    if len(entries) != len(order):
        raise ValueError(f"{name} field count")
    latest = {}
    for seq, (k, (item, end)) in enumerate(zip(entries, order, strict=True), 1):
        col, element = divmod(item - 1, 2)
        label = f"{'XYZ'[col]}({element + 1})"
        offset = 16 * col + 4 * element
        addr = pair(rows, k, 7)
        if seq == 1:
            base = addr - offset
        if addr != base + offset:
            raise ValueError(f"{name} wrong element {label}")
        b = (seq if loading else item) * 16
        transfer = next(
            i
            for i in range(k, k + 100)
            if rows[i][0] == (0x3E55 if loading else 0x3E9A)
        )
        if (rows[transfer][-4], rows[transfer][-1]) != (addr, b):
            raise ValueError(f"{name} field {seq}")
        note = f"The leading pair at ${addr:04X} is ${b:02X}."
        if item in latest and loading:
            note += f" This replaces input {latest[item]}."
        latest[item] = seq
        mark(transfer, f"{'Store' if loading else 'Print'} {label}", note)
        if seq <= len(order) // 2:
            ordered_stops(name, rows, mark, start=transfer)(
                0x3D52,
                "Choose the next item",
                "The index control follows $97. Return to precedence."
                if end
                else "$96 requests another selector before the index control.",
                dest=0x3D54 if end else 0x3D07,
                acc=1 if end else 0,
            )
    updates = [i for i, x in enumerate(rows) if x[0] == 0x3277]
    nloops = {"double": 2, "inner": 1, "first": 1}.get(shape, 0)
    if len(updates) != 2 + 4 * nloops:
        raise ValueError(f"{name} loop steps")
    mark(
        updates[-1],
        "End the outer loop",
        "Store the terminal candidate three even though there is no third turn.",
    )
    if loading:
        result = latest[2] + latest.get(4, 0)
        program = TRAINER[name]
        if float(program["output"][-2]) != result:
            raise ValueError(f"{name} last inputs")
        ordered_stops(name, rows, mark, start=updates[-1])(
            0x3C85,
            "Format the check",
            f"X(2) contributes {latest[2]}."
            + (
                f" The last Y(2) contributes {latest[4]}. The sum is {result}."
                if 4 in latest
                else ""
            ),
        )
