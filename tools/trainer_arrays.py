"""Decode literal trainer array declarations and verify their live descriptors."""

import itertools
import math
import re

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
