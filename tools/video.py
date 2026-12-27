"""Reef crossing experiments on a stock 4 KiB П7 and a standalone ROM."""

import argparse
import json
from pathlib import Path
import sys
import time

from . import credits
from .console import screen_text
from .video_codec import RECORD, check, encode, records
from .video_scene import HEIGHT, WIDTH, WHITE, contacts, listing, scene

OUT = Path("build/video")


def save(name, data):
    (OUT / (name + ".json")).write_text(json.dumps(data, indent=2) + "\n")
    print(name, data)


def run(text, ms=6080, stop=False):
    from . import realtime

    keys = contacts(text)
    check(keys.pop() == "51")
    events = [(1, 81)]
    if stop:
        events.append((ms - 300, 78))
    lines = realtime.run(events, ms, contacts=keys, profile=True)
    check(all(l.endswith(" 1") for l in lines if l.startswith("K ")), "rejected key")
    data = [tuple(map(int, l.split()[1:])) for l in lines if l.startswith("D ")]
    return lines, data, keys


def stock(action):
    from . import realtime

    text = listing()
    check(text == credits.listing("software/video.txt"), "listing drift")
    frames = list(scene())
    lines, events, keys = run(text)
    work = json.loads(Path("build/workloads.json").read_text())["video"]
    check(
        work["contacts"] == keys and work["lines"] == text.splitlines(),
        "workload drift",
    )
    starts = [i for i, v in enumerate(events) if v[2] == 1]
    check(len(starts) == len(frames) + 1, ("wrong frame count", len(starts)))
    for f, a, b in zip(frames, starts[:-1], starts[1:], strict=True):
        expected = b"\x01\n\n\n" + b"\t" * 8
        expected += b"".join(
            f[i : i + WIDTH] + b"\r\n" + b"\t" * 8 for i in range(0, len(f), WIDTH)
        )
        check(bytes(v[2] & 127 for v in events[a:b]) == expected, ("bad display at", a))
    duration = (events[starts[-1]][0] - events[starts[0]][0]) / 1e7
    check(duration >= 5 and len(frames) / duration >= 5)
    (OUT / "game.json").write_text(json.dumps(realtime.snapshot(lines)) + "\n")
    if action == "verify":
        stopped, display, _ = run(text, 6500, True)
        check(
            display[: starts[-1]] == events[: starts[-1]] and display[-1][2] == 58,
            "stop failed",
        )
        realtime.circuit(stopped, contacts=keys, prefix=OUT / "stock")
    save(
        "stock",
        dict(
            frames=len(frames),
            seconds=duration,
            fps=len(frames) / duration,
            instructions=events[starts[-1]][1] - events[starts[0]][1],
            writes=starts[-1] - starts[0],
        ),
    )
    if action == "demo" and sys.stdout.isatty():
        origin = time.monotonic()
        print("\033[2J", end="")
        for i, f in zip(starts[:-1], frames, strict=True):
            time.sleep(max(0, origin + events[i][0] / 1e7 - time.monotonic()))
            print(
                "\033[H\n\n\n"
                + "\n".join(
                    "        " + screen_text(f[j : j + WIDTH])
                    for j in range(0, len(f), WIDTH)
                ),
                flush=True,
            )


def bench():
    results = {}
    for width in (32, 64):
        height = width // 4
        mode = "0E" if width == 32 else "0F"
        # Avoid a final LF on the bottom row. A CR before LF cancels deferred wrap.
        full = [
            bytes([WHITE]) * width + (b"\r\n" if y + 1 < height else b"")
            for y in range(height)
        ]
        cases = {
            "cell": [b"v"],
            "run": [b"v" * 8],
            "cursor": [b"\t" * 8],
            "row": [b"v" * width],
            "sparse": [b"\n" * (height - 1) + b"v" * 8],
            "full": full,
        }
        for name, rows in cases.items():
            statements = [
                "#СЕЛЕКТ(0,0,0)",
                "#СЕЛЕКТ(3,5,255)",
                f"#ПЕЧАТЬ(HEX({mode}),,)",
                "#М00",
            ]
            stream = b"\x01" + b"".join(rows)
            for i in range(0, len(stream), 72):
                statements.append(f"#ПЕЧАТЬ(HEX({stream[i : i + 72].hex().upper()}),,)")
            text = "\n".join(statements + ["#ПЕРЕХ М00", "СЧЕТ", ""])
            _, events, _ = run(text, 2400 if name == "full" else 600)
            starts = [i for i, e in enumerate(events) if e[2] == 1]
            check(len(starts) > 2, (width, name))
            a, b = starts[1:3]
            check(
                bytes(v[2] & 127 for v in events[a:b]) == stream, (width, name, b - a)
            )
            results[f"{width}/{name}"] = dict(
                ms=(events[b][0] - events[a][0]) / 10000,
                instructions=events[b][1] - events[a][1],
                writes=b - a,
            )
    save("bench", results)


