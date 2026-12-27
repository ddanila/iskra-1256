"""Night Journey. A stock П7 player with a cassette of three panoramic scenes."""

import argparse
import json
from pathlib import Path
import sys
import time
from .console import encode, screen_text
from .credits import SCREEN, listing
from .video_codec import check
from .video_scene import WHITE

OUT = Path("build/video/journey")
SOURCE = Path("software/journey.txt")
SETUP = "СЕЛЕКТ(1,80,24)"
# The moving middle five rows travel between two layers of scenery.
ART = (
    (
        "   .       ..            .       ..       .          ...          .",
        "  ...   .     ..     ....      ...      .....     .    ...    ...    .     ...",
        "                                    . .  .",
        "                                  ...     ..",
        "                                  ..      ...   .......",
        "                                  ..  .......   . . . .",
        "                                .............  .........",
        "..  ..  ..  ..  ..  ..  ..  ..  ..  ..  ..  ..  ..  ..  ..  ..  ..  ..  ..  ..",
    ),
    (
        "       ...     .            ...     ..       ....          .       ..      .",
        "  ...        .....      ..        .... ...           ...        ....     ..",
        "                                          .",
        "                                         ..",
        "                                        ...",
        "                                       ....",
        "                                    .........",
        "...   ..     ....    ...   ..     ....    ...   ..     ....    ...   ..     ...",
    ),
    (
        "  .       .      .     .   .      .            .     .   .      .       .",
        "     .        .          .    .       .  .         .        .        .       .",
        "                                    ......",
        "                                   ........",
        "                                   ........",
        "                                    .    .",
        "                                     ....",
        " .    ..   .    ...   ....    ..   .    ..   ...   ..     .  ...    ..    .",
    ),
)


def strips():
    return [s.ljust(80).replace(".", "Ж") for scene in ART for s in scene]


def frames():
    rows = [bytes(WHITE if c == "Ж" else 32 for c in row) for row in strips()]
    for base in (0, 8, 16):
        for i in range(96):
            x = min(i, 96 - i)
            yield b"\x01" + b"\r\n".join(
                row[pos : pos + 32]
                for row, pos in zip(
                    rows[base : base + 8],
                    [48 - x] * 2 + [x] * 5 + [48 - x],
                    strict=True,
                )
            )


def keys(lines):
    return b"".join(map(encode, lines))


def writer():
    return [
        SETUP,
        *(f'"{s}"=>СА{i:02}' for i, s in enumerate(strips())),
        'ВЫВОДА("ИК",СА00,24)',
    ]


def player():
    lines = [
        "СЕЛЕКТ(0,0,0)",
        "СЕЛЕКТ(3,5,255)",
        SETUP,
        f'ПЕЧАТЬ(HEX(0E03),"{SCREEN}",,)',
        'ВВОДА("ИК",СА00,24)',
        "ПЕЧАТЬ(HEX(0E03),,)",
        "М00",
    ]
    for s in range(3):
        lines.extend(
            [
                "1=>И00",
                "ЦИКЛ(И00,1,96)",
                "И00=>И01",
                f"И00<50ПЕРЕХ М0{s + 1}",
                "98-И00=>И01",
                f"М0{s + 1}",
                "50-И01=>И02",
            ]
        )
        for r in (0, 4):
            args = ["HEX(01)"] if not r else []
            for i in range(r, r + 4):
                args.append(f"STR(СА{8 * s + i:02},И0{2 if i < 2 or i == 7 else 1},32)")
                if i != 7:
                    args.append("HEX(0D0A)")
            lines.append("ПЕЧАТЬ(" + ",".join(args) + ",,)")
        lines.append("ЦИКЛ*")
    lines.append("ПЕРЕХ М00")
    return "".join("#" + s + "\n" for s in lines) + "СЧЕТ\n"


