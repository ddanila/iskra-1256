"""Decode literal trainer array declarations and verify their live descriptors."""

import itertools
import math
import re
from decimal import Decimal

from .trainer_control import number

HEADER = re.compile(rb"([A-Z][A-Z0-9]*)\x83(.)(..)[\xcb\xcc](....)", re.DOTALL)
INTEGER = re.compile(rb"(\xad)?(?:([\xb0-\xb2])|\x8d([0-9]{1,6}))")


def declaration(data, pos, language):
    algol = language == "ALGOL"
    marker = 0xCB if algol else 0xCC
    match = HEADER.match(data, pos)
    if not match or data[match.end() - 5] != marker:
        return None
    tag = match.end() - 9
    control = match[2][0]
    rank = control & 15
    kind = {0: "INTEGER", 16: "REAL", 32: "BOOLEAN"}.get(control & 240)
    if rank not in (1, 2) or not kind:
        return None
    i = match.end()
    bounds = []
    for dim in range(rank):
        pair = [] if algol else [1]
        for separator in ([0xBA] if algol else []) + [
            (0x95 if algol else 0x96) if dim + 1 < rank else (93 if algol else 41)
        ]:
            literal = INTEGER.match(data, i)
            if (
                not literal
                or literal.end() >= len(data)
                or data[literal.end()] != separator
            ):
                return None
            value = literal[2][0] - 176 if literal[2] else int(literal[3])
            pair.append(-value if literal[1] else value)
            i = literal.end() + 1
        bounds.append(pair)
    extents = [hi - lo + 1 for lo, hi in bounds]
    if min(extents) < 1:
        return None
    strides = [1] * rank
    if rank == 2:
        if algol:
            strides[0] = extents[1]
        else:
            strides[1] = extents[0]
    return i, {
        "name": match[1].decode(),
        "tag": tag,
        "control": control,
        "type": kind,
        "bounds": bounds,
        "strides": strides,
        "elements": math.prod(extents),
        "hex": data[pos:i].hex(),
    }


def allocate(array, writes, end):
    """Three distinct pair writers fill the reserved words during DISPLAY."""
    pairs = []
    for offset, caller in [(7, "3828"), (5, "3cbe"), (2, "331c")]:
        addr = array["tag"] + offset
        group = [e for e in writes if addr <= e["ram"] < addr + 2]
        if len(group) != 2 or any(
            e["pc"] != "223f"
            or e["mask"] != "ff"
            or e["ram"] != addr + i
            or e["stack"][:2] != [ret, caller]
            for i, (e, ret) in enumerate(zip(group, ("2820", "282b")))
        ):
            return
        pairs.extend(group)
    if any(x["step"] >= y["step"] for x, y in itertools.pairwise(pairs)):
        return
    table, count, base = [
        256 * x["byte"] + y["byte"] for x, y in zip(pairs[::2], pairs[1::2])
    ]
    rank = len(array["bounds"])
    if (
        table < end
        or count != array["elements"]
        or base - table not in (8 * rank, 14 * rank)
    ):
        return
    width = (base - table) // (2 * rank)
    size = 1 if array["type"] == "BOOLEAN" else width
    if base + count * size > 4096:
        return
    array.update(
        base=base,
        boundsAddress=table,
        elementSize=size,
        storageBytes=count * size,
        precision=2 * (width - 1),
        allocation=pairs,
    )


def describe(report):
    for a in report.get("arrays", []):
        bounds = ", ".join(f"{lo}:{hi}" for lo, hi in a["bounds"])
        yield f"ARRAY {a['name']}  {a['type']}  [{bounds}]  {a['elements']} elements  tag {a['tag']:04X}"
        if "base" in a:
            yield f"  Base {a['base']:04X}  bounds {a['boundsAddress']:04X}  {a['elementSize']} bytes per element  {a['storageBytes']} bytes allocated"


