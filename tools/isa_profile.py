"""Measure instructions retired by the exported keyboard sessions."""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

if __package__:
    from .logic_manual import encodings
else:
    from logic_manual import encodings

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"
OUT = BUILD / "isa-profile"


def profile_hashes():
    paths = ["workloads.json", "functional/terminal", "functional/p7.bin", "functional/valid.bin",
             "trainer/rom.bin", "trainer/valid.bin", "isa-profile/sessions.json"]
    return {path: hashlib.sha256((BUILD / path).read_bytes()).hexdigest() for path in paths}


def mode(op, detail):
    if op in (0x33, 0x37, 0x38, 0x39, 0x3d, 0x3e):
        op ^= 8
    if op < 0x20 or op == 0x3b:
        return ("call" if op < 0x20 else "return") + (" cross-bank" if detail else " same-bank")
    if op <= 0x23:
        return "immediate"
    if op in (0x24, 0x25):
        return "direct byte"
    if op in (0x26, 0x30):
        return ("ROM lookup" if op == 0x26 else "dispatch") + (" indexed" if detail else " zero")
    if 0x2c <= op <= 0x2e:
        return "conditional " + ("taken" if detail else "fallthrough")
    if op in (0x35, 0x36):
        return f"decimal base {8 if detail & 8 else 16} offset {detail & 7}"
    if op < 0x40:
        return {0x27: "exchange", 0x28: "poll", 0x29: "bus", 0x2f: "page jump",
                0x31: "bank select", 0x39: "bank select", 0x3f: "page select"}[op]
    group = op >> 4
    if group in (4, 8, 12):
        return "register byte"
    if (op & 0xf8) in (0x58, 0x68):
        if group == 6:
            return "small immediate"
        return "latched address" + (" after nonzero page" if detail else "")
    width = {1: "low nibble", 2: "high nibble", 3: "byte"}[group & 3]
    if not (op & 8):
        return "short " + width
    return ("paged " if detail else "page-zero ") + "indirect " + width


def measure(item, trainer):
    folder = BUILD / ("trainer" if trainer else "functional")
    rom = folder / ("rom.bin" if trainer else "p7.bin")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "counts"
        env = {k: v for k, v in os.environ.items() if not k.startswith("ISKRA_")}
        env["ISKRA_LOOPS"] = str(OUT / (item["id"] + ".loops"))
        env["ISKRA_SAMPLES"] = str(OUT / (item["id"] + ".samples"))
        env["ISKRA_FLOW"] = str(OUT / ("trainer.flow" if trainer else "p7.flow"))
        env.update(ISKRA_LONG_RUN="1", ISKRA_PROFILE=str(path), ISKRA_RAM_KIB=str(item.get("ramKiB", 4)),
                   ISKRA_PRINTER=str(path.with_suffix(".paper")))
        if trainer:
            env["ISKRA_TRAINER"] = "1"
        if item.get("rally"):
            env["ISKRA_RALLY"] = "1"
        if item.get("adc"):
            env["ISKRA_ADC"] = "demo"
        if item.get("emptyTape"):
            env["ISKRA_TAPE_OUT"] = str(path.with_suffix(".tap"))
        result = subprocess.run([BUILD / "functional/terminal", rom, folder / "valid.bin"],
                                env=env, input=" ".join(item["contacts"]).encode(),
                                capture_output=True, timeout=90, check=False)
        match = re.search(rb"keyboard wait [0-9a-f]+ after (\d+) instructions", result.stderr)
        if result.returncode or not match:
            raise RuntimeError((item["id"], result.stderr[-250:]))
        if trainer and item["contacts"] and (b"!0017 STOP" not in result.stdout or b"ERROR" in result.stdout):
            raise RuntimeError((item["id"], result.stdout[-150:]))
        counts = Counter()
        rounding = Counter()
        for row in path.read_text().splitlines():
            code, detail, n = row.split()
            arg = int(detail, 16)
            if code in ("35", "36") and arg & 128:
                rounding[code] += int(n)
            counts[code + " " + mode(int(code, 16), arg)] += int(n)
        if sum(counts.values()) != int(match[1]):
            raise RuntimeError("retirement mismatch for " + item["id"])
        return counts, rounding


def main():
    # Reading an existing evidence index needs no ROM dumper checkout.
    if __package__:
        from .trainer import prepare
    else:
        from trainer import prepare
    prepare()
    data = json.loads((BUILD / "workloads.json").read_text())
    OUT.mkdir(exist_ok=True)
    for name in ("trainer.flow", "p7.flow"):
        (OUT / name).write_bytes(b"")
    by_group = {k: Counter() for k in ("П7", "FORTRAN IV", "ALGOL 60", "trainer")}
    sessions = {}
    for bank in (data, data["trainer"]):
        for item in bank["programs"]:
            counts, rounding = measure(item, bank is not data)
            group = item.get("language", "П7")
            by_group[group].update(counts)
            if bank is not data:
                by_group["trainer"].update(counts)
            sessions[item["id"]] = dict(group=group, counts=counts, rounding=rounding)
    measure(dict(id="p7 boot", contacts=[]), False)
    cold, _ = measure(dict(id="trainer boot", contacts=[]), True)
    print("Sessions", len(data["programs"]), "standard +", len(data["trainer"]["programs"]), "trainer")
    print("Trainer boot only, combinations absent from П7", sorted(cold.keys() - by_group["П7"].keys()))
    (OUT / "sessions.json").write_text(json.dumps(sessions, indent=2, ensure_ascii=False))
    core = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT / "third_party/dac-emulation",
                                   text=True).strip()
    (OUT / "provenance.json").write_text(json.dumps(dict(core=core, hashes=profile_hashes()), indent=2))
    for group in ("П7", "FORTRAN IV", "ALGOL 60"):
        flags = Counter()
        for session in sessions.values():
            if session["group"] == group:
                flags.update(session["rounding"])
        print(group, "decimal instructions with bit 7 set:", dict(flags))
    labels = encodings()
    exercised = set()
    for label, counts in by_group.items():
        seen = {int(key[:2], 16) for key in counts}
        exercised.update(seen)
        rows = {labels[op] for op in seen if op in labels}
        stores = sum(n for k, n in counts.items() if "latched address" in k)
        high = sum(n for k, n in counts.items() if "after nonzero page" in k)
        print(label, sum(counts.values()), "instructions,", len(rows), "table rows,",
              high, "of", stores, "latched stores after a nonzero page")
    print("Table 12:", len(set(labels.values())), "rows,", len(labels), "encodings,",
          len(exercised & labels.keys()), "observed, unlisted:",
          sorted(f"{op:02x}" for op in exercised - labels.keys()))
    print("Unexercised encodings:", " ".join(f"{op:02x}" for op in sorted(labels.keys() - exercised)))
    for title, key in [("opcode", lambda k: k[:2]), ("mode", lambda k: k[3:]),
                       ("opcode and mode", lambda k: k)]:
        groups = {name: set(map(key, counts)) for name, counts in by_group.items()}
        a, b = groups["П7"], groups["trainer"]
        print(title, {name: len(values) for name, values in groups.items()})
        print("Shared", len(a & b), "П7 only", sorted(a - b), "trainer only", sorted(b - a))


if __name__ == "__main__":
    main()
