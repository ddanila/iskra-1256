"""Stock 4 KiB П7, manual 681 §§5.9 and 5.12, device 32."""

import argparse
import base64
import re
import json
from .analog_signal import (
    OUT,
    PERIOD,
    voltage,
    pcm,
    encode_levels,
    modulation,
    recover,
    convert,
)
import os
from pathlib import Path
import subprocess
from .circuit import image
from .console import encode, display


CAL = Path("software/calibration.txt").read_text().splitlines()[:-1]
INIT = ["32=>И12", "11=>И14", "32=>И13", "F07"]
LOAD = ["ВВОДП(,)", "ЛИСТ", "СЧЕТ"]
DIRECT = ["СЕЛЕКТ(6,32,0)", *INIT, *LOAD]


def run(name, lines, limit=3000000, edge=False, tape=None, **options):
    keys = b"".join(map(encode, lines))
    env = {k: v for k, v in os.environ.items() if not k.startswith("ISKRA_")}
    env["ISKRA_LOADER_TRACE"] = "1"
    env.update({"ISKRA_" + k: str(v) for k, v in options.items()})
    args = ["0", "0", "0", "4", str(limit), "0", "0", "0"]
    if tape is not None:
        args.append(str(len(tape)))
    packet = image("p7") + (tape or b"") + keys

    def execute(cpu):
        return subprocess.run(
            ["build/circuit/library-" + cpu, *args],
            input=packet,
            env=env,
            capture_output=True,
            timeout=240,
            check=True,
        ).stdout

    data = execute("reference")
    if edge:
        if "TAPE_OUT" in options:
            target = Path(options["TAPE_OUT"])
            reference = target.read_bytes()
            target.unlink()
        if execute("edge") != data:
            raise ValueError(name + " circuit mismatch")
        if "TAPE_OUT" in options and target.read_bytes() != reference:
            raise ValueError("circuit flux mismatch")
    if name:
        (OUT / (name + ".trace")).write_bytes(data)
    rows = data.splitlines()
    screen = display(bytes(int(l.split()[2], 16) for l in rows if l.startswith(b"D ")))
    times = [tuple(map(int, l.split()[1:])) for l in rows if l.startswith(b"J ")]
    waits = [int(l.split()[1]) for l in rows if l.startswith(b"W ")]
    events = [
        tuple(map(int, l.split()[1:2] + l.split()[3:]))
        for l in rows
        if l.startswith(b"I ")
    ]
    ram = b"".join(
        bytes.fromhex(l.split()[3].decode()) for l in rows if l.startswith(b"M ")
    )
    return screen, events, times, waits, ram


RX = Path("software/analog-receiver.txt").read_text().splitlines()


def reads(events):
    return [r for r in events if r[1] == 32 and r[2] in (12, 14)]


def frame(data):
    assert len(data) == 124
    return bytes([85, len(data)]) + data + bytes([sum(data) % 256, 0])


def record(label, lines):
    from .physical import terminal

    tape = OUT / (label + ".tap")
    keys = b"".join(map(encode, lines + ["ВЫВОДП(,)"]))
    screen = display(terminal(keys, TAPE_OUT=tape))
    if "OШИБKA" in screen:
        raise ValueError(screen[-100:])
    return tape


def programs():
    for n in (0, 12, 48):
        yield (
            "calibration" if not n else f"extended-{n}",
            CAL[:1] + ["#А00+0=>А00"] * n + CAL[1:],
        )


def clock(lines, times, n):
    # Last key of the selected input line through the following keyboard wait.
    i = sum(len(encode(line).split()) for line in lines[:n])
    return (times[i][0] - times[i - 1][0]) / 1e7


