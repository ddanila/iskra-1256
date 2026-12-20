"""Translated unit boundaries, declaration links and observed invocation lifetimes."""

import re

from .trainer_control import number

HEADING = re.compile(
    rb"([\xf7\xf8\xf9]) +([A-Z][A-Z0-9]*)([\x84\x85])(.)(..)\x8a(..)", re.DOTALL
)
FORMAL = re.compile(rb"([A-Z][A-Z0-9]*)([\x82\x83])(.)(..)", re.DOTALL)


def word(b):
    return int.from_bytes(b, "big")


def headings(data):
    for m in HEADING.finditer(data, 0xA8):
        tag = m.start(3)
        limit = int.from_bytes(m[6], "little")
        control = m[4][0]
        external = bool(control & 64)
        if not m.end() < limit <= len(data):
            continue
        pos = m.end()
        params = []
        if control & 15:
            if data[pos] != 40:
                continue
            pos += 1
            for i in range(control & 15):
                f = FORMAL.match(data, pos, limit)
                if (
                    not f
                    or f.end() >= limit
                    or data[f.end()] != (41 if i + 1 == control & 15 else 0xAC)
                ):
                    break
                params.append(
                    {
                        "name": f[1].decode(),
                        "tag": f.start(2),
                        "type": {0: "INTEGER", 16: "REAL", 32: "BOOLEAN"}.get(
                            f[3][0] & 48
                        ),
                        "array": f[2] == b"\x83",
                        "link": word(f[4]),
                        "control": f[3][0],
                        "mode": "name" if f[3][0] & 128 else "value",
                    }
                )
                pos = f.end() + 1
        if len(params) != control & 15:
            continue
        entry = data.find(b"\x80\x80" if m[1] != b"\xf7" else b"\x80\0", pos, limit)
        if m[1] != b"\xf7" and data[limit : limit + 2] == b"\x80\x80":
            entry = limit
            limit = len(data) - 1
        if entry < 0 and not external:
            continue
        yield {
            "name": m[2].decode(),
            "tag": tag,
            "start": m.start(),
            "language": "ALGOL" if m[1] == b"\xf7" else "FORTRAN",
            "kind": "function"
            if m[3] == b"\x84"
            else "subroutine"
            if m[1] == b"\xf8"
            else "procedure",
            "parameters": params,
            "control": control,
            "link": word(m[5]),
            "entry": None if external else entry,
            "end": limit,
        }


def arguments(data, pos):
    depth = 0
    start = pos + 1
    args = []
    for i in range(start, len(data)):
        c = data[i]
        if c in (0xA8, 40, 0xCD, 91):
            depth += 1
        elif c in (41, 93):
            if depth == 0:
                return i + 1, [*args, [start, i]]
            depth -= 1
        elif not depth and c == 0xAC:
            args.append([start, i])
            start = i + 1
        elif c in (0x21, 0x3B, 0xA1):
            break


def layout(data, report):
    procs = list(headings(data))
    units = [{"start": 0xA8, "language": report["language"], "kind": "main"}]
    for p in procs:
        if data[p["start"] - 2 : p["start"]] == b"$!":
            units[-1]["end"] = p["start"] - 1
            units.append(
                {
                    "start": p["start"],
                    "language": p["language"],
                    "kind": p["kind"],
                    "tag": p["tag"],
                }
            )
        p["locals"] = [
            v["tag"]
            for v in report["variables"]
            if p["entry"] and p["entry"] < v["tag"] < p["end"]
        ]
    units[-1]["end"] = len(data)
    sites = []
    for p in procs:
        target = p["tag"] if p["entry"] else p["link"]
        if not any(t["tag"] == target and t["entry"] for t in procs):
            continue
        for found in re.finditer(re.escape(p["tag"].to_bytes(2, "big")), data[0xA8:]):
            i = found.start() + 0xA8
            if any(q["start"] <= i < (q["entry"] or q["end"]) for q in procs):
                continue
            end = i + 2
            args = []
            if p["parameters"]:
                if data[end : end + 1] != b"\xa8":
                    continue
                parsed = arguments(data, end)
                if not parsed:
                    continue
                end, args = parsed
                if len(args) != len(p["parameters"]):
                    continue
            elif data[end : end + 1] in (b"\xdd", b"="):
                continue
            sites.append(
                {
                    "ram": i,
                    "end": end,
                    "arguments": args,
                    "tag": target,
                    "name": p["name"],
                }
            )
    # A subsequent FORTRAN CALL can reference the first CALL's link
    # instead of the definition. Accept only the explicit CALL token.
    for site in list(sites):
        if data[site["ram"] - 3 : site["ram"] - 1] != b"\xfc ":
            continue
        for match in re.finditer(
            b"\xfc " + re.escape(site["ram"].to_bytes(2, "big")), data
        ):
            pos = match.end()
            parsed = arguments(data, pos) if data[pos : pos + 1] == b"\xa8" else None
            if parsed and len(parsed[1]) == len(site["arguments"]):
                sites.append(
                    {
                        **site,
                        "ram": pos - 2,
                        "via": site["ram"],
                        "end": parsed[0],
                        "arguments": parsed[1],
                    }
                )
    report.update(
        units=units, procedures=procs, callSites=sorted(sites, key=lambda s: s["ram"])
    )


