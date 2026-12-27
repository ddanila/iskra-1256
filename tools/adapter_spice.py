"""Sensitivity experiment for the reconstructed П7 v3, with no fitted devices."""

import csv
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET

from .wiring import connections

OUT = Path("build/adapter/spice")
# Vcc, R scale, C scale, bus pF, gate RC ns, switch centre V, hysteresis half-width V,
# D27 turn-off RC ns. Bundled corners are experiments, not guaranteed limits.
CORNERS = {
    "typ": (5, 1, 1, 50, 12, 1.3, 0.35, 18),
    "light": (5.25, 0.95, 0.8, 20, 7, 1.15, 0.25, 8),
    "heavy": (4.75, 1.05, 1.2, 150, 25, 1.5, 0.4, 45),
    "skew": (5, 1, 1, 20, 7, 1.3, 0.35, 75),
}


def netlist():
    root = ET.parse("build/p7.xml")
    nodes = connections(root)
    for group in [
        ("D12.4", "VD1.2"),
        ("VD1.1", "R4.2", "C38.2", "D13.13"),
        ("R3.1", "R3.2", "R4.1"),
        ("D12.6", "VD2.2", "D14.8"),
        ("VD2.1", "C39.2", "D14.9"),
        ("VD3.2", "D14.10", "R7.2", "D13.1"),
        ("VD3.1", "C40.2", "C41.2", "D13.5"),
        ("J2.2", "C41.1"),
        ("J3.2", "C40.1"),
        ("D13.7", "C38.1", "C39.1", "J2.1", "J3.1"),
        ("D13.14", "R7.1", "R3.3"),
    ]:
        assert (
            len({nodes[(p.split(".")[0], int(p.split(".")[1]))] for p in group}) == 1
        ), group
    values = {c.get("ref"): c.findtext("value") for c in root.findall(".//comp")}
    for d in ("VD1", "VD2", "VD3"):
        assert values[d] == "KD522"
    return {
        k: float(values[k][:-1]) * {"n": 1e-9, "k": 1e3}[values[k][-1]]
        for k in ("C38", "C39", "C40", "C41", "R3", "R4", "R7")
    }


def deck(parts, corner, jumpers, scale, cold, trim):
    v, r, c, bus, g, t, h, oe = CORNERS[corner]
    cap = (parts["C40"] * (jumpers & 1) + parts["C41"] * (jumpers >> 1)) * c * scale
    supply = f"PWL(0 0 100n {v})" if cold else str(v)
    # First two switches sense D13's hysteretic inputs. Model the
    # matched bank. Positive call below represents inverted X1:13.
    return f"""P7 control, v3 sensitivity only
Vcc vcc 0 {supply}
Vcall call 0 PWL(0 0 999n 0 1u {v} 1999n {v} 2u 0 2999n 0 3u {v} 3999n {v} 4u 0)
.model kd D(Is=3n N=1.8 Rs=3 Cjo=3p Tt=5n)
.model ttl SW(Ron=15 Roff=1e10 Vt={t} Vh=.04)
.model st SW(Ron=1 Roff=1e10 Vt={t} Vh={h})
* D12:4 then the two gates through D13:8 and D12:6
R12 call y 100
C12 y 0 {g * 10}p
D1 y c38 kd
R34 vcc c38 {(parts["R4"] + trim * parts["R3"]) * r}
C38 c38 0 {parts["C38"] * scale * c}
S38 s38 vcc c38 0 st
R38 s38 0 10k
Bsel a 0 V=min(V(y),V(s38))
Rsel a sel 100
Csel sel 0 {2 * g * 10}p
D2 sel c39 kd
C39 c39 0 {parts["C39"] * scale * c}
Rin39 vcc c39 100k
* D14:10 open collector
Bboth both 0 V=min(V(sel),V(c39))
S14 joined 0 both 0 ttl
R7 vcc joined {parts["R7"] * r}
Cpin joined 0 10p
D3 joined c40 kd
C40plus41 c40 0 {cap + 5e-12}
Rin40 vcc c40 100k
Bmin sense 0 V=min(V(joined),V(c40))
S13 inv 0 sense 0 st
R13 vcc inv 1k
C13 inv 0 2p
Bmd ideal 0 V=V(inv)
Rmd ideal md 1k
Cmd md 0 {g}p
* Separate D14 reply sink and D27 output enable
Br raw 0 V=V(md)
Rdelay raw en 1k
Cdelay en 0 {g}p
Sr reply 0 en 0 ttl
Rpull vcc reply {1000 * r}
Cbus reply 0 {bus}p
R27 raw oe 1k
C27 oe 0 {oe}p
* Held low bit and an opposing high driver starting 25 ns after isolation
S27 data 0 oe 0 ttl
Vnew adapter 0 PWL(0 0 4024n 0 4025n {v})
Snew data vcc adapter 0 ttl
Cdata data 0 {bus}p
Rdata vcc data 10k
.control
set wr_singlescale
tran 1n 8u
wrdata samples.dat v(call) v(c38) v(c39) v(c40) v(md) v(reply) v(oe) v(data) v(adapter)
quit
.endc
.end
"""


