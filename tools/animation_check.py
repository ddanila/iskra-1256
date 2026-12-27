"""Verification and publication artifacts for stock П7 animations."""

import argparse
import json
from pathlib import Path
import sys
import time

from . import physical
from .animation import compile_show, load, render, W, H
from .console import encode, screen_text
from .credits import credit, listing
from .video_journey import keys
from .video_codec import check
from .distribution import terminal, memory


def verify(data, frames):
    data = bytes(b & 127 for b in data)
    check(b"\x0e\x03" in data, "missing 32-column clear")
    start = data.rindex(b"\x0e\x03") + 2
    # Reconstruct the CRT, retaining untouched rows across home commands.
    # Only the two output sequences emitted by this compiler are allowed.
    screen = bytearray(b" " * 256)
    positions = []
    pos = start
    for i, (name, cells) in enumerate(frames + [frames[0]]):
        positions.append(pos)
        check(data[pos : pos + 1] == b"\1", f"missing home at {name} frame {i}")
        pos += 1
        for y in range(H):
            if y == 4 and data[pos : pos + 1] == b"\1":
                break
            row = data[pos : pos + W]
            check(len(row) == W and min(row) >= 32, f"short row at {name} frame {i}")
            screen[y * W : (y + 1) * W] = row
            pos += W
            if y < H - 1:
                check(data[pos : pos + 2] == b"\r\n", f"bad cursor at {name} frame {i}")
                pos += 2
        check(screen == cells, f"display mismatch at {name} frame {i}")
    return positions


def timed_tape(name, lines, writer, tape, frames, writes):
    physical.OUT.mkdir(exist_ok=True, parents=True)
    save = physical.compare(name + "-save", keys(writer), write=True)
    flux = save.with_suffix(".flux")
    physical.inspect(flux, tape.read_bytes(), 256)
    stop = writes + 271 + 20
    script = keys(lines[:-1]) + encode(f"СЧЕТ ~{stop}")
    replay = physical.compare(name + "-load", script, source=flux)
    physical.check(replay, tape.read_bytes())
    trace = replay.with_suffix(".trace").read_text().splitlines()
    data = bytes(int(l.split()[2], 16) for l in trace if l.startswith("D "))
    verify(data, frames)
    check(data[-1] & 127 == 58, "no prompt after ОСТАН")
    return bus_time(replay)


def bus_time(prefix):
    bus = prefix.with_suffix(".bus").read_text().splitlines()
    return (int(bus[-1].split()[0]) - int(bus[0].split()[0])) / 1e9


def run(lines, tape, end, stop=None):
    from . import realtime

    events = [(1, 81)]
    if stop:
        events.append((stop, 78))
    trace = realtime.run(
        events, end, contacts=keys(lines).decode().split()[:-1], tape=tape
    )
    check(
        all(l.endswith(" 1") for l in trace if l.startswith("K ")), "rejected contact"
    )
    writes = [tuple(map(int, l.split()[1:])) for l in trace if l.startswith("D ")]
    return trace, writes, bytes(e[2] for e in writes)


