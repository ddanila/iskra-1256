"""Type at the keyboard of FAST Interactive, or load a program into it."""

import argparse
import sys
from pathlib import Path

from ..fast.common import keyboard_source
from .machines import screen, typed
from .rom.machine import contacts, session


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("keys", help="type the lines of the standard input")
    for name, text in (
        ("load", "type a program and run it"),
        ("show", "print the lines that load would type"),
    ):
        command = commands.add_parser(name, help=text)
        command.add_argument("source", type=Path)
        command.add_argument(
            "--relaxed", action="store_true", help="accept undeclared names"
        )
        if name == "load":
            command.add_argument(
                "--key", action="append", default=[], type=int, help="a contact"
            )
    args = parser.parse_args()
    try:
        if args.command == "keys":
            print(session(bytes(contacts(sys.stdin.read())))[0], end="")
            return
        text = args.source.read_text()
        if args.command == "show":
            print(keyboard_source(text, not args.relaxed)[0], end="")
            return
        events = typed(text, bytes(args.key), not args.relaxed)[1]
        print(screen(events), end="")
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
