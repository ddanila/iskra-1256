"""015-11 numerical experiments. Scans 531/12–13 and 19."""

from math import sin, tau
import json
import subprocess

from .fidelity import ROOT, MODELS

# Table 4. Conversion interval (us), frequency (Hz), dynamic error (%).
DYNAMIC = [
    (9, 8842, 50),
    (15, 2652, 25),
    (18, 1105, 12.5),
    (21, 473.6, 6.25),
    (24, 207.2, 3.12),
    (27, 92.1, 1.56),
    (30, 41.4, 0.78),
    (33, 18.8, 0.39),
    (36, 8.6, 0.2),
]
# Table 5. Code and absolute limits (mV) in the narrow and wide ranges.
STATIC = [
    (1, 2.5, 15),
    (2, 2.5, 15),
    (4, 2.5, 15),
    (8, 2.5, 15),
    (16, 2.5, 15),
    (32, 2.5, 16),
    (64, 2.6, 16),
    (128, 2.6, 18),
    (256, 2.8, 20),
    (500, 3, 25),
]


def measure(model, wide, waves):
    lines = (" ".join(map(str, [MODELS.index(model), wide, *w])) for w in waves)
    result = subprocess.check_output(
        [ROOT / "sar", "measure"], input="\n".join(lines), text=True
    )
    for line in result.splitlines():
        row = list(map(int, line.split()))
        if len(row) != 48:
            raise ValueError(row)
        yield list(zip(row[::3], row[1::3], row[2::3]))


def signed(word):
    return (word & 511) * (-1 if word & 512 else 1)


def experiment(model, wide):
    q = 10 if wide else 1
    levels = range(-511 * q, 511 * q + 1)
    dc = [
        signed(row[-1][2]) for row in measure(model, wide, ([v] * 16 for v in levels))
    ]
    if len(dc) != len(levels) or sorted(dc) != dc:
        raise ValueError("non-monotone conversion")
    checks = []
    for code, *limits in STATIC:
        for sign in (-1, 1):
            target = sign * code
            first = levels[dc.index(target)]
            last = levels[len(dc) - 1 - dc[::-1].index(target)]
            error = max(abs(v - target * q) for v in (first, last))
            if error > limits[wide]:
                raise ValueError((model, target, error))
            checks.append(dict(code=target, first=first, last=last, limit=limits[wide]))
    results = []
    for interval, hz, pct in DYNAMIC:
        estimate = tau * hz * interval / 10000
        if abs(estimate - pct) > 0.02:
            raise ValueError((interval, estimate, pct))
        waves = [
            [
                round(500 * q * sin(tau * (offset / 128 + hz * 3e-6 * (p + 1))))
                for p in range(16)
            ]
            for offset in range(128)
        ]
        codes = [signed(row[-1][2]) for row in measure(model, wide, waves)]
        errors = [abs(code * q - w[-1]) for code, w in zip(codes, waves, strict=True)]
        results.append(
            dict(
                us=interval,
                hz=hz,
                tablePercent=pct,
                equationPercent=estimate,
                peakCompletionErrorMv=max(errors),
            )
        )
    return dict(transitions=checks, sine=results)


def main():
    report = {}
    example = {}
    for model in MODELS:
        report[model] = [experiment(model, w) for w in (0, 1)]
        example[model] = {}
        for name, wave in dict(
            step=[-3000] * 6 + [150] * 10,
            ramp=[i * 245 for i in range(16)],
            threshold=[2555] * 16,
        ).items():
            trace = next(measure(model, 1, [wave]))
            example[model][name] = [
                dict(mv=v, trial=t, partial=c, sample=s)
                for v, (t, c, s) in zip(wave, trace, strict=True)
            ]
    (ROOT / "converter.json").write_text(
        json.dumps(dict(example=example, profiles=report), indent=2) + "\n"
    )


if __name__ == "__main__":
    main()