def pop(events, caller):
    pair = [e for e in events if e["stack"][1:2] == [caller]]
    if len(pair) != 2:
        return None
    h, l = pair
    if (
        h["ram"] + 1 != l["ram"]
        or h["stack"][0] != "217a"
        or l["stack"][0] != "2183"
        or h["mask"] != "ff"
        or l["mask"] != "ff"
        or h["step"] >= l["step"]
    ):
        return None
    return word(bytes([h["byte"], l["byte"]]))


def bindings(proc, run, start, stop):
    modes = [
        s for s in run["samples"] if start < s["step"] < stop and s["pc"] == "3b9a"
    ]
    links = [
        e
        for e in run["writes"]
        if start < e["step"] < stop and e["stack"][1:2] == ["3ca6"]
    ]
    params = proc["parameters"]
    if len(modes) != len(params) or len(links) != 2 * len(params):
        return []
    result = []
    previous = start
    for i in reversed(range(len(params))):
        param = params[i]
        j = 2 * (len(params) - 1 - i)
        high, low = links[j : j + 2]
        reads = [
            e
            for e in run["stackReads"]
            if previous < e["step"] < high["step"] and e["stack"][1] in ("3c9a", "3c9e")
        ]
        previous = low["step"]
        actual = pop(reads, "3c9a")
        formal = pop(reads, "3c9e")
        mode = modes[i]
        if (
            actual is None
            or not 0xA8 <= actual < 4096
            or len(reads) != 4
            or reads[1]["ram"] + 1 != reads[2]["ram"]
            or high["step"] >= low["step"]
            or formal != param["tag"]
            or high["ram"] != formal + 2
            or low["ram"] != formal + 3
            or high["mask"] != "ff"
            or low["mask"] != "ff"
            or actual != high["byte"] * 256 + low["byte"]
            or mode["control"] != param["control"]
            or mode["step"] >= reads[0]["step"]
        ):
            return []
        result.append(
            {
                **param,
                "address": actual,
                "storage": "indirect"
                if mode["named"] and param["mode"] == "name"
                else "private",
                "selection": mode,
                "stackReads": reads,
                "linkWrites": [high, low],
            }
        )
    return result[::-1]


def frames(report):
    run = report["execution"]
    reads = run["cursorEvents"]
    entries = {p["entry"]: p for p in report["procedures"] if p["entry"]}
    active = []
    calls = []
    for e in reads:
        if e["stack"][1] != "290c":
            continue
        if active and e["ram"] == active[-1]["resume"]:
            # Lookahead can read the very same delimiter in a deeper call.
            # Only a fresh pair of stack pops can retire this frame.
            call = active[-1]
            since = max([call["step"]] + [c["exit"] for c in calls if "exit" in c])
            stack = [
                s
                for s in run["stackReads"]
                if since < s["step"] < e["step"] and s["stack"][1] == "3a08"
            ]
            if len(stack) >= 2:
                pair = stack[-2:]
                writes = [
                    w
                    for w in run["writes"]
                    if call["step"] < w["step"] < pair[0]["step"]
                    and w["stack"][1] == "3623"
                    and w["ram"] in [v["ram"] for v in pair]
                ]
                if (
                    pop(pair, "3a08") == e["ram"] + 1
                    and len(writes) == 2
                    and all(
                        w["ram"] == r["ram"]
                        and w["byte"] == r["byte"]
                        and w["mask"] == "ff"
                        for w, r in zip(writes[::-1], pair)
                    )
                ):
                    active.pop()
                    call.update(
                        exit=e["step"], returnReads=pair, cursorSave=writes, resumed=e
                    )
                    returned = [
                        s
                        for s in run["samples"]
                        if pair[-1]["step"] < s["step"] < e["step"]
                        and s["pc"] == "3a23"
                    ]
                    if returned and call["kind"] == "function":
                        call["result"] = returned[-1]
                    continue
        p = entries.get(e["ram"])
        if not p or e["byte"] != 128:
            continue
        prior = [r for r in reads if r["step"] < e["step"] and r["stack"][1] == "290c"]
        if not prior:
            continue
        # A blank between a nullary call and END is consumed before
        # saving the resume cursor. Require consecutive observed bytes.
        end = prior[-1]["ram"]
        for prev in reversed(prior[:-1]):
            if prev["byte"] != 32 or prev["ram"] != end - 1:
                break
            end -= 1
        sites = [
            s for s in report["callSites"] if s["tag"] == p["tag"] and s["end"] == end
        ]
        if len(sites) != 1:
            continue
        site = sites[0]
        origin = next((r for r in reversed(prior) if r["ram"] == site["ram"]), None)
        if not origin:
            continue
        since = max(
            [origin["step"]]
            + [v["exit"] for v in calls if "exit" in v and v["step"] > origin["step"]]
        )
        bound = bindings(p, run, since, e["step"])
        call = {
            "id": len(calls) + 1,
            "parent": active[-1]["id"] if active else None,
            "step": e["step"],
            "entry": e,
            "name": p["name"],
            "tag": p["tag"],
            "kind": p["kind"],
            "site": site["ram"],
            "resume": prior[-1]["ram"],
            "bindings": bound,
            "completeBindings": len(bound) == len(p["parameters"]),
        }
        repeated = next((a for a in reversed(active) if a["tag"] == p["tag"]), None)
        if repeated:
            call["reentryOf"] = repeated["id"]
        calls.append(call)
        active.append(call)
    return calls


