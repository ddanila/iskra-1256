"""Feed physical trainer contacts to independent RTL and C edge machines."""

import argparse
import json
import os
import re
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryFile

from . import trainer
from .trainer_cases import algol, fortran
from .trainer_computation import cases
from .trainer_program import corpus
from .trainer_runtime import examples

OUT = Path("build/trainer-rtl")
VLT = OUT / "obj/Vstartup_integrated"


def programs():
    for name, expr, total in [
        ("add", "2+3", 5),
        ("subtract", "9-4-2", 3),
        ("priority", "2+3*4", 14),
        ("divide", "12/3/2", 2),
        ("condition", "IF 2<3 THEN 1 ELSE 0", 1),
        ("zero", "1/0", "!0115 ERROR"),
        ("third-wide", "1/3*3", 0.999999999999),
    ]:
        yield (
            "smoke" if name == "add" else "arithmetic",
            name,
            algol("A:=" + expr),
            total,
        )
    yield "programs", "fortran", fortran("A=2.+3."), 5
    yield "programs", "loop", dict(corpus("a"))["loop"], 7
    yield (
        "programs",
        "square",
        algol("A:=P(3)", "REAL A;REAL PROCEDURE P(X);VALUE X;REAL X;P:=X*X;"),
        9,
    )
    for group, _, name, source, total in cases():
        if (group, name) in (("calls", "inner"), ("computation", "subscript")):
            yield "programs", name, source, total
    for _, name, source, total in examples():
        if name in ("forward", "values-wide"):
            yield "programs", name, source, total


