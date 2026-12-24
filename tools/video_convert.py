"""Convert a local silent video track into an ISV stream and two previews."""

import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image

from .video_codec import check, encode, records
from .video_scene import WHITE, scene, WIDTH, HEIGHT


def font():
    # Use the same mask order as the hardware atlas. The cursor is disabled.
    raster = subprocess.check_output(
        ["build/bosgi/reference"],
        input=bytes([64, 0, 0, 0]) + bytes(range(32, 128)).ljust(1024),
    )
    a = np.frombuffer(raster, np.uint8).reshape(-1, 64)
    rows = np.array([a[i // 64 * 12 + 2 : i // 64 * 12 + 9, i % 64] for i in range(96)])
    return ((rows[:, :, None] >> np.arange(4, -1, -1)) & 1).astype(np.float32)


def project(pixels, mode, masks, previous, threshold):
    h, w = pixels.shape
    cells = pixels.reshape(h // 7, 7, w // 5, 5).transpose(0, 2, 1, 3).reshape(-1, 35)
    if mode == "glyph":
        shapes = masks.reshape(96, 35)
        # Match the entire dot pattern, with a small cost for changing a cell.
        error = (shapes**2).sum(1) - 2 * cells @ shapes.T
        if previous is not None:
            error[np.arange(len(cells)), np.frombuffer(previous, np.uint8) - 32] -= 0.45
        return (error.argmin(1) + 32).astype(np.uint8).tobytes()
    levels = np.array(
        [32, WHITE] if mode == "binary" else [32, 46, 43, WHITE], dtype=np.uint8
    )
    values = np.clip(cells.mean(1) + 0.5 - threshold, 0, 1)
    return levels[np.floor(values * (len(levels) - 1) + 0.5).astype(int)].tobytes()


def read(args, masks, errors):
    from PIL import ImageOps

    # Resample in physical screen proportions before matching cell interiors.
    info = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=width,height",
                "-of",
                "json",
                str(args.input.resolve()),
            ]
        )
    )
    check(info["streams"], "missing video track")
    src = info["streams"][0]
    w, h = args.width, args.height
    sx, sy = src["width"], src["height"]
    if args.crop:
        x, y, sx, sy = args.crop
        check(
            x >= 0
            and y >= 0
            and sx > 0
            and sy > 0
            and x + sx <= src["width"]
            and y + sy <= src["height"],
            "bad crop",
        )
    aspect = (230 / 150) * (w / 64) / (h / 16)
    factor = sx / sy / aspect
    width = max(1, round(w * 5 * min(1, factor)))
    height = max(1, round(h * 7 * min(1, 1 / factor)))
    filters = [f"fps={args.fps}"]
    if args.crop:
        filters.append(f"crop={sx}:{sy}:{x}:{y}:exact=1")
    filters.extend([f"scale={width}:{height}:flags=area", "format=gray"])
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-nostdin",
        "-noautorotate",
        "-i",
        str(args.input.resolve()),
        "-map",
        "0:v:0",
        "-an",
        "-vf",
        ",".join(filters),
        "-frames:v",
        str(args.limit),
        "-f",
        "rawvideo",
        "-",
    ]
    previous = None
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as p:
        while raw := p.stdout.read(width * height):
            check(len(raw) == width * height, "short frame")
            padded = ImageOps.pad(
                Image.frombytes("L", (width, height), raw), (w * 5, h * 7), color=0
            )
            pixels = np.asarray(padded, dtype=np.float32) / 255
            previous = project(pixels, args.mode, masks, previous, args.threshold)
            ideal = pixels.reshape(args.height, 7, args.width, 5).transpose(0, 2, 1, 3)
            rendered = masks[
                np.frombuffer(previous, np.uint8).reshape(args.height, args.width) - 32
            ]
            errors.append(float(np.mean((ideal - rendered) ** 2)))
            yield previous
        check(p.wait() == 0, "ffmpeg failed")


