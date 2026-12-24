"""Evaluate locally supplied video on its original presentation timeline."""

import argparse
import json
from pathlib import Path
import subprocess
import numpy as np
from PIL import Image, ImageOps
from .native_video import ROOT, build, lower
from .video_v2 import encode
from .video_codec import check
from .video_convert import font, project, previews

RATES = {64: (15, 12, 10, 8, 5), 48: (15, 12, 10, 8, 5), 32: (15, 12, 10, 5)}
HEIGHT = {64: 16, 48: 10, 32: 8}
MODES = ("binary", "four", "glyph", "dither")


def read_movie(path):
    check(path.is_file(), "provide INPUT=path to a local video")
    name = str(path.resolve())
    meta = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=width,height,duration:frame=best_effort_timestamp_time,pkt_duration_time,duration_time",
                "-of",
                "json",
                name,
            ]
        )
    )
    check(
        meta.get("streams") and 0 < len(meta.get("frames", ())) <= 18000,
        "expected 1..18000 video frames",
    )
    info = meta["streams"][0]
    stamps = np.array([float(f["best_effort_timestamp_time"]) for f in meta["frames"]])
    stamps -= stamps[0]
    check(np.all(np.diff(stamps) > 0), "nonmonotone presentation times")
    last = meta["frames"][-1]
    duration = float(info.get("duration", 0))
    if duration <= stamps[-1]:
        duration = stamps[-1] + float(
            last.get(
                "duration_time",
                last.get(
                    "pkt_duration_time",
                    np.median(np.diff(stamps)) if len(stamps) > 1 else 0,
                ),
            )
        )
    check(0 < duration <= 1200, "unknown duration or video longer than 20 minutes")
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-noautorotate",
        "-i",
        name,
        "-map",
        "0:v:0",
        "-an",
        "-vf",
        "scale=320:112:flags=area,format=gray",
        "-vsync",
        "0",
        "-f",
        "rawvideo",
        "-",
    ]
    movie = np.empty((len(stamps), 112, 320), np.uint8)
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as p:
        for frame in movie:
            check(p.stdout.readinto(frame) == frame.size, "incomplete frame")
        check(not p.stdout.read(1) and p.wait() == 0, "frame count mismatch")
    thumb = movie[:, ::4, ::4].astype(np.int16)
    cuts = np.flatnonzero(np.abs(np.diff(thumb, axis=0)).mean((1, 2)) > 255 * 0.35) + 1
    return movie, stamps, duration, cuts, info["width"] / info["height"]


def sample(stamps, seconds, cuts, fps):
    n = max(1, round(seconds * fps))
    indices = np.searchsorted(stamps, np.arange(n) / fps + 1e-7, side="right") - 1
    check(
        len(np.unique(np.searchsorted(cuts, indices, side="right"))) == len(cuts) + 1,
        "missed shot",
    )
    return indices


def resize(frame, aspect, w, h):
    factor = aspect / ((230 / 150) * (w / 64) / (h / 16))
    size = (
        max(1, round(w * 5 * min(1, factor))),
        max(1, round(h * 7 * min(1, 1 / factor))),
    )
    pic = Image.fromarray(frame).resize(size, Image.Resampling.BOX)
    return np.asarray(ImageOps.pad(pic, (w * 5, h * 7), color=0), np.float32) / 255


