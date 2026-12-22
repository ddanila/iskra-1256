"""Control records and evidence from the trainer's numeric interpreter."""

import itertools
import re
from decimal import Decimal


def number(raw):
    """Three or six packed pairs and a signed leading-digit exponent, in store order."""
    if len(raw) not in (4, 7):
        return None
    digits = raw[:-1].hex()
    exponent = raw[-1] & 127
    if not digits.isdigit() or (digits[0] == "0" and (int(digits) or exponent != 64)):
        return None
    if exponent >= 64:
        exponent -= 128
    magnitude = Decimal(digits).scaleb(exponent + 1 - len(digits))
    value = format(magnitude, "f")
    if "." in value:
        value = value.rstrip("0").rstrip(".")
    return ("-" if raw[-1] & 128 else "") + value


def completed_stores(variables, writes, width=4):
    """Track links at store time. Scratch copies and allocations lack the result header."""
    links = {v["tag"]: bytearray(v["link"].to_bytes(2, "big")) for v in variables}
    recent = {}
    values = {}
    for event in writes:
        address = event["ram"]
        for tag, pair in links.items():
            if address in (tag + 2, tag + 3):
                pair[address - tag - 2] = event["byte"]
        recent[address] = event
        if event["pc"] != "3e83" or event["stack"][:1] != ["3f90"]:
            continue
        base = address + 1 - width
        bound = [v for v in variables if int.from_bytes(links[v["tag"]], "big") == base]
        if len(bound) != 1:
            continue
        group = [recent.get(i) for i in range(base, address + 1)]
        if any(not e or e["mask"] != "ff" for e in group) or any(
            e["pc"] != "3e55"
            or e["stack"][:2] != ["3e80", "3f90"]
            or e["step"] >= following["step"]
            for e, following in itertools.pairwise(group)
        ):
            continue
        raw = bytes(e["byte"] for e in group)
        var = bound[0]
        key = (var["tag"], base)
        value = number(raw)
        yield {
            "name": var["name"],
            "tag": var["tag"],
            "address": base,
            "step": event["step"],
            "before": values.get(key),
            "value": value,
            "hex": raw.hex(),
            "stores": group,
            "kind": {"3279": "increment", "3bf8": "assignment"}.get(
                event["stack"][1], "store"
            ),
        }
        values[key] = value
        for i in range(base, address + 1):
            del recent[i]


def token_text(data, start, end, names):
    text = ""
    pos = start
    while pos < end:
        c = data[pos]
        ref = int.from_bytes(data[pos : pos + 2], "big")
        if ref in names and pos + 2 <= end:
            text += names[ref]
            pos += 2
        elif c == 0x8D and pos + 1 < end and 48 <= data[pos + 1] <= 57:
            pos += 1
        elif 0xB0 <= c <= 0xB2:
            text += str(c - 0xB0)
            pos += 1
        elif c == 0xBD:
            text += "="
            pos += 1
        elif c == 0xAD:
            text += "-"
            pos += 1
        elif c in b"0123456789.+-*/() <>=":
            text += chr(c)
            pos += 1
        else:
            return None
    return text.strip() or None