def run(
    name,
    source="",
    expected=None,
    *,
    seed=1,
    stage=0,
    ram_delay=0,
    io_delay=0,
    accelerate=False,
    p7=False,
    contacts=None,
    guard=None,
    options=(),
    settings=None,
):
    folder = OUT / "cases" / name
    folder.mkdir(exist_ok=True, parents=True)
    (folder / "failure.json").unlink(missing_ok=True)
    (folder / "result.json").unlink(missing_ok=True)
    text = (
        trainer.program(source)
        + ("<D-RUN>" if name.endswith("-wide") else "")
        + "<DISPLAY>"
        if source
        else ""
    )
    keys = (
        list(trainer.contacts(text))
        if source
        else ([0x63] if name == "key" or name.startswith("delay") else [])
    )
    if contacts is not None:
        keys = [int(k, 16) for k in contacts]
    if p7 and contacts is None:
        keys = [1]
    path = folder / "keys"
    path.write_text("".join(f"{key:02x}\n" for key in keys))
    if source:
        (folder / "source.txt").write_text(source + "\n")
        fast = trainer.replay(text)
        lines = fast.decode("latin1").strip().splitlines()
        ok = (
            lines[-1] == expected
            if isinstance(expected, str)
            else lines[-1] == "!0017 STOP"
            and float(lines[-2].split("=")[-1]) == expected
        )
        if not ok:
            raise ValueError((name, lines[-3:]))
    compact = bool(source) or contacts is not None
    command = [str(VLT)] if accelerate else ["vvp", "build/keyboard.vvp"]
    args = [
        "+trainer",
        "+trace=/dev/stdin",
        f"+seed={seed}",
        f"+stage={stage}",
        f"+keys={path}",
        f"+count={len(keys)}",
        f"+latency={ram_delay}",
        f"+io_delay={io_delay}",
    ]
    args.append(f"+coverage={folder}/observations")
    if p7:
        args.remove("+trainer")
        args.append("+contact" if contacts is None else "+p7_session")
    env = {k: v for k, v in os.environ.items() if not k.startswith("ISKRA_")}
    env.update(settings or {})
    if p7 and contacts is not None:
        env["ISKRA_P7_SESSION"] = "1"
    args.extend(options)
    if guard:
        args.append("+expect_guard")
        env["ISKRA_GUARD"] = "1"
    if compact:
        args.append("+compact")
    started = time.monotonic()
    # The pipe provides backpressure. No complete half-cycle trace on disk.
    with (
        (folder / "native.log").open("wb") as log,
        (folder / "rtl.log").open("wb") as rtl,
        TemporaryFile() as image,
    ):
        root = Path("build/functional") if p7 else trainer.BUILD
        image.write(
            (root / ("p7.bin" if p7 else "rom.bin")).read_bytes()
            + (root / "valid.bin").read_bytes()
        )
        image.seek(0)
        with subprocess.Popen(
            [
                "build/keyboard-edges",
                str(seed),
                str(len(keys)),
                str(path),
                str(int(compact)),
                str(stage),
            ][: 3 if p7 and contacts is None else None],
            env=env,
            stdin=image,
            stdout=subprocess.PIPE,
            stderr=log,
        ) as native:
            try:
                result = subprocess.run(
                    command + args,
                    stdin=native.stdout,
                    stdout=rtl,
                    stderr=subprocess.STDOUT,
                    timeout=1800 if accelerate else 14400,
                    check=False,
                )
            finally:
                native.stdout.close()
            status = native.wait()
    log = (folder / "native.log").read_text()
    actual = (folder / "rtl.log").read_text()
    if status or result.returncode or "PASS integrated" not in actual:
        kind = "divergence"
        for marker, category in [
            ("unexpected ROM gap", "missing ROM"),
            ("invalid decimal", "unresolved digit"),
            ("unsupported opcode", "unsupported instruction"),
            ("blocked at", "unresolved control"),
            ("absent hardware", "missing hardware"),
        ]:
            if marker in actual:
                kind = category
        (folder / "failure.json").write_text(
            json.dumps(
                {
                    "case": name,
                    "category": kind,
                    "args": args,
                    "detail": actual[-2400:],
                    "reference": log[-250:],
                },
                indent=2,
            )
            + "\n"
        )
        raise ValueError((name, status, result.returncode, actual[-480:], log[-150:]))
    output = bytes.fromhex("".join(re.findall("^D (..)$", log, re.MULTILINE)))
    waits = re.findall(r"wait (....) after (\d+) retirements", log)
    if waits != re.findall(r"Armed at (....) after (\d+) retirements", actual):
        raise ValueError((name, "wait mismatch"))
    if guard:
        pc, op, count = guard
        marker = f"guard {pc:04x} {op:02x} after {count}"
        if marker not in actual or marker not in log:
            raise ValueError((name, marker))
    elif contacts is not None:
        if len(waits) != len(keys) + 1:
            raise ValueError((name, waits[-1:]))
    elif source:
        if output != fast:
            raise ValueError((name, output[-100:], fast[-100:]))
        if len(waits) != len(keys) + 1 or waits[-1][0] != "0f10":
            raise ValueError((name, "incomplete keyboard session", waits[-1:]))
    elif p7:
        if waits != [("183a", "9958"), ("02ba", "12301")]:
            raise ValueError(waits)
    elif stage:
        expected_waits = (
            [("0f10", "87")] if stage == 1 else [("0f10", "745"), ("0c06", "807")]
        )
        if waits != expected_waits or output != b"\x03" * stage:
            raise ValueError((name, waits, output))
    else:
        expected_waits = [("0f10", "745")] + ([("0f10", "3016")] if keys else [])
        if waits != expected_waits or output != b"\x03" + (
            b" PROGRAM " if keys else b""
        ):
            raise ValueError((name, waits, output))
    (folder / "screen.bin").write_bytes(output)
    info = {
        "case": name,
        "engine": command[0],
        "args": args,
        "waits": waits,
        "guard": guard,
        "settings": settings or {},
        "seconds": round(time.monotonic() - started, 2),
    }
    (folder / "result.json").write_text(json.dumps(info, indent=2) + "\n")
    print(name, guard or waits[-1], info["seconds"], "s", flush=True)
    return output


def matrix():
    for seed in range(13):
        run(f"power-{seed}", seed=seed)
    for stage in [1, 2]:
        run(f"reset-{stage}", stage=stage)
    run("delay-ram", ram_delay=3)
    run("delay-io", io_delay=2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "group",
        choices=[
            "four-state",
            "boot",
            "key",
            "matrix",
            "smoke",
            "arithmetic",
            "programs",
            "verify",
        ],
    )
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument("--verilator", action="store_true")
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True, parents=True)
    if args.group == "four-state":
        _, _, source, total = next(programs())
        run("add-icarus", source, total)
    for name in ("boot", "key"):
        if args.group in (name, "smoke", "verify"):
            run(name)
    if args.group in ("matrix", "verify"):
        matrix()
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        futures = [
            pool.submit(run, name, source, total, accelerate=args.verilator)
            for group, name, source, total in programs()
            if args.group in (group, "verify")
        ]
        for job in futures:
            job.result()
