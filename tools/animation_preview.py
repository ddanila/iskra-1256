"""Render verified end-of-frame cells through the БОСГИ reference."""

import json
from pathlib import Path
import subprocess
import sys
import numpy as np
from PIL import Image


def preview(folder):
    cells = (folder / "frames.bin").read_bytes()
    intervals = json.loads((folder / "frame-ms.json").read_text())
    screens = bytearray()
    for i in range(0, len(cells), 256):
        screens.extend(bytes([32, 32, 7, 0]))
        screens.extend(
            b"".join(cells[y : y + 32].ljust(64) for y in range(i, i + 256, 32)).ljust(
                1024
            )
        )
    data = subprocess.check_output(["build/bosgi/reference"], input=screens)
    frames = []
    for row in np.frombuffer(data, np.uint8).reshape(len(intervals), 96, 32):
        dots = np.zeros((96, 32, 8), np.uint8)
        dots[:, :, 1:6] = ((row[:, :, None] >> np.arange(4, -1, -1)) & 1) * 255
        image = Image.fromarray(dots.reshape(96, 256)).resize(
            (460, 300), Image.Resampling.BILINEAR
        )
        image.putpalette(
            [
                int(x)
                for i in range(256)
                for x in (4 + i * 0.66, 14 + i * 0.94, 14 + i * 0.76)
            ]
        )
        frames.append(image)
    # GIF stores hundredths of a second. Round deadlines to avoid accumulated drift.
    durations = np.diff(np.rint(np.cumsum([0] + intervals) / 10).astype(int)) * 10
    frames[0].save(
        folder / "preview.gif",
        save_all=True,
        append_images=frames[1:],
        loop=0,
        duration=durations.tolist(),
    )


if __name__ == "__main__":
    preview(Path("build/animation") / sys.argv[1])
