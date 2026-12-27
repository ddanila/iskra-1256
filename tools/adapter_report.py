"""Combine independently measured gate timings with an ideal data-valid bound."""

import csv
from .adapter_live import OUT, run


def main():
    with (OUT / "spice/corners.csv").open() as f:
        rows = list(csv.DictReader(f))
    valid = [r for r in rows if int(r["valid_pair"])]
    # Only use warm v3 populated as drawn for the bridge to the live CPU.
    profiles = {
        r["case"].split("-")[0]: r
        for r in valid
        if r["case"].endswith("-J2-nF-warm-0.5")
    }
    results = []
    for name, shadow in (("typ", True), ("heavy", False)):
        r = profiles[name]
        reply = round(float(r["second_ns"]) * 1000)
        release = round(float(r["release_ns"]) * 1000)
        # Reuse the control delays as hypothetical adapter delays. This
        # experiment says nothing about the access time of a real PROM.
        results.append(run(shadow, "sum", (reply, release, reply - 5000), "-" + name))
        results.append(run(shadow, "early", (reply, release, 550000), "-" + name))
    off = max(float(r["disable_ns"]) for r in valid)
    lag = max(float(r["disable_ns"]) - float(r["release_ns"]) for r in valid)
    report = f"""# One-page adapter simulation

The direct П1 tap is supported in the digital model. A byte-only X23
snooper fails for the tested masked writes. An active page requires
exclusive selection at $2000. Call-only П7 isolation remains conditional.

## Capture and execution

```text
{(OUT / "capture.log").read_text().strip()}
{(OUT / "live.log").read_text().strip()}
```

## Control delays

Of {len(rows)} [cases](spice/corners.csv), {len(valid)} produced separate replies.
Among those, the latest observed D27 disable was {off:.2f} ns after call
withdrawal and the largest lag behind reply was {lag:.2f} ns.
{sum(int(r["overlap_25ns"]) for r in valid)} showed simultaneous enables
with a 25 ns handover. The remaining {len(rows) - len(valid)} cases without a valid pair
are excluded from the timing bounds. No hardware guard interval follows.

| Warm J2, nF | Second reply (ns) | Release (ns) | D27 off (ns) |
|---|---:|---:|---:|
"""
    for key, r in profiles.items():
        report += (
            f"| {key} | {r['second_ns']} | {r['release_ns']} | {r['disable_ns']} |\n"
        )
    report += "\nFor the typical and heavy profiles the live CPU sees data 5 ns before reply in the sum test and at 550 ns in the negative control.\n\n"
    report += "```text\n" + "\n".join(results) + "\n```\n"
    for path in sorted((OUT / "spice").glob("typ-*.svg")):
        report += f"\n![{path.stem}](spice/{path.name})\n"
    (OUT / "report.md").write_text(report)
    print(report)


if __name__ == "__main__":
    main()