def packed(group, base, width, op, stack):
    """Match the digit pairs in order and the separate final header."""
    if len(group) != width:
        return
    for i, e in enumerate(group):
        last = i == width - 1
        pc = ("3ead" if last else "3e9a") if op == "R" else ("3e83" if last else "3e55")
        expected = stack if op == "R" or last else ["3e80", *stack]
        if (
            e["pc"] != pc
            or e["op"] != op
            or e["mask"] != "ff"
            or e["ram"] != base + i
            or e["stack"][: len(expected)] != expected
            or (i and e["step"] <= group[i - 1]["step"])
        ):
            return
    return bytes(e["byte"] for e in group)


def dimension(arrays, operand, reads):
    # Pointer seven at 3A6F may still refer to the scalar used as an index.
    # The first lower-bound read follows the restore at 3A71.
    snapshot = operand.get("operand", "")
    if not re.fullmatch("(06|0c):[0-9a-f]{14}", snapshot) or not reads:
        return
    digits = int(snapshot[:2], 16)
    width = digits // 2 + 1
    raw = bytes.fromhex(snapshot[3:])
    value = number(raw[: width - 1] + raw[-1:])
    if value is None:
        return
    base = reads[0]["ram"]
    lower = packed(reads[:width], base, width, "R", ["3266", "32e7", "3a75"])
    extent = packed(reads[width:], base + width, width, "R", ["3266", "32e7", "3a7e"])
    if not lower or not extent:
        return
    matches = [
        (a, i)
        for a in arrays
        if a.get("precision") == digits
        and a["allocation"][-1]["step"] < operand["step"]
        for i in range(len(a["bounds"]))
        if a["boundsAddress"] + 2 * width * i == base
    ]
    if len(matches) != 1:
        return
    a, i = matches[0]
    lo, hi = a["bounds"][i]
    if number(lower) != str(lo) or number(extent) != str(hi - lo + 1):
        return
    return a, {
        "dimension": i + 1,
        "index": value,
        "bounds": [lo, hi],
        "operand": operand,
        "reads": reads,
    }


