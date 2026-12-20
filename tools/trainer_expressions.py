"""Translated expression trees and reductions observed at the trainer dispatches."""

import re

from .trainer_arrays import packed
from .trainer_control import number
from .trainer_invocations import link, owner

PRECEDENCE = {"=": 1, ">": 1, "<": 1, "+": 2, "-": 2, "*": 3, "/": 3, "**": 5}
SELECTORS = {
    "2b": "+",
    "2d": "-",
    "2a": "*",
    "0f": "/",
    "0a": "**",
    "3c": "<",
    "3e": ">",
    "2f": "=",
}
LITERAL = re.compile(rb"\x8d([0-9]+\.?[0-9]*)")
ENTIER = b"ENTIER\x81\x0e\xa8"


def nodes(node):
    for child in node.get("children", []):
        yield from nodes(child)
    yield node


class Parser:
    def __init__(self, data, report):
        self.data = data
        self.names = {
            v["tag"]: v["name"]
            for v in report["variables"] + report["arrays"] + report["procedures"]
        }
        for p in report["procedures"]:
            for a in p["parameters"]:
                self.names[a["tag"]] = a["name"]
                if a["array"]:
                    self.names[a["link"]] = a["name"]
        self.sites = {s["ram"]: s for s in report["callSites"]}

    def ref(self, i):
        return int.from_bytes(self.data[i : i + 2], "big")

    def parse(self, i, minimum=1, depth=0):
        d = self.data
        if depth > 40 or i >= len(d):
            raise ValueError
        c = d[i]
        start = i
        match = LITERAL.match(d, i)
        if c == 0xAD:
            right = self.parse(i + 1, 4, depth + 1)
            node = {
                "op": "negate",
                "operator": i,
                "children": [right],
                "text": "-" + right["text"],
            }
            i = right["end"]
        elif c == 40:
            child = self.parse(i + 1, 1, depth + 1)
            i = child["end"]
            if d[i : i + 1] != b")":
                raise ValueError
            i += 1
            node = {
                "group": True,
                "children": [child],
                "text": "(" + child["text"] + ")",
            }
        elif match or 0xB0 <= c <= 0xB2:
            text = match[1].decode() if match else str(c - 176)
            i = match.end() if match else i + 1
            node = {"literal": text, "text": text}
        elif d.startswith(ENTIER, i):
            arg = self.parse(i + len(ENTIER), 1, depth + 1)
            if d[arg["end"] : arg["end"] + 1] != b")":
                raise ValueError
            node = {
                "op": "ENTIER",
                "operator": i,
                "children": [arg],
                "text": "ENTIER(" + arg["text"] + ")",
            }
            i = arg["end"] + 1
        else:
            if c == 0x8C:
                i += 1
            # A separately resolved FORTRAN call retains its spelling before the link.
            if i not in self.sites and 65 <= c <= 90:
                while i < len(d) and 65 <= d[i] <= 90:
                    i += 1
                if i not in self.sites:
                    raise ValueError
            tag = self.ref(i)
            if tag not in self.names:
                raise ValueError
            name = self.names[tag]
            node = {"tag": tag, "text": name}
            if i in self.sites:
                site = self.sites[i]
                args = [self.parse(a, 1, depth + 1) for a, b in site["arguments"]]
                if any(arg["end"] != b for arg, (_, b) in zip(args, site["arguments"])):
                    raise ValueError
                node.update(
                    call=i,
                    children=args,
                    text=name + "(" + ",".join(a["text"] for a in args) + ")",
                )
                i = site["end"]
            else:
                i += 2
                if d[i : i + 1] in (b"[", b"\xcd"):
                    close = b"]" if d[i] == 91 else b")"
                    args = []
                    while True:
                        arg = self.parse(i + 1, 1, depth + 1)
                        args.append(arg)
                        i = arg["end"]
                        if d[i : i + 1] != b"\x91":
                            break
                    if d[i : i + 1] != close:
                        raise ValueError
                    i += 1
                    node.update(
                        indexed=True,
                        children=args,
                        text=name + "[" + ",".join(a["text"] for a in args) + "]",
                    )
        node.update(start=start, end=i)
        while i < len(d):
            op = (
                "**"
                if d.startswith(b"\xaa*", i)
                else "="
                if d[i] == 0xBD
                else chr(d[i])
            )
            if op == "=" and d[i] != 0xBD or PRECEDENCE.get(op, 0) < minimum:
                break
            right = self.parse(i + len(op), PRECEDENCE[op] + (op != "**"), depth + 1)
            node = {
                "start": start,
                "end": right["end"],
                "op": op,
                "operator": i,
                "children": [node, right],
                "text": node["text"] + op + right["text"],
            }
            i = right["end"]
        return node

    def trees(self, report):
        data = self.data
        declared = {v["tag"] + 4: v for v in report["variables"]}
        for i in range(0xA8, len(data)):
            if data[i] not in (0xDD, 61, 0xE3):
                continue
            condition = data[i] == 0xE3
            if condition:
                target = None
            elif i in declared:
                target = declared[i]["name"]
            elif self.ref(i - 2) in self.names:
                target = self.names[self.ref(i - 2)]
            elif data[i - 1] in (41, 93):
                start = max(data.rfind(b"[", 0, i), data.rfind(b"\xcd", 0, i)) - 2
                if start < 0xA8:
                    continue
                try:
                    dest = self.parse(start)
                except ValueError:
                    continue
                if not dest.get("indexed") or dest["end"] != i:
                    continue
                target = dest["text"]
                for arg in dest["children"]:
                    yield {"ram": arg["start"], "role": "index", "tree": arg}
            else:
                continue
            start = i + 1
            if condition and data[start : start + 1] in (b" ", b"\xce"):
                start += 1
            try:
                tree = self.parse(start)
            except ValueError:
                continue
            if (
                tree["end"] >= len(data)
                or data[tree["end"]] not in b" !;)\xa1\x92\x93\xdb\xd0\xd2"
            ):
                continue
            yield {
                "ram": i,
                "role": "condition" if condition else "assignment",
                "target": target,
                "tree": tree,
            }


