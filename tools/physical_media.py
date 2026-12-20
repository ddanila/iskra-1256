"""Re-time observed peaks to the 005-33 connector without decoding bytes."""

from pathlib import Path

import numpy as np
from scipy.ndimage import uniform_filter1d

from .capture_signal import ALT, FIRST, SIDE, audio, track

OUT = Path("build/physical")
CELL = 500_000


def observations(group):
    # Independent transfers. Anchor their final peaks together and remove
    # slow phase wander. No assumed region length or separator positions.
    gaps = abs(np.diff(group))
    pitch = np.median(gaps / np.rint(gaps / 93))
    steps = np.rint(gaps / pitch).astype(int)
    index = -np.r_[np.cumsum(steps[::-1])[::-1], 0]
    residual = CELL * (-abs(group - group[-1]) / pitch - index)
    jitter = residual - uniform_filter1d(residual, 21)
    return zip(index, group, np.rint(jitter).astype(int))


def extract():
    OUT.mkdir(parents=True, exist_ok=True)
    for name in (FIRST, SIDE, ALT):
        samples = audio(name)
        for channel in range(2):
            groups = track(samples[:, channel], name != FIRST)
            np.savez(OUT / f"{name}-{channel}.npz", *groups)
        del samples


def regions(mode):
    names = [FIRST, ALT if mode == "alternate" else SIDE]
    groups = []
    for name in names:
        for ch in range(1 if mode == "left" else 2):
            with np.load(OUT / f"{name}-{ch}.npz") as src:
                groups.append(list(src.values()))
    previous = None
    for zone, tracks in enumerate(zip(*groups, strict=True)):
        gap = (
            round((tracks[0][0] - previous) * CELL / 93) if previous is not None else 0
        )
        previous = tracks[0][-1]
        rows = {}
        for i, g in enumerate(tracks):
            for slot, frame, jitter in observations(g):
                key = (int(slot), 1 if i < len(tracks) // 2 else 2)
                rows.setdefault(key, []).append((i % 2, frame, jitter))
        yield zone, gap, rows


def medium(groups, first, stop, path, repair=False):
    pos = 160_000_000
    with path.with_suffix(".csv").open("w") as log:
        print(
            "ns,track,region,source_region,slot_from_end,left,right,residual_ns",
            file=log,
        )
        output = {}
        for zone, gap, rows in groups[first:stop]:
            if zone != first:
                pos += gap
            anchor = pos - min(rows)[0] * CELL

            # Only the explicit reconstruction borrows the interval
            # covering bytes [62,86) from the repeated checklist.
            splice = repair and zone == 16
            keys = rows.keys() | groups[51][2].keys() if splice else rows
            for slot, mask in sorted(keys):
                donor = 51 if splice and -1939 <= slot < -1699 else zone
                hits = groups[donor][2].get((slot, mask))
                if not hits:
                    continue
                when = anchor + slot * CELL
                jitter = round(sum(h[2] for h in hits) / len(hits))
                when += max(-24000, min(24000, jitter))
                output[when] = output.get(when, 0) | mask
                frames = {c: f for c, f, _ in hits}
                print(
                    when,
                    mask,
                    zone,
                    donor,
                    slot,
                    frames.get(0, ""),
                    frames.get(1, ""),
                    jitter,
                    sep=",",
                    file=log,
                )
            pos = anchor
    with path.open("w") as f:
        print("P12/1", pos + 300_000_000, file=f)
        for when, mask in sorted(output.items()):
            print(when, mask, file=f)
