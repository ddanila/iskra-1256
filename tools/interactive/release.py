"""Export the ROM of FAST Interactive and replay it on the circuit model."""

import argparse
import hashlib
import json
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor

from ..console import display
from ..fast.mandelbrot import grid
from ..trainer import KEYS
from .examples import EXAMPLES, source
from .machines import OUT, compiled, screen, stored, typed
from .observer import Cassette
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
FRACTIONS = """fraction x = 2.5E-3
fraction t[2]
t[1] = (x - 7) * 1.1 / 3
print t[1] : 9.4, integer(t[1]), " ", sqrt(x) < 1
print exp(-x), " ", ln(x), " ", x ^ 1.5
print sin(x), " ", tan(t[1]), " ", atan(t[1])
<LIST>
<RUN>"""
# Each of these ends with its only use of the tape, since the circuit model gives
# a program that looks for a key the next one of the text.
TAPES = [
    """byte t[3]
for i = 0 to 2
t[i] = i + 65
end
save "T", t[0 : 3]
t[0] = 0
rewind
load "T", t[0 : 3]
put t[0 : 3]
<RUN>""",
    'print 5\nsave "P"\n',
    "load\n",
]
# A busy printer, and a converter that reads what another one puts out.
DEVICES = """word a = device(36, 8, 1)
a = device(36, 10, 44)
a = device(32, 11, 0)
wait 1
a = device(32, 12, 0)
output 12
print a, device(32, 14, 0), "Ж"
output 5
print a
a = device(33, 4, 0)
<LIST>
<RUN>"""
ATTACHED = dict(
    ISKRA_PRINTER="1", ISKRA_DARO="0,2,0", ISKRA_ANALOG="loop", ISKRA_ANALOG_LOOP="1"
)
STEPS, LONG = 60000, 250000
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
    "eclipse-art": "Eclipse · record the pictures",
    "eclipse": "Eclipse · the film",
}
CALCULATIONS = {
    "survey1": "Mine survey · two series of heights and lengths",
    "survey2": "Mine survey · the first lengths are horizontal",
    "workbook-acid": "Acid and base · pH and indicators",
    "workbook-complex": "EDTA · pM",
    "workbook-redox": "Redox · potential",
    "izluchatel": "Izluchatel · a sound emitter",
}


def port(name):
    folder = "science" if name in CALCULATIONS else "games"
    return (SOURCES / folder / (name + ".fi")).read_text()


def replay(text=EDIT, steps=STEPS, tape=None, devices=None):
    """The two circuit models must agree with the fast model on each digit."""
    _, (data, kind, _), _ = build()
    keys = bytes(contacts(text))
    # A running program looks for keys. After the last one, it finds none.
    recorded = tape.data if tape else b""
    script = " ".join([*(f"{k:02x}" for k in keys), "continuous"]).encode()

    def start(model):
        command = ["build/circuit/library-" + model, *f"0 0 0 4 {steps} 1".split()]
        command += [str(int(bool(devices))), "0"]
        if tape:
            command.append(str(len(tape.data)))
        return subprocess.Popen(
            command,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            env=dict(os.environ) | (devices or {}),
        )

    models = [start(model) for model in ("reference", "edge")]
    traces = [
        m.communicate(data + kind + recorded + script, timeout=300)[0] for m in models
    ]
    if any(m.returncode for m in models) or traces[0] != traces[1]:
        raise ValueError("the circuit models differ")
    rows = [row.split() for row in traces[0].splitlines()]
    shown = display(bytes(int(row[2], 16) for row in rows if row[0] == b"D"))
    waits = [row for row in rows if row[0] == b"W"]
    if len(waits) != len(keys) + 1:
        raise ValueError("the circuit stopped before the last key")
    # The circuit starts with empty RAM, and SAVE records unused bytes of a page as well.
    empty = bytes(4096)
    fast, _, _, events = session(keys, ram=empty, tape=tape, devices=devices)
    if shown != fast:
        raise ValueError(("the circuit shows other text", shown))
    if [int(r[2], 16) for r in rows if r[0] == b"P"] != [c for c, _ in events["W"]]:
        raise ValueError("the circuit prints another text")
    if tape and tape.data.hex() != next(r[-1] for r in rows if r[0] == b"T").decode():
        raise ValueError("the circuit records another tape")
    return steps


def replay_tapes():
    """Data, a program saved and the same program loaded, all at once."""
    saved = Cassette()
    session(TAPES[1], tape=saved)
    tapes = [Cassette(), Cassette(), saved]
    with ThreadPoolExecutor(3) as pool:
        return sum(pool.map(replay, TAPES, [LONG] * 3, tapes))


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
            for name, title in (GAMES | CALCULATIONS).items()
        },
    )
    pictures = Cassette()
    typed(port("eclipse-art"), tape=pictures)
    catalog["programs"]["eclipse"]["tape"] = pictures.data.hex()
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
    print("With fractions:", replay(FRACTIONS, LONG), "instructions")
    print("With devices:", replay(DEVICES, LONG, devices=ATTACHED), "instructions")
    print("With a tape:", replay_tapes(), "instructions")
    for name in EXAMPLES:
        row = verify(name)
        print(
            f"{name:12} {row['stored']:4} bytes {row['ticks'] / 1e7:8.2f} s typed "
            f"and run {row['native'] / 1e7:8.2f} s compiled"
        )


if __name__ == "__main__":
    main()
