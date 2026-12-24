"""Combine size projections with separate guest measurements."""

import json
import sys
from .video_bbc import ROOT, padded
from .video_codec import check


def run(name):
    data = json.loads((ROOT / "bbc.json").read_text())
    rows = data["matrix"]
    for r in rows + data["variants"]:
        check(sum(r["sceneBytes"]) + 9 == r["bytes"])
        check(r["quality"]["worst"] <= 0.02)
        if "outer" in r:
            check(r["outer"]["raw"] == r["bytes"])
        r["minimumRomBytes"] = max(0, -r["headroom"])
        r["fitsRam"] = r["headroom"] >= 0
        r["fitsBanked"] = r["minimumRomBytes"] <= 4096
    if name == "video-silhouette-bench":
        for r in data["variants"]:
            print(r["variant"], r["fps"], r["tape"], r["quality"])
    elif name == "video-prediction-bench":
        for r in rows:
            print(r["width"], r["fps"], r["predictorSavings"])
    elif name == "video-compression-matrix":
        for r in rows:
            print(r["width"], r["fps"], padded(r["icv3"]), r["tape"], r["outer"])
    elif name == "report":
        summary = []
        for w in (64, 48, 32):
            profiles = [
                r
                for r in rows
                if r["width"] == w
                and not r["missedCuts"]
                and not r["quality"]["collapsedCuts"]
            ]
            for method in ("fitsRam", "fitsBanked"):
                best = max((r["fps"] for r in profiles if r[method]), default=None)
                summary.append(dict(width=w, storage=method, maxSampledFps=best))
                print(w, method, best)
        result = dict(
            storageOnly=summary,
            bbcEstimates=data,
            originalGuestRuns=json.loads((ROOT / "capacity.json").read_text()),
        )
        (ROOT / "report.json").write_text(json.dumps(result, indent=2) + "\n")
    else:
        raise ValueError(name)


if __name__ == "__main__":
    run(sys.argv[1])
