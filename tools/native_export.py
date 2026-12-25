"""Ship the released exhibits, with their source revision, to the museum."""

import hashlib
import json
from pathlib import Path
import subprocess
from .native_video import ROOT
from .video_codec import check


CLIPS = {
    "night": ROOT / "night",
    "orbit": Path("build/cinema/orbit"),
    "bad-apple": ROOT / "local",
}
# The local folder may hold a private film. Only this cassette is released.
BAD_APPLE = "28c2792acf4535c69f0b2a8ec4d07e2fbd0da0b2fcc71c03c01de7442239d932"


def export(name="night"):
    clip = CLIPS[name]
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
    out = Path("../dac/public/iskra-1256") / name
    check((out.parent / "live.wasm").is_file(), "missing DAC checkout")
    info = json.loads((clip / "manifest.json").read_text())
    info["revision"] = rev
    check(
        name != "bad-apple" or info["sha256"]["movie.tap"] == BAD_APPLE,
        "this is not the released cassette",
    )
    out.mkdir(exist_ok=True)
    files = ["movie.tap", "player.rom", "player.wasm", "player.asm"]
    if name == "bad-apple":
        info["sha256"].pop("movie.isv")
    else:
        files.append("movie.isv")
    for file in files:
        data = ((ROOT if file.endswith(".wasm") else clip) / file).read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        check(info["sha256"].setdefault(file, digest) == digest)
        (out / file).write_bytes(data)
    (out / "manifest.json").write_text(json.dumps(info, indent=2) + "\n")


if __name__ == "__main__":
    export()
