"""Bundle only the verified guest ROM and cassette for local DAC playback."""

import hashlib
import json
from struct import pack
from .video_codec import check


def bundle(folder):
    info = json.loads((folder / "manifest.json").read_text())
    check((info["width"], info["height"], info["kib"]) == (64, 16, 64))
    fps, n = info["fps"], info["frames"]
    check(fps in (5, 8, 9, 10, 12, 15) and 1 <= n <= 1200 * fps)

    def verified(name):
        data = (folder / name).read_bytes()
        check(
            hashlib.sha256(data).hexdigest() == info["sha256"][name], f"changed {name}"
        )
        return data

    rom = verified("player.rom")
    tape = verified("movie.tap")
    check(
        len(rom) == 16384
        and len(tape) == info["tape"]
        and 0 < len(tape) <= 61440
        and len(tape) % 256 == 0
    )
    body = pack("<8sBI", b"IVLOCAL1", fps, n) + rom + tape
    return body + hashlib.sha256(body).digest()
