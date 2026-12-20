"""Conservative decoder for short, translated 4 KiB trainer programs."""

import hashlib
import re

from . import trainer_arrays as arrays
from . import trainer_expressions as expressions
from . import trainer_invocations as calls
from .trainer_block import ADDRESSES
from .trainer_control import (
    completed_stores,
    controls,
    decisions,
    explain,
    saved_cursors,
    timeline,
)

BASE = 0xA8
TEXT = BASE + 0x400
# Execution 3 keyboard tokens observed in the relocated input.
SOURCE = {
    0xE0: "PROGRAM",
    0xE1: "BEGIN",
    0xF0: "VALUE",
    0xF7: "PROCEDURE",
    0xF8: "SUBROUTINE",
    0xF9: "FUNCTION",
    0xFC: "CALL",
    0xEB: "RETURN",
    0xF3: "ARRAY",
    0xFA: "DIMENSION",
    0xF6: "BOOLEAN",
    0xF4: "REAL",
    0xF5: "INTEGER",
    0xDD: ":=",
    0xD4: "END",
    0xE7: "ВЫВОД(",
    0xE6: "WRITE(",
    0xED: "FORMAT(",
    0xDC: "STOP",
    0xE9: "GO TO",
    0xE2: "FOR",
    0xE3: "IF",
    0xDB: "THEN",
    0xDA: "ELSE",
    0xD3: "DO",
    0xD0: "STEP",
    0xD1: "UNTIL",
    0xD2: "WHILE",
    0x21: "\n",
}
HEADER = {"ALGOL": b"\x8b\x00\xa9\xa2\xe1", "FORTRAN": b"\xe0\x21\x8b\x00\xab\xa2"}
# Each regex consumes whole fields. A high byte of zero in a link is
# meaningful and cannot safely be interpreted as a string terminator.
NAME = re.compile(rb"([A-Z][A-Z0-9]*)\x82([\x00\x10])(..)", re.DOTALL)
NUMBER = re.compile(rb"\x8d([0-9]+\.?[0-9]*)")
JUMP = re.compile(rb"\xe9 *([A-Z]+|[0-9]+)(..)", re.DOTALL)
LABEL = re.compile(rb"([A-Z]+|[0-9]+)\x87(.)..", re.DOTALL)


def word(data, pos):
    return int.from_bytes(data[pos : pos + 2], "big")


def source_text(raw):
    return "".join(
        SOURCE.get(c, chr(c) if 32 <= c < 127 else f"<{c:02X}>") for c in raw
    )


def operand(data, pos, variables):
    c = data[pos]
    if c in (0xB0, 0xB1, 0xB2):
        return str(c - 0xB0), pos + 1
    number = NUMBER.match(data, pos)
    if number:
        return number[1].decode(), number.end()
    if pos + 2 <= len(data) and word(data, pos) in variables:
        return variables[word(data, pos)]["name"], pos + 2
    return None


def expression(data, pos, variables):
    parts = []
    refs = []
    depth = 0
    need_operand = True
    while pos < len(data):
        c = data[pos]
        if need_operand:
            if c == 0xAD:
                parts.append("-")
                pos += 1
                continue
            if c == 40:
                depth += 1
                parts.append("(")
                pos += 1
                continue
            found = operand(data, pos, variables)
            if not found:
                return None
            if word(data, pos) in variables:
                refs.append((pos, word(data, pos)))
            atom, pos = found
            parts.append(atom)
            need_operand = False
        elif c == 41 and depth:
            depth -= 1
            parts.append(")")
            pos += 1
        elif c in b"+-*/":
            parts.append(chr(c))
            pos += 1
            need_operand = True
        elif not depth and c in (0x20, 0x21, 0x3B, 0xA1, 0x92, 0x93):
            return "".join(parts), pos, refs
        else:
            return None
    return None


