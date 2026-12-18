"""Find and verify trainer dictionary and П7 listing witnesses."""

import argparse
import json
from pathlib import Path

from . import dictionary
from .console import encode
from .trainer import contacts

OUT = Path("build/firmware-words")
PAIRS = {"pause": ("word-pause", "word-stop"), "print": ("word-print", "word-line")}
WORDS = {name for pair in PAIRS.values() for name in pair}


def runs(image):
    if image == "trainer":
        source = "PROGRAM\nA=2**3.\nEND$$"
        prefix = [f"{k:02x}" for k in contacts(source)]
        for name, key in zip(PAIRS["pause"], ("52@6000", "52"), strict=True):
            yield {"id": name, "image": image, "ramKiB": 4, "contacts": [*prefix, key]}
    else:
        for name, suffix in zip(PAIRS["print"], ("ПЕЧАТЬ", ""), strict=True):
            lines = ["#СТОП", "#СТОП", "ПРОГР 1" + suffix]
            yield {
                "id": name,
                "image": image,
                "ramKiB": 4,
                "contacts": b"".join(map(encode, lines)).decode().split(),
            }


def validate(name, trace, output):
    # Only the last contact can initiate the target. Exclude source echo,
    # earlier command diagnostics and the shared keyboard expansion at $0376.
    trainer = name in PAIRS["pause"]
    if trainer:
        paused = name == "word-pause"
        expected = b"!0015 PAUSE\r\n" if paused else b"!0017 STOP\r\n"
        sites = {0x10C9, 0xF47, 0xF21, 0xD8E, 0xDAF, 0xCE7, 0xCEA}
        readers = {0xB71, 0xBBB, 0xA07}
    else:
        listing = name == "word-print"
        expected = b"\r\n1 CTO\xf0\r\n" + (b"2 CTO\xf0\r\n" if listing else b"") + b":"
        sites = {0x6F3, 0x6FB, 0x1F2, 0x1F4, 0x1F8}
        readers = {0x28DE}
    if not output.endswith(expected):
        raise ValueError(f"{name} display changed")
    ram = bytearray(256)
    path = []
    reads = []
    with trace.open() as stream:
        for row in stream:
            if row.startswith("K"):
                path.clear()
                reads.clear()
                continue
            pc, dest, kind, before, _, sp, new_sp, *data = map(int, row.split())
            # Journey suffixes carry lookup or I/O fields, then RAM accesses.
            offset = 2 if kind in (3, 4) else 3 if kind >= 5 else 0
            for i in range(offset, len(data), 5):
                op, addr, _, _, value = data[i : i + 5]
                if op == 1 and addr < len(ram):
                    ram[addr] = value
            if pc in sites:
                path.append((pc, dest, before & 255, sp, new_sp))
            if kind == 4 and pc in readers and (trainer or 0x28A3 <= data[0] <= 0x28AA):
                if not trainer:
                    slot = data[0]
                    # grammar_state, A0, B4 restart offset and B9 remaining
                    if (ram[4], ram[0x18], ram[0x24], ram[0x29]) != (
                        1,
                        slot & 255,
                        0xAB,
                        0x28AB - slot,
                    ):
                        raise ValueError(f"{name} grammar state changed at {slot:04X}")
                reads.append((pc, data[0]))
    edges = [(pc, dest) for pc, dest, *_ in path]
    if trainer:
        token = 0xCA if paused else 0xCC
        want = [(0xF47, 0xF49), (0x10C9, 0x10CB)]
        if paused:
            want += [(0xF47, 0xF1C), (0xF21, 0xD89)]
        want += [(0xD8E, 0xD8F), (0xDAF, 0xCE7), (0xCE7, 0xB6F), (0xCEA, 0xBB2)]
        slots = [(0xB71, 0xB00 + ((token + 0xB5) & 255)), (0xBBB, 0xB00 + token - 1)]
        base, length = (0xA29, 5) if paused else (0xA97, 4)
        slots += [(0xA07, i) for i in range(base, base + length)]
        state = {pc: acc for pc, _, acc, _, _ in path}
        if (
            state.get(0x10C9) != 1
            or state.get(0xD8E) != token
            or state.get(0xCE7) != token
            or (paused and state.get(0xF21) != 13)
        ):
            raise ValueError(f"{name} CHAR or diagnostic selection changed")
    else:
        slots = [(0x28DE, i) for i in range(0x28A3, 0x28AB if listing else 0x28A4)]
        want = [(0x6F3, 0x6F5)]
        if listing:
            want = [
                (0x6F3, 0x6FB),
                (0x6FB, 0x1D3),
                (0x1F2, 0x1F4),
                (0x1F4, 0x1CF),
                (0x1F2, 0x1F6),
                (0x1F8, 0x1CC),
            ]
    calls = {0xF21, 0xDAF, 0xCE7, 0xCEA} if trainer else {0x6FB}
    if any(nxt != (sp + 1) % 16 for pc, _, _, sp, nxt in path if pc in calls):
        raise ValueError(f"{name} call stack changed")
    if reads != slots or edges != want:
        raise ValueError(f"{name} unexpected path {path} or reads {reads}")


