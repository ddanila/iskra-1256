"""Decode only witnessed records. These runs never modify historical coverage."""

import argparse
import json
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from . import circuit_library as circuit
from . import reading_cases
from .console import encode
from .firmware_trace import OUT, run, tests
from .trainer import contacts
from .trainer_coverage import check, fixed

ROOT = Path("firmware")
OPERATORS = ("add", "sub", "mul", "div")
# Each of these later audit runs supplies at least one new descriptor head.
READINGS = {
    "bridge-fa-value",
    "bridge-af-real",
    "bridge-af-late",
    "sep-formal",
    "init-pair",
    "init-boolean",
    "io-pair",
    "io-inner",
    "instant-pad",
    "instant-print-sum",
    "choose-yes",
    "repeat-two",
    "repeat-many",
    "statement-id",
    "statement-int",
    "algol-indexed",
    "array-io",
    "array-subscript",
    "boolean-literal",
    "boolean-true",
    "count-repeat",
    "format-no-places",
    "format-reversion",
    "format-tiny",
    "format-zero-field",
    "fortran-limit",
    "quoted-text",
    "quoted-prompt",
    "argument-comma",
    "argument-element",
    "argument-missing",
    "common-parameter",
    "external-list",
    "input-multidecl",
    "label-scalar",
    "odd-power",
    "pass-boolean-array",
    "pass-function",
    "pass-integer-array",
    "pass-procedure",
    "pass-switch",
    "real-function",
    "two-arrays",
    "value-array",
    "value-array-formal",
    "value-function",
    "value-list",
    "array-extra",
    "common-other",
    "common-row",
    "common-scalar",
    "common-single",
    "dimension-row",
    "external-call",
    "shared-row",
    "alias-b",
    "edit-comment",
    "edit-format",
    "edit-label-pair",
    "edit-line",
    "format-slash",
    "computed-jump",
    "goto-then",
}
EXTRA = {
    "a-control-0",
    "a-control-1",
    "a-control-2",
    "a-control-6",
    "a-bound-2",
    "a-reference",
    "f-external",
    "f-arithmetic-if-1",
    "f-arithmetic-if-2",
    "f-arithmetic-if-3",
    "a-input-1",
    "f-input-1",
    "a-bounds",
    "f-bounds",
    "f-format-0",
    "f-format-5",
    "a-gcd",
    "f-gcd",
    "a-bisect",
    "f-bisect",
    "a-and-1",
    "a-control-4",
    "a-control-8",
    "a-diagnostic-10",
    "a-syntax-4",
    "a-syntax-5",
    "a-syntax-7",
    "a-syntax-8",
    "algol-primes",
    "catalog-boiler",
    "catalog-calibration2",
    "f-comment",
    "f-common-scalar",
    "f-diagnostic-12",
    "f-ge-0",
    "f-ne-1",
    "f-syntax-0",
    "f-syntax-1",
    "f-syntax-2",
    "fortran-primes",
}
# Exact contact sequences from the audit. Some stop partway through a line.
# Appending the usual two dollar signs would change the experiment.
PROBES = {
    "partial-ch": ("trainer-1308", "BEGIN\nREAL A;\nA:=CH(.8)"),
    "recall-and-delete": ("trainer-68", "\nA:=<DISPLAY><RECALL><DELETE>"),
    "if-format-prefix": ("trainer-1424", "PROGRAM\nA=0.\nIF(1=1)A=1.FORMAT(7,"),
    "format-hollerith": (
        "format-hollerith",
        "PROGRAM\nWRITE(7,1)\n1FORMAT(5HHELLO)\nSTOP\nEND$$<DISPLAY>",
    ),
}