def verify_stream(data):
    # The display ignores the parity bit, even on control codes.
    data = bytes(v & 127 for v in data)
    # The credit stays up while the artwork loads. The film clears it.
    start = data.rindex(b"\x0e\x03") + 2
    pos = start
    for i, frame in enumerate(frames()):
        check(data.startswith(frame, pos), f"wrong journey frame {i}")
        pos += len(frame)
    check(data.startswith(b"\x01", pos), "loop did not restart")
    return start, pos


def physical_check(tape):
    from . import physical as p

    p.OUT.mkdir(exist_ok=True, parents=True)
    saved = p.compare("journey-save", keys(writer()), write=True)
    flux = saved.with_suffix(".flux")
    p.inspect(flux, tape.read_bytes(), 256)
    # Request ОСТАН during the first frame of the second loop.
    stop = sum(map(len, frames())) + 20
    script = keys(player().splitlines()[:-1]) + encode(f"СЧЕТ ~{stop}")
    loaded = p.compare("journey-load", script, source=flux)
    p.check(loaded, tape.read_bytes())
    trace = loaded.with_suffix(".trace").read_text().splitlines()
    data = bytes(int(l.split()[2], 16) for l in trace if l.startswith("D "))
    verify_stream(data)
    check(data[-1] & 127 == 58, "missing prompt")
    bus = loaded.with_suffix(".bus").read_text().splitlines()
    return (int(bus[-1].split()[0]) - int(bus[0].split()[0])) / 1e9


def main():
    from . import realtime
    from .physical import terminal

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True, parents=True)
    work = json.loads(Path("build/workloads.json").read_text())["journey"]
    text = listing(SOURCE)
    check(text == player() and work["lines"] == text.splitlines(), "listing drift")
    check(
        work["ramKiB"] == realtime.ram == 4
        and work["contacts"] == keys(text.splitlines()).decode().split()[:-1],
        "keyboard drift",
    )
    check(
        len(strips()) == 24 and all(len(r) == 80 for r in strips()),
        "wrong panorama size",
    )
    tape = OUT / "journey.tap"
    (OUT / "record.txt").write_text("\n".join(writer()) + "\n")
    terminal(keys(writer()), TAPE_OUT=tape, RAM_KIB=4)
    check(tape.stat().st_size == 2048, "wrong tape size")
    lines = realtime.run(
        work["events"], work["durationMs"], contacts=work["contacts"], tape=tape
    )
    events = [tuple(map(int, l.split()[1:])) for l in lines if l.startswith("D ")]
    start, end = verify_stream(bytes(e[2] for e in events))
    times = [
        (t - events[start][0]) / 1e7
        for t, _, c, _, _ in events[start : end + 1]
        if c & 127 == 1
    ]
    duration = times[-1]
    check(len(times) == 289 and duration < 29, "playback regression")
    worst = max(b - a for a, b in zip(times, times[1:]))
    check(worst < 0.12, "stalled frame")
    stats = dict(
        ramKiB=4,
        tapeBytes=tape.stat().st_size,
        writes=end - start,
        frames=len(times) - 1,
        seconds=duration,
        fps=(len(times) - 1) / duration,
        worstMs=1000 * worst,
    )
    (OUT / "game.json").write_text(json.dumps(realtime.snapshot(lines)) + "\n")
    if args.verify:
        stats["loadSeconds"] = physical_check(tape)
    print(stats)
    report = "verified.json" if args.verify else "timing.json"
    (OUT / report).write_text(json.dumps(stats, indent=2) + "\n")
    if args.demo and sys.stdout.isatty():
        origin = time.monotonic()
        print("\033[2J", end="")
        for t, frame in zip(times[:-1], frames(), strict=True):
            time.sleep(max(0, origin + t - time.monotonic()))
            print(
                "\033[H" + "\n".join(screen_text(r) for r in frame[1:].split(b"\r\n")),
                flush=True,
            )


if __name__ == "__main__":
    main()
