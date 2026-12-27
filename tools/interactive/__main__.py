"""Run a keyboard transcript or a host-lowered program on the functional core."""

import argparse
import json
from pathlib import Path
import sys
from .bytecode import ENGINES
from .language import Program
from .profile import OUT, measure
from .session import session, native


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmd = parser.add_subparsers(dest="command", required=True)
    cmd.add_parser("keys", help="read keyboard transcript from stdin")
    convert = cmd.add_parser("export", help="emit a native FAST project as JSON")
    convert.add_argument("source", type=Path)
    run = cmd.add_parser("run", help="lower a FAST subset program and check its result")
    run.add_argument("source", type=Path)
    run.add_argument("--engine", choices=ENGINES, default="hybrid")
    run.add_argument("--arg", action="append", default=[], type=int)
    args = parser.parse_args()
    try:
        if args.command == "keys":
            transcript = sys.stdin.read()
            if transcript.endswith(">\n"):
                transcript = transcript[:-1]
            print(session(transcript)[0], end="")
            return
        if args.command == "export":
            print(json.dumps(native(args.source.read_text()), indent=2))
            return
        p = Program(args.source.read_text())
        stats, ram = measure(p, args.engine, p.memory(args.arg), OUT / "run")
        addr = 256 + p.result
        t = p.procs["main"].result
        if t == "decimal":
            stats["result"] = int(ram[addr : addr + 8][::-1].hex())
        elif t:
            stats["result"] = int.from_bytes(ram[addr : addr + 2], "little")
        print(json.dumps(stats))
    except (ValueError, OverflowError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
