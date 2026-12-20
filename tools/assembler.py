"""Native front end for the shared Iskra ROM assembler and conservative listings."""

import argparse
import hashlib
import json
import subprocess
import sys
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build/asm"
CLI = OUT / "assembler"
SIZE = 16384


def native(mode, data, experimental=False):
    if not CLI.exists():
        subprocess.run(["make", "-s", "assembler"], cwd=ROOT, check=True)
    p = subprocess.run(
        [CLI, mode] + (["--experimental"] if experimental else []),
        input=data,
        check=False,
        capture_output=True,
    )
    if p.returncode:
        raise ValueError(
            p.stderr.decode().strip() or "Invalid input size or NUL in source"
        )
    return p.stdout.decode().splitlines()


def assemble(source, wrap=False, experimental=False, layout=None):
    data = bytearray(SIZE)
    kind = bytearray(SIZE)
    lines, expected, symbols = {}, {}, {}
    for record in native("--wrap" if wrap else "", source.encode(), experimental):
        tag, a, b, *rest = record.split()
        if tag == "S":
            symbols[a] = int(b)
        elif tag == "E":
            expected[int(a)] = int(b)
        else:
            pc = int(a)
            if layout is not None:
                layout[pc] = (int(rest[2]), int(rest[3]))
            data[pc], kind[pc], lines[pc] = int(b), int(rest[0]), int(rest[1])
    return data, kind, lines, expected, symbols


def decode(data, experimental=False):
    for line in native("--decode", data, experimental):
        size, text, manual = line.split("\t")
        yield int(size), text, manual


def write(prefix, source, wrap=False, base=None, experimental=False, result=None):
    prefix.parent.mkdir(parents=True, exist_ok=True)
    extra = {}
    if result is None:
        data, kind, lines, expected, symbols = assemble(source, wrap, experimental)
    else:
        data, kind = bytearray(result["bytes"]), bytearray(result["kind"])
        lines = {int(k): v for k, v in result["lines"].items()}
        expected = {int(k): v for k, v in result["expected"].items()}
        symbols = {d["name"]: d["value"] for d in result["defs"] if "value" in d}
        extra = {
            "version": 2,
            "definitions": result["defs"],
            "starts": result["starts"],
            "origins": result["origins"],
            "source": result["rows"],
            "xref": result["xref"],
        }
    if expected and base is None:
        raise ValueError(".expect needs --base and --valid")
    if base:
        rom, mask = base
        if len(rom) != SIZE or len(mask) != SIZE:
            raise ValueError("expected 16 KiB base and map")
        for pc, value in expected.items():
            if not mask[pc] or rom[pc] != value:
                raise ValueError(f"expectation failed at {pc:04X}")
        for pc in range(SIZE):
            if pc not in lines:
                data[pc], kind[pc] = rom[pc], mask[pc]
            elif pc in expected and data[pc] == rom[pc]:
                kind[pc] = mask[pc]
    if result:
        prefix.with_suffix(".xref.json").write_text(
            json.dumps(result["xref"], indent=2) + "\n"
        )
    prefix.with_suffix(".bin").write_bytes(data)
    prefix.with_suffix(".valid").write_bytes(kind)
    prefix.with_suffix(".map.json").write_text(
        json.dumps(dict(symbols=symbols, lines=lines, **extra), indent=2)
    )
    source_lines = source.splitlines()
    listing = []
    for pc, (_, text, label) in enumerate(decode(data, experimental)):
        if pc in lines:
            stmt = (
                source_lines[lines[pc] - 1]
                if result
                else source_lines[lines[pc] - 1].split(";")[0]
            )
            if (
                str(pc) not in result["starts"]
                if result
                else stmt.split(":")[-1].strip().startswith(".")
                or lines.get(pc - 1) == lines[pc]
            ):
                text, label = "", ""
            location = str(lines[pc])
            if result:
                row = result["rows"][lines[pc] - 1]
                location = f"{row['file']}:{row['line']}"
            listing.append(
                f"{pc:04X} {data[pc]:02X} {kind[pc]} {text:18} {label:9} {location:>5} {stmt}"
            )
    prefix.with_suffix(".lst").write_text("\n".join(listing) + "\n")
    return data, kind