def plot(rows, path):
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="610" viewBox="0 0 1000 610">',
        '<rect width="100%" height="100%" fill="white"/><g font-family="sans-serif" font-size="14">',
        '<text x="20" y="24">П7 v3   /   '
        + path.stem
        + "   /   sensitivity model, 0–5.25 V per row</text>",
    ]
    for i in range(9):
        x = 140 + i * 104
        svg.append(
            f'<path d="M{x} 40V570" stroke="#ddd"/><text x="{x}" y="596">{i} µs</text>'
        )
    for i, label in enumerate(
        [
            "Call active",
            "D13:13",
            "D14:9",
            "D13:5",
            "MD",
            "Reply (low)",
            "D27 enable",
            "Shared bit",
            "Adapter on",
        ]
    ):
        y = 90 + 59 * i
        points = " ".join(
            f"{140 + row[0] * 104e6:.2f},{y - row[i + 1] * 9:.2f}" for row in rows[::2]
        )
        svg.append(
            f'<text x="20" y="{y - 15}">{label}</text><polyline fill="none" stroke="#006a75" stroke-width="1.7" points="{points}"/>'
        )
    path.write_text("".join(svg) + "</g></svg>")


def simulate(parts, corner, jumpers, scale, cold, trim):
    title = f"{corner}-J{jumpers}-{'nF' if scale == 1 else 'pF'}-{'cold' if cold else 'warm'}-{trim}"
    source = OUT / (title + ".cir")
    source.write_text(deck(parts, corner, jumpers, scale, cold, trim))
    (OUT / "samples.dat").unlink(missing_ok=True)
    subprocess.run(
        ["ngspice", "-b", source.name],
        cwd=OUT,
        check=True,
        stdout=subprocess.DEVNULL,
        timeout=30,
    )
    rows = [
        tuple(map(float, line.split()))
        for line in (OUT / "samples.dat").read_text().splitlines()
    ]
    assert rows[-1][0] >= 7.999e-6
    if corner == "typ" and jumpers == 2 and trim == 0.5:
        plot(rows, OUT / (title + ".svg"))
    threshold = CORNERS[corner][5]

    def first(start, end, condition):
        return next(
            (
                round(row[0] * 1e9 - start, 2)
                for row in rows
                if start <= row[0] * 1e9 < end and condition(row)
            ),
            None,
        )

    # Require idle, two new assertions, and intervening release.
    reads = [first(a, a + 1000, lambda row: row[6] < threshold) for a in (1000, 3000)]
    idle = all(
        row[6] > threshold and row[7] < threshold
        for row in rows
        if 900 < row[0] * 1e9 < 990 or 2900 < row[0] * 1e9 < 2990
    )
    off = first(4000, 8001, lambda row: row[7] < threshold - 0.04)
    release = first(4000, 8001, lambda row: row[6] > threshold)
    overlap = any(row[7] > threshold and row[9] > threshold for row in rows)
    usable = idle and None not in [*reads, off, release] and all(x > 0 for x in reads)
    return dict(
        case=title,
        valid_pair=int(usable),
        first_ns=reads[0],
        second_ns=reads[1],
        release_ns=release,
        disable_ns=off,
        overlap_25ns=int(overlap),
    )


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    parts = netlist()
    rows = [
        simulate(parts, k, j, s, cold, trim)
        for k in CORNERS
        for j in range(4)
        for s in (1, 0.001)
        for cold in (False, True)
        for trim in ((0, 0.5, 1) if k == "typ" and j == 2 else (0.5,))
    ]
    with (OUT / "corners.csv").open("w") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    good = [r for r in rows if r["valid_pair"]]
    assert good and any(r["overlap_25ns"] for r in good)
    print(len(good), "of", len(rows), "cases returned two distinct replies")
    print("Maximum observed disable ns", max(r["disable_ns"] for r in good))


if __name__ == "__main__":
    main()