def samples(path):
    for line in path.read_text().splitlines():
        (
            step,
            pc,
            acc,
            cursor,
            top,
            parent,
            x,
            y,
            boolean,
            digits,
            selector,
            flags,
            named,
            count,
            index,
            carry,
        ) = line.split()
        width = int(digits, 16) // 2

        def decode(raw, width=width):
            return (
                number(bytes.fromhex(raw[: 2 * width] + raw[-2:]))
                if width in (3, 6)
                else None
            )

        yield {
            "step": int(step),
            "pc": pc,
            "acc": int(acc, 16),
            "cursor": int(cursor, 16),
            "stack": [top, parent],
            "x": decode(x),
            "y": decode(y),
            "rawX": x,
            "rawY": y,
            "boolean": int(boolean, 16),
            "digits": width * 2,
            "selector": selector,
            "control": int(flags, 16),
            "named": int(named, 16),
            "count": int(count, 16),
            "index": int(index, 16),
            "carry": bool(int(carry)),
        }


def owner(report, step):
    return next(
        (
            c["id"]
            for c in reversed(report["calls"])
            if c["step"] <= step < c.get("exit", -1)
        ),
        None,
    )


def link(run, tag, initial, step):
    pair = bytearray(initial.to_bytes(2, "big"))
    for w in run["writes"]:
        if w["step"] >= step:
            break
        if tag + 2 <= w["ram"] < tag + 4:
            if w["mask"] != "ff":
                return None
            pair[w["ram"] - tag - 2] = w["byte"]
    return word(pair)