@lru_cache(maxsize=1)
def isa():
    basic = native("--isa", b"")[1:]
    extended = native("--isa", b"", True)[1:]
    templates = list(decode(bytes(range(256)) * 64, True))
    result = []
    for op, line in enumerate(extended):
        _, name, manual, form, n, effect, time = line.split("\t")
        result.append(
            {
                "name": name,
                "manual": manual,
                "form": form,
                "size": int(n),
                "template": templates[op][1] if int(n) == 1 else name,
                "effect": effect,
                "time": time,
                "experimental": basic[op] != line,
            }
        )
    return result


def reviewed(image):
    catalog = json.loads((ROOT / "firmware/symbols.json").read_text())
    return [
        {
            "name": name,
            "type": "label",
            "value": int(pc, 16),
            "confidence": level,
            "evidence": f"{level} · {note}",
        }
        for pc, (name, level, note) in catalog[image].items()
    ]


def audited_starts(image):
    """Completed retirements checked in the full audit, beyond the stock profile."""
    manifest = json.loads((ROOT / "firmware/audit-boundaries.json").read_text())
    return {str(int(pc, 16)): width for pc, width in manifest[image].items()}


def bounded_starts(image):
    """Widths independently required by the retained circuit recordings."""
    manifest = json.loads((ROOT / "firmware/bounded-boundaries.json").read_text())
    return {str(int(pc, 16)): width for pc, width in manifest[image].items()}


def firmware_project(image):
    """Expose the actual source names without turning every label into an annotation."""
    symbols = reviewed(image)
    known = {item["value"] for item in symbols}
    entry = "standard.asm" if image == "p7" else "trainer.asm"
    result = project(ROOT / "firmware" / entry)
    if result["issues"]:
        raise ValueError(result["issues"][:2])
    for item in result["defs"]:
        if item["type"] == "macro":
            continue
        pc = item["value"]
        if pc not in known and (
            item["type"] == "label" or (item["type"] == "constant" and pc >= 256)
        ):
            symbols.append({"type": "label", "name": item["name"].lower(), "value": pc})
    return {
        "definitions": symbols,
        "starts": result["starts"],
        "retained": result["expected"],
        "bounded": bounded_starts(image),
        "audited": audited_starts(image),
        "bytes": result["bytes"],
        "kind": result["kind"],
    }


def firmware_symbols(image):
    return firmware_project(image)["definitions"]


def driver(**request):
    p = subprocess.run(
        ["node", ROOT / "tools/asm-native.mjs"],
        input=json.dumps(request),
        text=True,
        check=False,
        capture_output=True,
    )
    if p.returncode:
        raise ValueError(p.stderr)
    return json.loads(p.stdout)


def project(file, action="assemble", **kw):
    return driver(
        action=action,
        file=str(file),
        instructions=sorted({"CALL"} | {i["name"] for i in isa()}),
        multiple=action == "lint",
        lint=action == "lint",
        **kw,
    )


def profile(flow):
    roles = [0] * SIZE
    edges = defaultdict(set)
    if flow:
        with flow.open() as stream:
            for record in stream:
                tag, src, dest = record.split()
                pc, target = int(src), int(dest)
                if not 0 <= pc < SIZE or not 0 <= target < SIZE:
                    raise ValueError("Out of range flow record")
                if tag == "R":
                    roles[pc] |= target
                elif tag == "E":
                    edges[pc].add(target)
                else:
                    raise ValueError("Unknown flow record")
    return roles, {k: sorted(v) for k, v in edges.items()}


def lab_profiles():
    profiles = {}
    for name in ("p7", "trainer"):
        roles, edges = profile(ROOT / "build/isa-profile" / (name + ".flow"))
        source = firmware_project(name)
        profiles[name] = {
            "roles": roles,
            "edges": edges,
            "starts": source["starts"],
            "retained": source["retained"],
            "bounded": source["bounded"],
            "audited": source["audited"],
        }
    (OUT / "iskra-flow.json").write_text(
        json.dumps(profiles, separators=(",", ":")) + "\n"
    )


