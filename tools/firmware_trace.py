"""One private set of retired-instruction observations per workload."""

import json
import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .console import display, encode
from .trainer import contacts

OUT = Path("build/semantic")
IMAGES = ("p7", "trainer")


def tests(data):
    for image, bank in zip(IMAGES, (data, data["trainer"])):
        for item in bank["programs"]:
            yield image, item, "catalog"
        yield image, {"id": "cold", "contacts": []}, "probe"
    for name, lines in {
        "digit1": ["@01"],
        "digit2": ["@02"],
        "blank": ["@51"],
        "clear": ["СБРОС"],
        "list": ["ЛИСТ"],
        "syntax": ["9+3="],
        "store": ["#9+3=>А00"],
        "list-line": ["#9+3=>А00", "ЛИСТ"],
        "text": ['#ПЕЧАТЬ("ABC",)', "СЧЕТ"],
        "second-variable": ["#9+3=>А01", "#ПЕЧАТЬ(А01,)", "СЧЕТ"],
        "reuse": ["#9=>А00", "#А00+3=>А00", "#ПЕЧАТЬ(А00,)", "СЧЕТ"],
        "text2": ['#ПЕЧАТЬ("ABD",)', "СЧЕТ"],
        "empty-tape": ["ВЫВОДП(,)"],
        "tape-save": ["#9+3=>А00", "ВЫВОДП(,)"],
        "tape-load": ["ВВОДП(,)", "СЧЕТ"],
        **{
            k: ["#" + expr + "=>А00", "#ПЕЧАТЬ(А00,)", "СЧЕТ"]
            for k, expr in {
                "add": "9+3",
                "sub": "9-3",
                "mul": "9*3",
                "div": "9/3",
                "power": "9^3",
                "sqrt": "9SQR",
                "zero": "9/0",
                "fraction": "9.1+3",
                "negative": "3-9",
                "carry": "9+1",
                "literal": "9",
                "sin": "9SIN",
                "cos": "9COS",
                "log": "9LN",
                "absolute": "9ABS",
                "round-down": "9.1INT",
                "square": "9^2",
                "sqrt-negative": "(3-9)SQR",
                "exp": "9EXP",
            }.items()
        },
    }.items():
        yield (
            "p7",
            {"id": name, "contacts": b"".join(map(encode, lines)).decode().split()},
            "probe",
        )
    # Exercise all nine split hundreds and the carry out of the low byte.
    for size in (9, 24, 123, 257, 321, 456, 512, 699, 799, 899, 999, 1000):
        code = (
            f"PROGRAM\nDIMENSION X({size})\nX({size})=9+3\n"
            f"WRITE(7,1)X({size})\n1FORMAT(F8.1)\nSTOP\nEND"
        )
        yield (
            "trainer",
            {
                "id": f"f-dimension-{size}",
                "lines": code.splitlines(),
                "contacts": [f"{x:02x}" for x in contacts(code + "$$<DISPLAY>")],
            },
            "probe",
        )
    for lang in ["f", "a"]:
        for name, expr in [
            ("add", "9+3"),
            ("sub", "9-3"),
            ("mul", "9*3"),
            ("div", "9/3"),
            ("literal", "9"),
            ("carry", "9+1"),
            ("negative", "3-9"),
            ("fraction", "9.1+3"),
        ]:
            code = (
                f"PROGRAM\nA={expr}\nWRITE(7,1)A\n1FORMAT(F8.1)\nSTOP\nEND"
                if lang == "f"
                else f"BEGIN\nREAL A;\nA:={expr};\nВЫВОД(A)\nEND"
            )
            yield (
                "trainer",
                {
                    "id": lang + "-" + name,
                    "lines": code.splitlines(),
                    "contacts": [f"{x:02x}" for x in contacts(code + "$$<DISPLAY>")],
                },
                "probe",
            )


def run(job, journey=None, *, full_output=False):
    image, item, group = job
    root = OUT / image
    name = group + "-" + item["id"]
    folder = Path("build/trainer" if image == "trainer" else "build/functional")
    env = {k: v for k, v in os.environ.items() if not k.startswith("ISKRA_")}
    env.update(
        ISKRA_ENTRIES=str(root / (name + ".entries")),
        ISKRA_INVOCATIONS=str(root / (name + ".calls")),
        ISKRA_SEMANTIC=str(root / name),
        ISKRA_RAM_KIB=str(item.get("ramKiB", 4)),
        ISKRA_LONG_RUN="1",
        ISKRA_PRINTER=str(root / (name + ".paper")),
    )
    if journey is not None:
        env["ISKRA_JOURNEY"] = str(journey)
    if image == "trainer":
        env["ISKRA_TRAINER"] = "1"
    if item.get("rally"):
        env["ISKRA_RALLY"] = "1"
    if item.get("adc"):
        env["ISKRA_ADC"] = "demo"
    if item.get("emptyTape"):
        tape = root / (name + ".tap")
        tape.unlink(missing_ok=True)
        env["ISKRA_TAPE_OUT"] = str(tape)
    if name == "probe-tape-save":
        env["ISKRA_TAPE_OUT"] = str(root / "probe.tap")
    if name == "probe-tape-load":
        env["ISKRA_TAPE_IN"] = str(root / "probe.tap")
    (root / (name + ".paper")).unlink(missing_ok=True)
    if name == "probe-tape-save":
        (root / "probe.tap").unlink(missing_ok=True)
    p = subprocess.run(
        [
            "build/functional/terminal",
            folder / ("rom.bin" if image == "trainer" else "p7.bin"),
            folder / "valid.bin",
        ],
        check=False,
        input=" ".join(item["contacts"]).encode(),
        env=env,
        capture_output=True,
        timeout=120,
    )
    count = re.search(rb"after (\d+) instructions", p.stderr)
    if not count or (p.returncode and group == "catalog"):
        raise ValueError((name, p.stderr[-300:]))
    return {
        "image": image,
        "name": name,
        "steps": int(count[1]),
        "result": p.stderr.decode().splitlines()[-1],
        "text": display(p.stdout)[0 if full_output else -140 :]
        if group == "probe"
        else "",
    }


def main():
    for image in IMAGES:
        (OUT / image).mkdir(exist_ok=True, parents=True)
    jobs = list(tests(json.loads(Path("build/workloads.json").read_text())))
    load = [j for j in jobs if j[1]["id"] == "tape-load"]
    with ThreadPoolExecutor(4) as pool:
        rows = list(pool.map(run, [j for j in jobs if j not in load])) + list(
            map(run, load)
        )
    (OUT / "sessions.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2))
    print(len(rows), "profiled sessions")


if __name__ == "__main__":
    main()
