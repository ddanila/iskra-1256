"""Drive the guest via keyboard contacts. Native export shares DAC's translator."""

import json
from pathlib import Path
import subprocess
from ..console import display
from .console_rom import build, TOKENS, RAM
from .profile import run


def keys(text):
    text = text.upper().replace("\r", "")
    names = sorted(TOKENS, key=len, reverse=True)
    pos = 0
    while pos < len(text):
        if text[pos] in " \t":
            pos += 1
            continue
        key = next((k for k in names if text.startswith(k, pos)), None)
        if key is None:
            raise ValueError(f"unknown contact near {text[pos : pos + 12]!r}")
        yield TOKENS[key]
        pos += len(key)


def session(text):
    data = bytes(keys(text))
    stats, ram, events = run(build()[1], bytes(4096), "demo", data)
    if bytes(row[0] for row in events["K"]) != data:
        raise ValueError("unconsumed keys")
    return display(bytes(c for c, _ in events["D"])), ram, stats, events


def environment():
    return dict(
        keys=TOKENS,
        cells=RAM,
        libraries={
            name: Path("examples/fast/lib", name + ".asm").read_text()
            for name in ("display", "keyboard")
        },
    )


def native(text):
    script = """import {nativeProject} from './tools/interactive/translate.mjs';
    import {readFileSync} from 'node:fs';
    try{console.log(JSON.stringify(nativeProject(...JSON.parse(readFileSync(0,'utf8')))))}
    catch(e){console.error(e.message);process.exit(1)}"""
    p = subprocess.run(
        ["node", "--input-type=module", "-e", script],
        input=json.dumps([text, environment()]),
        text=True,
        capture_output=True,
        check=False,
    )
    if p.returncode:
        raise ValueError(p.stderr.strip())
    return json.loads(p.stdout)
