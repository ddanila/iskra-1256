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

# The checked-in examples run offline. Keep expected output out of the CPU.
notes = {
    "manual-05": "Square root and addition give 302.91608.",
    "manual-28": "Look for 10, 22 and 8.1830695.",
    "manual-32": "Restart at line two. The first value changes from 10 to 0.",
    "manual-48": "Trace the assignments through 8.1830695, then stop on line four.",
    "manual-49": "Powers of two overflow at exponent 210. Error 28 is expected.",
    "manual-53": "The branch stops at 205 before overflow.",
    "manual-56": "Test (2,2) inside and (0,0) outside. Enter more coordinates at the prompts.",
    "manual-58": "Each of 10, 20 and 30 starts a nested count from 1 to 4.",
    "manual-numbers": "Number formats, trigonometry and π to twelve significant digits.",
    "manual-errors": "Expect errors 1, 25, 28 and 28, then a successful result of 56.",
    "manual-boundaries": "Trigger errors 32, 31, 7, 8, 13, 9, 16 and 33. Finish with 56.",
    "manual-editor": "Insert a logarithm and change the print format. Removing the line changes 4.7106 to 8.1830.",
    "manual-input": "Raw contacts 41, 42 and 43 produce ABC.",
    "manual-delimiter": "A missing end marker gives error 37. The next calculation returns 56.",
    "manual-branch": "The computed jump skips division and prints 3.27.",
    "manual-calls": "A nested call returns to the multiplication. Look for 2.4 and 0.3090170.",
    "manual-array": "Read π back from three indexed variables.",
    "manual-strings": "Print a table label, the machine name and a single letter.",
    "factory-01": "Check arithmetic, calls and memory. Expect ТЕСТ 1 ПРОШЕЛ.",
    "factory-02": "Compare five precisions of 20/3. Expect ТЕСТ 2 ПРОШЕЛ.",
    "factory-04": "The first failure is intentional. The editor repairs the listing before ТЕСТ 4 ПРОШЕЛ.",
    "factory-07": "The firmware should report 4 КБАЙТ and a successful memory test.",
    "factory-keyboard": "The sweep sends codes 0–106 and 128–234. Expect ТЕСТ КЛАВ ПРОШЕЛ.",
}
programs = []
for case in cases():
    if not case.path or not (case.name.startswith("library-") or case.name in notes):
        continue
    lines = case.path.read_text().splitlines()
    contacts = b"".join(map(encode, lines)).decode().split()
    editable = case.name.startswith("library-") or case.name == "manual-56"
    entry = dict(
        id=case.name,
        title=case.description,
        lines=lines,
        contacts=contacts,
        expected=case.expected or notes[case.name],
    )
    if editable or case.name == "factory-keyboard":
        cut = lines.index("СЧЕТ") + 1
        entry["start"] = sum(len(encode(s).split()) for s in lines[:cut])
        if editable:
            entry["inputs"] = [s.split(" ~")[0] for s in lines[cut:]]
    programs.append(entry)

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