def cassette(label, lines):
    tape = record(label, lines)
    flux = OUT / (label + ".flux")
    flux.unlink(missing_ok=True)
    rw = dict(TAPE_MODEL="physical", limit=18000000)
    saved = run(label + "-save", lines + ["ВЫВОДП(,)"], TAPE_OUT=flux, **rw)
    if "OШИБKA" in saved[0]:
        raise ValueError(saved[0][-80:])
    raw = tape.read_bytes()
    s, _e, t, w, _m = run(label + "-read", LOAD, TAPE_IN=flux, **rw)
    control = run(label + "-instant", LOAD, tape=raw)
    if s != control[0] or not s.endswith(" 5.0000000\n\r:"):
        raise ValueError((s[-100:], control[0][-100:]))
    return dict(
        name=label,
        bytes=len(raw),
        physical=clock(LOAD, t, 1),
        instant=clock(LOAD, control[2], 1),
        steps=w[len(encode(LOAD[0]).split())] - w[len(encode(LOAD[0]).split()) - 1],
        display=s,
    )


def data_tape(data, packed=False):
    raw = bytes(v for n in frame(data) for v in (0, n))
    if packed:
        raw = data.ljust(256, b"\0")
    path = OUT / ("packed.flux" if packed else "data.flux")
    with path.open("w") as f:
        print("P12/1 1800000000000", file=f)
        print(107157900, 3, file=f)
        ns = 112657900
        for b in raw:
            for i in range(10):
                print(ns, 3 if i == 9 else 1 if b & (1 << i) else 2, file=f)
                ns += 500000
    return path


def capture(name, lines, **opts):
    s, e, t, w, m = run(name, lines, limit=9000000, **opts)
    result = s.split(":CЧET")[-1]
    return (
        dict(
            ok="BLOCK OK" in result,
            screen=result[-110:],
            seconds=(t[-1][0] - t[-2][0]) / 1e7,
            steps=w[-1] - w[-2],
        ),
        e,
        m,
    )


def aligned(lines, count=128):
    # One timing calibration with a silent source. Playback never follows reads.
    _, e, _, _, _ = run(None, lines, limit=1100000, VOLTAGE=voltage("silence", [0]))
    rows = reads(e)
    if len(rows) < 2 * count or [x[2] for x in rows[: 2 * count]] != [12, 14] * count:
        raise ValueError("unexpected sample order")
    return rows[0][0] - PERIOD // 2 - 240


