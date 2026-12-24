"""Evaluate locally supplied video on its original presentation timeline."""

import argparse
import json
from pathlib import Path
import subprocess
import numpy as np
from PIL import Image, ImageOps
from .native_video import ROOT, build as legacy, lower
from . import cinema, icv4
from .video_v2 import encode
from .video_codec import check
from .video_convert import font, project, previews

RATES = {64: (15, 12, 10, 8, 5), 48: (15, 12, 10, 8, 5), 32: (15, 12, 10, 5)}
HEIGHT = {64: 16, 48: 10, 32: 8}
MODES = ("binary", "four", "glyph", "dither", "edge", "adaptive")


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
        "-fps_mode",
        "passthrough",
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


def steady(pictures, cuts, band):
    """Hold a cell until its brightness clearly crosses one half.

    A cell that changes without any changed neighbour also waits, unless it
    has moved at least 0.35 from the threshold. Every cut starts afresh.
    """
    screens, held = [], []
    lit = None
    for i, pic in enumerate(pictures):
        value = pic.reshape(16, 7, 64, 5).mean((1, 3))
        exact = value >= 0.5
        if lit is None or i in cuts:
            lit = exact
        else:
            change = lit ^ np.where(lit, value >= 0.5 - band, value >= 0.5 + band)
            pad = np.pad(change, 1).astype(int)
            near = sum(
                pad[1 + y : 17 + y, 1 + x : 65 + x]
                for y in (-1, 0, 1)
                for x in (-1, 0, 1)
            )
            lit = lit ^ (change & ((near > 1) | (np.abs(value - 0.5) >= 0.35)))
        held.append(int((lit != exact).sum()))
        screens.append(np.where(lit, 118, 32).astype(np.uint8).tobytes())
    return screens, dict(
        band=band, heldShare=sum(held) / (1024 * len(held)), heldWorst=max(held)
    )


def score(metrics):
    return (
        metrics["iou"]
        - metrics["mse"]
        + 0.25 * metrics["edgeIoU"]
        - 0.12 * metrics["churn"]
    )


