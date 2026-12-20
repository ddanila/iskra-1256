"""Fresh machines for each replay. Only a recorded block crosses sessions."""

import argparse
import json
import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import trainer_block, trainer_rtl
from .circuit_library import printer_settings
from .trainer_cases import Case

CATALOG = json.loads(Path("firmware/trainer-replays.json").read_text())
ROOT = trainer_rtl.OUT / "cases"
PRINTER = [
    "paper-list-busy",
    "paper-list-first",
    "paper-list-fault",
    "paper-list-off",
    "paper-clear-busy",
    "paper-report-busy",
]
TAPE = [
    "p12-load-algol",
    "p12-checksum",
    "p12-protected",
    "p12-interface",
    "p12-drive",
    "p12-framing",
]


def replay(name, accelerate):
    folder = ROOT / name
    folder.mkdir(exist_ok=True, parents=True)
    item = dict(
        CATALOG[name if name != "p12-framing" else "p12-drive"],
        image="trainer",
        id=name,
    )
    if name == "p12-framing":
        item["p12"] = {"loadFrom": "p12-record-algol", "badFrame": 27}
    keys = Case(name, "a", item["source"], keys=item["keys"]).stream()
    opts = []
    settings = {}
    paper = folder / "fast.paper"
    block = folder / "fast.block"
    for path in (paper, block, folder / "rtl.block"):
        path.unlink(missing_ok=True)
    if "daro" in item:
        settings["ISKRA_DARO"] = printer_settings(item)
        cfg = item["daro"]
        opts = [
            "+daro",
            f"+reset_polls={cfg['resetPolls']}",
            f"+print_delay={cfg['bytePolls']}",
        ]
        if cfg["paperOut"]:
            opts.append("+paper_out")
    if "p12" in item:
        settings["ISKRA_P12"] = trainer_block.settings(item)
        opts = ["+p12"]
        cfg = item["p12"]
        for field, opt in zip(
            trainer_block.FIELDS,
            ("byte_polls", "rewind_polls", "bad_frame", "loss_at", "disconnect_after"),
            strict=True,
        ):
            opts.append(f"+{opt}={cfg.get(field, 0)}")
        if cfg.get("protectedMedia"):
            opts.append("+protected_media")
        if cfg.get("atBeginning"):
            opts.append("+at_start")
        if "loadFrom" in cfg:
            media = (ROOT / cfg["loadFrom"] / "playback.block").read_bytes()
            if cfg.get("badChecksum"):
                media = media[:-1] + bytes([(media[-1] + 1) & 255])
            path = folder / "mount.bin"
            path.write_bytes(media)
            opts.append(f"+mount={path}")
            settings["ISKRA_TAPE_IN"] = str(path)
    env = {k: v for k, v in os.environ.items() if not k.startswith("ISKRA_")}
    env.update(settings, ISKRA_TRAINER="1", ISKRA_RAM_KIB="4")
    if "p12" in item:
        env["ISKRA_TAPE_OUT"] = str(block)
    if not item.get("printerDisconnected"):
        env["ISKRA_PRINTER"] = str(paper)
    fast = subprocess.run(
        [
            "build/functional/terminal",
            "build/trainer/rom.bin",
            "build/trainer/valid.bin",
        ],
        input=" ".join(keys).encode(),
        capture_output=True,
        env=env,
        check=True,
        timeout=120,
    )
    output = trainer_rtl.run(
        name,
        contacts=keys,
        settings=settings,
        options=opts,
        accelerate=accelerate,
        io_delay=2 if name in ("paper-list-busy", "p12-drive") else 0,
    )
    try:
        validate(name, folder, item, output, fast.stdout)
    except Exception:
        (folder / "result.json").unlink(missing_ok=True)
        raise


def validate(name, folder, item, output, reference):
    paper = folder / "fast.paper"
    block = folder / "fast.block"
    if output != reference:
        raise ValueError((name, "CRT", output[-100:], reference[-100:]))

    def records(engine):
        return re.findall(
            r"^[PBRT] .+$", (folder / f"{engine}.log").read_text(), re.MULTILINE
        )

    rows = records("rtl")
    if rows != records("native"):
        raise ValueError((name, "peripheral state", rows[:3], records("native")[:3]))

    def payload(tag):
        return bytes(int(x.split()[1], 16) for x in rows if x.startswith(tag + " "))

    if "p12" in item:
        data = payload("B")
        calls = (folder / "observations").read_text().splitlines()
        attempts = calls.count("io 08 0c 1 1")
        if name in ("p12-checksum", "p12-framing") and attempts != 3:
            raise ValueError((name, "read attempts", attempts))
        if name == "p12-framing" and calls.count("io 08 04 3 1") != attempts:
            raise ValueError("missing framing response")
        if name in ("p12-load-algol", "p12-record-algol", "p12-checksum") and (
            not attempts or calls.count("io 08 0d 1 1") != attempts * len(data)
        ):
            raise ValueError((name, "incomplete block read"))
        if "loadFrom" in item["p12"] and data != (folder / "mount.bin").read_bytes():
            raise ValueError((name, "read altered medium"))
        if not any(x.startswith("T ") for x in rows) or data != (
            block.read_bytes() if block.exists() else b""
        ):
            raise ValueError((name, "medium", len(data)))
        if name == "p12-record-algol" and (
            len(data) != len(trainer_block.ADDRESSES) + 1
            or sum(data[:-1]) % 256 != data[-1]
        ):
            raise ValueError("record checksum")
        if name == "p12-load-algol" and b"A=12.0000" not in output:
            raise ValueError("load result")
        error = {
            "p12-checksum": 145,
            "p12-framing": 145,
            "p12-protected": 144,
            "p12-drive": 143,
            "p12-interface": 143,
        }.get(name)
        if error and f"!{error:04d} ERROR".encode() not in output:
            raise ValueError((name, output[-120:]))
        (folder / "rtl.block").write_bytes(data)
        if name == "p12-record-algol":
            playback = folder / "playback.block"
            subprocess.run(
                [
                    "vvp",
                    trainer_rtl.OUT / "media.vvp",
                    f"+source={folder}/rtl.block",
                    f"+dest={playback}",
                ],
                check=True,
            )
            if playback.read_bytes() != data:
                raise ValueError("serial playback")
    else:
        data = payload("P")
        if (
            data != (paper.read_bytes() if paper.exists() else b"")
            or data != item["paper"].encode()
        ):
            raise ValueError((name, "printer", data))
        if not data and b"!0142 ERROR" not in output:
            raise ValueError(name)
        (folder / "rtl.paper").write_bytes(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("group", choices=["printer", "cassette", "verify"])
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument("--verilator", action="store_true")
    args = parser.parse_args()
    with ThreadPoolExecutor(args.jobs) as pool:
        jobs = []
        if args.group != "printer":
            replay("p12-record-algol", args.verilator)
            jobs.extend(TAPE)
        if args.group != "cassette":
            jobs.extend(PRINTER)
        futures = [pool.submit(replay, n, args.verilator) for n in jobs]
        for f in futures:
            f.result()
