"""Generate a per-encoding index of solver results and retired firmware bytes."""
from collections import Counter
import json
from pathlib import Path

from tools import equivalence_flow as flow, rattle
from tools.equivalence import CORE, EVIDENCE, digest
from tools.equivalence_memory import opcodes
from tools.equivalence_decimal import OPS as DECIMAL
from tools.equivalence_reference import SELECTORS
from tools.logic_manual import encodings

ALIASES = {0x33, 0x37, 0x38, 0x39, 0x3d, 0x3e}
UNRESOLVED = {0x2a, 0x2b, 0x32, 0x34, 0x3a, 0x3c}
LAYERS = ("antt", "rattle", "c", "rtl")


def firmware(core):
    folder = Path("build/isa-profile")
    manifest = folder / "provenance.json"
    if not manifest.exists():
        return None, None
    from tools.isa_profile import profile_hashes
    provenance = json.loads(manifest.read_text())
    try:
        if provenance != dict(core=core, hashes=profile_hashes()):
            return None, "stale"
    except FileNotFoundError:
        return None, "incomplete"
    counts = [dict(p7=0, trainer=0) for _ in range(256)]
    for session in json.loads((folder / "sessions.json").read_text()).values():
        image = "p7" if session["group"] == "П7" else "trainer"
        for key, n in session["counts"].items():
            counts[int(key.split()[0], 16)][image] += n
    return counts, provenance


def local_evidence(report):
    result = {}
    for key in ("decimal-invalid", "decimal-firmware"):
        path = EVIDENCE / f"{key}.json"
        if path.exists():
            evidence = json.loads(path.read_text())
            if (evidence["iskra"] == report["iskra"] and evidence["core"] == report["core"] and
                    all(Path(p).is_file() and digest(Path(p)) == value
                        for p, value in evidence["hashes"].items())):
                result[key] = dict(file=path.name, sha256=digest(path))
    return result


def rows(report, counts):
    verdicts = {check["name"]: check["status"] for check in report["checks"]}
    families = opcodes()
    labels = encodings()
    if set(range(256)) - labels.keys() != ALIASES | UNRESOLVED:
        raise ValueError("review raw opcode classification against the manual")
    for op in range(256):
        name = families.get(op)
        raw = f"{op:02x}"
        canonical = op ^ 8 if op in ALIASES else op
        row = dict(opcode=raw, canonical=f"{canonical:02x}", mnemonic=labels.get(canonical),
                   family=name or ("logic" if SELECTORS.get(op) else "branch" if op in SELECTORS
                                   else "unresolved" if op in UNRESOLVED else "alias" if op in ALIASES else None),
                   firmware=counts[op] if counts else None)
        checks = {layer: [] for layer in LAYERS}
        if op in flow.OPS:
            row["family"] = flow.OPS[op]
            row["domain"] = "14-bit PC, live stack slots, binary bank, ordered fetches and holes"
            checks["antt"] = ["reference"]
            checks["rattle"] = ["reference"] if report["pilot"] else []
            checks["c"] = [flow.label(op), flow.label(op, True)]
            checks["rtl"] = ["rtl-flow"]
            if op in flow.LOOKUP:
                checks["rtl"].append("rtl-lookup")
                row["domain"] = "ordered indexed reads, holes and shared ROM cells"
                if op != 38:
                    row["invalid"] = dict(policy="reject alias" if op == 56 else "characterize high pages")
        elif op in DECIMAL:
            row["family"] = "decimal-add" if canonical == 53 else "decimal-sub"
            row["domain"] = "valid participating digits"
            checks["antt"] = ["reference"]
            checks["rattle"] = ["reference", "decimal-reference"] if report["pilot"] else []
            checks["c"] = ["c-decimal-quotient", "c-decimal-" + raw]
            checks["rtl"] = ["rtl-decimal-pair", "rtl-decimal-four-state",
                             "rtl-decimal-sequence", "rtl-decimal-timing"]
        elif name or op in SELECTORS:
            checks["antt"] = ["reference"]
            checks["rattle"] = ["reference"] if report["pilot"] else []
            if name:
                checks["c"] = ["c-memory-" + name]
                if name.startswith(("sub-", "add-", "k")) or name in ("addi", "direct-add"):
                    checks["rtl"].append("rtl-arithmetic")
                if name not in ("addi", "k"):
                    checks["rtl"].append("rtl-address")
                    if name != "page":
                        checks["rtl"].append("rtl-memory")
            else:
                checks["c"] = ["c-step-" + raw]
                if SELECTORS[op]:
                    checks["c"].append("c-pins-" + raw)
                    checks["rtl"] = ["rtl-logic-" + raw, "rtl-capture-" + raw]
                else:
                    checks["rtl"] = ["rtl-branch-" + raw]
        for layer, required in checks.items():
            results = [verdicts.get(key) for key in required]
            if op in UNRESOLVED:
                status = "unsupported"
            elif "FAILED" in results:
                status = "failed"
            elif "passed" not in results:
                status = "not_run"
            elif layer == "rtl" or None in results:
                status = "partial"
            else:
                status = "passed"
            row[layer] = dict(status=status, checks=required)
        if op in DECIMAL:
            row["invalid"] = (dict(policy="reject before retirement", status=row["c"]["status"])
                              if op in ALIASES else dict(policy="comparison only", status="not_run"))
        yield row