def render(pixels, mode, masks, w, h):
    previous = None
    frames = []
    errors = []
    intersection = union = changes = 0
    matrix = np.array([[0, 2], [3, 1]], np.float32)
    bias = np.tile((matrix - 1.5) / 4, (h // 2, w // 2)).repeat(7, 0).repeat(5, 1)
    for pic in pixels:
        f = project(
            pic + bias if mode == "dither" else pic,
            "binary" if mode == "dither" else mode,
            masks,
            previous,
            0.5,
        )
        glyph = masks[np.frombuffer(f, np.uint8).reshape(h, w) - 32]
        ideal = pic.reshape(h, 7, w, 5).transpose(0, 2, 1, 3)
        errors.append(float(np.mean((ideal - glyph) ** 2)))
        a = ideal.mean((2, 3)) >= 0.5
        b = glyph.mean((2, 3)) >= 0.35
        intersection += int((a & b).sum())
        union += int((a | b).sum())
        if previous:
            changes += sum(i != j for i, j in zip(f, previous, strict=True))
        frames.append(f)
        previous = f
    return frames, dict(
        mse=sum(errors) / len(errors),
        iou=intersection / union if union else 1,
        changes=changes,
    )


def comparisons(movie, indices, aspect, choice, frames, masks, out):
    # Three rows at representative times. Compare the same physical aperture.
    from PIL import ImageDraw

    w, h = choice["width"], choice["height"]
    width, height = 460, round(300 * (h / 16) / (w / 64))
    sheet = Image.new("RGB", (width * 3, 24 + height * 3), "#04100c")
    draw = ImageDraw.Draw(sheet)
    for i, title in enumerate(["Source", "Cell brightness", "BOSGI dots"]):
        draw.text((8 + i * width, 6), title, fill="#c1ffca")
    for row, i in enumerate((0, len(indices) // 2, len(indices) - 1)):
        pic = resize(movie[indices[i]], aspect, w, h)
        codes = np.frombuffer(frames[i], np.uint8).reshape(h, w) - 32
        glyph = masks[codes]
        dots = np.zeros((h, w, 12, 8), np.float32)
        dots[:, :, 2:9, 1:6] = glyph
        dots = dots.transpose(0, 2, 1, 3).reshape(h * 12, w * 8)
        for col, plane in enumerate((pic, glyph.mean((2, 3)), dots)):
            img = Image.fromarray(np.uint8(255 * plane)).resize(
                (width, height), Image.Resampling.NEAREST
            )
            sheet.paste(
                ImageOps.colorize(img, "#04100c", "#c1ffca"),
                (col * width, 24 + row * height),
            )
    sheet.save(out / "comparison.png")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--build", action="store_true")
    parser.add_argument("--width", type=int, choices=RATES)
    parser.add_argument("--fps", type=int, choices=(5, 8, 10, 12, 15))
    parser.add_argument("--mode", choices=MODES)
    args = parser.parse_args()
    out = ROOT / "converted"
    check(
        not args.input.resolve().is_relative_to(out.resolve()),
        "input inside output directory",
    )
    movie, stamps, duration, cuts, aspect = read_movie(args.input)
    masks = font()
    out.mkdir(parents=True, exist_ok=True)
    table = []
    best = None
    for w, rates in RATES.items():
        if args.width and args.width != w:
            continue
        h = HEIGHT[w]
        for fps in (args.fps,) if args.fps else rates:
            row = dict(width=w, height=h, fps=fps)
            try:
                indices = sample(stamps, duration, cuts, fps)
            except ValueError as e:
                table.append(dict(row, rejected=str(e)))
                continue
            for mode in (args.mode,) if args.mode else MODES:
                pixels = (resize(movie[i], aspect, w, h) for i in indices)
                frames, metrics = render(pixels, mode, masks, w, h)
                entry = dict(row, mode=mode, **metrics)
                table.append(entry)
                boundaries = np.searchsorted(indices, cuts)
                if any(frames[i] == frames[i - 1] for i in boundaries):
                    entry["rejected"] = "cut disappeared after conversion"
                    continue
                stream = encode(frames, w, h, fps)
                entry.update(
                    archive=len(stream),
                    payload=lower(stream)[3],
                    durationError=len(frames) / fps - duration,
                )
                try:
                    entry.update(build(stream))
                except ValueError as e:
                    if "exceed RAM" not in str(e) and "CPU misses deadline" not in str(
                        e
                    ):
                        raise
                    entry["rejected"] = str(e)
                    continue
                rank = (
                    metrics["iou"] - metrics["mse"] + 0.1 * fps / 15 + 0.1 * w / 64,
                    -len(stream),
                )
                if not best or rank > best[0]:
                    best = (rank, entry, stream, indices)
    report = dict(
        seconds=duration,
        sourceFrames=len(stamps),
        cuts=stamps[cuts].tolist(),
        candidates=table,
    )
    if best:
        _, choice, stream, indices = best
        report.update(
            selected=choice,
            sourceIndices=indices.tolist(),
            sourceTimes=stamps[indices].tolist(),
            discarded=len(stamps) - len(set(indices)),
        )
    (out / "comparison.json").write_text(json.dumps(report, indent=2) + "\n")
    print(out / "comparison.json")
    if args.build:
        check(best, "no profile fits, see rejected candidates")
        build(stream, out=out)
        previews(
            lower(stream)[0],
            choice["width"],
            choice["height"],
            choice["fps"],
            masks,
            out,
        )
        comparisons(movie, indices, aspect, choice, lower(stream)[0], masks, out)
        print(choice)


if __name__ == "__main__":
    main()