def transfers(report):
    """Subscript evaluation precedes a transfer, sometimes by an entire RHS."""
    run = report["execution"]
    arrays = [a for a in report["arrays"] if "base" in a]
    events = sorted(run["writes"] + run.get("arrayReads", []), key=lambda e: e["step"])
    checks = []
    pending = []
    values = {}
    part = []
    array = None
    operand = None
    for j, e in enumerate(events):
        pc = e["pc"]
        if pc == "3a6f":
            operand = e
            part = []
        elif (
            operand
            and pc in ("3e9a", "3ead")
            and e["stack"][:2] == ["3266", "32e7"]
            and e["stack"][-1] in ("3a75", "3a7e")
        ):
            part.append(e)
            if pc != "3ead" or e["stack"][-1] != "3a7e":
                continue
            candidates = arrays
            for call in report.get("calls", []):
                if call["step"] < operand["step"] < call.get("exit", -1):
                    for binding in call["bindings"]:
                        if "table" in binding:
                            candidates = candidates + [
                                {**a, "boundsAddress": binding["table"], "caller": a}
                                for a in arrays
                                if a["tag"] == binding["address"]
                            ]
            found = dimension(candidates, operand, part)
            operand = None
            if not found:
                checks = []
                continue
            current, check = found
            current = current.get("caller", current)
            if check["dimension"] == 1:
                checks = []
                array = current
            if current is not array or check["dimension"] != len(checks) + 1:
                continue
            checks.append(check)
            lo, hi = check["bounds"]
            index = Decimal(check["index"])
            error = (
                "0104"
                if index != int(index)
                else "0105"
                if not lo <= index <= hi
                else None
            )
            if error:
                if f"!{error} ERROR" in run["output"]:
                    yield {
                        "kind": "array-bounds-error",
                        "code": error,
                        "name": array["name"],
                        "tag": array["tag"],
                        "step": e["step"],
                        "checks": checks,
                        "dimension": len(checks),
                        "bounds": [lo, hi],
                        "index": check["index"],
                    }
                checks = []
        elif pc == "3f75":
            if not array or len(checks) != len(array["bounds"]):
                checks = []
                continue
            offset = sum(
                (int(c["index"]) - c["bounds"][0]) * s
                for c, s in zip(checks, array["strides"], strict=True)
            )
            addr = int(e["pointer7"], 16)
            predicted = array["base"] + offset * array["elementSize"]
            access = {
                "name": array["name"],
                "tag": array["tag"],
                "checks": checks,
                "indices": [int(c["index"]) for c in checks],
                "address": addr,
                "predicted": predicted,
                "pointer": e,
                "offset": offset,
            }
            checks = []
            width = array["elementSize"]
            if addr != predicted:
                # The BOOLEAN path can reach a byte inside a neighbouring scalar.
                # Preserve the typed bus transfer without assigning ownership.
                if width == 1:
                    pending.append((access, width))
                continue
            if any(
                other is not array
                and addr < other["base"] + other["storageBytes"]
                and addr + width > other["boundsAddress"]
                for other in arrays
            ):
                continue
            pending.append((access, width))
        elif pending and pc in ("3ead", "3e83", "2133", "223f"):
            access, width = pending[-1]
            addr = access["address"]
            if e["ram"] != addr + width - 1:
                continue
            read = e["op"] == "R"
            if width == 1:
                if (pc, e["stack"][:2]) != (
                    ("2133", ["32c5", "3a59"]) if read else ("223f", ["3f87", "3bf8"])
                ) or e["mask"] != "ff":
                    continue
                group = [e]
                raw = bytes([e["byte"]])
                value = {0: "FALSE", 1: "TRUE"}.get(e["byte"])
            else:
                if pc not in ("3ead", "3e83"):
                    continue
                group = events[j - width + 1 : j + 1]
                raw = packed(
                    group,
                    addr,
                    width,
                    e["op"],
                    ["32d5", "3a59"] if read else ["3f90", "3bf8"],
                )
                if not raw:
                    continue
                value = number(raw)
            pending.pop()
            if group[0]["step"] <= access["pointer"]["step"]:
                continue
            kind = "array-read" if read else "array-write"
            if access["predicted"] != addr:
                yield {
                    **access,
                    "kind": "array-address-mismatch",
                    "step": e["step"],
                    "hex": raw.hex(),
                    "transfer": group,
                }
                continue
            if read and raw[0] == 255:
                kind = "array-uninitialized"
                if "!0102 ERROR" in run["output"]:
                    access["code"] = "0102"
            yield {
                **access,
                "kind": kind,
                "step": e["step"],
                "before": values.get(addr),
                "value": value,
                "hex": raw.hex(),
                "transfer": group,
            }
            values[addr] = value


def annotate(report):
    """Tie an access to the observed arm containing its subscript cursor."""
    controls = {c["ram"]: c for c in report["controls"] if c["kind"] == "if"}
    for e in report["arrayEvents"]:
        step = e["checks"][0]["operand"]["step"]
        cursor = next(
            (
                r
                for r in reversed(report["execution"]["cursorEvents"])
                if r["step"] < step
            ),
            None,
        )
        seen = set()
        for d in reversed(report["decisions"]):
            if d["step"] >= step or d["ram"] not in controls or d["ram"] in seen:
                continue
            seen.add(d["ram"])
            c = controls[d["ram"]]
            end = c["false"] if d["outcome"] == "true" else c["end"]
            if cursor and d["destination"] <= cursor["ram"] < end:
                e.setdefault("decisions", []).append(d["step"])
        indices = ",".join(c["index"] for c in e["checks"])
        label = f"{e['name']}({indices})"
        if e["kind"] == "array-bounds-error":
            text = f"{label}  {e['code']} ERROR  dimension {e['dimension']} bounds {e['bounds']}"
        elif e["kind"] == "array-address-mismatch":
            text = f"{label}  expected {e['predicted']:04X}, observed pointer {e['address']:04X}"
        else:
            value = e["value"] if e["value"] is not None else e["hex"]
            text = f"{e['kind']} {label} = {value}  RAM {e['address']:04X}"
            if e.get("code"):
                text += f"  {e['code']} ERROR"
        e["summary"] = text
