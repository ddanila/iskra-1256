"""Generate the effect inventory and the edition's independent source register."""

import hashlib
import json
import re
import subprocess
import sys
from collections import Counter
from urllib.parse import quote

import tomllib

from tools.isa_entries import entries
from tools.isa_findings import ERRATA, FINDINGS, PROOFS
from tools.isa_manual import CAT, GLOSSARY, ISA, OUT, ROOT, RULES, inventory

VERSION = tomllib.loads((ISA / "lean/lakefile.toml").read_text())["version"]
TAG = "isa-v" + VERSION
PIN = "6749c4c3f8a7d5751302bee5dd6a17efa2816667"
BASE = f"https://github.com/ddanila/iskra-1256-schematics/blob/{PIN}/"
SOURCES = json.loads((ISA / "sources.json").read_text())
DEST = OUT / "audit"


def source_link(key):
    return BASE + quote(SOURCES[key][0])


def primary(row):
    name = row["mnemonic"]
    if row["form"] == "branch":
        return "BRANCH"
    if row["form"] in ("short", "indirect", "reg", "direct") or name.endswith(".ST"):
        return "RAM"
    return {
        "CALL13": "STACK",
        "RET": "STACK",
        "BANK": "BANK",
        "TABLE": "INDEX",
        "DISPATCH": "INDEX",
        "PAGE": "RAM",
    }.get(name, {"LOG": "LOGIC", "BUS": "BUS", "BCD": "BCD"}.get(row["rule"], "ALU"))


def effects(row):
    name = row["mnemonic"]
    domain = primary(row)
    result = {
        "header": "HEADER",
        "ROM": "INDEX" if domain == "INDEX" else "FETCH",
        "PC": domain if domain in ("STACK", "BRANCH") or name == "DISPATCH" else "FETCH",
        "ACC": domain,
        "W1": domain,
        "W2": domain,
    }
    if row["flags"] == "= =":
        result.update(W1="HOLD", W2="HOLD")
    if name in ("BANK", "CALL13", "RET", "JMP"):
        result["ACC"] = "HOLD"
    if domain == "INDEX" or name == "PAGE":
        result.update(W1="FREE", W2="FREE")
    if domain == "STACK":
        result.update(SP="STACK", STACK="STACK", BANK="STACK")
        if name == "RET":
            result["unmatched"] = "STALE"
    if name == "BANK":
        result["BANK"] = "BANK"
    if name == "DISPATCH":
        result.update(BANK="INDEX", highPage="HIGH")
    if name == "PAGE" or row["form"] == "indirect":
        result["PAGE"] = "RAM"
    if domain == "RAM" and name != "PAGE":
        result.update(EA="RAM", RAM="RAM", absent="LIMIT")
        if not name.startswith("ST"):
            result.update(W1="ALU", W2="ALU")
            if not name.endswith(".ST"):
                result["ACC"] = "ALU"
        if name.endswith(".ST"):
            result["postDecimal"] = "EA"
    if domain == "BCD":
        result.update(RAM="BCD", EA="EA", invalid="DIGIT")
    if domain == "BUS":
        result["bus"] = "BUS"
        for field in {
            "IO": ["DEVICE", "IN", "OUT", "wait"],
            "POLL": ["request", "wait"],
            "XCHG": ["IN", "OUT"],
        }[name]:
            result[field] = "BUS"
    return result


def require(test, reason):
    if not test:
        raise ValueError(f"ISA audit: {reason}")


def validate_sources(full=False):
    pin = subprocess.check_output(["git", "ls-files", "-s", "third_party/schematics"], text=True).split()
    require(pin[1] == PIN, "review sources after updating the schematic pin")
    root = ROOT / "third_party/schematics"
    for key, (path, sha) in SOURCES.items():
        require(re.fullmatch("[0-9a-f]{64}", sha) and path and ".." not in path, key)
        if full or (root / ".git").exists():
            require(hashlib.sha256((root / path).read_bytes()).hexdigest() == sha, key)


