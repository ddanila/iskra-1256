"""Package the guarded functional machine and example contact streams for DAC."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

from compatibility import cases
from console import KEYS, display, encode
from functional import ROOT, image

out = ROOT / "build/browser"
out.mkdir(exist_ok=True, parents=True)
core = ROOT / "third_party/dac-emulation"
hw = ROOT / "third_party/hardware"
machine = core / "machines/iskra1256"
clang = sys.argv[1]
wasm = out / "iskra.wasm"


def capture(*args):
    return subprocess.check_output(args, text=True).strip()


def revision(path):
    return capture("git", "-C", path, "rev-parse", "HEAD")


rom, mask = image()
(out / "image.h").write_text(
    "".join(
        "static const unsigned char "
        + name
        + "[16384] = {"
        + ",".join(map(str, data))
        + "};\n"
        for name, data in [("image", rom), ("valid", mask)]
    )
)
subprocess.run(
    [
        clang,
        "-std=c11",
        "-O2",
        "-Wall",
        "-Wextra",
        "-Werror",
        "-mexec-model=reactor",
        "-Wl,--strip-all",
        "-I",
        out,
        "-I",
        machine,
        ROOT / "cosim/browser.c",
        machine / "functional.c",
        machine / "keyboard.c",
        machine / "screen.c",
        "-o",
        wasm,
    ],
    check=True,
)

programs = []
for case in cases():
    if case.name.startswith("library-") or case.name in ("manual-32", "factory-07"):
        lines = case.path.read_text().splitlines()
        contacts = b"".join(map(encode, lines)).decode().split()
        programs.append(
            dict(id=case.name, title=case.description, lines=lines, contacts=contacts)
        )

data = dict(
    research=revision(ROOT),
    core=revision(core),
    hardware=revision(hw),
    compiler=capture(clang, "--version").splitlines()[0],
    sha256=hashlib.sha256(wasm.read_bytes()).hexdigest(),
    experimental=mask.count(2),
    unresolved=mask.count(0),
    keys=KEYS,
    glyphs=[display(bytes([i])) for i in range(256)],
    programs=programs,
)
(out / "machine.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
(out / "NOTICE.txt").write_text(
    "DAC Emulation\n"
    + (core / "LICENSE").read_text()
    + "\nIskra hardware archive (radioegor146/iskra-1256)\n"
    + (hw / "LICENSE").read_text()
)
