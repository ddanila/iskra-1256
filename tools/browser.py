"""Package the guarded functional machine and example contact streams for DAC."""

import hashlib
import json
import subprocess
import sys

import trainer
import trainer_catalog
from assembler import firmware_symbols, isa, project
from console import KEYS, display, screen_text
from credits import MODERN, REPOSITORY, listing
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
        for name, data in [
            ("image", rom),
            ("valid", mask),
            ("upper", trainer.upper_rom()),
        ]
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
        machine / "assembly.c",
        machine / "keyboard.c",
        machine / "screen.c",
        "-o",
        wasm,
    ],
    check=True,
)

catalog = json.loads((ROOT / "build/workloads.json").read_text())


def lesson(path):
    experimental = "alias" in path.stem
    result = project(path, experimental=experimental)
    if result["issues"]:
        raise ValueError((path, result["issues"]))
    return {
        "id": path.stem,
        "experimental": experimental,
        "source": path.read_text(),
        "files": {
            name: (path.parent / name).read_text() for name in result["dependencies"]
        },
        "mode": "overlay" if result["expected"] else "standalone",
    }


(out / "iskra-toolchain.js").write_text(
    "// Exported by Iskra tools/browser.py from tools/toolchain.mjs. Edit upstream.\n"
    + (ROOT / "tools/toolchain.mjs").read_text()
)
data = {
    "credit": f"{MODERN}. Period programs carry their own credit.",
    "instructions": isa(),
    "firmwareSymbols": {name: firmware_symbols(name) for name in ("p7", "trainer")},
    "research": revision(ROOT),
    "core": revision(core),
    "hardware": revision(hw),
    "compiler": capture(clang, "--version").splitlines()[0],
    "sha256": hashlib.sha256(wasm.read_bytes()).hexdigest(),
    "experimental": mask.count(2),
    "unresolved": mask.count(0),
    "assembly": [lesson(f) for f in sorted((ROOT / "examples/assembly").glob("*.asm"))],
    "keys": KEYS,
    "screenGlyphs": [screen_text(bytes([i])) for i in range(128)],
    "glyphs": [display(bytes([i])) for i in range(256)],
    "programs": catalog["programs"],
    "trainer": {
        "keys": trainer.KEYS,
        "programs": catalog["trainer"]["programs"],
        "exercises": trainer_catalog.exercises() + trainer_catalog.manual_programs(),
    },
    "mooring": listing(ROOT / "examples/mooring/listing.txt")
    + "ЛИСТ\nСЧЕТ\n"
    + (ROOT / "examples/mooring/inputs.txt").read_text(),
}
(out / "machine.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
(out / "NOTICE.txt").write_text(
    f"Modern software and research: {MODERN}. {REPOSITORY}\n"
    "Period programs and ROM bytes belong to their authors. Each program in machine.json\n"
    f"has its own credit. See {REPOSITORY}/blob/main/docs/attribution.md\n\n"
    "DAC Emulation\n"
    + (core / "LICENSE").read_text()
    + "\nIskra hardware archive (radioegor146/iskra-1256)\n"
    + (hw / "LICENSE").read_text()
)
