"""One damaged frame in an otherwise unmodified RECORD. No CPU state injection."""

import argparse
import hashlib
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from . import trainer_block as block
from . import trainer_rom as tr
from .trainer_rom import OUT, SIZE, digest, load, require, rom, save


def case(addr):
    # The ALGOL recording already contains state two. Prefer a single-bit
    # change for both $80 and $82. Keep the sender's checksum in every case.
    source = "p12-record-algol" if addr == 0xFD8 else "p12-record-cold"
    offset = block.ADDRESSES.index(0x31)
    before = block.record(source)
    mask = before[offset] ^ ((addr - 0xF56) & 255)
    fault = (
        {"flipBit": {"offset": offset, "bit": mask.bit_length() - 1}}
        if mask.bit_count() == 1
        else {"xorByte": {"offset": offset, "mask": mask}}
    )
    return {
        "id": f"p12-offset-byte-{addr:04x}",
        "image": "trainer",
        "ramKiB": 4,
        "contacts": ["27", "ba"],
        "p12": {"loadFrom": source, "atBeginning": True, **fault},
    }


def bounded(run, addr, medium):
    # Stop at the DISPATCH, before the next fetch. The error recovery
    # after changing the high byte is not promised to terminate.
    step = 4092338
    traces = []
    for core in ("reference", "edge"):
        env = {
            "ISKRA_ROM_TRACE": "1",
            "ISKRA_ROM_FOCUS": f"{addr:04x}",
            "ISKRA_P12": block.settings(run),
        }
        traces.append(
            subprocess.check_output(
                [
                    f"build/circuit/library-{core}",
                    "1",
                    "0",
                    "0",
                    "4",
                    str(step),
                    "0",
                    "1",
                    "0",
                    str(len(medium)),
                ],
                env=env,
                timeout=180,
                input=rom()
                + bytes([1]) * SIZE
                + medium
                + " ".join(run["contacts"]).encode(),
            )
        )
    expected = f"M {step} L {addr:04x} {rom()[addr]:02x}".encode()
    require(
        traces[0] == traces[1]
        and expected in traces[0].splitlines()
        and traces[0].endswith(f"S {step} budget\n".encode()),
        addr,
    )
    return {
        "address": addr,
        "status": "bounded",
        "step": step,
        "run": run,
        "medium": hashlib.sha256(medium).hexdigest(),
        "trace": hashlib.sha256(traces[0]).hexdigest(),
    }


def verify(addr):
    run = case(addr)
    before = block.record(run["p12"]["loadFrom"])
    medium = block.input_block(run)
    require(
        [i for i, (x, y) in enumerate(zip(before, medium, strict=True)) if x != y]
        == [41],
        addr,
    )
    require(
        medium[41] == (addr - 0xF56) & 255 and medium[-1] != sum(medium[:-1]) & 255,
        addr,
    )
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "events"
        fresh, events = tr.search.profile(run, rom_events=path)
        if events is None:
            return bounded(run, addr, medium)
        reads, first, _ = tr.observe(path.read_bytes(), rom())
    require(reads == tr.inferred(events), addr)
    step = first["L", 0xF54, addr]
    result = tr.search.circuit.replay(
        run,
        True,
        fresh["retired"],
        rom_image=rom() + bytes([1]) * SIZE,
        rom_focus=(addr, step, "L"),
    )
    require(result["matched"], result)
    print(f"${addr:04X}", step, fresh["retired"], flush=True)
    mask = bytearray(SIZE)
    for t, _, i in reads:
        mask[i] |= tr.BITS[t]
    return {
        "address": addr,
        "status": "matched",
        "step": step,
        "run": fresh,
        "roles": mask.hex(),
        "medium": hashlib.sha256(medium).hexdigest(),
        "trace": result["sha256"],
    }


def campaign(jobs):
    tr.trainer.prepare()
    tr.search.circuit.FOLDER.mkdir(exist_ok=True, parents=True)
    for name in ("p12-record-cold", "p12-record-algol"):
        block.record(name)
    a = load("audit.json")
    targets = [
        i for i in range(0xF00, 0x1000) if not a["roles"][i] and not a["bounded"][i]
    ]
    with ThreadPoolExecutor(min(jobs, 6)) as pool:
        records = list(pool.map(verify, targets))
    save("media.json", {"audit": digest(OUT / "audit.json"), "records": records})


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--jobs", type=int, default=4)
    campaign(p.parse_args().jobs)