def deck(image):
    machine = json.loads(Path("build/workloads.json").read_text())
    for im, item, _ in tests(machine):
        name = item["id"]
        if im != image:
            continue
        if im == "p7":
            if name in {
                "manual-branch",
                "manual-array",
                "manual-errors",
                "manual-input",
                "manual-strings",
            }:
                yield name, item["lines"], item["contacts"], None
        elif name in {f"{lang}-{op}" for lang in "af" for op in OPERATORS} | {
            "f-dimension-123",
            "f-dimension-257",
        }:
            yield name, item["lines"], item["contacts"], None
    if image == "p7":
        for tag, expr, var in [
            *[(k, "9" + op + "3", "00") for k, op in zip(OPERATORS, "+-*/")],
            ("units", "9+4", "00"),
            ("tens", "8+3", "00"),
            ("var1", "9+3", "01"),
            ("var10", "9+3", "10"),
            ("power", "9^3", "00"),
            ("fraction", "9.1+3", "00"),
            ("group", "(9+3)*2", "00"),
            ("plain", "9+3*2", "00"),
            ("zero", "9/0", "00"),
            ("sin", "9SIN", "00"),
            ("sqrt", "9SQR", "00"),
            ("log", "9LN", "00"),
        ]:
            lines = [f"#{expr}=>А{var}", f"#ПЕЧАТЬ(А{var},)", "СЧЕТ"]
            yield tag, lines, b"".join(map(encode, lines)).decode().split(), None
    else:
        for item in reading_cases.runs("trainer"):
            name = item["id"]
            if name in READINGS:
                example = reading_cases.TRAINER[name]
                src = [example["source"]]
                if not example.get("partial"):
                    src.append(example.get("keys", "<DISPLAY>"))
                yield name, src, item["contacts"], None
        audited = {
            r["id"]: r["contacts"]
            for r in json.loads((ROOT / "audit-runs.json").read_text())["trainer"]
        }
        for name, (audit_id, keys) in PROBES.items():
            stream = [f"{v:02x}" for v in contacts(keys)]
            if stream != audited[audit_id]:
                raise ValueError(f"{name} keyboard script changed")
            yield name, [keys], stream, None
        for c, keys in fixed():
            if c.name in EXTRA:
                yield c.name, [*c.source.splitlines(), c.keys], keys or c.stream(), c


def replay(image, name, keys, read):
    item = {"contacts": keys, "id": "decode-" + name}
    with TemporaryDirectory() as work:
        path = Path(work) / "run"
        # A long run can scroll the first diagnostic or RUN off the last screen.
        result = run((image, item, "probe"), path, full_output=True)
        evidence = read(path, result["steps"])
        comparison = circuit.replay(item, image == "trainer", result["steps"])
        if not comparison["matched"]:
            raise ValueError(f"{name} circuit disagreement")
        return {
            **evidence,
            "steps": result["steps"],
            "screen": result["text"].replace("\r", ""),
            "digest": comparison["sha256"],
        }


def descriptor_source(value, tail):
    """Match the order of the class, argument and depth tests at $2564."""
    if value < 32:
        return f"grammar_call ${0x1600 + 256 * value + tail:04X}"
    if value & 0xC0 != 0x80:
        return f"grammar_option ${value:02X}"
    action = ("action", "argument", "depth", "argument_depth")[(value >> 4) & 3]
    suffix = f", ${tail:02X}" if value & 16 else ""
    return f"grammar_{action} ${value & 15:02X}{suffix}"


def descriptor_path(v):
    if v < 32:
        return "Save return position and replace grammar cursor"
    if v & 192 != 128:
        return "Set workspace option"
    return ("Read argument, then " if v & 16 else "") + (
        "check depth" if v & 32 else "dispatch action"
    )


