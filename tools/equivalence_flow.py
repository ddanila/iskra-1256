"""Circular stack contracts and ordered reader transactions."""

import json
import subprocess
from pathlib import Path

STACK = {**dict.fromkeys(range(32), "call"), 49: "bank", 57: "bank", 51: "ret", 59: "ret"}
LOOKUP = {38: "table", 48: "dispatch", 56: "dispatch"}
OPS = STACK | LOOKUP


# Edits of functional.c that a proof must reject, with the failing property.
FAULTS = [
    ("offset", 48, "2 + m->acc", "1 + m->acc", "reads"),
    ("alias", 56, "iskra_program_byte(m,next) > 63", "iskra_program_byte(m,next) > 64", "retirement"),
    ("table", 38, "page | m->acc", "page | (m->acc ^ 1)", "reads"),
    ("push", 0, "stack[m->sp] = (uint16_t)next", "stack[(m->sp+15)&15] = (uint16_t)next", "slots"),
    ("carry", 0, "stack[m->sp] = (uint16_t)next", "stack[m->sp] = pc+2", "slots"),
    ("bank", 49, "(pc & 0x2000) ^", "m->bank ^", "control"),
    ("live", 59, "m->written &= ~", "m->written |= ", "slots"),
    ("stale", 59, "if (!(m->written & (1u << m->sp)))", "if (0)", "retirement"),
    ("restore", 59, "next = m->stack[m->sp]", "next = m->stack[m->sp]+1", "control"),
]
CARD_FAULTS = [
    ("card", 48, "return s->bytes[address-ISKRA_CARD_BASE]", "return m->image[address]", "reads"),
]


def label(op, card=False):
    return ("c-card-" if card else "c-flow-") + ("call" if op < 32 else f"{op:02x}")


def prove(item, core, cbmc, evidence, op, source=None, fault=None, card=False):
    cmd = [
        cbmc,
        "cosim/equivalence_flow.c",
        source or core / "functional.c",
        core / "keyboard.c",
        f"-I{core}",
        f"-DOP={op}",
        *(["-DCARD"] if card else []),
        "--unwind",
        "1",
        "--arrays-uf-always",
        "--no-array-field-sensitivity",
        "--slice-formula",
        "--json-ui",
    ]
    item["solver"] = "CBMC SAT"
    for witness in [False] if fault else [False, True]:
        extra = ["--cover", "cover", "-DWITNESS"] if witness else ["--unwinding-assertions"]
        run = subprocess.run(cmd + extra, check=False, capture_output=True, timeout=100)
        suffix = ".reach.json" if witness else ".json"
        (evidence / (item["name"] + suffix)).write_bytes(run.stdout)
        messages = json.loads(run.stdout)
        if witness:
            goals = [g for m in messages for g in m.get("goals", [])]
            need = {"call": 35, "bank": 2, "ret": 3, "table": 5, "dispatch": 7}[OPS[op]]
            if run.returncode or len(goals) != need or any(g["status"] != "satisfied" for g in goals):
                raise ValueError(f"unreachable path for {op:02x}")
            item["witnesses"] = need
        else:
            props = [p for m in messages for p in m.get("result", [])]
            failed = {p["description"] for p in props if p["status"] != "SUCCESS"}
            required = {"control", "slots", "reads", "frame", "retirement"} | ({"card"} if card else set())
            if fault:
                if run.returncode != 10 or fault not in failed:
                    raise ValueError(f"missed {fault} mutation")
            elif run.returncode or failed or not required.issubset(p["description"] for p in props):
                raise ValueError(f"flow {op:02x} {failed} {run.stderr}")
            item["properties"] = sorted(required)


def checks(check, task, core, cbmc, evidence):
    if task in ("report", "ci", "c"):
        for op in OPS:
            if not 0 < op < 32:
                check(label(op), prove, core, cbmc, evidence, op)
                check(label(op, True), prove, core, cbmc, evidence, op, None, None, True)
    if task in ("report", "ci", "rtl"):
        check("rtl-flow", components)
        check("rtl-lookup", lookup_components)
    if task in ("report", "negative"):
        from tools.equivalence import replace_once

        for card, (name, op, old, new, fault) in [(False, f) for f in FAULTS] + [(True, f) for f in CARD_FAULTS]:
            path = evidence.parent / f"fault-flow-{name}.c"
            path.write_text(replace_once((core / "functional.c").read_text(), old, new))
            check("reject-flow-" + name, prove, core, cbmc, evidence, op, path, fault, card)


def components(item):
    from tools.rtl_formal import flow_lec

    root = Path("build/equivalence/flow")
    root.mkdir(exist_ok=True, parents=True)
    item.update(flow_lec(root))


def lookup_components(item):
    from tools.rtl_formal import lookup_lec

    root = Path("build/equivalence/lookup")
    root.mkdir(exist_ok=True, parents=True)
    item.update(lookup_lec(root))
