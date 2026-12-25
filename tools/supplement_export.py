"""Publish only the isolated benches and checked guest observations."""

import json
from hashlib import sha256
import subprocess
from .analog_run import ROOT
from .compatibility import OUT


def main():
    report = json.loads((ROOT / "full.json").read_text())
    frames = json.loads((OUT / "factory-06/screens.json").read_text())
    patterns = []
    for width in (64, 32):
        frame = next(
            f
            for f in reversed(frames)
            if f["width"] == width and "!" in f["rows"][0] and "¤" in f["rows"][0]
        )
        patterns.append(frame["rows"])
    trace = (ROOT / "reference.log").read_bytes()
    if trace != (ROOT / "edge.log").read_bytes():
        raise ValueError("circuit mismatch")
    steps = int(
        next(l for l in reversed(trace.splitlines()) if l.startswith(b"W ")).split()[1]
    )
    wasm = (ROOT / "lab.wasm").read_bytes()
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    data = dict(
        revision=revision,
        sha256=sha256(wasm).hexdigest(),
        steps=steps,
        screen=(ROOT / "analog.txt").read_text().strip(),
        unwired=(ROOT / "unwired.txt").read_text().strip(),
        patterns=patterns,
        checks=report["before"],
    )
    (ROOT / "lab.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    )
    print(ROOT / "lab.json")


if __name__ == "__main__":
    main()