def validate(report):
    if (report["iskra"] != rattle.revision(Path.cwd()) or report["core"] != rattle.revision(CORE)
            or report["rattle"] != rattle.PIN):
        raise ValueError("stale revision, rerun equivalence")
    paths = {"pilot": rattle.BINARY, "antt": rattle.FORK / rattle.TOOLS[1]}
    for name, value in report["hashes"].items():
        path = paths.get(name, Path(name))
        if not path.is_file() or digest(path) != value:
            raise ValueError(f"stale evidence for {name}, rerun equivalence")


def coverage():
    source = EVIDENCE / "report.json"
    report = json.loads(source.read_text())
    validate(report)
    counts, profile = firmware(report["core"])
    entries = list(rows(report, counts))
    local = local_evidence(report)
    for op in DECIMAL:
        if op not in ALIASES and "decimal-invalid" in local:
            entries[op]["invalid"].update(status="characterized", **local["decimal-invalid"])
    totals = {key: Counter(row[key]["status"] for row in entries) for key in LAYERS}
    summary = {k: report[k] for k in ("iskra", "core", "rattle", "versions", "domain", "status", "hashes")}
    if report["status"] == "PASSED" and report["task"] in ("report", "ci"):
        passed = {c["name"] for c in report["checks"] if c["status"] == "passed"}
        for row in entries:
            if row["family"] in (None, "alias", "unresolved"):
                continue
            expected = dict(antt="passed", rattle="passed" if report["pilot"] else "not_run",
                            c="passed", rtl="partial")
            if any(row[key]["status"] != value or
                   not passed.issuperset(row[key]["checks"]) for key, value in expected.items()):
                raise ValueError(f"incomplete proof evidence for {row['opcode']}")
    from tools import quorum
    qpath = quorum.OUT / "report.json"
    cases = {}
    if qpath.is_file():
        evidence = json.loads(qpath.read_text())
        if evidence["iskra"] == report["iskra"] and quorum.current(evidence):
            cases = evidence["opcodes"]
            summary["quorum"] = dict(sha256=digest(qpath), task=evidence["task"])
    for row in entries:
        item = cases.get(row["opcode"])
        row["quorum"] = ("component" if item and item["three"] else "two_way" if item else
                         "unsupported" if row["family"] in (None, "alias", "unresolved") else "not_run")
        if item:
            row["observations"] = item
    from tools import rtl_formal
    formal = rtl_formal.index(report["iskra"])
    if formal:
        summary["rtl_formal"] = formal
    summary.update(decimal_evidence=local, report_sha256=digest(source), profile=profile, totals=totals, opcodes=entries)
    (EVIDENCE / "coverage.json").write_text(json.dumps(summary, indent=2) + "\n")
    lines = ["# Iskra instruction coverage", "", report["domain"], "",
             "RTL is partial because these are component proofs. Firmware columns count retired instructions.",
             "A dash means no current profile. See [check details](report.json) and [property index](coverage.json).",
             "", "| Layer | Results |", "|---|---|"]
    for key, totals_by_status in totals.items():
        lines.append(f"| {key} | " + ", ".join(f"{n} {s}" for s, n in totals_by_status.items()) + " |")
    lines += ["", "Decimal proofs apply to valid participating digits. Invalid 3D/3E inputs must stop before "
              "retirement in C. Invalid 35/36 inputs have no arithmetic equivalence claim."]
    for name, info in local.items():
        lines.append(f"* [{name}]({info['file']})")
    if formal:
        lines += ["", "[RTL assertions and equivalence](../../rtl-formal/report.md) "
                  "are separate component evidence and do not increase opcode totals."]
    if cases:
        lines += ["", "Quorum compares executable outputs per field. "
                  "See [observations](../../quorum/report.md) for paired and three-way fields."]
    if counts:
        lines += ["", "Retirements by opcode with a passing C proof. Counts do not filter operand validity.", ""]
        for image, label in (("p7", "П7"), ("trainer", "Trainer")):
            total = sum(row[image] for row in counts)
            covered = sum(row["firmware"][image] for row in entries if row["c"]["status"] == "passed")
            if total:
                lines.append(f"* {label} {covered:,} of {total:,} ({covered/total:.2%})")
    lines += ["", "| Byte | Canonical | Mnemonic | Family | AnTT | Rattle | C | RTL | Quorum | П7 | Trainer |",
              "|---|---|---|---|---|---|---|---|---|---:|---:|"]
    for row in entries:
        fields = [row["opcode"], row["canonical"], row["mnemonic"] or "-", row["family"] or "-"]
        fields += [row[key]["status"] for key in LAYERS] + [row["quorum"]]
        fields += [str(row["firmware"][k]) if counts else "-" for k in ("p7", "trainer")]
        lines.append("| " + " | ".join(fields) + " |")
    (EVIDENCE / "coverage.md").write_text("\n".join(lines) + "\n")
    print(json.dumps(totals))