def candidates(target):
    if target == "pause":
        for body in ("PAUSE 1", "A=2**3", "A=2**3.", "DO2I=1,3\n2A=I"):
            for mode in ("<DISPLAY>", "<CHAR>"):
                keys = [f"{k:02x}" for k in contacts(f"PROGRAM\n{body}\nEND$$" + mode)]
                yield keys
                yield [*keys[:-1], keys[-1] + "@6000"]
    else:
        for cmd in ("ПЕЧАТЬ(1,)", "ПРОГР 1", "ПРОГР 1,ПЕЧАТЬ", "ПРОГР 1ПЕЧАТЬ"):
            yield b"".join(map(encode, ["#СТОП", "#СТОП", cmd])).decode().split()


def search(target):
    from .firmware_search import profile

    trainer = target == "pause"
    image = "trainer" if trainer else "p7"
    reader, first, length = (0xA07, 0xA29, 5) if trainer else (0x28DE, 0x28A3, 6)
    gate = (0xF47, 0xF1C) if trainer else (0x6F3, 0x6FB)
    results = []
    for keys in candidates(target):
        run, events = profile(
            {"id": "probe", "image": image, "ramKiB": 4, "contacts": keys}
        )
        if not events:
            continue
        slots = {k[2] for k in events if k[:2] == ("T", reader)}
        matched = len(slots.intersection(range(first, first + length)))
        selected = ("E", *gate) in events
        results.append(dict(run, matched=matched, selected=selected))
        if selected and matched == length:
            break
    # Try removing line separators without changing either outcome. Keep
    # the readable multi-line versions as the public recordings.
    reduced = []
    for original in runs(image):
        keys = [k for k in original["contacts"] if k != "51"]
        if trainer and len(keys) < len(original["contacts"]):
            fresh, events = profile(dict(original, contacts=keys))
            if events:
                reduced.append(fresh)
    (OUT / (target + ".json")).write_text(
        json.dumps({"probes": results, "compact": reduced}, indent=2) + "\n"
    )
    if not results or not results[-1]["selected"] or results[-1]["matched"] != length:
        raise ValueError(f"{target} directed search exhausted")


def main():
    from .firmware_search import profile

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", choices=[*PAIRS, "eof", "pr"])
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if args.target == "pr":
        return dictionary.search_pr()
    if args.target in (None, "eof"):
        dictionary.search_eof()
        if args.target:
            return
    if args.target:
        search(args.target)
    for image in ("p7", "trainer"):
        for run in runs(image):
            if args.target and run["id"] not in PAIRS[args.target]:
                continue
            fresh, events = profile(run, journey=OUT / (run["id"] + ".trace"))
            if not events:
                raise ValueError(run["id"])
            print(run["id"], fresh["retired"], "retirements", *run["contacts"])


if __name__ == "__main__":
    main()
