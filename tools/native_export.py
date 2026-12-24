"""Ship only the original exhibit, with its source revision, to the museum."""

import hashlib
import json
from pathlib import Path
import subprocess
from .native_video import ROOT
from .video_codec import check


def export(orbit=False):
    result = subprocess.check_output(
        [
            "git",
            "status",
            "--porcelain",
            "--",
            "tools",
            "cosim",
            "mk",
            "Makefile",
            "third_party/dac-emulation",
        ]
    )
    check(not result, "commit the verified player before export")
    rev = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    out = Path("../dac/public/iskra-1256") / ("orbit" if orbit else "night")
    check((out.parent / "live.wasm").is_file(), "missing DAC checkout")
    out.mkdir(exist_ok=True)
    clip = Path("build/cinema/orbit") if orbit else ROOT / "night"
    info = json.loads((clip / "manifest.json").read_text())
    info["revision"] = rev
    for name in ("movie.tap", "movie.isv", "player.rom", "player.wasm", "player.asm"):
        data = ((ROOT if name.endswith(".wasm") else clip) / name).read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        check(info["sha256"].setdefault(name, digest) == digest)
        (out / name).write_bytes(data)
    (out / "manifest.json").write_text(json.dumps(info, indent=2) + "\n")


if __name__ == "__main__":
    export()
