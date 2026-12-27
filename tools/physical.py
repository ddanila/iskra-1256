"""Cold ROM sessions on timed connector signals. Logical media are oracles only."""

import argparse
import hashlib
import json
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .circuit import image
from .console import display, encode
from .trainer_block import recorder
from .trainer_program import contacts

OUT = Path("build/physical")
ARCHIVE = Path("captures/cassettes/recovered")
LOAD = "ВВОДП(,)"


def run(
    name,
    keys,
    source=None,
    write=False,
    trainer=False,
    engine="reference",
    vectors=False,
    kib=4,
    budget=60000000,
    **options,
):
    prefix = OUT / (name + "-" + engine)
    env = {k: v for k, v in os.environ.items() if not k.startswith("ISKRA_")}
    env["ISKRA_TAPE_MODEL"] = "physical"
    env.update({"ISKRA_" + key: str(value) for key, value in options.items()})
    if source:
        env["ISKRA_TAPE_IN"] = str(source)
    for var, suffix, wanted in (
        ("TAPE_OUT", ".flux", write),
        ("P12_BUS", ".bus", True),
        ("P12_VECTORS", ".vec", vectors),
    ):
        if wanted:
            path = prefix.with_suffix(suffix)
            path.unlink(missing_ok=True)
            env["ISKRA_" + var] = str(path)
    rom = "trainer" if trainer else "p7"
    result = subprocess.run(
        [
            "build/circuit/library-" + engine,
            str(int(trainer)),
            "0",
            "0",
            str(kib),
            str(budget),
            "0",
            "1",
            "0",
        ],
        input=image(rom) + keys,
        env=env,
        capture_output=True,
        timeout=300,
        check=True,
    )
    prefix.with_suffix(".trace").write_bytes(result.stdout)
    return prefix


def received(prefix):
    data = bytearray()
    faults = []
    pending = None
    for line in prefix.with_suffix(".bus").read_text().splitlines():
        ns, cmd, _arg, status, value = line.split()
        if cmd in ("c", "d"):
            pending = cmd
        elif cmd == "4":
            if status == "3":
                faults.append(int(ns))
            elif pending == "d" and status == "2":
                data.append(int(value, 16))
            pending = None
    return bytes(data), faults


def check(prefix, expected):
    data, faults = received(prefix)
    if faults or data != expected:
        first = next(
            (i for i, (a, b) in enumerate(zip(data, expected)) if a != b),
            min(len(data), len(expected)),
        )
        raise ValueError((prefix, first, len(data), len(expected), faults[:3]))
    return len(data)


def compare(name, keys, **opts):
    ref = run(name, keys, **opts)
    edge = run(name, keys, engine="edge", **opts)
    for ext in [".trace", ".bus"] + ([".flux"] if opts.get("write") else []):
        if ref.with_suffix(ext).read_bytes() != edge.with_suffix(ext).read_bytes():
            raise ValueError(f"{name} CPU disagreement in {ext}")
    lines = ref.with_suffix(".trace").read_bytes().splitlines()
    waits = [line.split() for line in lines if line.startswith(b"W ")]
    last = next(line.split() for line in lines if line.startswith(b"A "))
    wait_pc = b"0f10" if opts.get("trainer") else b"183a"
    if not waits or waits[-1][1:3] != [last[1], wait_pc]:
        raise ValueError((name, waits[-1:], last))
    print(name, waits[-1][:3], flush=True)
    return ref


def replay(jobs):
    from .physical_media import extract, medium, regions

    extract()
    files = json.loads((ARCHIVE / "catalog.json").read_text())["files"]
    rows = []
    for mode in ("left", "alternate", "stereo"):
        groups = list(regions(mode))
        for item in files:
            first, stop = item["zones"]
            name = f"{mode}-{first:03}"
            path = OUT / (name + ".flux")
            medium(groups, first, stop, path)
            keys = encode(item["replay"]["command"])
            ref = run(name, keys, path, vectors=name == "stereo-080")
            data, faults = received(ref)
            match = hashlib.sha256(data).hexdigest() == item["sha256"]
            rows.append(
                {
                    "name": name,
                    "bytes": len(data),
                    "faults_ns": faults,
                    "match": match and not faults,
                }
            )
            if first and mode != "left" and not rows[-1]["match"]:
                raise ValueError(rows[-1])
            if not first and mode == "stereo":
                if rows[-1]["match"]:
                    raise ValueError("damage was hidden")
                aligned = groups.copy()
                aligned[16] = list(regions("left"))[16]
                medium(aligned, first, stop, OUT / "splice.flux", repair=True)
                repaired = run("splice", keys, OUT / "splice.flux")
                rows.append(
                    {
                        "name": "splice",
                        "bytes": check(repaired, (ARCHIVE / item["path"]).read_bytes()),
                        "match": True,
                    }
                )
        print(mode, flush=True)
    # The clipped continuation must retain its framing failure.
    medium(groups, 70, 80, OUT / "fragment.flux")
    fragment = run("fragment", encode(LOAD), OUT / "fragment.flux")
    data, faults = received(fragment)
    if not faults:
        raise ValueError("clipped opening went undetected")
    rows.append(
        {"name": "fragment", "bytes": len(data), "faults_ns": faults, "match": None}
    )

    def circuit(first):
        item = next(i for i in files if i["zones"][0] == first)
        name = f"stereo-{first:03}"
        prefix = compare(
            "cold-" + name,
            encode(item["replay"]["command"]),
            source=OUT / (name + ".flux"),
        )
        check(prefix, (ARCHIVE / item["path"]).read_bytes())
        row = next(r for r in rows if r["name"] == name)
        row["circuit"] = True
        if first != 35:
            row["printer_bytes"] = paper(first)

    with ThreadPoolExecutor(jobs) as pool:
        list(pool.map(circuit, (35, 80, 119, 161, 189)))
    (OUT / "replay.json").write_text(json.dumps(rows, indent=2) + "\n")


