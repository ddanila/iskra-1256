"""Small stock loops isolating output costs. All timings come from home writes."""

from pathlib import Path
import json
from statistics import median, mean
from math import ceil
from . import realtime
from .distribution import terminal, memory
from .video_journey import keys
from .video_codec import check
from .animation_media import measure


def stats(dt):
    return dict(
        meanMs=mean(dt),
        medianMs=median(dt),
        p95Ms=sorted(dt)[ceil(0.95 * len(dt)) - 1],
        worstMs=max(dt),
        fps=1000 / mean(dt),
    )


def trial(w, h, mode):
    # Eight distinct offsets including both directions. All strips share
    # a uniform allocation, so pressure can be expressed in whole slots.
    width = w + 8
    art = (" .+Ж" if mode == "gray" else "   Ж") * 20
    rows = list(range(h))
    n = w
    x = 0
    if mode == "dirty":
        rows = [h // 2, h // 2 + 1]
    if mode == "rect":
        rows = [h // 2, h // 2 + 1]
        x = w // 2 - 4
        n = 8
    if mode == "sprite":
        rows = [h // 2]
        n = 16
        art = "        ЖЖЖЖ" + " " * 68
    setup = [
        "СЕЛЕКТ(0,0,0)",
        "СЕЛЕКТ(3,5,255)",
        f"СЕЛЕКТ(1,{width},2)",
        f'"{art[:width]}"=>СА00',
        f'"{art[1 : width + 1]}"=>СА01',
        f"ПЕЧАТЬ(HEX({'0E' if w == 32 else '0F'}03),,)",
        "М00",
        "1=>И00",
        "ЦИКЛ(И00,1,8)",
    ]
    if mode == "parallax":
        setup += ["9-И00=>И01"]
    if mode == "pose":
        setup += ["0=>И02", "И00<5ПЕРЕХ М01", "1=>И02", "М01"]
    if mode == "indexed":
        setup += ["0=>И02"]
    indexed = mode in ("indexed", "pose")
    commands = []
    expected = [bytearray() for _ in range(8)]
    block = 1 if mode == "single" else (3 if w == 64 else 4)
    for k in range(0, len(rows), block):
        args = []
        for i in range(k, min(k + block, len(rows))):
            prefix = (b"\x01" + b"\n" * rows[0] if not i else b"\r\n") + b"\t" * x
            reverse = mode == "parallax" and i % 2
            args.extend(
                [
                    f"HEX({prefix.hex().upper()})",
                    f"STR(СА{'И02' if indexed else '00'},И0{int(reverse)},{n})",
                ]
            )
            for t, frame in enumerate(expected):
                offset = (7 - t if reverse else t) + int(mode == "pose" and t >= 4)
                frame.extend(
                    prefix + art[offset : offset + n].replace("Ж", "v").encode()
                )
        commands.append("ПЕЧАТЬ(" + ",".join(args) + ",,)")
    if mode == "procedure":
        body = ["ПЕРЕХ П1", "ЦИКЛ*", "ПЕРЕХ М00", "П1"] + commands
    else:
        body = commands + ["ЦИКЛ*", "ПЕРЕХ М00"]
    lines = ["#" + s for s in setup + body]

    def run(count):
        source = lines.copy()
        source[2] = f"#СЕЛЕКТ(1,{width},{count})"
        result = realtime.run(
            [(1, 81)],
            int(1500 + len(body) * 240 + w * h * 4),
            contacts=keys(source + ["СЧЕТ"]).decode().split()[:-1],
            profile=True,
        )
        ev = [tuple(map(int, l.split()[1:])) for l in result if l.startswith("D ")]
        data = bytes(e[2] & 127 for e in ev)
        if b"\1" not in data:
            check(b"20" in data or b"23" in data, (w, mode, count, data[:50]))
            return None
        a = data.index(b"\1")
        check(
            data.startswith(b"".join(expected) + b"\1", a), (w, mode, count, data[:90])
        )
        return ev[a :: len(expected[0])][:9]

    ev = run(2)
    check(bool(ev), (w, mode))
    # Report a measured lower bound without exercising unknown
    # firmware paths at the memory exhaustion boundary.
    lo = 2
    for extra in (1, 2, 4, 8, 16):
        if not run(2 + extra):
            break
        lo = 2 + extra
    delta = [(b[0] - a[0]) / 10000 for a, b in zip(ev, ev[1:])]
    return dict(
        **stats(delta),
        instructions=(ev[-1][1] - ev[0][1]) / 8,
        writes=len(expected[0]),
        statements=len(commands),
        programBytes=2912 - memory(terminal(lines + ["ЛИСТ"])),
        scratchSlots=lo - 2,
        slotBytes=width,
    )


def main():
    out = Path("build/animation")
    out.mkdir(exist_ok=True, parents=True)
    data = {}
    for w, h in [(32, 8), (48, 10), (64, 16)]:
        for mode in (
            "full",
            "single",
            "dirty",
            "rect",
            "sprite",
            "parallax",
            "indexed",
            "procedure",
            "pose",
            "gray",
        ):
            result = trial(w, h, mode)
            data[f"{w}/{mode}"] = result
            print(w, mode, round(result["fps"], 2), flush=True)
    (out / "bench.json").write_text(json.dumps(data, indent=2) + "\n")
    results = {name: measure(out, name) for name in ("resident", "packs", "cues")}
    (out / "media.json").write_text(json.dumps(results, indent=2) + "\n")
    print(results)


if __name__ == "__main__":
    main()
