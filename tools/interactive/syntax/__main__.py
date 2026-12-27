"""Experimental syntax lab. Read source from stdin or reproduce the comparison."""

import argparse
import json
import sys

from ...fast.minimal import DIALECTS, Parser
from ..session import keys, native
from .machine import contacts, session
from .metrics import overlay
from .study import ROOT, collect, report, save


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmd = parser.add_subparsers(dest="action", required=True)
    for action in ("lower", "export"):
        cmd.add_parser(action).add_argument("dialect", choices=DIALECTS)
    for action in ("keys", "bench", "report"):
        cmd.add_parser(action)
    args = parser.parse_args()
    try:
        if args.action == "bench":
            data = collect()
            save(data)
            print(ROOT / "results.json")
        elif args.action == "report":
            path = ROOT / "report.md"
            path.write_text(report(json.loads((ROOT / "results.json").read_text())))
            print(path)
        elif args.action == "keys":
            stream = bytearray()
            for row in sys.stdin:
                s = row.strip()
                if s.startswith("<"):
                    stream.extend(keys(s if s.endswith(">") else s + "\n"))
                else:
                    stream.extend(contacts(overlay(row, False)))
            print(session(stream)[0], end="")
        else:
            listing = Parser(args.dialect).parse(sys.stdin.read()).compact()
            print(
                json.dumps(native(listing))
                if args.action == "export"
                else listing.rstrip()
            )
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