def register():
    proofs = (ISA / "lean/Iskra/Proofs.lean").read_text()
    make = "\n".join(p.read_text() for p in [ROOT / "Makefile", *sorted((ROOT / "mk").glob("*.mk"))])
    findings = {}
    for key, (grade, extent, sheets, path, models, target, probe) in FINDINGS.items():
        require(
            grade in GLOSSARY
            and grade in {"Schematic-derived", "Inferred", "Unresolved", "Emulator policy", "Documented"}
            and extent in ("traced", "partial", "conflicting", "unsupported"),
            key,
        )
        # This edition has no instrument captures. A model result cannot be
        # promoted to Measured without a separate measurement record.
        require(sheets and set(sheets.split()) <= SOURCES.keys() and path and models and probe, key)
        require(re.search(rf"^[^#\n:]*\b{target}\b[^\n:]*:", make, re.MULTILINE), target)
        names = PROOFS.get(key, "").split()
        for name in names:
            require(f"theorem {name} " in proofs, name)
        findings[key] = {
            "class": grade,
            "coverage": extent,
            "drawings": sheets.split(),
            "circuit": path,
            "models": models,
            "command": "make " + target,
            "probe": probe,
            "theorems": names,
        }
    operations = {}
    counts = Counter()
    for r in entries():
        mapping = effects(r)
        require({"ACC", "W1", "W2", "ROM", "header", "PC"} <= mapping.keys(), r["id"])
        for topic in mapping.values():
            counts[findings[topic]["coverage"]] += 1
        operations[r["id"]] = {
            k: r[k] for k in ("syntax", "pattern", "length", "rule", "reads", "effect", "pc", "flags")
        } | {"effects": mapping}
    table = inventory()
    codes = {}
    for op in range(256):
        raw = f"{op:02X}"
        if op in table:
            codes[raw] = {"kind": "listed", "entry": table[op]["id"]}
        elif raw in CAT["aliases"]:
            codes[raw] = {
                "kind": "experimental",
                "mate": CAT["aliases"][raw],
                "finding": "DECODE",
                "entry": table[int(CAT["aliases"][raw], 16)]["id"],
            }
        else:
            require(raw in CAT["unresolved"], raw)
            codes[raw] = {"kind": "unassigned", "finding": "GAPS"}
    require(
        len({e[0] for e in ERRATA}) == len(ERRATA) and all(e[1] in findings for e in ERRATA), "errata"
    )
    referenced = {k for row in operations.values() for k in row["effects"].values()}
    require(referenced | {"RESET", "DECODE", "GAPS"} == set(findings), "orphan or missing finding")
    return {
        "version": VERSION,
        "schematics": PIN,
        "sources": {k: {"url": source_link(k), "sha256": v[1]} for k, v in SOURCES.items()},
        "rules": RULES,
        "findings": findings,
        "reset": "RESET",
        "entries": operations,
        "codes": codes,
        "coverage": counts,
        "errata": [
            dict(zip(("id", "finding", "kind", "text", "action"), e, strict=True)) for e in ERRATA
        ],
    }


def main():
    task = sys.argv[1]
    validate_sources(task == "full")
    audit = register()
    DEST.mkdir(parents=True, exist_ok=True)
    (DEST / "register.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n")
    if task != "check":
        kinds = ["control", "flags", "decimal"] + (["sweep"] if task == "full" else [])
        results = {k: json.loads((DEST / (k + ".json")).read_text()) for k in kinds}
        report = {
            "version": VERSION,
            "mode": task,
            "coverage": audit["coverage"],
            "observations": results,
            "proposed_board_tests": {k: f["probe"] for k, f in audit["findings"].items()},
            "errata": audit["errata"],
        }
        (DEST / "errata.json").write_text(
            json.dumps(audit["errata"], ensure_ascii=False, indent=2) + "\n"
        )
        (DEST / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
        lines = ["# ISA " + VERSION + " · " + task, "", "| Entry | Classified effects |", "|---|---|"]
        for key, row in audit["entries"].items():
            labels = [
                f"{effect} → {topic} ({audit['findings'][topic]['coverage']})"
                for effect, topic in row["effects"].items()
            ]
            lines.append(f"| {key} {row['syntax']} | {', '.join(labels)} |")
        lines.extend(["", "## Unlisted bytes", ""])
        for raw, code in audit["codes"].items():
            if code["kind"] != "listed":
                lines.append(
                    f"- {raw} · {code['kind']} · {code['finding']} {code.get('entry', '')}".rstrip()
                )
        lines.extend(["", "## Errata and open questions", ""])
        for e in audit["errata"]:
            lines.append(
                f"- [{e['id']} · {e['kind']}](#{e['finding'].lower()}--{audit['findings'][e['finding']]['class'].lower().replace(' ', '-')}) {e['text']} {e['action']}"
            )
        for key, f in audit["findings"].items():
            lines.extend(
                [
                    "",
                    "## " + key + " · " + f["class"],
                    "",
                    " · ".join(f"[{key}]({source_link(key)})" for key in f["drawings"]),
                    "",
                    f["circuit"],
                    "",
                    f["models"],
                    "",
                    f["probe"],
                    "",
                    f"`{f['command']}`",
                ]
            )
        (DEST / "coverage.md").write_text("\n".join(lines) + "\n")
    print("ISA", VERSION, task, dict(audit["coverage"]))


if __name__ == "__main__":
    main()
