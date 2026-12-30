"""Reproduce the guest, exercise the slot and audit the terminal raster."""

import csv
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import NamedTemporaryFile
from .fast.projects import build, check
from .fast.monitor import monitor, PALETTE
from .fast.cassette import cassette
from .fast.mandelbrot import grid
from .fast.runtime import execute
from .interactive.rom import build as interactive
from .interactive.rom.machine import contacts

OUT = Path("build/slot")
SRC = Path("examples/fast")


def project(entry, files):
    return build(dict(entry=entry, files=files, target="unharvard"))


def generate():
    OUT.mkdir(exist_ok=True, parents=True)
    s = (SRC / "projects/mandelbrot.fast").read_text()
    reference = project("grid.fast", {"grid.fast": s})
    d = reference["debug"]
    stats, ram, _ = execute(
        reference["bytes"], reference["kind"], bytearray(4096), 8192, d["done"], boot=d
    )
    assert ram[256:768] == grid()
    s = (
        "extern proc show_grid()\n"
        + s.rstrip().removesuffix("end")
        + "    show_grid()\nend\n"
    )
    asm = ".proc show_grid\nANDI 0\nDISPATCH 2\n.byte 0\nRET\n.endproc"
    r = project("grid.fast", {"grid.fast": s, "show.asm": asm})
    d = r["debug"]
    assert r["link"]["pages"][:2] == [1, 2]
    symbols = check(monitor())["symbols"]
    (OUT / "grid.fast").write_text(s)
    (OUT / "show.asm").write_text(asm + "\n")
    (OUT / "grid.asm").write_text(r["source"])
    (OUT / "grid.tap").write_bytes(bytes(d["tape"]))
    (OUT / "monitor.bin").write_bytes(bytes(d["loader"]))

    def hexfile(name, values):
        (OUT / (name + ".hex")).write_text("".join(f"{n:02x}\n" for n in values))

    hexfile("monitor", d["loader"])
    hexfile("grid", d["tape"])
    hexfile("expected", grid())
    hexfile("palette", PALETTE)
    restart = symbols["RESTART"]
    short = cassette(bytes([0x30, restart >> 8, restart & 255]))
    hexfile("return", short)
    # Verify the full cursor wrap through genuine CPU calls before fetching
    # the first opcode. Every byte value occurs in each page.
    hexfile("bulk", cassette(bytes(n ^ page for page in range(32) for n in range(256))))
    bad = bytearray(short)
    bad[257] ^= 1
    hexfile("bad", bad)
    patch = project(
        "slot.fast",
        {
            p.name: p.read_text()
            for p in (SRC / "projects/slot.fast", SRC / "lib/p7-slot.asm")
        },
    )
    hexfile("patch", patch["debug"]["tape"])
    modified = project(
        "patch.asm", {"patch.asm": (SRC / "projects/patch.asm").read_text()}
    )
    hexfile("self", modified["debug"]["tape"])
    # Alternate channel B. Each address is executed as a RET on a private
    # diagnostic image. The CPU has to choose a distinct call site per token.
    instructions = "".join(
        f"BANK\nCALL13 ${0x600 + n:04x}\n" for n in (241, 242, 138, 146, 243)
    )
    calls = project(
        "calls.asm", {"calls.asm": ".org $2000\n" + instructions + "done: JMP done\n"}
    )
    hexfile("calls", calls["debug"]["tape"])
    # What the card can hold beside the monitor, and keys that make it show a 5.
    stock = [
        Path(f"build/functional/{name}.bin").read_bytes() for name in ("p7", "valid")
    ]
    keys = 2, 12, 3, 33, 58, 0, 0, 81
    own = interactive()[1][:2], contacts("print 2 + 3\n<RUN>")
    for name, (data, valid), pressed in (("p7", stock, keys), ("interactive", *own)):
        assert len(data) == len(valid) == 16384
        hexfile(name, data)
        hexfile(name + "-valid", valid)
        hexfile(name + "-keys", pressed)
    stats.update(
        bytes=r["link"]["capacity"] - r["link"]["free"],
        zones=len(d["tape"]) // 256,
        bulk=8192,
        bad=symbols["HALT"],
        self=modified["debug"]["done"],
        patch=patch["debug"]["done"],
        calls=calls["debug"]["done"],
    )
    (OUT / "stats.json").write_text(json.dumps(stats))
    print(stats)


