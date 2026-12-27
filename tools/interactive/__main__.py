"""Run a keyboard transcript or a host-lowered program on the functional core."""

import argparse
import json
import sys
from pathlib import Path

from ..fast.common import import_numbered, interactive
from .bytecode import ENGINES
from .language import Program
from .profile import OUT, measure
from .session import keys
from .syntax.machine import TOKENS, contacts, session


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmd = parser.add_subparsers(dest="command", required=True)
    cmd.add_parser("keys", help="read keyboard transcript from stdin")
    for action in ("import", "load", "export"):
        sub = cmd.add_parser(action)
        sub.add_argument("source", type=Path)
        if action != "import":
            sub.add_argument("--relaxed", action="store_true")
        if action == "load":
            sub.add_argument("--key", action="append", default=[], type=int)
    run = cmd.add_parser("run", help="lower a FAST subset program and check its result")
    run.add_argument("source", type=Path)
    run.add_argument("--relaxed", action="store_true")
    run.add_argument("--key", action="append", default=[], type=int)
    run.add_argument("--engine", choices=ENGINES, default="hybrid")
    run.add_argument("--arg", action="append", default=[], type=int)
    args = parser.parse_args()
    try:
        if args.command == "keys":
            stream = []
            for row in sys.stdin:
                stream.extend(
                    keys(row if row.startswith(("<BREAK>", "<LINE>")) else row.rstrip())
                    if row.startswith("<")
                    or row.strip().upper() in ("STEP", "CONTINUE", "STOP")
                    else contacts(row)
                )
            print(session(stream)[0], end="")
            return
        if args.command == "import":
            print(import_numbered(args.source.read_text(), TOKENS), end="")
            return
        if args.command == "load" or (
            args.command == "run" and args.source.suffix == ".fi"
        ):
            data = interactive(args.source.read_text(), TOKENS, not args.relaxed)
            print(session(data["contacts"] + [77, *args.key])[0], end="")
            return
        if args.command == "export":
            print(
                json.dumps(
                    dict(
                        entry="main.fast",
                        strict=not args.relaxed,
                        files={"main.fast": args.source.read_text()},
                        args=[],
                    ),
                    indent=2,
                )
            )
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
