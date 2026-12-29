"""Export the ROM of FAST Interactive and replay it on the circuit model."""

import argparse
import hashlib
import json
import subprocess

from ..console import display
from ..fast.mandelbrot import grid
from ..trainer import KEYS
from .examples import EXAMPLES, source
from .machines import OUT, compiled, screen, stored, typed
from .ports import SOURCES
from .rom import asm, build, codes
from .rom.machine import contacts, session

# Edit a program, list it, run it twice and use each kind of memory.
EDIT = """word x = 0
for i = 1 to 20
x += i
end
print x
<LIST>
<RUN>"""
# Numbers with a sign, and parts of a text.
PARTS = """byte t[6]
integer a = -7
t[0 : 3] = a / 2
if t[0 : 3] == " -3" and a < 1
a = number(t[0 : 3]) ^ 2
end
print a, abs(-a)
<LIST>
<RUN>"""
STEPS = 60000
GAMES = {
    "motion": "Motion",
    "life": "Life",
    "pong": "Pong",
    "game2048": "2048",
    "sokoban": "Sokoban",
    "xonix": "Xonix",
    "piton": "Piton",
    "ochko": "Ochko",
    "junkyard": "Junkyard",
    "maze": "Maze",
    "laser": "Laser",
    "cascade": "Cascade",
    "treasure-island": "Treasure Island",
    "seabattle": "Sea Battle",
    "chess4": "Small chess",
}


def port(name):
    return (SOURCES / (name + ".fi")).read_text()


def replay(text=EDIT):
    """The two circuit models must agree with the fast model on each digit."""
    _, (data, kind, _), _ = build()
    keys = bytes(contacts(text))
    # A running program looks for keys. After the last one, it finds none.
    script = " ".join([*(f"{k:02x}" for k in keys), "continuous"]).encode()

    def start(model):
        command = ["build/circuit/library-" + model, *f"0 0 0 4 {STEPS} 1 0 0".split()]
        return subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE)

    models = [start(model) for model in ("reference", "edge")]
    traces = [m.communicate(data + kind + script, timeout=90)[0] for m in models]
    if any(m.returncode for m in models) or traces[0] != traces[1]:
        raise ValueError("the circuit models differ")
    rows = [row.split() for row in traces[0].splitlines()]
    shown = display(bytes(int(row[2], 16) for row in rows if row[0] == b"D"))
    waits = [row for row in rows if row[0] == b"W"]
    if len(waits) != len(keys) + 1:
        raise ValueError("the circuit stopped before the last key")
    if shown != session(keys)[0]:
        raise ValueError(("the circuit shows other text", shown))
    return STEPS


def verify(name):
    """Run one example on both machines."""
    _, keys, want = EXAMPLES[name]
    keys = bytes(contacts(keys))
    stats, events, ram = typed(source(name), keys)
    native, shown, _ = compiled(source(name), keys)
    out = screen(events)
    if out != screen(shown):
        raise ValueError((name, "the compiled program shows other text"))
    if want is None:
        points = [row for row in out.splitlines() if row]
        want = [n == 0 for n in grid()]
        if [c == "*" for row in points for c in row.ljust(32)] != want:
            raise ValueError((name, "escape grid"))
    elif out.split() != want.split():
        raise ValueError((name, out))
    return dict(ticks=stats["ticks"], native=native["ticks"], stored=stored(ram))


def waits():
    """ROM ranges whose return address tells what a key is wanted for."""
    _, (_, _, symbols), cost = build()
    names = dict(read="key", number="readnumber", key="s_key", text="s_ask")
    return {
        use: [symbols[name.upper()], symbols[name.upper()] + cost[name]]
        for use, name in names.items()
    }


def export():
    text, (data, kind, _), _ = build()
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT / "interactive.asm").write_text(text)
    (OUT / "interactive.rom").write_bytes(data)
    (OUT / "interactive.valid").write_bytes(kind)
    catalog = dict(
        words={word: contact for word, (contact, _) in codes.WORDS.items()},
        commands=codes.COMMANDS,
        quoted={char: contact for contact, char in codes.typed().items()},
        letters={c: KEYS[c] for c in codes.LETTERS},
        waits=waits(),
        cells=asm.RAM,
        rom=data.hex(),
        mask=kind.hex(),
        sha256=hashlib.sha256(data + kind).hexdigest(),
        programs={
            name: dict(title=title, source=source(name), input=keys)
            for name, (title, keys, _) in EXAMPLES.items()
        }
        | {
            name: dict(title=title, group="Ports of П7 programs", source=port(name))
            for name, title in GAMES.items()
        },
    )
    (OUT / "interactive.json").write_text(
        json.dumps(catalog, ensure_ascii=False) + "\n"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", action="store_true", help="only export the ROM")
    args = parser.parse_args()
    export()
    if args.assets:
        return
    print("Circuit replay:", replay() + replay(PARTS), "instructions")
    for name in EXAMPLES:
        row = verify(name)
        print(
            f"{name:12} {row['stored']:4} bytes {row['ticks'] / 1e7:8.2f} s typed "
            f"and run {row['native'] / 1e7:8.2f} s compiled"
        )


if __name__ == "__main__":
    main()
