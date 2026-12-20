"""Correlate trainer pointer checkpoints with bindings and local numeric cells."""

from .trainer_control import number
from .trainer_invocations import link


def checkpoints(path):
    with path.open() as stream:
        for line in stream:
            step, pc, target, w2, stack, workspace, caller, parent = line.split()
            yield {
                "step": int(step),
                "pc": pc,
                "next": target,
                "w2": bool(int(w2)),
                "stack": int(stack, 16),
                "workspace": int(workspace, 16),
                "caller": caller,
                "parent": parent,
            }


def gap(row):
    return row["stack"] - row["workspace"]


def memory(rows):
    peak = min(rows, key=gap)
    return {
        "start": rows[0],
        "last": rows[-1],
        "peak": peak,
        "minimumGap": gap(peak),
        "workspaceHigh": max(r["workspace"] for r in rows),
        "stackLow": min(r["stack"] for r in rows),
    }


def accesses(run, base, size, start, stop):
    # Accesses describe physical bytes. Aliased formals can share the
    # same evidence. Scratch writes outside the activation are excluded.
    return sorted(
        (
            e
            for events in (run["writes"], run["numericReads"])
            for e in events
            if start <= e["step"] < stop and base <= e["ram"] < base + size
        ),
        key=lambda e: e["step"],
    )


def local_cells(report, call, width, stop):
    run = report["execution"]
    for v in report["variables"] + report["arrays"]:
        # Nested procedure ranges overlap. The innermost declaration wins.
        scopes = [
            p
            for p in report["procedures"]
            if p["entry"] and p["entry"] < v["tag"] < p["end"]
        ]
        if not scopes or max(scopes, key=lambda p: p["entry"])["tag"] != call["tag"]:
            continue
        tag = v["tag"]
        slot = {"name": v["name"], "tag": tag}
        since = call["step"]
        if "bounds" in v:
            if "base" not in v:
                yield slot
                continue
            base = v["base"]
            size = v["storageBytes"]
            slot.update(boundsAddress=v["boundsAddress"], allocation=v["allocation"])
        else:
            writes = [
                w
                for w in run["writes"]
                if call["step"] <= w["step"] < stop and w["ram"] in (tag + 2, tag + 3)
            ]
            if writes:
                if len(writes) != 2 or [
                    (w["ram"], w["mask"], w["stack"][1]) for w in writes
                ] != [(tag + 2, "ff", "331c"), (tag + 3, "ff", "331c")]:
                    yield slot
                    continue
                slot["allocation"] = writes
                since = writes[-1]["step"] + 1
            base = link(run, tag, v["link"], stop)
            size = width
        if (
            base is None
            or base
            < next(r["end"] for r in report["regions"] if r["kind"] == "translated")
            or base + size > 4096
        ):
            yield slot
            continue
        events = accesses(run, base, size, since, stop)
        slot.update(address=base, size=size, accesses=events)
        for event in events:
            if event["op"] == "R":
                slot.setdefault("firstRead", event)
            elif event["stack"][1] == "330b":
                slot.setdefault("initialization", event)
            elif event["stack"][1] == "3f90":
                slot.setdefault("firstStore", event)
        if "exit" in call:
            slot["aboveWorkspaceOnReturn"] = base >= call["memory"]["last"]["workspace"]
        yield slot


def resolve(report, call, binding):
    """Follow a named actual through active enclosing formals only."""
    chain = [binding["tag"]]
    b = binding
    while b["storage"] == "indirect":
        tag = b["address"]
        if tag in chain:
            return chain, None
        chain.append(tag)
        if "effective" in b:
            break
        if not call["parent"]:
            return chain, None
        call = report["calls"][call["parent"] - 1]
        b = next((x for x in call["bindings"] if x["tag"] == tag), None)
        if b is None:
            return chain, None
    return chain, b.get("effective")


def attach(report, width):
    run = report["execution"]
    rows = run["memoryEvents"]
    report["memory"] = memory(rows)
    for key in ("failure", "predictedDemand", "predictedGap"):
        if key in run.get("memoryEvidence", {}):
            report["memory"][key] = run["memoryEvidence"][key]
    last = max(
        [rows[-1]["step"]] + [a["step"] for a in run["writes"] + run["numericReads"]]
    )
    by_step = {r["step"]: r for r in rows}
    for call in report["calls"]:
        end = call.get("exit", last + 1)
        window = [r for r in rows if call["step"] <= r["step"] <= end]
        if (
            not window
            or window[0]["step"] != call["step"]
            or ("exit" in call and window[-1]["step"] != end)
        ):
            raise ValueError("cursor and memory trace disagree")
        stats = call["memory"] = memory(window)
        origin = next(
            e["step"]
            for e in reversed(run["cursorEvents"])
            if e["step"] < call["step"]
            and e["ram"] == call["site"]
            and e["stack"][1] == "290c"
        )
        if origin not in by_step:
            raise ValueError("missing call site checkpoint")
        stats["before"] = by_step[origin]
        if "exit" in call:
            returns = [r for r in window if r["pc"] == "3a11"]
            if returns:
                stats["restored"] = returns[-1]
        call["localCells"] = list(local_cells(report, call, width, end))
        for b in call["bindings"]:
            chain, addr = resolve(report, call, b)
            b["linkPath"] = chain
            first = b["linkWrites"][0]["step"]
            b["previousLink"] = link(run, b["tag"], b["link"], first)
            if "exit" in call:
                b["linkOnReturn"] = link(run, b["tag"], b["link"], end)
            b["linkHistory"] = [
                w
                for w in run["writes"]
                if first <= w["step"] < end and w["ram"] in (b["tag"] + 2, b["tag"] + 3)
            ]
            if addr is None:
                continue
            b["effective"] = addr
            size = width
            if b["array"]:
                size = next(
                    (
                        a["storageBytes"]
                        for a in report["arrays"]
                        if a.get("base") == addr
                    ),
                    0,
                )
            b["accesses"] = accesses(run, addr, size, call["step"], end)
            if b["storage"] == "private":
                writes = accesses(
                    run, addr, width, b["selection"]["step"], call["step"]
                )
                copy = {
                    w["ram"]: w for w in writes if w["op"] == "W" and w["mask"] == "ff"
                }
                if len(copy) == width:
                    b["copy"] = [copy[addr + i] for i in range(width)]
                    b["copiedValue"] = number(bytes(e["byte"] for e in b["copy"]))