def listing(data, mask, flow=None, experimental=False, symbols=None, *, audit=None):
    if len(data) != SIZE or len(mask) != SIZE or any(k > 3 for k in mask):
        raise ValueError("Expected a 16 KiB ROM and validity map")
    if audit is None:
        roles, edges = profile(flow)
    else:
        roles, edges = list(map(int, audit["roles"])), audit["edges"]
    symbols = symbols or {}
    result = driver(
        action="disassemble",
        bytes=list(data),
        kind=list(mask),
        isa=isa(),
        roles=roles,
        edges=edges,
        experimental=experimental,
        defs=symbols.get("definitions", []),
        starts=symbols.get("starts"),
        retained=symbols.get("retained"),
        bounded=symbols.get("bounded", {}),
        audited=symbols.get("audited", {}),
        rows=symbols.get("source", []),
        lines=symbols.get("lines", {}),
    )
    if "retained" in symbols:
        for pc, role in enumerate(roles):
            bounded = str(pc) in symbols.get("bounded", {}) and mask[pc]
            if (role & 1 or bounded) and str(pc) not in result["decoded"]:
                raise ValueError(f"executed byte left undecoded at {pc:04X}")
    return result


def save_listing(out, result):
    out.with_suffix(".asm").write_text(result["source"])
    out.with_suffix(".xref.json").write_text(
        json.dumps(
            {key: result[key] for key in ("labels", "references", "counts")}, indent=2
        )
        + "\n"
    )


def audited_listing(report, folder):
    """Round-trip the stock listing with every discovery in the audit."""
    image = report["image"]
    data = bytes.fromhex(report["rom"])
    mask = bytes(map(int, report["mask"]))
    symbols = firmware_project(image)
    result = listing(data, mask, symbols=symbols, audit=report)
    out = folder / "listing"
    save_listing(out, result)
    compiled = project(out.with_suffix(".asm"))
    if compiled["issues"]:
        raise ValueError(compiled["issues"][:2])
    if compiled["starts"] != symbols["starts"] or len(compiled["lines"]) != SIZE:
        raise ValueError(image + " audit listing changed reviewed boundaries")
    if write(out, compiled["source"], base=(data, mask), result=compiled) != (data, mask):
        raise ValueError(image + " audit listing failed round trip")


def firmware():
    for name in ("p7", "trainer", "sparse"):
        trainer = name == "trainer"
        folder = ROOT / "build" / ("trainer" if trainer else "functional")
        data = bytearray((folder / ("rom.bin" if trainer else "p7.bin")).read_bytes())
        mask = bytearray((folder / "valid.bin").read_bytes())
        if name == "sparse":
            for i, k in enumerate(mask):
                if k == 2:
                    mask[i] = data[i] = 0
        flow = ROOT / "build/isa-profile" / ("trainer.flow" if trainer else "p7.flow")
        source_map = firmware_project("trainer" if trainer else "p7")
        result = listing(
            data,
            mask,
            flow if name != "sparse" else None,
            symbols=source_map,
        )
        (OUT / name).with_suffix(".asm").write_text(result["source"])
        source = result["source"]
        compiled = project((OUT / name).with_suffix(".asm"))
        if compiled["issues"]:
            raise ValueError(compiled["issues"][:2])
        expected = {
            pc: width for pc, width in source_map["starts"].items()
            if all(mask[int(pc):int(pc) + width])
        }
        if compiled["starts"] != expected or len(compiled["lines"]) != SIZE:
            raise ValueError(name + " listing changed reviewed boundaries")
        if write(
            OUT / name, compiled["source"], base=(data, mask), result=compiled
        ) != (data, mask):
            raise ValueError(name + " failed round trip")
        save_listing(OUT / name, result)
        print(
            name,
            "verified",
            len(data),
            "bytes and validity flags,",
            source.count(" executed"),
            "executed",
        )

    lab_profiles()