def controls(data, report):
    names = {v["tag"]: v["name"] for v in report["variables"]}
    fields = report["fields"]
    patches = {f["ram"]: f["target"] for f in fields if f["kind"] == "patch"}
    algol = report["language"] == "ALGOL"
    for f in fields:
        p = f["ram"]
        if f["kind"] != "keyword":
            continue
        if data[p] == 0xE3:
            start = p + 1 if algol else p + 2
            stop = data.find(b"\xdb" if algol else b")", start)
            if stop < 0 or (not algol and data[p + 1 : p + 2] != b"\xce"):
                continue
            expr = token_text(data, start, stop, names)
            if not expr:
                continue
            patch = stop + 1
            if patch in patches:
                other = patches[patch]
                has_else = data[other] == 0xDA and other + 1 in patches
                yield {
                    "kind": "if",
                    "ram": p,
                    "condition": expr,
                    "test": stop,
                    "true": patch + 3,
                    "false": other,
                    "else": has_else,
                    "end": patches[other + 1] if has_else else other,
                }
            elif not algol:
                targets = {}
                selectors = []
                pos = patch
                for sign, separator in [
                    ("negative", None),
                    ("zero", 0x98),
                    ("positive", 0x99),
                ]:
                    if separator is not None:
                        if data[pos : pos + 1] != bytes([separator]):
                            break
                        selectors.append(pos)
                        pos += 1
                    label = re.match(rb"[0-9]+", data[pos:])
                    if not label:
                        break
                    pos += len(label[0])
                    target = int.from_bytes(data[pos : pos + 2], "big")
                    if data[target : target + 1] != b"\x87":
                        break
                    targets[sign] = target
                    pos += 2
                if len(targets) == 3 and len(set(targets.values())) == 3:
                    yield {
                        "kind": "arithmetic IF",
                        "ram": p,
                        "condition": expr,
                        "test": stop,
                        "targets": targets,
                        "selectors": selectors,
                        "end": pos,
                    }
        if (algol and data[p] != 0xE2) or (not algol and data[p] != 0xD3):
            continue
        if not algol and not re.match(rb" +[0-9]+..\xa2", data[p + 1 :], re.DOTALL):
            continue
        # The exit patch immediately precedes the body block, unlike list links.
        patch = next(
            (
                i
                for i in patches
                if i > p
                and data[i - 1] == (0xD3 if algol else 0xA1)
                and data[i + 3 : i + 4] == b"\x8b"
            ),
            None,
        )
        if patch is None:
            continue
        body = patch + 3
        assign = next(
            (a for a in fields if a["kind"] == "assignment" and p < a["ram"] < patch),
            None,
        )
        if not assign:
            continue
        start = assign["operator"] + 1
        limit = patch - 1
        if algol:
            separators = {0x92: ",", 0xD0: " STEP ", 0xD1: " UNTIL ", 0xD2: " WHILE "}
        else:
            separators = {0x93: ",", 0x94: ","}
        parts = []
        selectors = []
        pos = start
        while pos <= limit:
            if pos + 2 <= limit and int.from_bytes(data[pos : pos + 2], "big") in names:
                pos += 2
                continue
            if pos == limit or data[pos] in separators:
                text = token_text(data, start, pos, names)
                if text is None:
                    break
                parts.append(text)
                if pos == limit:
                    codes = bytes(data[i] for i in selectors)
                    if algol and not (
                        all(c == 0x92 for c in codes)
                        or codes
                        in (b"\xd0\xd1", b"\xd2", b"\xd0\xd1\x92", b"\x92\xd0\xd1")
                    ):
                        break
                    if not algol and codes not in (b"\x93", b"\x93\x94"):
                        break
                    if patches[patch] <= body:
                        break
                    yield {
                        "kind": "loop",
                        "ram": p,
                        "tag": assign["tag"],
                        "variable": names[assign["tag"]],
                        "spec": "".join(parts),
                        "selectors": selectors,
                        "body": body,
                        "exitPatch": patch,
                        "end": patches[patch],
                    }
                    break
                selectors.append(pos)
                parts.append(separators[data[pos]])
                if data[pos] == 0x92:
                    if patches.get(pos + 1) != body:
                        break
                    pos += 3
                start = pos + 1
            pos += 1


