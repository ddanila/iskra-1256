"""Measure alternative file layouts with real П7 array writes and timed reads."""

from . import physical
from .video_journey import keys
from .video_codec import check
from .animation import load, compile_show


def measure(folder, layout):
    spec = load("eclipse")
    _, writer = compile_show(spec)
    rows = writer[1:-1]
    physical.OUT.mkdir(exist_ok=True, parents=True)
    if layout == "resident":
        groups = [rows]
    elif layout == "packs":
        groups = [rows[i : i + 8] for i in range(0, len(rows), 8)]
    else:
        # Keep the atlas and replace a single cue slot. Measure transport
        # only. The specialized production compiles these cues into code.
        groups = [rows]
        for shot in spec["shots"]:
            cue = "".join(
                f"{layer['y'] + 8:02}{layer['dx'] + 1}" for layer in shot["layers"]
            )
            cue += f"{shot.get('repeat', 1):02}{shot.get('hold', 0):02}"
            groups.append([f'"{cue.ljust(64)}"=>СА{len(rows):02}'])
    size = len(rows) + (layout == "cues")
    save = [f"СЕЛЕКТ(1,64,{size})"]
    read = save.copy()
    for group in groups:
        slot = group[0][-4:]
        save.extend(group + [f'ВЫВОДА("ИК",{slot},{len(group)})'])
        read.extend([f'ВВОДА("ИК",{slot},{len(group)})', f"ПЕЧАТЬ({slot},,)"])
    label = "animation-" + layout
    tap = folder / (label + ".tap")
    physical.terminal(keys(save), TAPE_OUT=tap)
    flux = physical.run(label + "-record", keys(save), write=True).with_suffix(".flux")
    physical.inspect(flux, tap.read_bytes(), 256)
    replay = physical.run(label + "-read", keys(read), source=flux)
    physical.check(replay, tap.read_bytes())
    # Each select/stop pair bounds one zone. Locate the file markers
    # to exclude time spent typing between successive immediate reads.
    bus = [l.split() for l in replay.with_suffix(".bus").read_text().splitlines()]
    starts = [i for i, b in enumerate(bus) if b[1] == "0" and b[2] == "08"]
    ends = [i for i, b in enumerate(bus) if b[1:3] == ["b", "08"]]
    image = tap.read_bytes()
    headers = [i for i in range(len(starts)) if image[256 * i] == 1]
    check(len(starts) == len(ends) == len(image) // 256 and len(headers) == len(groups))
    durations = [
        (int(bus[ends[b - 1]][0]) - int(bus[starts[a]][0])) / 1e9
        for a, b in zip(headers, headers[1:] + [len(ends)], strict=True)
    ]
    return dict(
        bytes=len(image), files=len(groups), loads=durations, seconds=sum(durations)
    )