def terminal(keys, trainer=False, **options):
    from .console import command

    env = {k: v for k, v in os.environ.items() if not k.startswith("ISKRA_")}
    env.update({"ISKRA_" + key: str(value) for key, value in options.items()})
    env["ISKRA_LONG_RUN"] = "1"
    args = command()
    if trainer:
        args = [args[0], "build/trainer/rom.bin", "build/trainer/valid.bin"]
        env["ISKRA_TRAINER"] = "1"
    for var in ("ISKRA_PRINTER", "ISKRA_TAPE_OUT"):
        if var in env:
            Path(env[var]).unlink(missing_ok=True)
    return subprocess.check_output(args, input=keys, env=env, timeout=120)


def paper(first):
    keys = encode(LOAD) + encode("СЧЕТ")
    original = ARCHIVE / f"verified/{first:03}-months.tap"
    for model, src in (
        ("instant", original),
        ("physical", OUT / f"stereo-{first:03}.flux"),
    ):
        dest = OUT / f"{first}-{model}.paper"
        terminal(keys, RAM_KIB=64, TAPE_IN=src, TAPE_MODEL=model, PRINTER=dest)
    data = dest.read_bytes()
    if not data or data != (OUT / f"{first}-instant.paper").read_bytes():
        raise ValueError(f"{first} printed tables disagree")
    return len(data)


def inspect(path, expected, size):
    # Independent sender oracle. Check every position, including the first
    # separator, the erased interval and the service bit of every byte.
    with path.open() as stream:
        next(stream)
        events = iter(tuple(map(int, line.split())) for line in stream)
        for start in range(0, len(expected), size):
            t, pair = next(events)
            if pair != 3:
                raise ValueError("missing initial separator")
            t += 5_500_000
            for i, byte in enumerate(expected[start : start + size]):
                for slot in range(10):
                    pair = 3 if slot == 9 else 1 if byte & (1 << slot) else 2
                    if next(events) != (t, pair):
                        raise ValueError((path, start + i, slot))
                    t += 500_000
        if next(events, None):
            raise ValueError("extra pulses")


def synthetic(language, edge):
    trainer = language != "p7"
    if trainer:
        keys = " ".join(recorder("p12-record-" + language)["contacts"]).encode()
        read = " ".join(f"{k:02x}" for k in contacts("<TAPE><DISPLAY>")).encode()
        opts = {"P12": "1,2,0,0,0,0,0"}
    else:
        keys = encode("#2=>А00") + encode("ВЫВОДП(,)")
        read = encode(LOAD)
        opts = {}
    oracle = OUT / (language + (".block" if trainer else ".tap"))
    terminal(keys, trainer, TAPE_OUT=oracle, **opts)
    expected = oracle.read_bytes()
    if not expected or (
        trainer and (len(expected) != 4089 or sum(expected[:-1]) % 256 != expected[-1])
    ):
        raise ValueError(oracle)
    runner = compare if edge else run
    saved = runner(
        "save-" + language, keys, write=True, trainer=trainer, vectors=not trainer
    )
    src = saved.with_suffix(".flux")
    inspect(src, expected, 4089 if trainer else 256)
    if trainer:
        check(saved, expected)
    loaded = runner("load-" + language, read, source=src, trainer=trainer)
    check(loaded, expected)
    if trainer:
        lines = loaded.with_suffix(".trace").read_bytes().splitlines()
        output = display(
            bytes(int(l.split()[2], 16) for l in lines if l.startswith(b"D "))
        )
        value = "A=12.0000" if language == "algol" else "0.120000E+02"
        if value not in output or "!0017 STOP" not in output:
            raise ValueError(output)
    if language == "algol":
        for fault, index in (("checksum", -10), ("early", 2)):
            lines = src.read_text().splitlines()
            ns, mask = lines[index].split()
            lines[index] = f"{ns} {3 - int(mask) if fault == 'checksum' else 3}"
            bad = OUT / (fault + ".flux")
            bad.write_text("\n".join(lines) + "\n")
            response = terminal(b"27", True, TAPE_MODEL="physical", TAPE_IN=bad)
            if b"!0145 ERROR" not in response:
                raise ValueError(fault)
    return {"language": language, "bytes": len(expected), "circuit": edge}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=("synthetic", "replay", "report"))
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument("--edge", action="store_true")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if args.task == "synthetic":
        with ThreadPoolExecutor(args.jobs) as pool:
            rows = list(
                pool.map(
                    lambda lang: synthetic(lang, args.edge), ("p7", "algol", "fortran")
                )
            )
        (OUT / "synthetic.json").write_text(json.dumps(rows, indent=2) + "\n")
    elif args.task == "replay":
        replay(args.jobs)
    else:
        rows = json.loads((OUT / "replay.json").read_text())
        lines = ["# П12 physical replay", "", "## Cold save and reload", ""]
        for row in json.loads((OUT / "synthetic.json").read_text()):
            lines.append(
                f"- {row['language']} transferred {row['bytes']} bytes. "
                f"Circuit comparison {row['circuit']}"
            )
        lines.extend(
            [
                "",
                "## Archive",
                "",
                "| Transfer | Bytes | Faults | Catalog match | CPU pair | Printed bytes |",
                "|---|---:|---:|---|---|---:|",
            ]
        )
        for r in rows:
            lines.append(
                f"| {r['name']} | {r['bytes']} | {len(r.get('faults_ns', []))} | {r['match']} | "
                f"{r.get('circuit', '—')} | {r.get('printer_bytes', '—')} |"
            )
        (OUT / "report.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