def attach(report, width):
    from .trainer_control import completed_stores

    run = report["execution"]
    report["calls"] = frames(report)
    for c in report["calls"]:
        p = next(p for p in report["procedures"] if p["tag"] == c["tag"])
        c["language"] = p["language"]
        if "exit" not in c:
            continue
        for binding in c["bindings"]:
            target = next(
                (
                    v
                    for v in report["variables"] + report["arrays"]
                    if v["tag"] == binding["address"]
                ),
                None,
            )
            if binding["storage"] == "private":
                if binding["mode"] == "name":
                    # An expression passed by name receives a synthetic $82 tag.
                    tag = binding["address"]
                    descriptor = [
                        w
                        for w in run["writes"]
                        if binding["selection"]["step"] < w["step"] < c["step"]
                        and tag <= w["ram"] < tag + 4
                    ]
                    if (
                        len(descriptor) == 4
                        and descriptor[0]["byte"] == 0x82
                        and all(
                            e["ram"] == tag + i
                            and e["mask"] == "ff"
                            and e["stack"][1] == pc
                            for i, (e, pc) in enumerate(
                                zip(descriptor, ("3bab", "3baf", "3bb3", "3bb3"))
                            )
                        )
                    ):
                        binding["temporary"] = descriptor
                        binding["effective"] = word(
                            bytes(e["byte"] for e in descriptor[2:])
                        )
                else:
                    binding["effective"] = binding["address"]
            elif target:
                binding["actual"] = target["name"]
                binding["effective"] = (
                    target.get("base")
                    if binding["array"]
                    else link(run, target["tag"], target["link"], c["step"])
                )
            if binding["array"] and target and "base" in target:
                # The formal has a separate bounds table, but shares its caller's data.
                tag = binding["link"]
                writes = [
                    w
                    for w in run["writes"]
                    if c["step"] < w["step"] < c["exit"]
                    and w["stack"][1] == "3828"
                    and w["ram"] in (tag + 7, tag + 8)
                ]
                if (
                    len(writes) == 2
                    and [w["ram"] for w in writes] == [tag + 7, tag + 8]
                    and all(w["mask"] == "ff" for w in writes)
                ):
                    binding["table"] = word(bytes(w["byte"] for w in writes))
                    binding["tableWrites"] = writes
        if p["kind"] == "function":
            stores = list(completed_stores([p], run["writes"], width))
            c["resultStores"] = [
                s for s in stores if owner(report, s["step"]) == c["id"]
            ]
            result = c.get("result")
            if result and c["resultStores"]:
                store = c["resultStores"][-1]
                reload = [
                    r
                    for r in run.get("numericReads", [])
                    if store["step"] < r["step"] < result["step"]
                    and r["stack"][1] == "3a23"
                ]
                if (
                    len(reload) == width
                    and all(
                        r["ram"] == store["address"] + i and r["mask"] == "ff"
                        for i, r in enumerate(reload)
                    )
                    and bytes(r["byte"] for r in reload).hex() == store["hex"]
                    and result["x"] is not None
                    and result["x"] == store["value"]
                ):
                    c["resultReads"] = reload
                    c["value"] = result["x"]


def attribute(report):
    for group in (
        "updates",
        "arrayEvents",
        "decisions",
        "loops",
        "operations",
        "loads",
    ):
        for e in report.get(group, []):
            step = e["start"]["step"] if group == "loops" else e["step"]
            frame = owner(report, step)
            if frame:
                e["frame"] = frame
                call = report["calls"][frame - 1]
                if "address" in e:
                    bindings = [
                        b
                        for b in call["bindings"]
                        if (
                            b["array"]
                            and group == "arrayEvents"
                            and b["address"] == e["tag"]
                            and b.get("table") == e["checks"][0]["reads"][0]["ram"]
                        )
                        or (not b["array"] and b.get("effective") == e["address"])
                    ]
                    if len(bindings) == 1:
                        e["formal"] = bindings[0]["name"]
                if (
                    group == "updates"
                    and e["tag"]
                    in next(
                        p["locals"]
                        for p in report["procedures"]
                        if p["tag"] == call["tag"]
                    )
                    and not any(
                        u["tag"] == e["tag"]
                        and u.get("frame") == frame
                        and u["step"] < step
                        for u in report["updates"]
                    )
                ):
                    e["before"] = None


def describe(report):
    if report.get("procedures"):
        for u in report["units"]:
            yield f"{u['start']:04X}–{u['end'] - 1:04X}  {u['language']} {u['kind']} unit"
    for p in report.get("procedures", []):
        args = ", ".join(f"{a['name']} by {a['mode']}" for a in p["parameters"])
        yield f"{p['tag']:04X}  {p['language']} {p['kind']} {p['name']}({args})"
    for site in report.get("callSites", []):
        note = ""
        if "calls" in report and not any(
            c["site"] == site["ram"] for c in report["calls"]
        ):
            note = "  no observed entry"
        yield f"{site['ram']:04X}  call site {site['name']} → {site['tag']:04X}{note}"
    for c in report.get("calls", []):
        yield f"Call #{c['id']}  {c['name']} at {c['site']:04X}  parent {c['parent'] or 'main'}  step {c['step']}"
        if not c["completeBindings"]:
            yield "  Unresolved argument binding"
        for b in c["bindings"]:
            addr = b.get("effective")
            yield (
                f"  {b['name']} by {b['mode']}  {b.get('actual', b['storage'])}  RAM "
                + (f"{addr:04X}" if addr is not None else "?")
                + (f"  value {b['value']}" if "value" in b else "")
            )
            if "linkPath" in b:
                path = " → ".join(f"{tag:04X}" for tag in b["linkPath"])
                yield f"    Links {path}"
        for slot in c.get("localCells", []):
            addr = slot.get("address")
            yield f"  Local {slot['name']} tag {slot['tag']:04X}  RAM " + (
                f"{addr:04X}" if addr is not None else "?"
            )
        if "exit" in c:
            value = f"  result {c['value']}" if "value" in c else ""
            yield f"  Resume {c['resume']:04X} at step {c['exit']}{value}"
        else:
            yield "  Return unresolved"
