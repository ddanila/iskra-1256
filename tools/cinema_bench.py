"""Reproducible compression measurements and playback for Orbit."""

import json
import subprocess
from collections import Counter
from .orbit import ROOT, START, SCENES, frames, generate
from .cinema import ALL, prepare, select, serialize, build, decode
from .video_codec import check
from .native_video import ROOT as NATIVE


def save(name, result):
    (ROOT / f"{name}.json").write_text(json.dumps(result, indent=2) + "\n")
    print(name, ROOT / f"{name}.json", flush=True)


def profile(w=64, fps=10):
    return list(frames(w, {64: 16, 48: 10, 32: 8}[w], fps)), [
        x * fps for x in START[:-1]
    ]


def measure(rows, w, h, fps, cuts, limit=0, scene=False):
    bodies, counts = select(rows, cuts, limit, scene)
    tape, _, size = serialize(bodies, w, h, fps)
    return dict(
        payload=size, tape=len(tape), counts=counts, limit=limit, perScene=scene
    )


def compare():
    f, cuts = profile()
    report = {}
    for key in ("runs", "packed", "sparse", "span", "invert", "hold", "all"):
        modes = ALL if key == "all" else {key}
        r = prepare(f, 64, 16, 10, cuts, enabled=modes)
        report[key] = measure(r, 64, 16, 10, cuts)
        if key != "all":
            r = prepare(f, 64, 16, 10, cuts, enabled=ALL - {key})
            report["without-" + key] = measure(r, 64, 16, 10, cuts)
    from .native_video import trace
    from .video_rom import assemble
    from .cinema_rom import player

    probes = []
    for w, h in ((64, 16), (48, 10), (32, 8)):
        blank = b" " * (w * h)
        for x in (0, w // 2, w - 1):
            edit = blank[:x] + b"v" + blank[x + 1 :]
            timing = {}
            for mode in ("sparse", "runs", "packed", "span"):
                records = prepare([blank, edit], w, h, 10, [], enabled={mode})
                data, _, _ = serialize(select(records)[0], w, h, 10)
                rom, _ = assemble(player(w, h, 16, data))
                before, after = trace(rom, data, 64, 2, w)
                check(after[-1] == edit)
                timing[mode] = after[0] - before[0]
            probes.append(dict(width=w, column=x, ticks=timing))
    report["oneEdit"] = probes
    save("compression", report)


def dictionaries():
    f, cuts = profile()
    rows = prepare(f, 64, 16, 10, cuts, dictionaries=True)
    table = [measure(rows, 64, 16, 10, cuts)]
    for limit in (16, 32, 64, 128):
        for scene in (False, True):
            b, _ = select(rows, cuts, limit, scene)
            check(list(decode(serialize(b, 64, 16, 10)[0])) == f)
            table.append(measure(rows, 64, 16, 10, cuts, limit, scene))
    save("dictionary", table)


def events(out, report):
    path = out / "display.txt"
    result = subprocess.check_output(
        [NATIVE / "run", "64", str(report["frames"]), str(report["width"])],
        input=(out / "player.rom").read_bytes() + (out / "movie.tap").read_bytes(),
        env={"ICV_EVENTS": str(path), "ASAN_OPTIONS": "detect_leaks=0"},
    )
    check(len(result.splitlines()) == report["frames"])
    return Counter(int(l.split()[1]) for l in path.read_text().splitlines())


def full():
    profiles = []
    selected = None
    for fps in (10, 8):
        for w, h in ((64, 16), (48, 10), (32, 8)):
            f, cuts = profile(w, fps)
            options = []
            for interval in (2, 5, 10):
                r = prepare(f, w, h, fps, cuts, interval, dictionaries=True)
                for limit in (0, 16, 32, 64, 128):
                    for scene in (False, True) if limit else (False,):
                        options.append(
                            dict(
                                interval=interval,
                                **measure(r, w, h, fps, cuts, limit, scene),
                            )
                        )
            choice = min(options, key=lambda o: o["payload"])
            entry = dict(width=w, fps=fps, options=options)
            profiles.append(entry)
            if choice["tape"] > 61440:
                entry["rejected"] = "capacity"
                continue
            out = ROOT / "orbit" if selected is None else None
            try:
                entry["run"] = build(
                    f,
                    w,
                    h,
                    fps,
                    cuts,
                    out,
                    interval=choice["interval"],
                    limit=choice["limit"],
                    scene=choice["perScene"],
                )
            except ValueError as exc:
                if str(exc) != "CPU misses deadline":
                    raise
                entry["rejected"] = str(exc)
                continue
            if selected is None:
                selected = entry["run"]
                transactions = events(out, selected)
                selected.update(
                    format="ICV3",
                    interval=choice["interval"],
                    displayBytes=sum(transactions.values()),
                    ramEnd=4096 + selected["tape"],
                    scenes=[
                        dict(
                            name=name,
                            second=t,
                            displayBytes=sum(
                                transactions[i]
                                for i in range(t * fps, START[j + 1] * fps)
                            ),
                        )
                        for j, (name, t) in enumerate(zip(SCENES, START))
                    ],
                )
                (out / "manifest.json").write_text(
                    json.dumps(selected, indent=2) + "\n"
                )
    save("matrix", dict(selected=selected, profiles=profiles))
    check(selected, "no film profile fits")


if __name__ == "__main__":
    import sys

    ROOT.mkdir(exist_ok=True, parents=True)
    {
        "source": generate,
        "compression": compare,
        "dictionary": dictionaries,
        "full": full,
    }[sys.argv[1]]()


def preview():
    import numpy as np
    from .native_convert import comparisons, synchronized, font

    out = ROOT / "orbit"
    info = json.loads((out / "manifest.json").read_text())
    movie = np.memmap(ROOT / "orbit.gray", np.uint8, "r", shape=(6570, 112, 320))
    indices = np.arange(info["frames"]) * 30 // info["fps"]
    film = list(decode((out / "movie.tap").read_bytes()))
    masks = font()
    metrics = []
    for i, f in zip(indices, film):
        a = movie[i].reshape(16, 7, 64, 5).transpose(0, 2, 1, 3) / 255
        b = masks[np.frombuffer(f, np.uint8).reshape(16, 64) - 32]
        metrics.append(float(np.mean((a - b) ** 2)))
    info.update(
        worst=int(np.argmax(metrics)),
        meanGlyphError=float(np.mean(metrics)),
        maxGlyphError=max(metrics),
    )
    save(
        "quality",
        dict(
            worstFrame=info["worst"],
            meanGlyphError=info["meanGlyphError"],
            maxGlyphError=max(metrics),
        ),
    )
    comparisons(movie, indices, 230 / 150, info, film, masks, out)
    synchronized(movie, indices, 230 / 150, info, film, masks, out)


def report():
    save(
        "report",
        {
            k: json.loads((ROOT / f"{k}.json").read_text())
            for k in (
                "matrix",
                "quality",
                "dictionary",
                "compression",
                "hybrid",
                "stream",
                "sound",
            )
        },
    )