def probe(edge):
    tape = record("calibration", CAL)
    raw = tape.read_bytes()
    expected = run("logical", LOAD, tape=raw)[0].split(":BBOД П(,)")[-1]
    s, e, t, w, _m = run("control", DIRECT, edge=edge, ADC_CONTROL=tape)
    delivered = reads(e)
    if (
        not expected.endswith(" 5.0000000\n\r:")
        or not s.endswith(expected)
        or bytes(x[5] for x in delivered) != raw
    ):
        raise ValueError(s[-160:])
    if [x[2] for x in delivered] != [12, 14] * 256:
        raise ValueError("unexpected control protocol")
    # Keep the header and low bytes. Zero the other high bytes to stay in range.
    bad = [i for i in range(0, len(raw), 2) if raw[i] & 126]
    start = aligned(DIRECT)
    projected = bytes(n if i % 2 else int(i == 0) for i, n in enumerate(raw[:256]))
    levels = [
        (lo + 256 * (hi & 1)) * (-10 if hi & 128 else 10)
        for hi, lo in zip(projected[::2], projected[1::2])
    ]
    wave = voltage(
        "projected",
        [levels[i * 100 // PERIOD] for i in range((128 * PERIOD + 99) // 100)],
        start,
        100000,
    )
    _failed, events, *_ = run(
        "direct", DIRECT[:6], limit=250000, edge=edge, VOLTAGE=wave
    )
    got = bytes(x[5] for x in reads(events)[:256])
    if got != projected or not bad:
        raise ValueError((bad, got[:32]))
    # Control for the possibility that the parser ignores interspersed zeros.
    padded = raw[:2] + b"".join(bytes([0, n]) for n in raw[2 : raw.index(23) + 1])
    path = OUT / "padding.bin"
    path.write_bytes(padded.ljust(256, b"\0") + raw[256:])
    padded_screen = run("padding", DIRECT[:6], ADC_CONTROL=path)[0]
    if "OШИБKA 52" not in padded_screen:
        raise ValueError(padded_screen)
    return dict(
        control=expected,
        controlSteps=w[-1],
        controlLoadSeconds=clock(DIRECT, t, 6),
        incompatibleOffsets=bad,
        firstZone=raw[:25].hex(),
        projected=got[:25].hex(),
        directStop=(OUT / "direct.trace").read_text().splitlines()[-1][:80],
        paddingError=52,
        originTicks=start,
    )


def sample_values(events):
    r = reads(events)
    if len(r) != 256 or any(row[4] != 2 for row in r):
        raise ValueError("incomplete read")
    return [
        (-1 if a[5] & 128 else 1) * ((a[5] & 1) * 256 + b[5]) * 10
        for a, b in zip(r[::2], r[1::2])
    ]


def validate(row, m, data):
    if not row["ok"] or frame(data)[:-1][::-1] not in m:
        raise ValueError(row)


def transfer(data, edge):
    start = aligned(RX)
    levels = encode_levels(frame(data))
    path = pcm("clean", levels, start)
    row, e, m = capture("clean", RX, VOLTAGE=path, edge=edge)
    validate(row, m, data)
    if sample_values(e) != [n * 10 for n in frame(data)]:
        raise ValueError("ADC mismatch")
    r = reads(e)
    row.update(
        acquisition=(r[-1][0] - r[0][0]) / 1e7,
        startTicks=start,
        bytes=len(data),
        contacts=len(b"".join(map(encode, RX)).split()),
    )
    row["throughput"] = len(data) / row["seconds"]
    corrupt = bytearray(frame(data))
    corrupt[4] ^= 1
    negative, _, _ = capture(
        "corrupt", RX, VOLTAGE=pcm("corrupt", encode_levels(corrupt), start)
    )
    if "BAD BLOCK" not in negative["screen"]:
        raise ValueError(negative)
    return row


def stress(data, start, model="ideal"):
    # These are deterministic stress cases, not a population error estimate.
    variants = {
        "clean": {},
        "early": dict(phase=-500),
        "late": dict(phase=500),
        "late100us": dict(phase=1000),
        "slow": dict(drift=-0.001),
        "fast": dict(drift=0.001),
        "fast1pct": dict(drift=0.01),
        "gain": dict(gain=0.99),
        "noise": dict(noise=4),
        "ac20Hz": dict(ac=True),
    }
    result = {}
    for name, args in variants.items():
        path = pcm("trial-" + name, encode_levels(frame(data)), start, **args)
        row, e, m = capture(None, RX, VOLTAGE=path, ANALOG_MODEL=model)
        errors = sum(a != b * 10 for a, b in zip(sample_values(e)[:127], frame(data)))
        exact = frame(data)[:-1][::-1] in m
        result[name] = dict(errors=errors, accepted=row["ok"], exact=exact)
        if not errors and not (row["ok"] and exact):
            raise ValueError((name, row))
    return result


def audio_trials(start, model="ideal"):
    results = {}
    for mode in ("binary", "pam4", "fsk"):
        expected, levels = modulation(mode)
        results[mode] = {}
        for name, args in [
            ("clean", {}),
            ("ac20Hz", dict(ac=True)),
            ("offset", dict(phase=600, noise=10, drift=0.001)),
        ]:
            path = pcm(mode + "-" + name, levels, start, **args)
            _, events, _ = capture(None, RX, VOLTAGE=path, ANALOG_MODEL=model)
            symbols = recover(mode, sample_values(events))
            results[mode][name] = sum(a != b for a, b in zip(symbols, expected))
    return results


def compare_data(data):
    path = data_tape(data)
    lines = [RX[0], "#СЕЛЕКТ(12,8,0)", *RX[6:]]
    row, e, m = capture("checked-tape", lines, TAPE_IN=path, TAPE_MODEL="physical")
    validate(row, m, data)
    row.update(
        acquisition=(e[-1][0] - e[0][0]) / 1e7, throughput=len(data) / row["seconds"]
    )
    # Cassette can deliver contiguous bytes directly without the ADC unpack loop.
    path = data_tape(data, packed=True)
    lines = [RX[0], "#СЕЛЕКТ(12,8,0)", RX[6], "СЧЕТ"]
    short, _, m = capture("packed-tape", lines, TAPE_IN=path, TAPE_MODEL="physical")
    if data[::-1] not in m or "OШИБKA" in short["screen"]:
        raise ValueError(short)
    return row, dict(
        seconds=short["seconds"],
        steps=short["steps"],
        throughput=len(data) / short["seconds"],
    )


def bench(edge):
    direct = probe(edge)
    data = bytes((17 + i * 73) % 256 for i in range(124))
    row = transfer(data, edge)
    start = row["startTicks"]
    ideal = voltage(
        "ideal",
        [
            frame(data)[i * 100 // PERIOD] * 10
            for i in range((128 * PERIOD + 99) // 100)
        ],
        start,
        100000,
    )
    good, _, ram = capture("ideal", RX, VOLTAGE=ideal)
    validate(good, ram, data)
    tape, packed = compare_data(data)
    tests = stress(data, start)
    audio = audio_trials(start)
    programs_result = []
    for label, lines in programs():
        result = cassette(label, lines)
        raw = (OUT / (label + ".tap")).read_bytes()
        result.pop("display")
        result["firstImpossible"] = next(
            i for i in range(0, len(raw), 2) if raw[i] & 126
        )
        result["secondsWithTypedSetup"] = (
            result["physical"] + len(encode(LOAD[0]).split()) / 4
        )
        result["staged"] = stage(label)
        programs_result.append(result)
    return dict(
        control=direct,
        programs=programs_result,
        receiver=row,
        checkedTape=tape,
        packedTape=packed,
        stress=tests,
        offlineSymbolErrors=audio,
        circuit=edge,
        payload=data.hex(),
        bridges=[bridge_case(n, edge and n == 2) for n in (2, 10, 24)],
        classification="cassette-assisted bootstrap",
        speedup=tape["seconds"] / row["seconds"],
    )


def bridge_listing(n):
    if not 2 <= n <= 24:
        raise ValueError(n)
    # n rows of 12, two input strings per row, one output, header and scratch.
    source = Path("software/analog-bridge.txt").read_text()
    for before, after in [
        ("1,12,8", f"1,12,{3 * n + 2}"),
        ("СА00,5", f"СА00,{2 * n + 1}"),
        ("А01=2П", f"А01={n}П"),
        ("И04,1,3", f"И04,1,{2 * n - 1}"),
        ("INT+5", f"INT+{2 * n + 1}"),
        ("СА07", f"СА{3 * n + 1:02}"),
        ("СА05,2", f"СА{2 * n + 1:02},{n}"),
    ]:
        if before not in source:
            raise ValueError(before)
        source = source.replace(before, after)
    return source.splitlines()


def prepare(label, tape):
    raw = tape.read_bytes()
    if len(raw) not in (512, 768) or raw[:2] != b"\x01\x1f" or raw[-256] != 28:
        raise ValueError("expected an unnamed two- or three-zone program")
    # Extract the exact source characters written by the ROM. No host tokenizer.
    chunks = [raw[i : i + 256] for i in range(0, len(raw), 256)]
    text = b"".join(
        c[2 if i == 0 else 1 : c.index(23, 1)] for i, c in enumerate(chunks)
    )
    rows = text.split(b"\x1f")
    if rows[-1] == b"":
        rows.pop()
    n = len(rows)
    if any(len(row) != 12 for row in rows):
        raise ValueError(rows)
    payload = b"".join(rows)
    block = bytes([85, n, *divmod(sum(payload), 256), 0, 0]) + payload
    program = bridge_listing(n)
    (OUT / (label + "-receiver.txt")).write_text("\n".join(program) + "\n")
    start = aligned(program, len(block))
    return program, block, start


def bridge(label, lines, edge):
    from .physical import inspect

    tape = record(label, lines)
    raw = tape.read_bytes()
    n = len(lines)
    program, block, start = prepare(label, tape)
    payload = block[6:]
    if len(payload) != n * 12:
        raise ValueError("missing line")
    if n == 2:
        damaged = bytearray(block)
        damaged[6] ^= 1
        bad = pcm("damaged", encode_levels(damaged), start)
        screen, ev, *_ = run("rejected", program, edge=edge, VOLTAGE=bad, tape=b"")
        if "BAD BLOCK" not in screen.split(":CЧET")[-1] or any(x[1] == 136 for x in ev):
            raise ValueError("bad checksum accepted")
    signal = pcm(label, encode_levels(block), start)
    flux = OUT / (label + "-bridge.flux")
    flux.unlink(missing_ok=True)
    s, e, t, w, _m = run(
        label + "-bridge",
        program,
        limit=20000000,
        VOLTAGE=signal,
        TAPE_MODEL="physical",
        TAPE_OUT=flux,
        edge=edge,
    )
    adc = reads(e)
    got = bytes(x[5] for x in adc[1::2])
    if got != block or "OШИБKA" in s or "BAD BLOCK" in s.split(":CЧET")[-1]:
        raise ValueError((label, len(got), got[:16], s[-160:]))
    inspect(flux, raw, 256)
    result, _events, times, steps, _ = run(
        label + "-reload",
        LOAD,
        edge=edge,
        TAPE_MODEL="physical",
        TAPE_IN=flux,
        limit=18000000,
    )
    expected = run(None, LOAD, tape=raw, limit=18000000)[0]
    if result != expected or not result.endswith(" 5.0000000\n\r:"):
        raise ValueError(result[-150:])
    preparation = (t[-1][0] - t[-2][0]) / 1e7
    contacts = len(b"".join(map(encode, program)).split())
    load = clock(LOAD, times, 1)
    # Replay with a persistent transport, including guest rewind and clear.
    sequence = program + ["F04(2)", "СБРОС", *LOAD]
    same, io, st, _, _ = run(
        label + "-continuous",
        sequence,
        VOLTAGE=signal,
        TAPE_MODEL="physical",
        limit=20000000,
    )
    if "OШИБKA" in same or not same.endswith(" 5.0000000\n\r:") or reads(io) != adc:
        raise ValueError(same[-140:])
    last = sum(len(encode(x).split()) for x in sequence[:-2])
    elapsed = (st[last][0] - st[contacts - 1][0]) / 1e7
    free = run(None, program + ["ЛИСТ"] * 4, VOLTAGE=signal, tape=b"", limit=16000000)[
        0
    ]
    available = int(re.findall(r"ПAMЯTЬ=(\d+)", free)[-1])
    return dict(
        lines=n,
        payloadBytes=len(payload),
        startTicks=start,
        contacts=contacts,
        acquisition=(adc[-1][0] - adc[0][0]) / 1e7,
        prepareSeconds=preparation,
        loadSeconds=load,
        separateSessionsSeconds=preparation + load,
        totalSeconds=elapsed,
        freeAfterReceive=available,
        stringBytes=12 * (3 * n + 2),
        typedSecondsAt4ContactsPerSecond=st[last][0] / 1e7 + last / 4,
        cassetteTypedSecondsAt4ContactsPerSecond=times[len(encode(LOAD[0]).split())][0]
        / 1e7
        + len(encode(LOAD[0]).split()) / 4,
        receiverSteps=w[-1] - w[-2],
        loadSteps=steps[len(encode(LOAD[0]).split())]
        - steps[len(encode(LOAD[0]).split()) - 1],
        effectiveBps=len(payload) / elapsed,
        cassetteBps=len(payload) / load,
        run=result if n == 2 else result.split(":CЧET")[-1],
        circuit=edge,
    )


def staging_lines(raw):
    source = Path("software/analog-staging.txt").read_text()
    if len(raw) == 768:
        source = (
            source.replace("1,0,7", "1,0,10")
            .replace("СА00,4", "СА00,6")
            .replace("И04,1,3", "И04,1,5")
            .replace("INT+4", "INT+6")
            .replace("СА06", "СА09")
        )
    return source.splitlines()


def stage(label):
    raw = (OUT / (label + ".tap")).read_bytes()
    lines = staging_lines(raw)
    path = pcm(label + "-stage", encode_levels(raw), aligned(lines, len(raw)))
    s, e, t, w, m = run(label + "-stage", lines, VOLTAGE=path, limit=12000000)
    if (
        not s.endswith("STAGED\n\r:")
        or m[768 : 768 + len(raw)][::-1] != raw
        or bytes(x[5] for x in reads(e)[1::2]) != raw
    ):
        raise ValueError("image staging mismatch")
    if label == "calibration":
        run(
            "raw-output",
            lines + ["СЕЛЕКТ(13,136,0)", "ВЫВОДМ(,,,СА04,2)"],
            VOLTAGE=path,
            limit=12000000,
            tape=b"",
        )
        if "20e8 00 ROM_hole" not in (OUT / "raw-output.trace").read_text():
            raise ValueError("revisit raw output ROM evidence")
    return dict(
        seconds=(t[-1][0] - t[-2][0]) / 1e7,
        steps=w[-1] - w[-2],
        acquisition=(reads(e)[-1][0] - reads(e)[0][0]) / 1e7,
        installed=False,
    )


def bridge_case(n, edge):
    lines = ["#2+3+0+0=>А00"] + ["#А00+0+0=>А00"] * (n - 2) + CAL[1:]
    return bridge("rows-" + str(n), lines, edge)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "mode", choices=["probe", "test", "bench", "report", "wav", "encode", "export"]
    )
    parser.add_argument("--wav", type=Path)
    parser.add_argument("--tap", type=Path)
    parser.add_argument(
        "--start", type=int, default=0, help="playback start in nominal 100 ns ticks"
    )
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True, parents=True)
    if args.mode == "encode":
        if not args.tap:
            parser.error("--tap required")
        _, block, start = prepare("local", args.tap)
        print(pcm("local", encode_levels(block), start), "start ticks", start)
        return
    if args.mode == "export":
        from .physical import inspect

        report = json.loads((OUT / "report.json").read_text())
        first = report["bridges"][0]
        if not first["circuit"]:
            raise ValueError("missing circuit replay")
        tape = (OUT / "rows-2.tap").read_bytes()
        inspect(OUT / "rows-2-bridge.flux", tape, 256)
        revision = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True
        ).strip()
        info = dict(
            revision=revision,
            examples=report["bridges"],
            tape=base64.b64encode(tape).decode(),
        )
        (OUT / "example.json").write_text(
            json.dumps(info, indent=2, ensure_ascii=False) + "\n"
        )
        return
    if args.mode == "wav":
        if not args.wav:
            parser.error("--wav required")
        print(convert(args.wav, args.start))
        return
    if args.mode == "probe":
        result = probe(True)
    elif args.mode == "test":
        result = dict(
            probe=probe(True),
            data=transfer(bytes(range(124)), True),
            bridge=bridge_case(2, True),
        )
    else:
        result = bench(True)
    path = OUT / (args.mode + ".json")
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(path)


if __name__ == "__main__":
    main()
