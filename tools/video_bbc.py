"""Read-only statistical probe of the pinned BBC release. No media export."""

from collections import Counter
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import zipfile
import numpy as np
from PIL import Image

from . import icv4
from .video_outer import Outer
from .cinema import record as legacy, ALL
from .video_codec import check
from .video_v2 import row_runs

REV = "f0d6890e3ca7b6dac1008b3cce99f2ceda1c6118"
SHA = "7b4489bd957e438efba06e07c39178d8a0c43c218750694909162880d6627ec9"
ARCHIVE = "badappl_deltas_as_released.zip"
ROOT = Path("build/feasibility")
RATES = (5, 6, 7, 8, 9, 10, 11, 12, 15)


def archive():
    if os.getenv("BBC_ZIP"):
        raw = Path(os.environ["BBC_ZIP"]).read_bytes()
    else:
        cmd = [
            "git",
            "-C",
            os.getenv("BBC_REPO", "../bad-apple"),
            "show",
            REV + ":" + ARCHIVE,
        ]
        r = subprocess.run(
            cmd,
            capture_output=True,
            check=False,
            env=dict(os.environ, GIT_NO_LAZY_FETCH="1"),
        )
        check(r.returncode == 0, "provide the local pinned archive via BBC_ZIP")
        raw = r.stdout
    check(hashlib.sha256(raw).hexdigest() == SHA, "unexpected BBC release")
    return zipfile.ZipFile(io.BytesIO(raw))


def inspect(z):
    # Compare each 2x3 PNG patch with the six non-control bits in Mode 7.
    codes = np.array([[1, 2], [4, 8], [16, 64]])
    mismatches = bad_delta = 0
    prev = None
    cuts = []
    last = None
    counts = {}
    alignment = []
    for folder, suffix, n in [
        ("frames", "png", 5040),
        ("bin", "bin", 4962),
        ("delta", "delta.bin", 4962),
    ]:
        path = f"badappl/{folder}/"
        check(
            {p for p in z.namelist() if p.startswith(path) and not p.endswith("/")}
            == {f"{path}badappl-{i}.{suffix}" for i in range(1, n + 1)},
            "incomplete archive",
        )
        counts[folder] = n
    for i in range(1, 5041):
        with Image.open(io.BytesIO(z.read(f"badappl/frames/badappl-{i}.png"))) as pic:
            check(pic.size == (76, 66))
            gray = np.asarray(pic.convert("L"), dtype=np.int16)
        if last is not None and np.abs(gray - last).mean() > 255 * 0.35:
            cuts.append(i - 1)
        last = gray
        if i <= 4962:
            raw = np.frombuffer(
                z.read(f"badappl/bin/badappl-{i}.bin"), np.uint8
            ).reshape(22, 40)
            delta = np.frombuffer(
                z.read(f"badappl/delta/badappl-{i}.delta.bin"), np.uint8
            ).reshape(22, 40)
            pix = (gray >= 127).reshape(22, 3, 38, 2).transpose(0, 2, 1, 3)
            mismatches += int(np.any((pix * codes).sum((2, 3)) + 32 != raw[:, 2:]))
            if prev is not None:
                bad_delta += int(np.any(np.where(prev == raw, 0, raw) != delta))
            if i % 220 == 50:
                # Match a sparse sample by Hamming distance, allowing for rate drift.
                binary = (raw[:, 2:, None, None] & codes) > 0
                target = binary.transpose(0, 2, 1, 3).reshape(66, 76)

                def distance(offset, target=target, i=i):
                    with Image.open(
                        io.BytesIO(z.read(f"badappl/frames/badappl-{i + offset}.png"))
                    ) as p:
                        return int(
                            np.count_nonzero(
                                (np.asarray(p.convert("L")) >= 127) != target
                            )
                        )

                errors = [distance(k) for k in range(79)]
                alignment.append(
                    dict(
                        index=i,
                        bestOffset=int(np.argmin(errors)),
                        sameIndex=errors[0],
                        best=min(errors),
                    )
                )
            prev = raw
        yield gray
    counts.update(
        alignment=alignment,
        pngMode7Mismatches=mismatches,
        deltaMismatchesAfterFirst=bad_delta,
        cutCandidates=cuts,
        seconds=5040 / 25,
        mode7Seconds=4962 / 25,
    )
    yield counts


def padded(size):
    return (size + 255) // 256 * 256