def raster():
    table = [int(v, 16) for v in Path("build/bosgi/masks.hex").read_text().split()]
    lines = (OUT / "raster.txt").read_text().splitlines()
    assert len(lines) == 1024
    pixels = grid()
    picture = bytearray(512 * 256)
    for i, line in enumerate(lines):
        ch, *rows = bytes.fromhex(line)
        assert len(rows) == 16 and ch == PALETTE[pixels[i // 2]]
        bank, slot = divmod(ch - 32, 32)
        for scan, dots in enumerate(rows):
            expected = 0
            if ch != 32 and 2 <= scan <= 8:
                at = slot * 8 + scan - 1
                nibble = ~table[bank * 256 + at] & 15
                expected = int(f"{nibble:04b}"[::-1], 2) * 2 + (
                    ~table[768 + at] >> bank & 1
                )
            if dots != expected:
                raise ValueError(
                    f"character {i} scan {scan}, dots {dots} expected {expected}"
                )
            for x in range(5):
                if dots & (16 >> x):
                    picture[(i // 64 * 16 + scan) * 512 + i % 64 * 8 + x] = 255
    (OUT / "display.pgm").write_bytes(b"P5\n512 256\n255\n" + picture)
    subprocess.run(["convert", OUT / "display.pgm", OUT / "display.png"], check=True)
    print("PASS 512 escape counts, 1024 characters and 16384 glyph rows")


BOARDS = dict.fromkeys(("return", "patch", "bad", "self", "bulk"), "board")
BOARDS["empty"] = "interactive"


def run(case):
    stats = json.loads((OUT / "stats.json").read_text())
    folder = BOARDS.get(case, "cpu")
    args = [OUT / folder / "Vslot_live", f"+file={case}", f"+halt={stats['bad']:x}"]
    if case != "grid":
        args.append(f"+limit={8000000 if case == 'bulk' else 4000000}")
    if case in ("patch", "bad", "calls", "self", "bulk"):
        args.append(f"+stop={stats[case]:x}")
    log = OUT / (case + ".log")
    # Concurrent long replays must never interleave their evidence.
    with NamedTemporaryFile(dir=OUT, prefix=case + ".", delete=False) as f:
        trace = Path(f.name)
        result = subprocess.run(args, check=False, stdout=f, stderr=subprocess.STDOUT)
    if result.returncode:
        raise RuntimeError(f"{case} simulation failed, see {trace}")
    verify(case, trace.read_text())
    trace.replace(log)


def verify(case, text):
    if case in ("grid", "return"):
        assert "PASS firmware calculator" in text
        crt = bytes.fromhex(" ".join(re.findall(r"^CRT (..)", text, re.M)))
        assert b"= 5.0000000" in crt and crt.endswith(b":")
        if case == "grid":
            assert "PASS CRT" in text
            raster()
    elif case == "empty":
        assert "PASS firmware calculator" in text
        crt = re.findall(r"^CRT (..)", text, re.M)
        assert bytes.fromhex("".join(crt)) == b"5\r\n"
    elif case == "calls":
        assert re.findall("EXEC (....)", text) == [
            "06f1",
            "06f2",
            "068a",
            "0692",
            "06f3",
        ]
    else:
        assert "STOP" in text and "state 0" in text
    print(
        case,
        *(s for s in text.splitlines() if s.startswith(("PASS", "STOP", "EXEC"))),
        sep="\n",
    )


def report():
    stats = json.loads((OUT / "stats.json").read_text())
    text = (OUT / "grid.log").read_text()
    loader, kernel = map(int, re.search(r"HALF_CLOCKS (\d+) (\d+)", text).groups())
    size, retires, steps, calls = map(
        int,
        re.search(
            r"PASS loaded (\d+) bytes in (\d+) instructions (\d+) steps (\d+) calls",
            text,
        ).groups(),
    )
    scale = 12_000_000
    with (OUT / "electrical/lines.csv").open() as f:
        lines = list(csv.DictReader(f))
    good = [r for r in lines if not int(r["overlap"])]
    synthesis = (OUT / "synthesis.log").read_text()
    resources = {
        k: int(re.findall(r"^ +" + k + r" +(\d+)$", synthesis, re.M)[-1])
        for k in ("DP16KD", "LUT4", "TRELLIS_FF")
    }
    evidence = []
    for case in ("calls", "bad", "bulk", "patch", "self", "empty", "return", "grid"):
        log = (OUT / (case + ".log")).read_text()
        verify(case, log)
        evidence.append(
            case
            + "  "
            + "  ".join(
                row
                for row in log.splitlines()
                if row.startswith(("PASS", "EXEC", "STOP", "stock poll 183a"))
            )
        )
    summary = f"""# Single-slot Iskra 1256 simulation

![Verified Mandelbrot raster](display.png)

The guest computed 512 Q4.12 escape counts and emitted 1,024 characters.
The last keyboard transaction after firmware restart produced 5.0000000
and returned to the colon prompt. See [CPU trace](grid.log).

## Cost

The executable uses {stats["bytes"]} of 8192 bytes. Device 8 supplied
{stats["zones"]} zones. The loader programmed {size} bytes including padding,
using two nibble commands and one readback per byte, plus unlock and lock.
It reached the program after {retires} instructions and {calls} modeled calls
in {steps} simulation steps. Assuming an unstalled 6 MHz oscillator,
{loader} half cycles give {loader / scale:.6f} s for loading and
{kernel} give {kernel / scale:.6f} s for execution including character output.
These counts exclude service time with the clock stopped, physical tape
latency, display persistence and FPGA configuration. The independent
functional kernel took {stats["instructions"]} instructions before rendering.

## Electrical sensitivity

The [line sweep](electrical/lines.csv) covers {len(good)} normal cases and
{len(lines) - len(good)} deliberately opposing drivers. The smallest modeled
data lead was {min(float(r["data_lead_ns"]) for r in good):.2f} ns and the
latest reply release was {max(float(r["release_ns"]) for r in good):.2f} ns.
The assumed driver impedances and thresholds have no measured calibration.

## Implementation

Yosys ECP5 mapping used {resources["DP16KD"]} embedded RAM blocks,
{resources["LUT4"]} LUT4 cells and {resources["TRELLIS_FF"]} flip-flops.
See the [synthesis log](synthesis.log), [schematic](carrier/carrier.pdf),
[unrouted placement](carrier/carrier.kicad_pcb) and [carrier BOM](carrier/bom.csv).
J1 defines a proposed module interface. No FPGA ball assignment, board
power qualification, timing closure or mechanical fit has been verified.

## Test evidence

```text
{chr(10).join(evidence)}
```
"""
    (OUT / "report.md").write_text(summary)
    print(summary)


if __name__ == "__main__":
    for job in sys.argv[1:]:
        if job == "generate":
            generate()
        elif job == "report":
            report()
        elif job == "raster":
            raster()
        else:
            run(job)
