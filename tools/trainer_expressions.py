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
                        and e["mask"] == "ff"
                    ),
                    None,
                )
                if read and read["step"] not in used:
                    candidates.append((expr, node, read))
        if len(candidates) != 1:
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


def inputs(report, width):
    """The workspace at 3B9A can still contain the preceding operand for P(I)."""
    run = report["execution"]
    for c in report["calls"]:
        for b in c["bindings"]:
            if b["storage"] != "private" or b["array"]:
                continue
            base = b.get("effective")
            if base is None:
                continue
            writes = [
                w
                for w in run["writes"]
                if b["selection"]["step"] < w["step"] < b["linkWrites"][0]["step"]
                and base <= w["ram"] < base + width
            ]
            if len(writes) != width:
                continue
            if all(
                w["mask"] == "ff"
                and w["ram"] == base + i
                and (
                    w["stack"] == ["3ed4", "330b", "3fba"]
                    if i < width - 1
                    else w["stack"] == ["2256", "3edd", "330b"]
                )
                for i, w in enumerate(writes)
            ):
                b["copy"] = writes
                b["value"] = number(bytes(w["byte"] for w in writes))


def parent_of(root, node):
    for parent in nodes(root):
        if parent.get("group"):
            continue
        for index, child in enumerate(parent.get("children", [])):
            while child.get("group"):
                child = child["children"][0]
            if child is node:
                return parent, index
    return None, None


def consumer(report, expr, node, step, value, frame):
    """Check the next use in this tree and activation against the observed value."""
    if value is None:
        return
    parent, index = parent_of(expr["tree"], node)
    if parent and "op" in parent:
        for op in report["operations"]:
            if (
                op["step"] > step
                and op["operator"] == parent["operator"]
                and op.get("frame") == frame
            ):
                if op["operands"][index] == value:
                    return {"kind": "operation", "step": op["step"], "operand": index}
                return
    elif parent and "call" in parent:
        for c in report["calls"]:
            if (
                c["step"] > step
                and c["site"] == parent["call"]
                and c["parent"] == frame
            ):
                if (
                    index < len(c["bindings"])
                    and c["bindings"][index].get("value") == value
                ):
                    return {
                        "kind": "argument",
                        "step": c["step"],
                        "frame": c["id"],
                        "parameter": index,
                    }
                return
    elif expr["role"] == "index" or parent and parent.get("indexed"):
        for access in report.get("arrayEvents", []):
            for check in access["checks"]:
                if check["operand"]["step"] > step:
                    if check["index"] == value:
                        return {
                            "kind": "index",
                            "step": access["step"],
                            "dimension": check["dimension"],
                        }
                    return
    elif expr["role"] == "condition":
        for decision in report["decisions"]:
            if (
                decision["ram"] == expr["ram"]
                and decision["step"] <= step < decision["reads"][-1]["step"]
                and decision["outcome"] == str(value).lower()
            ):
                return {
                    "kind": "branch",
                    "step": decision["reads"][-1]["step"],
                    "destination": decision["destination"],
                }
    else:
        target = expr["target"]
        if frame:
            call = report["calls"][frame - 1]
            if target == call["name"] and call.get("value") == value:
                for store in call["resultStores"]:
                    if store["step"] > step and store["value"] == value:
                        return {"kind": "return", "step": store["step"], "frame": frame}
        stores = report["updates"] + [
            e for e in report.get("arrayEvents", []) if e["kind"] == "array-write"
        ]
        for store in sorted(stores, key=lambda e: e["step"]):
            if store["step"] > step and store.get("frame") == frame:
                if (
                    target.split("[")[0] in (store["name"], store.get("formal"))
                    and store["value"] == value
                ):
                    return {
                        "kind": "store",
                        "step": store["step"],
                        "address": store["address"],
                    }
                return


def connect(report, width):
    inputs(report, width)
    for expr in report["expressions"]:
        for node in nodes(expr["tree"]):
            if "op" in node:
                for op in report["operations"]:
                    if op["operator"] == node["operator"]:
                        dest = consumer(
                            report,
                            expr,
                            node,
                            op["step"],
                            op.get("value"),
                            op.get("frame"),
                        )
                        if dest:
                            op["consumer"] = dest
            if "call" in node:
                for c in report["calls"]:
                    if c["site"] == node["call"] and "value" in c:
                        dest = consumer(
                            report, expr, node, c["exit"], c["value"], c["parent"]
                        )
                        if dest:
                            c["consumer"] = dest
