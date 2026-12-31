"""Where the time of a port goes, by procedure, in the code of both compilers.

One comes from the compiler on the Iskra and the other from the Python compiler for the
same card. Both take the listing that FAST Interactive records.
"""

import argparse
import re
from bisect import bisect_right
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from ..fast import selfhost
from ..fast.projects import build
from ..fast.targets import CARD
from .machines import built_on_iskra, listed
from .observer import run
from .ports import PORTS, chosen, since


def spent(card, port):
    """The ticks at each address while the port plays."""

    def played(keys):
        return run(card, bytes(port.ram), keys)[2]

    keys = chosen(port.keys, lambda keys: since(played(keys), 0))
    return {at: ticks for at, _, ticks in played(keys)["P"]}


def by_procedure(ticks, places):
    """Seconds of each procedure, from the address where it begins"""
    starts = sorted(places)
    found = Counter()
    for at, n in ticks.items():
        i = bisect_right(starts, at)
        found[places[starts[i - 1]] if i else "start"] += n / 1e7
    return found


def on_iskra(port, text):
    return by_procedure(spent(built_on_iskra(text), port), selfhost.procedures(text))


def from_python(port, text):
    files = {"main.fast": text}
    made = build(dict(entry="main.fast", files=files, target="unharvard", opt=2))
    debug = made["debug"]
    stops = {"DONE": debug["done"], "FAULT": debug.get("rangeTrap", 65535)}
    places = {int(at): row["proc"] for at, row in debug["pcs"].items()}
    # The lower half only jumps to the program, as built_on_iskra() has it.
    code, kinds = bytearray(made["bytes"]), bytearray(made["kind"])
    code[:3], kinds[:3] = [48, CARD.origin >> 8, 0], b"\1" * 3
    return by_procedure(spent((code, kinds, stops), port), places)


def compare(port):
    text = listed(re.sub(r"const pace = \d+", "const pace = 0", port.source()))
    return on_iskra(port, text), from_python(port, text)


def table(name, found, limit):
    rows = [f"{name}: {', '.join(f'{sum(f.values()):.3f} s' for f in found)}"]
    tops = [f.most_common(limit) for f in found]
    for i in range(max(map(len, tops))):
        cells = [f"{t[i][1]:8.3f}  {t[i][0]:16}" if i < len(t) else "" for t in tops]
        rows.append("".join(f"{cell:30}" for cell in cells).rstrip())
    return "\n".join(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("ports", nargs="*", default=["ochko", "game2048", "xonix"])
    parser.add_argument("--limit", type=int, default=12, help="procedures of each")
    args = parser.parse_args()
    ports = [port for port in PORTS if port.name in args.ports]
    with ThreadPoolExecutor() as pool:
        for port, found in zip(ports, pool.map(compare, ports), strict=True):
            print(table(port.name, found, args.limit), end="\n\n")


if __name__ == "__main__":
    main()