def decisions(structures, reads):
    for control in structures:
        if control["kind"] == "loop":
            continue
        for i, e in enumerate(reads[:-1]):
            if e["ram"] != control["test"]:
                continue
            if control["kind"] == "if":
                if reads[i + 1]["ram"] == control["true"]:
                    outcome = "true"
                    dest = i + 1
                elif [r["ram"] for r in reads[i + 1 : i + 4]] == list(
                    range(e["ram"] + 1, e["ram"] + 4)
                ):
                    outcome = "false"
                    dest = i + 4
                else:
                    continue
                if dest >= len(reads) or reads[dest]["ram"] != control[outcome]:
                    continue
            else:
                dest = i + 1
                while (
                    dest < len(reads)
                    and e["ram"] < reads[dest]["ram"] <= control["end"]
                ):
                    dest += 1
                if dest == len(reads):
                    continue
                outcome = next(
                    (
                        k
                        for k, a in control["targets"].items()
                        if a == reads[dest]["ram"]
                    ),
                    None,
                )
                if not outcome:
                    continue
            yield {
                "ram": control["ram"],
                "condition": control["condition"],
                "outcome": outcome,
                "destination": reads[dest]["ram"],
                "step": e["step"],
                "reads": reads[i : dest + 1],
            }


def saved_cursors(writes, stack_reads):
    """Match low-first pushes with high-first reads from the same two cells."""
    pending = {}
    last = {}
    for e in sorted(writes + stack_reads, key=lambda e: e["step"]):
        addr = e["ram"]
        if e["op"] == "W":
            pending.pop(addr, None)
            pending.pop(addr - 1, None)
            last[addr] = e
            if e["stack"][:2] != ["2172", "21ea"] or e["stack"][2] not in (
                "38b1",
                "3c6b",
            ):
                continue
            low = last.get(addr + 1)
            if low and low["stack"] == ["2164", *e["stack"][1:]]:
                pending[addr] = {
                    "cursor": (e["byte"] << 8) | low["byte"],
                    "writes": [low, e],
                }
        elif e["stack"][0] == "217a" and addr in pending:
            pending[addr]["high"] = e
        elif e["stack"][0] == "2183" and addr - 1 in pending:
            pair = pending.pop(addr - 1)
            high = pair.pop("high", None)
            if high and pair["cursor"] == (high["byte"] << 8) | e["byte"]:
                pair["reads"] = [high, e]
                yield pair


def timeline(structures, reads, updates, accesses=()):
    loops = [s for s in structures if s["kind"] == "loop"]
    active = []
    visits = []
    values = {}
    events = [(e["step"], "cursor", e) for e in reads] + [
        (u["step"], "scalar", u) for u in updates
    ]
    events.extend((e["step"], "array", e) for e in accesses)
    successors = {a["step"]: b for a, b in itertools.pairwise(reads)}
    for _, kind, e in sorted(events, key=lambda entry: entry[0]):
        if kind == "array":
            for visit in active:
                if visit["iterations"]:
                    row = visit["iterations"][-1]
                    if not row.get("closed"):
                        row.setdefault("arrayEvents", []).append(e["step"])
                        e.setdefault("loopCounters", []).append(row["counter"])
            continue
        if kind == "scalar":
            values[e["tag"]] = e
            for visit in active:
                row = visit["iterations"][-1] if visit["iterations"] else None
                if visit["tag"] == e["tag"]:
                    visit["counterStores"].append(e["step"])
                    if row:
                        row["closed"] = True
                elif row and not row.get("closed"):
                    row["updates"].append(e["step"])
            continue
        for loop in loops:
            if e["ram"] == loop["ram"]:
                visit = {
                    "ram": loop["ram"],
                    "tag": loop["tag"],
                    "start": e,
                    "parent": active[-1]["start"]["step"] if active else None,
                    "iterations": [],
                    "counterStores": [],
                }
                active.append(visit)
                visits.append(visit)
        if not active:
            continue
        visit = active[-1]
        loop = next(l for l in loops if l["ram"] == visit["ram"])
        if e["ram"] == loop["body"]:
            counter = values.get(loop["tag"])
            if counter and counter["step"] > visit["start"]["step"]:
                visit["iterations"].append(
                    {"entry": e, "counter": counter["step"], "updates": []}
                )
        elif e["ram"] == loop["exitPatch"] + 2:
            following = successors.get(e["step"])
            if (
                following
                and following["ram"] == loop["end"]
                and e["stack"][-1] == "36fd"
            ):
                visit["exit"] = e
                visit["resume"] = following
                active.pop()
    return visits