def extract(image, path, steps):
    native = image == "p7"
    bounds = []
    stack = []
    stack_op = None
    tokens = {}
    consumers = {}
    heads = {}
    layout = json.loads((ROOT / "layouts.json").read_text())[image]
    events = {}
    visits = Counter()
    descriptors = {}
    skipped = {}
    head = None
    pending = None
    operand = None
    chars = 0
    step = 0
    ram = {}
    sites = (
        {
            0x375,
            0x25FD,
            0x2B1F,
            0x2C2B,
            0x1590,
            0x1791,
            0x3148,
            0x715,
            0x1CDA,
            0x2C95,
            0x2C9F,
        }
        if native
        else {
            0x20C5,
            0x2154,
            0x2133,
            0x1647,
            0x164A,
            0x2389,
            0x238B,
            0x23AB,
            0x2564,
            0x2567,
            0x256E,
            0x2573,
            0x257A,
            0x257F,
            0x2575,
            0x2587,
            0x258F,
            0x2593,
            0x21B6,
            0x223F,
            0x394D,
            0x3957,
            0x3959,
            0x854,
            0x3E55,
            0x3E83,
            0xC38,
            0x2A68,
            0x2354,
        }
    )
    labels = {
        0x375: "Keyboard expansion",
        0x25FD: "Grammar token",
        0x2B1F: "Grammar dispatch",
        0x1590: "Arithmetic dispatch",
        0x1CDA: "Computed branch",
        0x715: "Error ladder",
        0x3148: "Display",
        0xC38: "Console",
        0x1647: "Grammar cursor",
        0x394D: "Incoming priority",
        0x3957: "Stack priority",
        0x3959: "Priority decision",
        0x854: "Arithmetic dispatch",
        0x2354: "Diagnostic",
    }
    writes = {int(k, 16): v for k, v in layout["writers"].items() if k != "2C2B"}
    sites.update(writes)
    with path.open() as stream:
        for line in stream:
            if line.startswith("K "):
                chars += 1
                continue
            step += 1
            pc = int(line.partition(" ")[0])
            visits[pc] += 1
            if (
                pc not in sites
                and (native or not 0x1658 <= pc <= 0x1FFF)
                and not (native and tokens)
            ):
                continue
            r = list(map(int, line.split()))
            dest, kind = r[1:3]
            if native and tokens and kind < 3:
                for j in range(7, len(r), 5):
                    op, addr, _, old, _new = r[j : j + 5]
                    if addr not in tokens:
                        continue
                    if op:
                        heads.pop(addr, None)
                    elif addr in heads and old == tokens[addr][3]:
                        consumers.setdefault(addr, [step, pc])
            if native and pc not in sites:
                continue
            if pc in (0x20C5, 0x2154):
                stack_op = pc
            if (stack_op, pc) in ((0x20C5, 0x223F), (0x2154, 0x2133)):
                # Indexed memory access follows the A7 register read.
                if r[-5] != int(pc == 0x223F):
                    raise ValueError(f"stack access at {step}")
                stack.append([step, stack_op, pc, r[-4], r[-1]])
                stack_op = None
            if pc == 0x2389:
                head = None
            if pc == 0x1647:
                offset = r[4] & 255
            if pc == 0x164A:
                cursor = 0x1600 + 256 * (r[4] & 255) + offset
            if not native and kind == 4 and 0x1600 <= r[7] < 0x2000:
                head = [step, pc, r[7], r[8]]
            if pc == 0x238B:
                if not head or head[2] != cursor or head[3] != r[3] & 255:
                    raise ValueError(f"descriptor mismatch at {step}")
                pending = head
            # A skip proves a one-byte action head as well, but never
            # attribute the effects of the ordinary decoder to this visit.
            if not native and pc == 0x23AB:
                if not pending or pending[3] != 0x80 + (r[3] & 255) or kind != 3:
                    raise ValueError(f"unmatched skipped action at {step}")
                skipped.setdefault(pending[2], [*pending, step, r[7], dest])
                pending = None
            if pc == 0x2564:
                val = r[4] & 255
                if pending and pending[3] == val:
                    descriptors.setdefault(
                        pending[2], [*pending, step, descriptor_path(val)]
                    )
                operand = (
                    pending
                    if pending
                    and pending[3] == val
                    and (val < 32 or val & 0xD0 == 0x90)
                    else None
                )
                pending = None
            if operand and pc in (0x2575, 0x2587, 0x21B6, 0x258F, 0x2593):
                addr, code = operand[2:4]
                is_call = code < 32
                if pc in (0x2575, 0x2587):
                    if (pc == 0x2587) != is_call:
                        raise ValueError(f"wrong operand reader at {step}")
                elif pc == 0x21B6:
                    if (
                        head[2] != addr + 1
                        or cursor != head[2]
                        or head[3] != r[3] & 255
                    ):
                        raise ValueError(f"wrong descriptor operand at {step}")
                    row = descriptors[addr]
                    if len(row) == 6:
                        row.append([*head, step])
                    if not is_call:
                        operand = None
                elif pc == 0x258F:
                    if not is_call or r[3] & 255 != code:
                        raise ValueError(f"wrong grammar page at {step}")
                else:
                    if r[3] & 255 != head[3]:
                        raise ValueError(f"wrong grammar offset at {step}")
                    if len(descriptors[addr][6]) == 5:
                        descriptors[addr][6].extend(
                            [step, 0x1600 + 256 * code + head[3]]
                        )
                    operand = None
            if pc in (0x2567, 0x256E, 0x2573, 0x257A):
                yes, no, mask, match = {
                    0x2567: (0x2587, 0x2569, 224, 0),
                    0x256E: (0x2570, 0x2597, 192, 128),
                    0x2573: (0x2577, 0x2575, 16, 0),
                    0x257A: (0x2584, 0x257C, 32, 0),
                }[pc]
                if dest != (yes if val & mask == match else no):
                    raise ValueError((step, hex(pc), val, dest))
            if pc in labels:
                slot, value = r[7:9] if kind in (3, 4) else (None, r[3] & 255)
                if pc == 0x25FD and slot not in range(0x2535, 0x2551, 7):
                    continue
                key = (
                    pc,
                    slot
                    if pc in (0x25FD, 0x394D, 0x3957, 0x1590, 0x854, 0x2B1F)
                    else None,
                )
                events.setdefault(key, [step, pc, labels[pc], slot, value, dest, chars])
            if pc in writes or pc == 0x2C2B:
                for j in range(7, len(r), 5):
                    op, addr, _, _, value = r[j : j + 5]
                    if op != 1:
                        continue
                    if pc == 0x2C2B:
                        tokens[addr] = [step, pc, addr, value]
                        heads[addr] = step
                        consumers.pop(addr, None)
                    else:
                        if pc in (0x2342, 0x2349, 0x2350):
                            bounds.append([step, pc, writes[pc], addr, value])
                            continue
                        ram[(pc, addr)] = [step, pc, writes[pc], addr, value]
    if step != steps:
        raise ValueError("truncated path")
    for addr, row in tokens.items():
        row.append(consumers.get(addr))
    return {
        "bounds": bounds,
        "stack": stack,
        "events": sorted(events.values()),
        "fields": sorted(ram.values()),
        "program": sorted(tokens.values(), key=lambda x: -x[2]),
        "descriptors": list(descriptors.values()),
        "skippedActions": list(skipped.values()),
        "visits": visits,
    }