def previews(frames, w, h, fps, masks, out):
    glyphs = np.zeros((96, 12, 8), np.uint8)
    glyphs[:, 2:9, 1:6] = masks * 255
    # Show the same part of the 64 by 16 screen in both previews.
    colors = np.array([32, 46, 43, WHITE])
    for name in ("cells", "bosgi"):
        images = []
        for frame in frames[: min(len(frames), fps * 10)]:
            indices = np.frombuffer(frame, np.uint8).reshape(h, w) - 32
            if name == "cells":
                levels = masks.mean((1, 2))
                levels[colors - 32] = np.linspace(0, 1, 4)
                im = Image.fromarray(np.uint8(levels[indices] * 255))
                method = Image.Resampling.NEAREST
            else:
                dots = glyphs[indices].transpose(0, 2, 1, 3).reshape(12 * h, 8 * w)
                im = Image.fromarray(dots)
                method = Image.Resampling.BILINEAR
            im = im.resize((w * 12, h * 31), method)
            if name == "bosgi":
                im.putpalette(
                    [
                        int(x)
                        for i in range(256)
                        for x in (4 + i * 0.66, 14 + i * 0.94, 14 + i * 0.76)
                    ]
                )
            images.append(im)
        times = [round(i * 100 / fps) * 10 for i in range(len(images) + 1)]
        images[0].save(
            out / (name + ".gif"),
            save_all=True,
            append_images=images[1:],
            loop=0,
            duration=np.diff(times).tolist(),
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path)
    parser.add_argument("--fps", type=int, default=5)
    parser.add_argument("--mode", choices=("binary", "gray", "glyph"), default="binary")
    parser.add_argument("--width", type=int, default=60)
    parser.add_argument("--height", type=int, default=12)
    parser.add_argument("--crop", type=int, nargs=4, metavar=("X", "Y", "W", "H"))
    parser.add_argument("--threshold", type=float, default=0.5)
    parser.add_argument("--limit", type=int, default=18000)
    parser.add_argument(
        "--stock",
        action="store_true",
        help="verify a short clip and export a looping П7 program",
    )
    parser.add_argument(
        "--rom", action="store_true", help="build and verify a 48 by 10 monochrome ROM"
    )
    args = parser.parse_args()
    check(
        1 <= args.width <= 64
        and 1 <= args.height <= 16
        and 1 <= args.fps <= 60
        and 0 <= args.threshold <= 1
        and 1 <= args.limit <= 18000,
        "invalid output parameters",
    )
    masks = font()
    out = Path("build/video") / ("converted" if args.input else "reef")
    out.mkdir(parents=True, exist_ok=True)
    artifacts = (
        "stock.txt",
        "player.bin",
        "player.valid",
        "player.asm",
        "clip.isv",
        "stats.json",
        "bosgi.gif",
        "cells.gif",
    )
    for artifact in artifacts:
        check(
            not args.input or args.input.resolve() != (out / artifact).resolve(),
            "copy source outside the output directory first",
        )
    errors = []
    if args.input:
        frames = list(read(args, masks, errors))
    else:
        frames = list(scene())
        args.width, args.height = WIDTH, HEIGHT
    w, h, fps = args.width, args.height, args.fps
    stream = encode(frames, w, h, fps)
    decoded = list(records(stream))
    check(
        frames == [frame for n, _, frame in decoded for _ in range(n)],
        "round trip failed",
    )
    for artifact in artifacts:
        (out / artifact).unlink(missing_ok=True)
    previews(frames, w, h, fps, masks, out)
    (out / "clip.isv").write_bytes(stream)
    stats = dict(
        width=w,
        height=h,
        fps=fps,
        frames=len(frames),
        bytes=len(stream),
        modes=Counter(chr(b[0]) for _, b, _ in decoded),
    )
    if errors:
        stats["maskMSE"] = sum(errors) / len(errors)
    if args.stock:
        from .video_import import export

        stats["stockFps"] = export(stream, out)
    if args.rom:
        from .video_rom import benchmark

        check(
            (w, h, args.mode) == (WIDTH, HEIGHT, "binary"),
            "--rom requires --width 48 --height 10 --mode binary",
        )
        stats["rom"] = benchmark(frames, out)
    (out / "stats.json").write_text(json.dumps(stats, indent=2) + "\n")
    print(out, stats)


if __name__ == "__main__":
    main()