def explain(report):
    """Human view. All step references resolve to the JSON event records."""
    by_address = {c["ram"]: c for c in report.get("controls", [])}
    for c in by_address.values():
        pos = f"{c['ram']:04X}"
        if c["kind"] == "loop":
            if report["language"] == "ALGOL":
                heading = f"FOR {c['variable']} := {c['spec']} DO"
            else:
                heading = f"DO {c['variable']} = {c['spec']}"
            yield f"{pos}  {heading}   body {c['body']:04X}   exit {c['end']:04X}"
        elif c["kind"] == "if":
            yield f"{pos}  IF {c['condition']}   true {c['true']:04X}   false {c['false']:04X}"
        else:
            targets = "   ".join(
                f"{sign} {dest:04X}" for sign, dest in c["targets"].items()
            )
            yield f"{pos}  arithmetic IF ({c['condition']})   {targets}"
    if "updates" not in report:
        return
    stores = {e["step"]: e for e in report["updates"]}
    accesses = {e["step"]: e for e in report.get("arrayEvents", [])}
    from .trainer_expressions import operation_text

    detail = {}
    for e in report.get("loads", []):
        detail[e["step"]] = f"read {e['name']} = {e['value']}  RAM {e['address']:04X}"
    for e in report.get("operations", []):
        detail[e["step"]] = operation_text(e)
    for call in report.get("calls", []):
        detail[call["step"]] = f"enter {call['name']} #{call['id']}"
        if "exit" in call:
            detail[call["exit"]] = f"resume after {call['name']} #{call['id']}"
        if "value" in call:
            detail[call["result"]["step"]] = f"return {call['name']} = {call['value']}"
    if stores or accesses or detail:
        yield "Execution timeline" if accesses or detail else "Completed numeric stores"
    for step in sorted(stores.keys() | accesses.keys() | detail.keys()):
        if step in detail:
            yield f"  {step:>9}  {detail[step]}"
            continue
        if step in accesses:
            yield f"  {step:>9}  {accesses[step]['summary']}"
            continue
        u = stores[step]
        yield f"  {u['step']:>9}  {u['kind']:<10} {u['name']} = {u['value'] or '?'}  RAM {u['address']:04X}  {u['hex']}"
    for visit in report.get("loops", []):
        c = by_address[visit["ram"]]
        parent = f"  parent step {visit['parent']}" if visit["parent"] else ""
        yield f"Loop {c['ram']:04X}  step {visit['start']['step']}{parent}"
        if visit.get("savedCursors"):
            yield "  Saved and restored cursors  " + " ".join(
                f"{e['cursor']:04X}" for e in visit["savedCursors"]
            )
        yield f"  Pass  {c['variable']:>6}  Body stores (before → after)"
        for i, row in enumerate(visit["iterations"], 1):
            changes = [stores[s] for s in row["updates"]]
            text = ", ".join(
                f"{u['name']} {u['before'] or '?'} → {u['value'] or '?'}"
                for u in changes
            )
            value = stores[row["counter"]]["value"] or "?"
            if row.get("arrayEvents"):
                text = ", ".join(
                    [accesses[s]["summary"] for s in row["arrayEvents"]]
                    + ([text] if text else [])
                )
            yield f"  {i:4}  {value:>6}  {text or '—'}"
        if "exit" in visit:
            yield f"  Exit through patch {c['exitPatch']:04X} at step {visit['exit']['step']}"
    for d in report.get("decisions", []):
        yield f"  {d['step']:>9}  IF {d['condition']}  {d['outcome']} → {d['destination']:04X}"
        if "taken" in d:
            yield f"             Taken  {d['taken']}    Skipped  {d['skipped']}"
