"""Illustrative X1 line loading and open-drain release at the adapter."""

import csv
from itertools import product
from pathlib import Path
import subprocess

OUT = Path("build/slot/electrical")


def trial(v, r, c, delay, overlap):
    # Call starts at 1 us. Four 24 MHz periods to drive, another to reply.
    # Withdraw at 1.8 us. Old driver is present only as a negative control.
    start = 1000 + 4 * 1000 / 24 + delay
    end = 1800 + delay
    title = f"{v}-{r}-{c}-{delay}-{overlap}"
    deck = f"""Single slot X1 line bounds. R in ohms, C in pF
V5 five 0 PWL(0 0 200n {v})
V33 logic 0 PWL(0 0 400n 0 600n 3.3)
* One host address line with assumed LVC receiver and stub.
Va host 0 PWL(0 0 920n 0 925n 3.4)
Rhost host address 80
Caddr address 0 {c + 6}p
* Pull-ups hold buffer inputs high before configuration.
Rinit logic config 10k
Cinit config 0 5p
* Delay proxies for the two buffered output paths, including translation.
Vd den 0 PWL(0 0 {start}n 0 {start + 1}n 3.3 {end}n 3.3 {end + 1}n 0)
Vr ren 0 PWL(0 0 {start + 41.667}n 0 {start + 42.667}n 3.3 {end}n 3.3 {end + 1}n 0)
.model od SW(Ron=18 Roff=1e10 Vt=1.5 Vh=0.1)
Sd data 0 den 0 od
Sr reply 0 ren 0 od
Rd five data {r}
Rr five reply {r}
Cd data 0 {c}p
Cr reply 0 {c}p
* Opposing source is an intentional fault, not the normal circuit.
Vold old 0 PWL(0 0 995n 0 1000n {3.3 if overlap else 0} 1350n {3.3 if overlap else 0} 1351n 0)
Vsense five rail 0
So rail data old 0 od
.control
set wr_singlescale
tran 0.5n 2.8u
wrdata slot.dat v(address) v(config) v(data) v(reply) i(Vsense)
quit
.endc
.end
"""
    path = OUT / (title + ".cir")
    path.write_text(deck)
    (OUT / "slot.dat").unlink(missing_ok=True)
    subprocess.run(
        ["ngspice", "-b", path.name], cwd=OUT, stdout=subprocess.DEVNULL, check=True
    )
    rows = [
        list(map(float, x.split())) for x in (OUT / "slot.dat").read_text().splitlines()
    ]
    assert rows[-1][0] > 2.79e-6

    def transition(t, index, high):
        return next(
            round(row[0] * 1e9 - t, 2)
            for row in rows
            if row[0] * 1e9 >= t and (row[index] >= 2 if high else row[index] <= 0.8)
        )

    setup = 80 - transition(920, 1, True)
    data = transition(1000, 3, False)
    ack = transition(1000, 4, False)
    peak = max(abs(row[5]) for row in rows) * 1000
    assert (peak > 20) == bool(overlap)
    return dict(
        case=title,
        overlap=overlap,
        input_lead_ns=round(setup, 2),
        config_high_ns=transition(0, 2, True),
        reply_ns=ack,
        data_lead_ns=round(ack - data, 2),
        release_ns=transition(1800, 4, True),
        opposing_mA=round(peak, 2),
    )


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    rows = [
        trial(*args)
        for args in product((4.75, 5.25), (470, 1000, 2200), (20, 150), (5, 20), (0, 1))
    ]
    with (OUT / "lines.csv").open("w") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    normal = [r for r in rows if not r["overlap"]]
    assert all(r["input_lead_ns"] > 0 and r["data_lead_ns"] > 0 for r in normal)
    print(
        "minimum data lead ns",
        min(r["data_lead_ns"] for r in normal),
        "latest reply release ns",
        max(r["release_ns"] for r in normal),
    )


if __name__ == "__main__":
    main()