def decode_program(data, language):
    variables = {}
    fields = []
    pos = BASE
    assign = 0xDD if language == "ALGOL" else 0x3D

    def emit(end, kind, text, **info):
        nonlocal pos
        fields.append(
            {"ram": pos, "kind": kind, "text": text, "hex": data[pos:end].hex(), **info}
        )
        pos = end

    while pos < len(data):
        c = data[pos]
        found = arrays.declaration(data, pos, language)
        if found:
            end, array = found
            emit(end, "array", array["name"], descriptor=array)
            continue
        name = NAME.match(data, pos)
        jump = JUMP.match(data, pos)
        label = LABEL.match(data, pos)
        if name:
            tag = name.end() - 4
            variables[tag] = {
                "name": name[1].decode(),
                "tag": tag,
                "control": name[2][0],
                "link": word(data, tag + 2),
                "references": [],
            }
            emit(tag + 4, "variable", name[1].decode(), tag=tag)
            continue
        if c == assign and fields and fields[-1]["kind"] == "variable":
            tag = fields[-1]["tag"]
            start = pos + 1
        elif (
            pos + 2 < len(data)
            and data[pos + 2] == assign
            and word(data, pos) in variables
        ):
            tag = word(data, pos)
            start = pos + 3
        else:
            tag = None
        if tag is not None:
            value = expression(data, start, variables)
            if value:
                expr, end, refs = value
                var = variables[tag]
                for addr, ref in refs:
                    variables[ref]["references"].append(addr)
                if start == pos + 3:
                    var["references"].append(pos)
                emit(
                    end,
                    "assignment",
                    var["name"] + ("=" if language == "FORTRAN" else ":=") + expr,
                    tag=tag,
                    expression=expr,
                    operator=start - 1,
                )
                continue
        if jump:
            target = word(data, jump.end() - 2)
            if BASE <= target < len(data) and data[target] == 0x87:
                emit(jump.end(), "jump", "GO TO " + jump[1].decode(), target=target)
                continue
        if label:
            emit(label.end(), "label", label[1].decode(), tag=label.end() - 4)
        elif c == 0x8B and pos + 4 <= len(data) and data[pos + 3] == 0xA2:
            emit(pos + 4, "header", "block", link=word(data, pos + 1))
        elif c == 0x8A and pos + 3 <= len(data):
            # patch_forward_address writes the low byte first, unlike GO TO.
            target = int.from_bytes(data[pos + 1 : pos + 3], "little")
            if pos + 3 <= target < len(data):
                emit(pos + 3, "patch", "forward address", target=target)
            else:
                emit(pos + 3, "raw", "unknown")
        elif c == 0x8C and pos + 3 <= len(data) and word(data, pos + 1) in variables:
            ref = word(data, pos + 1)
            variables[ref]["references"].append(pos + 1)
            emit(pos + 3, "output", variables[ref]["name"], tag=ref)
        elif c in (0x20, 0x21, 0x3B, 0xA1):
            emit(
                pos + 1,
                "separator",
                {0x20: "space", 0x21: "line", 0x3B: ";", 0xA1: "statement"}[c],
            )
        elif c in SOURCE:
            emit(pos + 1, "keyword", SOURCE[c])
        elif data[pos : pos + 2] == b"$$":
            emit(pos + 2, "end", "$$")
        else:
            emit(pos + 1, "raw", "unknown")
    return fields, list(variables.values())