def schedule(sizes, rate, buffers, fps):
    """Cold prefill, sequential reader, release a buffer after its last byte."""
    fill = 256 / rate
    ready = [0.0] * buffers
    now = 0.0
    used = 0
    stalls = []
    for i, size in enumerate(sizes):
        now = max(i / fps, now)
        while size:
            zone, offset = divmod(used, 256)
            if ready[zone] > now:
                stalls.append(i)
                now = ready[zone]
            part = min(256 - offset, size)
            size -= part
            used += part
            if used % 256 == 0:
                ready.append(max(now, ready[-1]) + fill)
    return dict(
        buffers=buffers,
        fps=fps,
        startupSeconds=buffers * fill,
        firstStall=next(iter(stalls), None),
        finishSeconds=now,
    )


def tape():
    from . import physical as p
    from . import video_tape
    from .console import encode as key

    p.OUT.mkdir(exist_ok=True, parents=True)
    keys = b"".join(key(s) for s in listing().splitlines()[:-1]) + key("ВЫВОДП(,)")
    file = OUT / "reef.tap"
    p.terminal(keys, TAPE_OUT=file)
    saved = p.compare("video-save", keys, write=True)
    loaded = p.compare("video-load", key(p.LOAD), source=saved.with_suffix(".flux"))
    n = p.check(loaded, file.read_bytes())
    bus = loaded.with_suffix(".bus").read_text().splitlines()
    seconds = (int(bus[-1].split()[0]) - int(bus[0].split()[0])) / 1e9
    rate = n / seconds
    stream = encode(list(scene()), WIDTH, HEIGHT, 5)
    sizes = [len(body) + RECORD.size for _, body, _ in records(stream)]
    sizes[0] += len(stream) - sum(sizes)
    # Confirm the existing array interface independently of program loading.
    # Delimiters in arbitrary binary data are not safe in this text format.
    setup = key("СЕЛЕКТ(1,64,2)")
    fields = OUT / "fields.tap"
    payload = (
        setup
        + key('"' + "X" * 64 + '"=>СА00')
        + key('"' + "O" * 64 + '"=>СА01')
        + key('ВЫВОДА("ИК",СА00,2)')
    )
    p.terminal(payload, TAPE_OUT=fields)
    reply = p.terminal(
        setup + key('ВВОДА("ИК",СА00,2)') + key("ПЕЧАТЬ(СА00,СА01,)"), TAPE_IN=fields
    )
    check(b"X" * 64 + b"\n\r" + b"O" * 64 in reply, "array read")
    cases = [
        schedule(sizes, rate, buffers, fps)
        for buffers in (1, 2)
        for fps in (5, 10, 15, 20, 25)
    ]
    native = [
        video_tape.run(OUT, saved.with_suffix(".flux"), buffers) for buffers in (1, 2)
    ]
    save(
        "tape",
        dict(
            native=native,
            bytes=n,
            seconds=seconds,
            bytesPerSecond=rate,
            streamBytes=len(stream),
            worst=max(sizes),
            average=sum(sizes) / len(sizes),
            scenarios=cases,
        ),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action", choices=("test", "demo", "verify", "rom", "bench", "tape", "report")
    )
    action = parser.parse_args().action
    OUT.mkdir(exist_ok=True, parents=True)
    if action == "rom":
        from .video_rom import benchmark

        save("rom", benchmark(list(scene()), OUT))
    elif action == "bench":
        bench()
    elif action == "tape":
        tape()
    elif action == "report":
        report = {
            name: json.loads((OUT / (name + ".json")).read_text())
            for name in ("stock", "bench", "rom", "tape")
        }
        save("report", report)
    else:
        stock(action)


if __name__ == "__main__":
    main()
