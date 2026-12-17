"""Native front end for the shared Iskra ROM assembler and conservative listings."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build/asm"
CLI = OUT / "assembler"
SIZE = 16384


def native(mode, data, experimental=False):
    if not CLI.exists():
        subprocess.run(["make", "-s", "assembler"], cwd=ROOT, check=True)
    p = subprocess.run([CLI, mode] + (["--experimental"] if experimental else []), input=data, capture_output=True)
    if p.returncode:
        raise ValueError(p.stderr.decode().strip() or "Invalid input size or NUL in source")
    return p.stdout.decode().splitlines()


def assemble(source, wrap=False, experimental=False):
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
            data[pc], kind[pc], lines[pc] = int(b), int(rest[0]), int(rest[1])
    return data, kind, lines, expected, symbols


def decode(data, experimental=False):
    for line in native("--decode", data, experimental):
        size, text, manual = line.split("\t")
        yield int(size), text, manual


def write(prefix, source, wrap=False, base=None, experimental=False):
    data, kind, lines, expected, symbols = assemble(source, wrap, experimental)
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
    prefix.with_suffix(".bin").write_bytes(data)
    prefix.with_suffix(".valid").write_bytes(kind)
    prefix.with_suffix(".map.json").write_text(json.dumps(dict(symbols=symbols, lines=lines), indent=2))
    source_lines = source.splitlines()
    listing = []
    for pc, (_, text, label) in enumerate(decode(data, experimental)):
        if pc in lines:
            stmt = source_lines[lines[pc]-1].split(";")[0]
            if stmt.split(":")[-1].strip().startswith(".") or lines.get(pc-1) == lines[pc]:
                text, label = "", ""
            listing.append(f"{pc:04X} {data[pc]:02X} {kind[pc]} {text:18} {label:9} {lines[pc]:5} {stmt}")
    prefix.with_suffix(".lst").write_text("\n".join(listing)+"\n")
    return data, kind


def listing(data, mask, flow=None, experimental=False):
    roles = bytearray(SIZE)
    edges = defaultdict(set)
    if flow:
        for record in flow.read_text().splitlines():
            tag, src, dest = record.split()
            if tag == "R":
                roles[int(src)] |= int(dest)
            else:
                edges[int(src)].add(int(dest))
    ins = list(decode(data, experimental))
    # Do not speculate about the bank latch after a join or follow unknown tables.
    todo = [0, 256] + [i for i, r in enumerate(roles) if r & 1]
    starts, targets, operands = set(), {0, 256}, set()
    while todo:
        pc = todo.pop()
        if pc in starts or not mask[pc] or roles[pc] & 6:
            continue
        n, text, _ = ins[pc]
        op, page = data[pc], pc & ~255
        if text.startswith(".") or (n == 2 and (pc % 256 == 255 or not mask[pc+1])):
            continue
        starts.add(pc)
        if n == 2:
            operands.add(pc+1)
        dest = set(edges.get(pc, ()))
        if 0x2c <= op <= 0x2f:
            dest.add(page | data[pc+1])
        targets.update(dest)
        todo.extend(dest)
        if op not in (0x2f, 0x30, 0x3b, 0x33, 0x38):
            todo.append(page | ((pc+n) & 255))

    def name(i):
        return {0: "power_on", 256: "reset_line"}.get(i, f"L{i:04X}")

    result = ["; Reader offset / bytes / manual / evidence. L labels are inferred."]
    pc, kind = 0, 0
    while pc < SIZE:
        if pc in targets:
            result.append(name(pc)+":")
        if not mask[pc]:
            end = pc+1
            while end < SIZE and not mask[end] and end not in targets:
                end += 1
            result.append(f"    .hole {end-pc} ; {pc:04X} unknown")
            pc = end
            continue
        if mask[pc] != kind:
            kind = mask[pc]
            result.append(f".kind {kind}")
        n, text, label = ins[pc]
        conflict = (pc in operands and (pc in starts or roles[pc] & 1)) or roles[pc] in (3,5,7)
        if pc in starts and n == 2 and (pc+1 in targets or pc+1 in starts or
                roles[pc+1] & 5 or mask[pc+1] != kind):
            conflict = True
        if conflict or pc not in starts:
            n, text, label = 1, f".byte ${data[pc]:02X}", "-"
            note = "conflict" if conflict else "table" if roles[pc] & 4 else "operand" if roles[pc] & 2 else "unclassified"
            if roles[pc] & 1:
                note += " / executed " + ins[pc][1]
        else:
            note = "executed" if roles[pc] & 1 else "inferred"
            if 0x2c <= data[pc] <= 0x2f:
                text = text.split()[0]+" "+name((pc & ~255) | data[pc+1])
            if pc in edges:
                note += " -> " + ", ".join(map(name, sorted(edges[pc])))
        result.append(f"    {text:20} ; {pc:04X} {data[pc:pc+n].hex(' '):5} {label:8} {note}")
        pc += n
    return "\n".join(result)+"\n"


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
        source = listing(data, mask, flow if name != "sparse" else None)
        (OUT / f"{name}.asm").write_text(source)
        if write(OUT / name, source) != (data, mask):
            raise ValueError(name+" failed round trip")
        print(name, "verified", len(data), "bytes and validity flags,", source.count(" executed"), "executed")


def test():
    from functional import image
    from logic_manual import encodings
    manual = encodings()
    for i, row in enumerate(native("--isa", b"")[1:]):
        assert row.split("\t")[2] == manual.get(i, "-"), row
    data, mask = image()
    assert hashlib.sha256(data).hexdigest() == "f5a60244573e85d16c672ec614a0294184c0a5c996b5a420f5040e01961b208f"
    assert hashlib.sha256(mask).hexdigest() == "fcd04d8483a1e8b2f453243f69a28e855512856dca734bbcbc4fb37b41e6348e"
    for path in (ROOT / "examples/assembly").glob("*.asm"):
        write(OUT / path.stem, path.read_text(), experimental="alias" in path.stem, base=(data, mask) if ".expect" in path.read_text() else None)
    print("Manual encodings and pre-migration П7 bytes and provenance verified")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["firmware", "test", "assemble", "disassemble"])
    p.add_argument("file", type=Path, nargs="?")
    p.add_argument("-o", type=Path, default=OUT/"output")
    p.add_argument("--experimental", action="store_true")
    p.add_argument("--wrap", action="store_true")
    p.add_argument("--base", type=Path)
    p.add_argument("--valid", type=Path)
    p.add_argument("--flow", type=Path)
    args = p.parse_args()
    try:
        if args.action == "firmware":
            firmware()
        elif args.action == "test":
            test()
        elif not args.file:
            p.error("missing file")
        elif args.action == "assemble":
            if args.base and not args.valid:
                p.error("--base requires --valid")
            write(args.o, args.file.read_text(), args.wrap,
                  (args.base.read_bytes(), args.valid.read_bytes()) if args.base else None, args.experimental)
        else:
            args.o.with_suffix(".asm").write_text(listing(args.file.read_bytes(),
                args.valid.read_bytes() if args.valid else bytes([1])*SIZE, args.flow, args.experimental))
    except ValueError as e:
        p.error(str(e))