def reductions(run):
    """Observe the right operand in group one and the restored left in group two."""
    current = None
    for s in run["samples"]:
        pc = s["pc"]
        if pc in ("39ff", "3acf", "3a46"):
            op = (
                SELECTORS.get(s["selector"])
                if pc == "39ff"
                else "negate"
                if pc == "3acf"
                else "ENTIER"
                if s["count"] == 14
                else None
            )
            current = None
            if not op:
                continue
            args = [s["x"]] if pc != "39ff" else [s["y"], s["x"]]
            current = {"op": op, "operands": args, "entry": s, "rounding": []}
        elif current and pc == "0705" and s["stack"][0] == "0666" and s["index"] < 8:
            guard = s["rawX"][2 * (7 - s["index"])]
            current["rounding"].append(
                {
                    "step": s["step"],
                    "guard": guard,
                    "increment": s["carry"],
                    "sample": s,
                }
            )
        elif current and pc in ("3952", "3a48"):
            entry = current["entry"]
            op = current["op"]
            failed = (
                op == "/"
                and entry["x"] in ("0", "-0")
                and "!0115 ERROR" in run["output"]
            )
            if (
                s["cursor"] == entry["cursor"]
                and (failed or s["selector"] == entry["selector"])
                and s["digits"] == entry["digits"]
            ):
                current.update(step=s["step"], completion=s)
                if failed:
                    current["error"] = "0115"
                else:
                    current["value"] = (
                        bool(s["boolean"]) if op in ("<", ">", "=") else s["x"]
                    )
                yield current
            current = None


def loads(report, width):
    run = report["execution"]
    reads = run.get("numericReads", [])
    for j, e in enumerate(reads):
        if e["pc"] != "3ead" or e["stack"][1] != "3a59":
            continue
        group = reads[j + 1 - width : j + 1]
        base = e["ram"] + 1 - width
        raw = packed(group, base, width, "R", ["32d5", "3a59"])
        if not raw or raw[0] == 255:
            continue
        frame = owner(report, e["step"])
        variables = [
            v
            for v in report["variables"]
            if link(run, v["tag"], v["link"], e["step"]) == base
        ]
        if frame:
            params = [
                a
                for a in report["calls"][frame - 1]["bindings"]
                if not a["array"] and a.get("effective") == base
            ]
            if params:
                variables = params
        if len(variables) == 1:
            v = variables[0]
            yield {
                "name": v["name"],
                "tag": v["tag"],
                "address": base,
                "step": e["step"],
                "value": number(raw),
                "reads": group,
            }


def observed(report, data):
    """Match operator reads, including repeated evaluations of a single tree."""
    run = report["execution"]
    used = set()
    for event in reductions(run):
        entry = event["entry"]
        candidates = []
        for expr in report["expressions"]:
            root = expr["tree"]
            stop = root["end"]
            if expr["role"] == "condition" and data[stop] == 32:
                stop += 1
            if not root["start"] < entry["cursor"] <= stop + 1:
                continue
            for node in nodes(root):
                if node.get("op") != event["op"] or node["end"] >= entry["cursor"]:
                    continue
                addr = node["operator"]
                read = next(
                    (
                        e
                        for e in reversed(run["cursorEvents"])
                        if e["ram"] == addr
                        and e["step"] < entry["step"]
                        and e["byte"] == data[addr]
                    ),
                    None,
                )
                if read and read["step"] not in used:
                    candidates.append((expr, node, read))
        if not candidates:
            continue
        # The input cursor can have read the following operator already.
        # Only a complete operand span can have been reduced.
        expr, node, read = candidates[0]
        used.add(read["step"])
        event.update(
            expression=expr["ram"],
            operator=node["operator"],
            operatorRead=read,
            text=node["text"],
        )
        yield event


def describe(report):
    for e in report["expressions"]:
        yield f"{e['ram']:04X}  {e.get('target') or e['role']}  ←  {e['tree']['text']}"


def operation_text(e):
    args = " " + e["op"] + " "
    text = args.join(str(x) for x in e["operands"])
    if len(e["operands"]) == 1:
        text = e["op"] + " " + text
    result = e.get("value", "ERROR " + e.get("error", "?"))
    rounding = "".join(
        f"  guard {r['guard']} " + ("round up" if r["increment"] else "clear")
        for r in e["rounding"]
    )
    return f"{text} → {result}  PC {e['entry']['pc']}  {e['entry']['digits']} digits{rounding}"
