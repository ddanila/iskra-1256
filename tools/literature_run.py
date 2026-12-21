"""Replay a literature experiment on the existing cold-start comparison harness."""

import hashlib
import json
import os
import subprocess
from pathlib import Path

from .circuit import image
from .console import display, encode

OUT = Path("build/literature")
SOURCES = json.loads(Path("docs/literature.json").read_text())


APPLIED = json.loads(Path("docs/applied.json").read_text())


def link(source):
    return source["url"] + (
        "#page=" + str(source["pages"][0])
        if source.get("file", "scan.pdf").endswith(".pdf") and not source.get("local")
        else ""
    )


def example(key, source, title, lines, inputs, expected, note):
    lines = lines + ["СЧЕТ"]
    head = contacts(lines)
    data = {
        "id": "history-" + key,
        "title": title,
        "lines": lines,
        "expected": expected,
        "ramKiB": 4,
        "corrections": note,
        "source": SOURCES[source]["title"],
        "url": SOURCES[source]["url"] + "#page=" + str(SOURCES[source]["pages"][0]),
        "contacts": head + contacts(inputs),
    }
    if inputs:
        data.update(inputs=inputs, start=len(head))
    return data


def contacts(lines):
    return b"".join(map(encode, lines)).decode().split()


class Runs:
    def __init__(self, compare=False):
        self.compare = compare
        self.records = []
        self.examples = []
        OUT.mkdir(exist_ok=True, parents=True)

    def run(
        self,
        name,
        keys,
        *,
        tape=None,
        gap=False,
        adc=False,
        overlay=None,
        budget=None,
        physical=None,
        kib=4,
    ):
        if kib not in ((4, 8) if self.compare else (4, 8, 16, 32, 48, 64)):
            raise ValueError(kib)
        options = [] if tape is None else ["1", "0", str(len(tape))]
        rom = bytearray(image("p7"))
        if overlay is not None:
            if len(overlay) != 2 or any(rom[0x60E8:0x60EA]):
                raise ValueError("expected two guarded bytes")
            rom[0x20E8:0x20EA] = overlay
            rom[0x60E8:0x60EA] = bytes([2, 2])
        data = rom + (tape or b"") + " ".join(keys).encode()

        def execute(engine):
            env = {k: v for k, v in os.environ.items() if not k.startswith("ISKRA_")}
            if physical is not None:
                source, dest = physical
                env.update(
                    ISKRA_TAPE_MODEL="physical", ISKRA_TAPE_OUT=str(dest) + engine
                )
                if source:
                    env.update(ISKRA_TAPE_IN=str(source) + engine)
            return subprocess.check_output(
                [
                    "build/circuit/library-" + engine,
                    "0",
                    "0",
                    str(int(adc)),
                    str(kib),
                    str(budget or 8000000),
                    "0",
                    *options,
                ],
                input=data,
                timeout=180,
                env=dict(
                    env,
                    ISKRA_SITES="1",
                ),
            )

        ref = execute("reference")
        rows = ref.decode().splitlines()
        waits = [x for x in rows if x.startswith("W ")]
        stops = [x for x in rows if x.startswith("S ")]
        if budget:
            if stops != [f"S {budget} budget"]:
                raise ValueError((name, stops))
        elif gap:
            if (
                len(stops) != 1
                or stops[0].split()[2] != "20e8"
                or not stops[0].endswith(" ROM_hole")
            ):
                raise ValueError((name, stops))
        elif stops or len(waits) != len(keys) + 1:
            raise ValueError((name, stops, len(waits), len(keys)))
        if self.compare:
            edge = execute("edge")
            if edge != ref:
                (OUT / (name + ".edge")).write_bytes(edge)
                (OUT / (name + ".ref")).write_bytes(ref)
                raise ValueError(f"{name} circuit mismatch")

        def stream(prefix):
            return display(
                bytes(int(x.split()[2], 16) for x in rows if x.startswith(prefix + " "))
            )

        screen, paper = stream("D"), stream("P")
        medium = None
        metadata = {"ramKiB": kib}
        if tape is not None:
            footer = next(x for x in rows if x.startswith("T ")).split(" ", 7)
            medium = bytes.fromhex(footer[7])
            metadata["tape"] = list(map(int, footer[1:7]))
            metadata["tapeSHA256"] = hashlib.sha256(medium).hexdigest()
        if overlay is not None:
            metadata["overlay"] = overlay.hex()
            metadata["printerBytes"] = "".join(
                x.split()[2] for x in rows if x.startswith("P ")
            )
        metadata["ramSHA256"] = hashlib.sha256(
            b"".join(bytes.fromhex(x.split()[3]) for x in rows if x.startswith("M "))
        ).hexdigest()
        self.records.append(
            {
                **metadata,
                "id": name,
                "contacts": keys,
                "screen": screen,
                "paper": paper,
                "stops": stops,
                "sites": [
                    f"{int(x.split()[1]):04X}"
                    for x in rows
                    if x.startswith("C ")
                    and int(x.split()[1])
                    in (
                        0x1F26,
                        0x1F35,
                        0x3F00,
                        0x3F7E,
                        0x3757,
                        0x3759,
                        0x3788,
                        0x37EA,
                        0x20E8,
                        0x37E0,
                        0x37BA,
                        0x2307,
                        0x3677,
                        0x2285,
                    )
                ],
                "circuit": self.compare,
                "digest": hashlib.sha256(ref).hexdigest(),
                "final": stops or waits[-1:],
            }
        )
        return screen, paper, medium

    def save(self, name):
        (OUT / (name + ".json")).write_text(
            json.dumps(
                {"runs": self.records, "programs": self.examples},
                ensure_ascii=False,
                indent=2,
            )
            + "\n"
        )
        print(name, len(self.records), "matched" if self.compare else "native")
