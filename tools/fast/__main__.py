import argparse
import json
from pathlib import Path
import subprocess
from .compiler import Compiler
from .runtime import ROOT, run, write


def main():
    parser = argparse.ArgumentParser(description="FAST native compiler")
    parser.add_argument("action", choices=["compile", "run", "dump-ir"])
    parser.add_argument("source", type=Path)
    parser.add_argument("-O", type=int, choices=range(3), default=2)
    parser.add_argument("-o", type=Path)
    parser.add_argument("--kib", type=int, choices=[4, 8, 16, 32, 48, 64], default=4)
    parser.add_argument("--arg", action="append", type=lambda x: int(x, 0), default=[])
    args = parser.parse_args()
    try:
        subprocess.run(["make", "-s", "fast-tools"], check=True)
        c = Compiler(args.source.read_text(), args.O, args.kib)
        if args.action == "compile":
            prefix = args.o or ROOT / args.source.stem
            write(c, prefix)
            print(
                f"{prefix}.bin, {sum(map(bool, c.kind))} ROM bytes, maximum call depth {c.frames['main']['depth']}"
            )
        elif args.action == "dump-ir":
            for group in c.groups:
                print(group.line, *group.ops, sep="\t")
        else:
            stats, _, crt = run(c, args.arg)
            print(json.dumps(dict(stats, displayHex=crt.hex())))
    except (ValueError, OSError) as exc:
        parser.error(f"{args.source}: {exc}")


if __name__ == "__main__":
    main()