def pressure(spec, tape, frames, end):
    # Reserve additional 64-character variables for the entire loop.
    passed = 0
    slots = int(compile_show(spec)[0][2].split(",")[-1][:-1])
    for extra in (1, 2, 4, 8, 9, 12, 16):
        if slots + extra > 45:
            break
        lines, _ = compile_show(spec, extra)
        _, _, data = run(lines, tape, end)
        if b"\x0e\x03" not in data:
            check(b"20" in data, ("unexpected failure", data[:60]))
            return dict(extraSlotsPassed=passed, firstTestedFailure=extra, error=20)
        verify(data, frames)
        passed = extra
    return dict(extraSlotsPassed=passed)


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def play(name, action):
    from . import realtime
    from .animation_bench import stats

    spec = load(name)
    out = Path("build/animation") / name
    out.mkdir(exist_ok=True, parents=True)
    lines, writer = compile_show(spec)
    frames = list(render(spec))
    source = "\n".join(lines) + "\n"
    check(realtime.ram == 4)
    if name == "eclipse" and action != "compile":
        check(
            source == listing("software/eclipse.txt"),
            "listing drift, regenerate with animation-compile",
        )
    free = memory(terminal(lines[:-1] + ["ЛИСТ"]))
    slots = len(writer) - 2
    tape = out / (name + ".tap")
    physical.terminal(keys(writer), TAPE_OUT=tape)
    # Bound the replay separately from its modeled tape load.
    end = 92000 if name == "eclipse" else min(120000, 5000 + len(frames) * 200)
    trace, writes, data = run(lines, tape, end)
    if b"\x0e\x03" not in data:
        raise ValueError(
            f"{free} free after listing, {slots} x 64 art, guest failure {screen_text(data[:90])}"
        )
    positions = verify(data, frames)
    starts = [writes[i] for i in positions]
    dt = [(b[0] - a[0]) / 10000 for a, b in zip(starts, starts[1:])]
    report = dict(
        ramKiB=4,
        freeAfterListing=free,
        artBytes=slots * 64,
        tapeBytes=tape.stat().st_size,
        frames=len(frames),
        seconds=sum(dt) / 1000,
        **stats(dt),
        instructions=starts[-1][1] - starts[0][1],
        writes=positions[-1] - positions[0],
    )
    scenes = {}
    for i, (label, _) in enumerate(frames):
        scenes.setdefault(label, []).append(i)
    report["scenes"] = {
        label: stats([dt[i] for i in indices]) for label, indices in scenes.items()
    }
    if name == "eclipse":
        check(
            len(scenes) >= 6
            and 60 <= report["seconds"] <= 90
            and report["fps"] >= 8
            and max(dt) < 200,
            "timing regression",
        )
        check(tape.stat().st_size <= 2048, "cassette regression")
    (out / "player.txt").write_text(source)
    (out / "record.txt").write_text("\n".join(writer) + "\n")
    (out / "frames.bin").write_bytes(b"".join(cells for _, cells in frames))
    write_json(out / "frame-ms.json", dt)
    # Check completed frames before the next home write, even on partial updates.
    write_json(out / "checkpoints.json", [writes[i - 1][:2] for i in positions[1:]])
    write_json(out / "game.json", realtime.snapshot(trace))
    write_json(
        out / "workload.json",
        dict(
            lines=lines,
            credit=credit("software/eclipse.txt").notice,
            contacts=keys(lines).decode().split()[:-1],
            events=[[1, 81]],
            durationMs=end,
            ramKiB=4,
        ),
    )
    if action == "verify":
        report["pressure"] = pressure(spec, tape, frames, end)
        for label, indices in scenes.items():
            stop = int(starts[indices[len(indices) // 2]][0] / 10000) + 1
            _, stopped, output = run(lines, tape, stop + 800, stop)
            check(
                stopped[-1][0] > stop * 10000 and output.endswith(b":"),
                f"stop failed at {label}",
            )
        report["loadSeconds"] = timed_tape(
            name, lines, writer, tape, frames, report["writes"]
        )
    print({k: v for k, v in report.items() if k != "scenes"})
    write_json(out / ("verified.json" if action == "verify" else "timing.json"), report)
    if action == "demo" and sys.stdout.isatty():
        origin = time.monotonic()
        print("\033[2J", end="")
        for (_, cells), ev in zip(frames, starts[:-1], strict=True):
            time.sleep(max(0, origin + (ev[0] - starts[0][0]) / 1e7 - time.monotonic()))
            print(
                "\033[H"
                + "\n".join(
                    screen_text(cells[j : j + W]) for j in range(0, len(cells), W)
                ),
                flush=True,
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("test", "demo", "compile", "verify"))
    parser.add_argument("scene")
    args = parser.parse_args()
    play(args.scene, args.action)
