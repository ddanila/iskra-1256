import argparse
import json
from pathlib import Path
import subprocess
from .compiler import Compiler
from .numeric import decode
from .runtime import ROOT, execute, read
from .projects import build, read_files, save


def main():
    parser = argparse.ArgumentParser(
        description="FAST native compiler and Iskra linker"
    )
    parser.add_argument(
        "action", choices=["compile", "run", "dump-ir", "link", "build"]
    )
    parser.add_argument("source", type=Path)
    parser.add_argument("--asm", action="append", type=Path, default=[])
    parser.add_argument(
        "-O", type=lambda x: x if x == "s" else int(x), choices=(0, 1, 2, "s")
    )
    parser.add_argument("-o", type=Path)
    parser.add_argument("--kib", type=int, choices=[4, 8, 16, 32, 48, 64])
    parser.add_argument(
        "--arg", action="append", type=lambda x: x if "." in x else int(x, 0)
    )
    parser.add_argument("--key", action="append", type=lambda x: int(x, 0), default=[])
    args = parser.parse_args()
    try:
        subprocess.run(["make", "-s", "fast-tools"], check=True)
        if args.action == "dump-ir":
            c = Compiler(
                args.source.read_text(),
                args.O if args.O is not None else 2,
                args.kib or 4,
            )
            for group in c.groups:
                print(group.line, *group.ops, sep="\t")
            return
        if args.source.suffix == ".json":
            spec = json.loads(args.source.read_text())
        else:
            spec = dict(
                version=1,
                entry=args.source.name,
                files=read_files([args.source, *args.asm]),
            )
        for key, val in [("args", args.arg), ("opt", args.O), ("kib", args.kib)]:
            if val is not None:
                spec[key] = val
        if args.action == "run":
            spec.setdefault("args", [])
        result = build(spec)
        debug = result["debug"]
        link = result["link"]
        if args.action == "run":
            ram = bytearray(debug["kib"] * 1024)
            for addr, n in debug["initial"].items():
                ram[addr] = n
            if debug["done"] is None:
                raise ValueError("run requires a done label")
            stats, ram, crt = execute(
                result["bytes"],
                result["kind"],
                ram,
                result["symbols"].get("FN_MAIN", 0),
                debug["done"],
                debug["trap"] or 65535,
                contacts=args.key,
                domain=debug["sqrtTrap"],
            )
            frame = debug["frames"].get("main", {})
            print(
                json.dumps(
                    dict(
                        stats,
                        result=decode(
                            frame.get("resultType"), read(ram, frame.get("result", ()))
                        ),
                        rom=16384 - link["free"],
                        cells=len(link["cells"]),
                        displayHex=crt.hex(),
                    )
                )
            )
        else:
            prefix = args.o or ROOT / args.source.name.removesuffix(
                ".iskra.json"
            ).removesuffix(".asm").removesuffix(".fast")
            save(result, prefix)
            prefix.with_suffix(".iskra.json").write_text(
                json.dumps(spec, indent=2) + "\n"
            )
            if spec["entry"].endswith(".fast"):
                meta = dict(
                    frames=debug["frames"],
                    locations=debug["locations"],
                    decisions=debug["decisions"],
                    sourceLines={
                        str(pc): loc["line"] for pc, loc in debug["pcs"].items()
                    },
                    romBytes=16384 - link["free"],
                    ramKiB=debug["kib"],
                )
                prefix.with_suffix(".fast.json").write_text(
                    json.dumps(meta, indent=2) + "\n"
                )
            print(
                f"{prefix}.bin, {16384 - link['free']} ROM bytes, maximum call depth {link['depth']}"
            )
    except (ValueError, OSError, KeyError, TypeError) as exc:
        parser.error(f"{args.source}: {exc}")


if __name__ == "__main__":
    main()
