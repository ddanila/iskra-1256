import argparse
import json
import os
from pathlib import Path
import subprocess
from .compiler import Compiler
from .targets import TARGETS, ROM, resolve
from .numeric import decode
from .profile import read_profile, report
from .runtime import ROOT, execute, read
from .projects import build, read_files, save


def main():
    parser = argparse.ArgumentParser(
        description="FAST native compiler and Iskra linker"
    )
    parser.add_argument("action", choices=["run", "dump-ir", "build", "trace"])
    parser.add_argument("source", type=Path)
    parser.add_argument("--steps", type=int, default=1024)
    parser.add_argument("--target", choices=TARGETS)
    parser.add_argument("--cassette", type=Path)
    parser.add_argument(
        "--data", type=Path, help="a text to put behind the program on its cassette"
    )
    parser.add_argument("--asm", action="append", type=Path, default=[])
    parser.add_argument(
        "-O", type=lambda x: x if x == "s" else int(x), choices=(0, 1, 2, "s")
    )
    parser.add_argument("-o", type=Path)
    parser.add_argument("--kib", type=int, choices=ROM.ram)
    parser.add_argument(
        "--arg", action="append", type=lambda x: x if "." in x else int(x, 0)
    )
    parser.add_argument("--key", action="append", type=lambda x: int(x, 0), default=[])
    parser.add_argument(
        "--relaxed", action="store_true", help="accept undeclared names"
    )
    parser.add_argument(
        "--checked", action="store_true", help="stop at a wrong array index"
    )
    parser.add_argument(
        "--profile", action="store_true", help="show the time that each line takes"
    )
    args = parser.parse_args()
    try:
        subprocess.run(["make", "-s", "fast-tools"], check=True)
        if args.action == "dump-ir":
            resolve(args.target or "rom").validate(args.kib or 4)
            if args.source.suffix == ".fi":
                from .minimal import Parser

                for stmt in (
                    Parser(strict=not args.relaxed, resident=False)
                    .parse(args.source.read_text())
                    .statements
                ):
                    print(stmt.line, *stmt.tokens, sep="\t")
                return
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
        if args.data:
            for name, text in read_files([args.data]).items():
                if spec["files"].setdefault(name, text) != text:
                    raise ValueError("duplicate project file " + name)
            spec["data"] = args.data.name
        for key, val in [
            ("target", args.target),
            ("args", args.arg),
            ("opt", args.O),
            ("kib", args.kib),
        ]:
            if val is not None:
                spec[key] = val
        if args.cassette and args.action != "run":
            raise ValueError("--cassette is only valid for run")
        if args.action == "run":
            spec.setdefault("args", [])
        if spec["entry"].endswith(".fast") and spec.get("args"):
            spec["args"] = [
                str(n) if isinstance(n, int) and abs(n) > 2**53 - 1 else n
                for n in spec["args"]
            ]
        if args.relaxed:
            spec["strict"] = False
        if args.checked:
            spec["checked"] = True
        result = build(spec)
        debug = result["debug"]
        link = result["link"]
        segments = [result, *result.get("segments", [])]
        size = sum(
            s["link"].get("capacity", 16384) - s["link"]["free"] for s in segments
        )
        if args.action == "trace":
            from .trace import compare

            subprocess.run(["make", "-s", "circuit-library-tools"], check=True)
            found = compare(result, args.steps)
            path = args.o or ROOT / "trace.json"
            path.write_text(json.dumps(found, indent=2) + "\n")
            if found["firstDifference"]:
                raise ValueError(f"circuit mismatch, see {path}")
            print(
                f"{path} · {len(found['pcs'])} matching retirements · {found['stop']}"
            )
            return
        if args.action == "run":
            ram = bytearray(debug["kib"] * 1024)
            for addr, n in debug["initial"].items():
                ram[addr] = n
            if debug["done"] is None:
                raise ValueError("run requires a done label")
            times = ROOT / f"profile-{os.getpid()}.txt" if args.profile else None
            # Results, traps and the end belong to the last segment.
            end = segments[-1]["debug"]
            stats, ram, crt = execute(
                result["bytes"],
                result["kind"],
                ram,
                result["symbols"].get("FN_MAIN", debug.get("origin", 0)),
                end["done"],
                end["trap"] or 65535,
                contacts=args.key,
                boot=debug if "tape" in debug else None,
                tape=args.cassette.read_bytes() if args.cassette else None,
                domain=end["sqrtTrap"],
                bounds=end.get("rangeTrap"),
                profile=times,
            )
            if times:
                print(report(read_profile(times), debug, spec["files"]))
                times.unlink()
            frame = end["frames"].get(end["ending"], {})
            print(
                json.dumps(
                    dict(
                        stats,
                        result=decode(
                            frame.get("resultType"), read(ram, frame.get("result", ()))
                        ),
                        rom=size,
                        cells=len(link["cells"]),
                        displayHex=crt.hex(),
                    )
                )
            )
        else:
            prefix = args.o or ROOT / args.source.name.removesuffix(
                ".iskra.json"
            ).removesuffix(".asm").removesuffix(".fast").removesuffix(".fi")
            save(result, prefix)
            prefix.with_suffix(".iskra.json").write_text(
                json.dumps(spec, indent=2) + "\n"
            )
            if "tape" in debug:
                print(
                    f"{prefix}.tap, {prefix}.boot.bin, {size} executable RAM bytes"
                )
                return
            print(
                f"{prefix}.bin, {size} ROM bytes, maximum call depth {link['depth']}"
            )
    except (ValueError, OSError, KeyError, TypeError) as exc:
        parser.error(f"{args.source}: {exc}")


if __name__ == "__main__":
    main()