def test():
    from functional import image
    from logic_manual import encodings

    manual = encodings()
    for i, row in enumerate(native("--isa", b"")[1:]):
        assert row.split("\t")[2] == manual.get(i, "-"), row
    data, mask = image()
    assert (
        hashlib.sha256(data).hexdigest()
        == "f5a60244573e85d16c672ec614a0294184c0a5c996b5a420f5040e01961b208f"
    )
    assert (
        hashlib.sha256(mask).hexdigest()
        == "fcd04d8483a1e8b2f453243f69a28e855512856dca734bbcbc4fb37b41e6348e"
    )
    for path in (ROOT / "examples/assembly").glob("*.asm"):
        result = project(path, experimental="alias" in path.stem)
        assert not result["issues"], (path, result["issues"])
        write(
            OUT / path.stem,
            result["source"],
            experimental="alias" in path.stem,
            base=(data, mask) if ".expect" in path.read_text() else None,
            result=result,
        )
    print("Manual encodings and pre-migration П7 bytes and provenance verified")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "action",
        choices=[
            "firmware",
            "test",
            "assemble",
            "disassemble",
            "lint",
            "format",
            "symbols",
            "xref",
        ],
    )
    p.add_argument("file", type=Path, nargs="?")
    p.add_argument("-o", type=Path, default=OUT / "output")
    p.add_argument("--experimental", action="store_true")
    p.add_argument("--wrap", action="store_true")
    p.add_argument("--base", type=Path)
    p.add_argument("--valid", type=Path)
    p.add_argument("--flow", type=Path)
    p.add_argument("--symbols", type=Path)
    p.add_argument("--firmware", choices=["p7", "trainer"])
    p.add_argument("--kib", type=int, choices=[4, 8, 16, 32, 64], default=4)
    p.add_argument("--strict", action="store_true")
    p.add_argument("--json", action="store_true")
    p.add_argument("--disable", action="append", default=[])
    group = p.add_mutually_exclusive_group()
    group.add_argument("--check", action="store_true")
    group.add_argument("--write", action="store_true")
    args = p.parse_args()
    try:
        subprocess.run(["make", "-s", "assembler"], cwd=ROOT, check=True)
        if args.action == "firmware":
            firmware()
        elif args.action == "test":
            test()
        elif not args.file:
            p.error("missing file")
        elif args.action == "disassemble":
            symbols = json.loads(args.symbols.read_text()) if args.symbols else {}
            data = args.file.read_bytes()
            mask = args.valid.read_bytes() if args.valid else bytes([1]) * SIZE
            if args.firmware:
                source = firmware_project(args.firmware)
                symbols.setdefault("definitions", []).extend(source["definitions"])
                # Only apply stock boundaries to matching ROMs. Edited images
                # and user-supplied project maps retain their own analysis.
                if "starts" not in symbols and all(
                    not kind or (known and value == original)
                    for kind, known, value, original in zip(
                        mask, source["kind"], data, source["bytes"]
                    )
                ):
                    symbols.update({k: source[k] for k in ("starts", "retained", "bounded", "audited")})
            art = listing(
                data,
                mask,
                args.flow,
                args.experimental,
                symbols,
            )
            args.o.parent.mkdir(exist_ok=True, parents=True)
            save_listing(args.o, art)
        else:
            if args.base and not args.valid:
                p.error("--base requires --valid")
            base = None
            if args.base:
                rom, mask = args.base.read_bytes(), args.valid.read_bytes()
                if len(rom) != SIZE or len(mask) != SIZE:
                    raise ValueError("Expected 16 KiB base and map")
                base = {"bytes": list(rom), "kind": list(mask)}
            result = project(
                args.file,
                args.action,
                base=base,
                wrap=args.wrap,
                experimental=args.experimental,
                kib=args.kib,
                overlay=bool(args.base),
            )
            issues = [
                d
                for d in result["issues"]
                if d["severity"] == "error" or d["code"] not in args.disable
            ]
            if args.json and (args.action == "lint" or issues):
                print(json.dumps(issues, indent=2))
            else:
                for d in issues:
                    print(
                        f"{d['file']}:{d['line']}:{d['column']} {d['code']} {d['message']}",
                        file=sys.stderr,
                    )
                    for via in d.get("via", []):
                        print(
                            f"  from {via['name']} at {via['file']}:{via['line']}",
                            file=sys.stderr,
                        )
            if any(d["severity"] == "error" or args.strict for d in issues):
                sys.exit(1)
            if args.action == "assemble":
                write(
                    args.o,
                    result["source"],
                    args.wrap,
                    (args.base.read_bytes(), args.valid.read_bytes())
                    if args.base
                    else None,
                    args.experimental,
                    result,
                )
            if args.action == "format":
                text = result["formatted"]
                if args.check:
                    sys.exit(int(text.encode() != args.file.read_bytes()))
                elif args.write:
                    args.file.write_text(text)
                else:
                    print(text, end="")
            if args.action in ("symbols", "xref"):
                records = result["defs"] if args.action == "symbols" else result["xref"]
                if args.json:
                    print(json.dumps(records, indent=2))
                elif args.action == "symbols":
                    for d in records:
                        print(
                            d["name"],
                            d["type"],
                            d.get("value", "-"),
                            d["at"]["file"],
                            d["at"]["line"],
                        )
                else:
                    for name, refs in records.items():
                        print(name, *(f"{r['file']}:{r['line']}" for r in refs))
    except (ValueError, OSError) as e:
        p.error(str(e))