def render(pixels, mode, masks, w, h):
    previous = None
    frames = []
    errors = []
    intersection = union = changes = edge_hit = edge_total = 0
    matrix = np.array([[0, 2], [3, 1]], np.float32)
    bias = np.tile((matrix - 1.5) / 4, (h // 2, w // 2)).repeat(7, 0).repeat(5, 1)
    for pic in pixels:
        if mode == "edge":
            values = pic.reshape(h, 7, w, 5).mean((1, 3))
            padded = np.pad(values, 1, mode="edge")
            neighbours = (
                padded[:-2, 1:-1]
                + padded[2:, 1:-1]
                + padded[1:-1, :-2]
                + padded[1:-1, 2:]
            ) * 0.25
            values = values + 0.45 * (values - neighbours)
            if previous:
                values += np.where(
                    np.frombuffer(previous, np.uint8).reshape(h, w) == 32, -0.05, 0.05
                )
            f = np.where(values >= 0.43, 118, 32).astype(np.uint8).tobytes()
        else:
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
        for axis in (0, 1):
            left, right = np.diff(a, axis=axis), np.diff(b, axis=axis)
            edge_hit += int((left & right).sum())
            edge_total += int((left | right).sum())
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
        edgeIoU=edge_hit / edge_total if edge_total else 1,
        churn=changes / (max(1, len(frames) - 1) * w * h),
        worst=int(np.argmax(errors)),
        worstMSE=max(errors),
    )


def comparisons(movie, indices, aspect, choice, frames, masks, out):
    # Three rows at representative times. Compare the same physical aperture.
    from PIL import ImageDraw

    w, h = choice["width"], choice["height"]
    width, height = 460, round(300 * (h / 16) / (w / 64))
    sheet = Image.new("RGB", (width * 3, 24 + height * 4), "#04100c")
    draw = ImageDraw.Draw(sheet)
    for i, title in enumerate(["Source", "Cell brightness", "BOSGI dots"]):
        draw.text((8 + i * width, 6), title, fill="#c1ffca")
    for row, i in enumerate((0, len(indices) // 2, len(indices) - 1, choice["worst"])):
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


def scene_render(movie, indices, boundaries, aspect, w, h, masks, mode):
    frames = []
    modes = []
    total = {k: 0 for k in ("mse", "iou", "edgeIoU", "changes", "churn")}
    worst = -1
    for start, end in zip([0, *boundaries], [*boundaries, len(indices)]):
        best = None
        for method in MODES[:-1] if mode == "adaptive" else [mode]:
            pixels = (resize(movie[i], aspect, w, h) for i in indices[start:end])
            fs, stats = render(pixels, method, masks, w, h)
            if not best or score(stats) > best[0]:
                best = score(stats), fs, stats, method
        _, fs, stats, method = best
        modes.append(method)
        frames.extend(fs)
        for k in total:
            total[k] += stats[k] * (
                1 if k == "changes" else (end - start) / len(indices)
            )
        if stats["worstMSE"] > worst:
            worst = stats["worstMSE"]
            position = start + stats["worst"]
    return frames, dict(total, worst=int(position), worstMSE=worst, sceneModes=modes)


def synchronized(movie, indices, aspect, choice, frames, masks, out):
    w, h = choice["width"], choice["height"]
    width = 368
    height = round(240 * (h / 16) / (w / 64))
    height += height % 2
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pixel_format",
        "gray",
        "-video_size",
        f"{3 * width}x{height}",
        "-framerate",
        str(choice["fps"]),
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "16",
        "-pix_fmt",
        "yuv420p",
        str(out / "synchronized.mp4"),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for i, f in zip(indices, frames, strict=True):
            pic = resize(movie[i], aspect, w, h)
            glyph = masks[np.frombuffer(f, np.uint8).reshape(h, w) - 32]
            dots = np.zeros((h, w, 12, 8), np.float32)
            dots[:, :, 2:9, 1:6] = glyph
            dots = dots.transpose(0, 2, 1, 3).reshape(h * 12, w * 8)
            planes = [
                np.asarray(
                    Image.fromarray(np.uint8(255 * v)).resize(
                        (width, height), Image.Resampling.NEAREST
                    )
                )
                for v in (pic, glyph.mean((2, 3)), dots)
            ]
            proc.stdin.write(np.hstack(planes).tobytes())
        proc.stdin.close()
        check(proc.wait() == 0, "preview encoding failed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--build", action="store_true")
    parser.add_argument(
        "--local",
        action="store_true",
        help="build a silent 64 × 16 RAM-only file for DAC",
    )
    parser.add_argument("--width", type=int, choices=RATES)
    parser.add_argument("--fps", type=int, choices=(5, 8, 9, 10, 12, 15))
    parser.add_argument("--mode", choices=MODES)
    codec = parser.add_mutually_exclusive_group()
    codec.add_argument("--legacy", action="store_true")
    codec.add_argument(
        "--icv4",
        action="store_true",
        help="binary screens with automatic 4 KiB ROM spill",
    )
    parser.add_argument(
        "--ram-only",
        action="store_true",
        help="reject ICV4 candidates requiring media in ROM",
    )
    args = parser.parse_args()
    if args.local:
        if args.legacy or args.width not in (None, 64):
            parser.error("--local requires the 64-column ICV4 decoder")
        args.build = args.icv4 = args.ram_only = True
        args.width = 64
        args.mode = args.mode or "binary"
        args.fps = args.fps or 9
    if args.ram_only and not args.icv4:
        parser.error("--ram-only requires --icv4")
    modes = ("binary", "edge", "dither") if args.icv4 else MODES
    if args.mode and args.mode not in modes:
        parser.error("--icv4 supports binary, edge and dither")
    adaptive = icv4.adaptive if args.icv4 else cinema.adaptive
    out = ROOT / ("local" if args.local else "converted")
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
            for mode in (args.mode,) if args.mode else modes:
                boundaries = np.searchsorted(indices, cuts)
                frames, metrics = scene_render(
                    movie, indices, boundaries, aspect, w, h, masks, mode
                )
                entry = dict(row, mode=mode, **metrics)
                table.append(entry)
                if any(frames[i] == frames[i - 1] for i in boundaries):
                    entry["rejected"] = "cut disappeared after conversion"
                    continue
                stream = encode(frames, w, h, fps)
                entry.update(
                    archive=len(stream),
                    payload=lower(stream)[3]
                    if args.legacy
                    else icv4.encode(frames, w, h, fps, boundaries)[2]
                    if args.icv4
                    else cinema.serialize(
                        cinema.select(cinema.prepare(frames, w, h, fps, boundaries))[0],
                        w,
                        h,
                        fps,
                    )[2],
                    durationError=len(frames) / fps - duration,
                )
                if args.local and mode == "binary":
                    # Accept small edge errors only when exact screens do not fit.
                    for band in (0.05, 0.1):
                        if entry["payload"] <= 60 * 1024:
                            break
                        frames, held = steady(
                            (resize(movie[i], aspect, w, h) for i in indices),
                            boundaries,
                            band,
                        )
                        stream = encode(frames, w, h, fps)
                        entry.update(
                            held,
                            exactPayload=entry.get("exactPayload", entry["payload"]),
                            payload=icv4.encode(frames, w, h, fps, boundaries)[2],
                        )
                if args.ram_only and entry["payload"] > 60 * 1024:
                    entry["rejected"] = "media exceeds 60 KiB of RAM"
                    continue
                try:
                    entry.update(
                        legacy(stream)
                        if args.legacy
                        else adaptive(frames, w, h, fps, boundaries)
                    )
                    entry["archive"] = len(stream)
                except ValueError as e:
                    if "exceed RAM" not in str(e) and "CPU misses deadline" not in str(
                        e
                    ):
                        raise
                    entry["rejected"] = str(e)
                    continue
                rank = (
                    score(metrics) + 0.1 * fps / 15 + 0.1 * w / 64,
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
        chosen = lower(stream)[0]
        if args.legacy:
            legacy(stream, out=out)
        else:
            adaptive(
                chosen,
                choice["width"],
                choice["height"],
                choice["fps"],
                np.searchsorted(indices, cuts),
                out,
            )
        if args.local:
            from .local_video import bundle

            target = out / "movie.iskra-video"
            data = bundle(out)
            tmp = target.with_suffix(".tmp")
            tmp.write_bytes(data)
            tmp.replace(target)
            print(
                f"{target} · {choice['frames']} frames at {choice['fps']} fps · {choice['tape']} cassette bytes"
            )
            return
        synchronized(movie, indices, aspect, choice, chosen, masks, out)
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