def timeline(pixels, fps, cuts, vary=False):
    n = round(len(pixels) * fps / 25)
    order = np.arange(n) * 25 // fps
    if vary:
        # Keep one sample per time slot, concentrating changes near motion peaks.
        movement = np.abs(np.diff(pixels.astype(np.int16), axis=0)).mean((1, 2))
        for i in range(1, n):
            a = order[i]
            b = min(len(pixels), a + 2, (i + 1) * 25 // fps)
            if b > a + 1 and movement[a] > movement[a - 1] * 1.5:
                order[i] += 1
    shots = np.searchsorted(cuts, order, side="right")
    return order, shots


def quality(pixels, order, shots, fps, threshold, margin, simplify):
    previous = None
    stats = Counter()
    mismatch = edge_error = changed = total = peak = 0
    reference = 108
    for i, idx in enumerate(order):
        source = pixels[idx]
        exact = source >= reference
        cut = i == 0 or shots[i] != shots[i - 1]
        proposed = source >= threshold
        if not cut:
            proposed = np.where(
                abs(source.astype(np.int16) - threshold) < margin, previous, proposed
            )
            if simplify:
                isolated = (exact[:, 1:-1] != exact[:, :-2]) & (
                    exact[:, 1:-1] != exact[:, 2:]
                )
                proposed[:, 1:-1] = np.where(
                    isolated, previous[:, 1:-1], proposed[:, 1:-1]
                )
        errors = int((proposed != exact).sum())
        if cut or errors > source.size * 0.02:
            proposed = exact
        if previous is not None:
            changed += int((proposed != previous).sum())
            if cut and np.array_equal(previous, proposed):
                stats["collapsedCuts"] += 1
        errors = int((proposed != exact).sum())
        stats["timeline"] += int(
            (proposed != (pixels[i * 25 // fps] >= reference)).sum()
        )
        mismatch += errors
        peak = max(peak, errors)
        edge_error += sum(
            int((np.diff(exact, axis=d) != np.diff(proposed, axis=d)).sum())
            for d in (0, 1)
        )
        previous = proposed
        total += source.size
        yield np.where(proposed, 118, 32).astype(np.uint8).tobytes()
    h, w = pixels.shape[1:]
    yield dict(
        different=mismatch / total,
        timelineDifference=stats["timeline"] / total,
        worst=peak / (w * h),
        edgeError=edge_error / (len(order) * (2 * w * h - w - h)),
        churn=changed / total,
        collapsedCuts=stats["collapsedCuts"],
    )


def measure(pixels, fps, cuts, variant="exact"):
    h, w = pixels.shape[1:]
    order, shots = timeline(pixels, fps, cuts, variant == "motion")
    spec = {
        "exact": (108, 0, False),
        "motion": (108, 0, False),
        "hysteresis": (108, 16, False),
        "isolated": (108, 6, True),
        "threshold": (128, 0, False),
    }[variant]
    samples = quality(pixels, order, shots, fps, *spec)
    counts = Counter()
    baseline = Counter()
    active = Counter()
    transitions = Counter()
    changes = Counter()
    savings = Counter()
    old = last = None
    totals = []
    chunk = Counter()
    scenes = Counter()
    cache = []
    outer = Outer()
    icv3 = 9
    for i in range(len(order)):
        f = next(samples)
        if i % (10 * fps) == 0:
            old = None
        body = icv4.record(old, f, w, counts)
        size = 2 + len(body)
        totals.append(size)
        scenes[int(shots[i])] += size
        chunk[i // (fps * 10)] += size
        if variant == "exact":
            outer.push(body)
            icv3 += 2 + len(legacy(old, f, w, h, ALL, baseline))
            if last:
                changes[sum(a != b for a, b in zip(last, f))] += 1
            if body[0] == 2:
                nr = 0
                invcost = 0
                for j in range(0, len(f), w):
                    b = f[j : j + w]
                    a = old[j : j + w] if old else None
                    if old:
                        inv = bytes(x ^ 86 for x in a)
                        if b != inv:
                            invcost += min(
                                len(x) for _, x in icv4.options(b, inv, None, None)
                            )
                    if a == b:
                        continue
                    nr += 1
                    transitions[len(row_runs(b)) - 1] += 1
                    opts = {
                        m: len(d)
                        for m, d in icv4.options(
                            b, a, f[j - w : j], old[j + w : j + 2 * w] if old else None
                        )
                    }
                    base = min(n for m, n in opts.items() if m not in icv4.PREDICTORS)
                    best = min(opts.values())
                    for m in icv4.PREDICTORS:
                        savings[m] += base - min(base, opts.get(m, base))
                    savings["combined"] += base - best
                    if b in cache:
                        savings["rowCacheGross"] += max(0, best - 2)
                        cache.remove(b)
                    cache.insert(0, b)
                    del cache[32:]
                active[nr] += 1
                if old:
                    savings["inverseResidual"] += max(0, size - 5 - invcost)
        old = last = f
    size = 9 + sum(totals)
    q = next(samples)
    report = dict(
        width=w,
        height=h,
        fps=fps,
        variant=variant,
        frames=len(order),
        secondsError=len(order) / fps - 201.6,
        bytes=size,
        tape=padded(size),
        headroom=61440 - padded(size),
        sceneBytes=list(scenes.values()),
        peakFrame=max(totals),
        p95Frame=int(np.percentile(totals, 95)),
        missedCuts=len(cuts) + 1 - len(set(shots)),
        quality=q,
        modes=counts,
    )
    if variant == "exact":
        report.update(
            outer=outer.finish(9 + 2 * len(order)),
            icv3=icv3,
            changedCells=changes,
            changedRows=active,
            transitions=transitions,
            predictorSavings=savings,
            tenSecondBytes=list(chunk.values()),
        )
    return report


def run():
    ROOT.mkdir(exist_ok=True, parents=True)
    pixels = {w: np.empty((5040, h, w), np.uint8) for w, h in icv4.SHAPES}
    with archive() as z:
        source = inspect(z)
        for i in range(5040):
            pic = Image.fromarray(next(source).astype(np.uint8))
            for w, h in icv4.SHAPES:
                pixels[w][i] = pic.resize((w, h), Image.Resampling.BOX)
        info = next(source)
    print(info, flush=True)
    results = []
    for w in (64, 48, 32):
        for fps in RATES:
            r = measure(pixels[w], fps, info["cutCandidates"])
            results.append(r)
            print(w, fps, r["icv3"], r["bytes"], r["tape"], flush=True)
    variants = [
        measure(pixels[64], fps, info["cutCandidates"], v)
        for v in ("motion", "hysteresis", "isolated", "threshold")
        for fps in (8, 10)
    ]
    report = dict(
        revision=REV, sha256=SHA, archive=info, matrix=results, variants=variants
    )
    (ROOT / "bbc.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    run()