def inspect_block(block, executions=None):
    if len(block) != len(ADDRESSES) + 1:
        raise ValueError(f"expected a 4089-byte trainer block, received {len(block)}")
    ram = bytearray(4096)
    for address, value in zip(ADDRESSES, block[:-1], strict=True):
        ram[address] = value
    calculated = sum(block[:-1]) & 255
    report = {
        "checksum": {
            "stored": block[-1],
            "computed": calculated,
            "valid": calculated == block[-1],
        },
        "language": None,
        "variables": [],
        "arrays": [],
        "fields": [],
        "regions": [],
    }

    def region(start, end, kind):
        if start < end:
            report["regions"].append(
                {"start": start, "end": end, "kind": kind, "hex": ram[start:end].hex()}
            )

    if executions is not None:
        digest = hashlib.sha256(block).hexdigest()
        matches = [r for r in executions.values() if r["blockSha256"] == digest]
        if len(matches) > 1 and any(r != matches[0] for r in matches[1:]):
            raise ValueError("multiple matching executions, select one with --run")
        match = next(iter(matches), None)
        if match is None:
            raise ValueError("execution report has no matching block")
        report["execution"] = match
    region(0, 24, "workspace")
    region(32, BASE, "workspace")
    end = word(ram, 0x82)
    lang = next((k for k, v in HEADER.items() if ram.startswith(v, BASE)), None)
    if ram.startswith(b"\xe0\x21\xfa ", BASE):
        lang = "FORTRAN"
    if (
        not lang
        or not BASE + 3 <= end <= TEXT
        or not (
            ram[end - 3 : end] == b"\xd4$$"
            or (ram[end - 1] == 36 and b"\xd4$!" in ram[BASE:end])
        )
    ):
        region(BASE, len(ram), "unknown")
        return report
    report["language"] = lang
    region(BASE, end, "translated")
    report["fields"], report["variables"] = decode_program(bytes(ram[:end]), lang)
    report["arrays"] = [
        f["descriptor"] for f in report["fields"] if f["kind"] == "array"
    ]
    calls.layout(bytes(ram[:end]), report)
    report["expressions"] = list(
        expressions.Parser(bytes(ram[:end]), report).trees(report)
    )
    report["controls"] = list(controls(bytes(ram[:end]), report))
    if executions is not None:
        for array in report["arrays"]:
            arrays.allocate(array, match["writes"], end)
        assignments = {
            f["operator"]: f["text"]
            for f in report["fields"]
            if f["kind"] == "assignment"
        }
        report["assignmentReads"] = [
            assignments[a] for a in match["cursorReads"] if a in assignments
        ]
        live = ram.copy()
        for e in match["writes"]:
            live[e["ram"]] = e["byte"]
        for var in report["variables"]:
            var["finalLink"] = word(live, var["tag"] + 2)
        width = (
            7
            if any(a.get("precision") == 12 for a in report["arrays"])
            or any(s["digits"] == 12 for s in match.get("samples", []))
            else 4
        )
        report["updates"] = list(
            completed_stores(report["variables"], match["writes"], width)
        )
        if "cursorEvents" in match:
            reads = match["cursorEvents"]
            report["decisions"] = sorted(
                decisions(report["controls"], reads), key=lambda e: e["step"]
            )
            for decision in report["decisions"]:
                control = next(
                    c for c in report["controls"] if c["ram"] == decision["ram"]
                )
                if control["kind"] != "if":
                    continue
                # Only name single, straight-line arms. A nested arm may contain
                # multiple candidate assignments whose stores must be tracked separately.
                if any(
                    control["true"] <= c["ram"] < control["end"]
                    for c in report["controls"]
                ):
                    continue
                arms = []
                for lo, hi in [
                    (control["true"], control["false"]),
                    (control["false"], control["end"]),
                ]:
                    arms.append(
                        [
                            f["text"]
                            for f in report["fields"]
                            if f["kind"] == "assignment" and lo <= f["ram"] < hi
                        ]
                    )
                if len(arms[0]) == 1 and len(arms[1]) == int(control["else"]):
                    selected = decision["outcome"] == "false"
                    decision["taken"] = (arms[selected] or ["continue"])[0]
                    decision["skipped"] = (arms[not selected] or ["—"])[0]
            if "samples" in match:
                calls.attach(report, width)
                if match.get("memoryEvents"):
                    from . import trainer_lifetimes

                    trainer_lifetimes.attach(report, width)
            if report["arrays"]:
                report["arrayEvents"] = list(arrays.transfers(report))
                arrays.annotate(report)
            report["loops"] = timeline(
                report["controls"],
                reads,
                report["updates"],
                report.get("arrayEvents", []),
            )
            saved = list(saved_cursors(match["writes"], match.get("stackReads", [])))
            for loop in report["loops"]:
                control = next(c for c in report["controls"] if c["ram"] == loop["ram"])
                loop["savedCursors"] = sorted(
                    (
                        pair
                        for pair in saved
                        if loop["ram"] < pair["cursor"] < control["body"]
                        and loop["start"]["step"]
                        <= pair["writes"][0]["step"]
                        <= loop.get("exit", {"step": float("inf")})["step"]
                    ),
                    key=lambda pair: pair["writes"][0]["step"],
                )
    if "calls" in report:
        report["operations"] = list(expressions.observed(report, ram))
        report["loads"] = list(expressions.loads(report, width))
        calls.attribute(report)
        expressions.connect(report, width)
    region(end, TEXT, "workspace")
    stop = ram.find(b"\xd4$$", TEXT)
    if stop >= 0 and ram[TEXT] == (0xE1 if lang == "ALGOL" else 0xE0):
        report["relocatedInput"] = source_text(ram[TEXT : stop + 3])
        region(TEXT, stop + 3, "relocated input")
        region(stop + 3, len(ram), "workspace")
    else:
        region(TEXT, len(ram), "unknown")
    return report


def render(report):
    check = report["checksum"]
    status = "OK" if check["valid"] else "MISMATCH"
    yield f"Checksum {status}  stored {check['stored']:02X}  computed {check['computed']:02X}"
    yield report["language"] or "Unrecognized layout"
    for r in report["regions"]:
        yield f"{r['start']:04X}–{r['end'] - 1:04X}  {r['kind']}"
        if r["kind"] == "unknown":
            for i in range(0, len(r["hex"]), 32):
                yield f"  {r['start'] + i // 2:04X}  {r['hex'][i : i + 32]}"
    for v in report["variables"]:
        refs = " ".join(f"{r:04X}" for r in v["references"])
        final = f"  after DISPLAY {v['finalLink']:04X}" if "finalLink" in v else ""
        yield f"{v['name']}  tag {v['tag']:04X}  link {v['link']:04X}{final}  references {refs}"
    yield "Translated fields in storage order"
    for f in report["fields"]:
        target = f" -> {f['target']:04X}" if "target" in f else ""
        yield f"{f['ram']:04X}  {f['hex']:<20} {f['kind']:<12} {f['text']}{target}"
    if "expressions" in report:
        yield from expressions.describe(report)
    yield from calls.describe(report)
    yield from arrays.describe(report)
    yield from explain(report)
    if "execution" in report:
        yield "Displayed " + report["execution"]["output"].strip()
        if "memory" in report:
            m = report["memory"]
            yield f"Minimum observed gap {m['minimumGap']} bytes at step {m['peak']['step']}"
    if "relocatedInput" in report:
        yield "Relocated input"
        yield report["relocatedInput"]