def trace_image(image):
    paths = {}
    visits = {}
    for name, src, keys, case in deck(image):
        item = replay(image, name, keys, lambda path, n: extract(image, path, n))
        if case:
            check(case, item["screen"])
        visits[name] = item.pop("visits")
        paths[name] = {**item, "source": "\n".join(src)}
        print(
            image,
            name,
            len(item["descriptors"]),
            len(item["program"]),
            repr(item["screen"][-34:]),
            flush=True,
        )
    return paths, visits


def verify(image, layout, paths):
    native = image == "p7"
    rom = (OUT / image / "rom.bin").read_bytes()
    supplements = READINGS | EXTRA | PROBES.keys()
    if len(paths) != (21 if native else 10 + len(supplements)) or (
        not native and not supplements <= paths.keys()
    ):
        raise ValueError("Incomplete contrast deck")
    for name, p in paths.items():
        for step, reader, addr, value, use, slot, dest in p["skippedActions"]:
            if not (
                not native and step < use <= p["steps"] and 0x1658 <= reader < 0x2000
                and 0x80 <= value < 0x90 and rom[addr] == value
                and slot == 0x23AD + (value & 15) and dest == 0x2300 + rom[slot]
            ):
                raise ValueError(f"{name} skipped action at {addr:04X}")
        for step, reader, addr, value, use, _, *extra in p["descriptors"]:
            if not (step < use and rom[addr] == value and 0x1658 <= reader < 0x2000):
                raise ValueError(f"{name} descriptor origin")
            if value < 32 or value & 0xD0 == 0x90:
                read, site, pos, byte, store, *transfer = extra[0]
                if not (
                    use < read < store <= p["steps"]
                    and 0x1658 <= site < 0x2000
                    and pos == addr + 1
                    and rom[pos] == byte
                ):
                    raise ValueError(f"{name} descriptor operand")
                if value < 32:
                    written, target = transfer
                    if written <= store or target != 0x1600 + 256 * value + byte:
                        raise ValueError(f"{name} grammar cursor")
                elif transfer:
                    raise ValueError(f"{name} unexpected grammar call")
            elif extra:
                raise ValueError(f"{name} unexpected descriptor operand")
    for i, op in enumerate(OPERATORS):
        for prefix in [""] if native else ["a-", "f-"]:
            p = paths[prefix + op]
            dest = {(e[1], e[5]) for e in p["events"]}
            reads = {(e[1], e[3], e[4]) for e in p["events"]}
            if native:
                base, char, token, last, grammar, runtime = [
                    int(v, 16) for v in layout["records"][i]
                ]
                if (
                    rom[base : base + 7] != bytes([7, 14, 105, char, 128, token, last])
                    or (0x25FD, base + 5, token) not in reads
                    or (0x2B1F, grammar) not in dest
                    or (0x1590, runtime) not in dest
                    or p["program"][1][3] != token
                ):
                    raise ValueError(f"broken grammar path {op}")
            else:
                slot = int(list(layout["priority"])[i], 16)
                if (0x854, int(layout["handlers"][i], 16)) not in dest or not all(
                    (pc, slot, 9 + i // 2) in reads for pc in (0x394D, 0x3957)
                ):
                    raise ValueError(f"broken trainer path {prefix + op}")
            answer = p["screen"].strip().splitlines()[-2].strip().removeprefix("A=")
            if float(answer) != (12, 6, 27, 3)[i]:
                raise ValueError(answer)
    if native:
        for name, expected in {
            "add": "291423b009701ca2",
            "units": "291424b009701ca2",
            "tens": "281423b009701ca2",
            "var1": "291423b109711ca2",
            "var10": "291423ba097a1ca2",
        }.items():
            if bytes(r[3] for r in paths[name]["program"]).hex() != expected:
                raise ValueError(name)
        for name, p in paths.items():
            for row in p["program"]:
                v = row[3]
                label = None
                if not name.startswith("manual-"):
                    label = layout["tokens"].get(f"{v:02X}")
                    if 32 <= v <= 41:
                        label = f"Digit {v - 32}"
                    for base, verb in [(176, "Store"), (112, "Read")]:
                        if v - base in (0, 1, 10):
                            label = f"{verb} А{v - base:02d}"
                row.append(label or "Unresolved in this context")


def publish(image, paths, visits):
    registry = json.loads((ROOT / "layouts.json").read_text())
    layout = registry[image]
    verify(image, layout, paths)
    target = OUT / (image + ".json")
    d = json.loads(target.read_text())
    for key, rec in d["records"].items():
        matches = {
            name: hits[int(key)] for name, hits in visits.items() if hits.get(int(key))
        }
        if matches:
            rec["examples"] = matches
    d["interpreter"] = {"version": registry["version"], "layout": layout, "runs": paths}
    target.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")) + "\n")


def startup_records(d, heads, lines):
    """Keep the ordinary records visible across the instruction boundaries.

    The three descriptors occupy six bytes. The two calls after the damaged
    return start on the *second* bytes of the first and second descriptors.
    """
    file, first = d["loc"][0x1680]
    source = lines[file]
    if [d["loc"][pc] for pc in range(0x1680, 0x1686)] != [
        [file, first + n] for n in (0, 1, 1, 2, 2, 3)
    ] or [line.split(";")[0].strip() for line in source[first-1:first+3]] != [
        "ADD.L A1", "CALL pack_exponent_digits.merge_addend", "CALL power_on",
        ".byte lo($1688)",
    ]:
        raise ValueError("lost startup instructions or grammar overlap at 1680")
    for pc in (0x1680, 0x1682, 0x1684):
        row = heads[pc]
        if (row[1] != 0x16C6 or row[6][1:3] != [0x16C6, pc + 1]
                or not row[0] < row[4] < row[6][0] < row[6][4]):
            raise ValueError(f"lost startup record at {pc:04X}")
        macro = descriptor_source(row[3], row[6][3])
        if source[d["loc"][0x167F][1]:first - 1].count(f"; ${pc:04X} {macro}") != 1:
            raise ValueError(f"wrong overlapping grammar record at {pc:04X}")
    if heads[0x1684][6][6] != 0x1688 or 0x1688 not in heads:
        raise ValueError("lost ordinary startup call to 1688")


def check_layouts(image):
    d = json.loads((OUT / (image + ".json")).read_text())
    runs = d["interpreter"]["runs"]
    if image == "p7":
        for start in range(0x2530, 0x254C, 7):
            f, n = d["loc"][start]
            if not list(d["files"].values())[f].splitlines()[n - 1].strip().startswith(
                "infix "
            ) or any(d["loc"][a] != [f, n] for a in range(start, start + 7)):
                raise ValueError(f"lost record source at {start:04X}")
    else:
        heads = {row[2]: row for r in runs.values() for row in r["descriptors"]}
        skipped = {row[2]: row[3] for r in runs.values() for row in r["skippedActions"]}
        lines = [text.splitlines() for text in d["files"].values()]
        startup_records(d, heads, lines)
        for addr, (f, n) in enumerate(d["loc"]):
            stmt = lines[f][n - 1].split(";")[0].strip()
            if addr in (0x1680, 0x1682, 0x1684):
                # Verified above against both the aligned data and unaligned code.
                continue
            if addr in heads:
                row = heads[addr]
                tail = row[6][3] if len(row) > 6 else None
                if stmt != descriptor_source(row[3], tail):
                    raise ValueError(f"unverified grammar descriptor at {addr:04X}")
                if tail is not None and d["loc"][addr + 1] != [f, n]:
                    raise ValueError(f"detached grammar operand at {addr:04X}")
                if row[3] < 32 and row[6][-1] not in heads:
                    raise ValueError(f"unobserved grammar target at {addr:04X}")
            elif addr in skipped and stmt.startswith("grammar_action "):
                if stmt != descriptor_source(skipped[addr], None):
                    raise ValueError(f"unverified skipped action at {addr:04X}")
            elif (
                stmt.startswith("grammar_")
                and " " in stmt
                and (
                    addr - 1 not in heads
                    or len(heads[addr - 1]) != 7
                    or d["loc"][addr - 1] != [f, n]
                )
            ):
                raise ValueError(f"unobserved grammar record at {addr:04X}")
        classes = {
            descriptor_path(x[3]) for r in runs.values() for x in r["descriptors"]
        }
        if classes != {descriptor_path(v) for v in range(256)}:
            raise ValueError(classes)
    for name, r in runs.items():
        if name.startswith("f-dimension-"):
            size = int(name.split("-")[-1])
            pair = {x[3]: x[4] for x in r["bounds"][: 3 if size == 257 else 2]}
            if pair[126] * 256 + pair[127] != size:
                raise ValueError(name)
        for step, pc, addr, _, consumer, _ in r["program"]:
            if not (
                0 <= addr < 4096
                and pc == 0x2C2B
                and (not consumer or step < consumer[0] <= r["steps"])
            ):
                raise ValueError(name)
        for step, pc, _, addr, value in r["fields"]:
            if not (
                1 <= step <= r["steps"]
                and 0 <= value < 256
                and 0 <= addr < 4096
                and d["loc"][pc]
            ):
                raise ValueError(name)
    print(image, len(runs), "recorded layouts verified")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--layouts", action="store_true")
    if parser.parse_args().layouts:
        for image in ("p7", "trainer"):
            check_layouts(image)
        return
    circuit.FOLDER.mkdir(exist_ok=True, parents=True)
    for image in ("p7", "trainer"):
        paths, visits = trace_image(image)
        publish(image, paths, visits)


if __name__ == "__main__":
    main()
