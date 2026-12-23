"""Reproduce the П7 workspace limit on an empty machine, using keyboard input only."""

import json
import os
import re
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from . import circuit_library, console, quorum

OUT = Path("build/ram64")
SIZES = (4, 8, 16, 32, 48, 64)
PHOTO = ("ЛИСТ", "1.0000001^(2^27)=>А01", "А01-12370106=>А02")
PROBE = "1+2*3=>А01"
ERROR = "OШИБKA 20"  # Latin lookalikes in the device-5 transcript
SOURCE = ("https://commons.wikimedia.org/wiki/File:Soviet_made_computer_"
          "ISKRA-1256%27s_display_with_internal_interpreter_in_progress.JPG")


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def session(kib, lines, **options):
    contacts = b"".join(map(console.encode, lines))
    env = {k: v for k, v in os.environ.items() if not k.startswith("ISKRA_")}
    env.update(ISKRA_RAM_KIB=str(kib), **options)
    p = subprocess.run(console.command(), input=contacts, env=env, capture_output=True,
                       check=True, timeout=30)
    wait = re.search(rb"keyboard wait [0-9a-f]+ after (\d+) instructions", p.stderr)
    require(wait, p.stderr[-250:])
    return dict(ramKiB=kib, lines=lines, contacts=contacts.decode().split(),
                retired=int(wait[1]), screen=console.display(p.stdout).splitlines())


def check(run, expected):
    # Compare complete answer lines. Echoes include assignments and are not answers.
    actual = [" ".join(s.split()) for s in run["screen"]
              if s.strip().startswith(("=", "OШИБKA"))]
    require(actual == expected, (run["ramKiB"], run["lines"], actual, expected))


def photo(kib, prefix=(), **options):
    run = session(kib, (*prefix, *PHOTO), **options)
    free = kib * 1024 - 1184
    require(any(s.endswith(f"ПAMЯTЬ={free}") for s in run["screen"]), run)
    # This is the current image's cold diagnostic, not a hardware expectation.
    cold_error = kib == 64 and prefix in ((), ("СБРОС",))
    check(run, [ERROR, "=-12370106"] if cold_error else ["= 674530.61", "=-11695575"])
    return run


def controls(kib, tmp):
    # Mark cases that must save an unfinished operation.
    for expr, answer, pending in [
        ("1+2", 3, False), ("1+2+3", 6, False), ("1*2+3", 5, False),
        ("(1+2)*3", 9, False), ("1+(2)", 3, False), ("9SQR", 3, False),
        ("1+(2+3)", 6, True), ("1+9SQR", 4, True), ("2^(2^2)", 16, True),
    ]:
        run = session(kib, (expr + "=>А01",))
        check(run, [ERROR if pending and kib == 64 else f"= {answer:#.8g}"])
        yield run
    for lines, expected in [
        (("2^27=>А00", "1.0000001^А00=>А01"), ["= 1.3421773E+08", "= 674530.61"]),
        (("1.0000001^134217728=>А01",), ["= 674530.47"]),
        (("1=>И01", "7=>АИ01", "А01=>А02"), ["= 1.0000000", "= 7.0000000", "= 7.0000000"]),
        (("1=>И01", "1+2*3=>АИ01"), ["= 1.0000000", ERROR if kib == 64 else "= 7.0000000"]),
        (("#" + PROBE, "ЛИСТ", "СЧЕТ", "А01=>А02"), ["= 7.0000000"]),
        (("1=>А01", "СЧЕТ", "А01=>А02"), ["= 1.0000000", "= 0.0000000"]),
    ]:
        run = session(kib, lines)
        check(run, expected)
        if "ЛИСТ" in lines:
            require(any(s.endswith(f"ПAMЯTЬ={kib * 1024 - 1184 - 6}") for s in run["screen"]), run)
        yield run
    strings = session(kib, ("СЕЛЕКТ(1,8,3)", '"ABC"=>СА02', "ПЕЧАТЬ(СА02,)"))
    check(strings, [])
    require("ABC" in (s.strip() for s in strings["screen"]), strings)
    yield strings
    tape = str(tmp / f"{kib}.tap")
    save = session(kib, ("#" + PROBE, "ВЫВОДП(,)"), ISKRA_TAPE_OUT=tape)
    check(save, [])
    yield save
    load = session(kib, ("ВВОДП(,)", "СЧЕТ", "А01=>А02"), ISKRA_TAPE_IN=tape)
    check(load, ["= 7.0000000"])
    yield load


# Keep the boot probes, direct window users and expression guards from ISKRA_JOURNEY.
# The editor at 21C0 refers to window_page as insert_page.
WINDOW = {0x27FA, 0x27FD, 0x1416, 0x141D, 0x14AE, 0x14B2, 0x14B6, 0x14EA,
          0x14ED, 0x21BD, 0x21C0, 0x0BAC, 0x0BB2, 0x114B, 0x1152, 0x13A9,
          0x13AF, 0x13B6, 0x13B9, 0x3E24, 0x3E2B}
WATCH = WINDOW | {0x0C, 0x0D, 0x0F, 0x18, 0x2E6, 0x2E8, 0x1429, 0x14EC, 0x14EF,
                  0x120F, 0x1210, 0x1211, 0x1215, 0x1216, 0x1217, 0x1219, 0x121E}


def state(bits):
    return dict(acc=bits & 255, w1=bits >> 8 & 1, w2=bits >> 9 & 1, page=bits >> 11)


def checkpoints(path, run, rom, valid):
    selected = []
    step = 0
    keys = []
    wanted = {str(pc).encode() for pc in WATCH}
    with path.open("rb") as stream:
        for line in stream:
            first, _, tail = line.partition(b" ")
            if first == b"K":
                keys.append(f"{int(tail):02x}")
                continue
            step += 1
            if first not in wanted:
                continue
            pc = int(first)
            dest, kind, before, after, _sp, _end, *ram = map(int, tail.split())
            require(kind in (0, 1) and len(ram) % 5 == 0, line)
            selected.append(dict(step=step, pc=f"{pc:04X}", next=f"{dest:04X}",
                                 op=rom[pc], retained=valid[pc] == 1, before=state(before),
                                 after=state(after), ram=[ram[i:i+5] for i in range(0, len(ram), 5)]))
    require(keys == run["contacts"] and step == run["retired"], (keys, step, run))
    return selected


def guard(events, kib, scanned, edited=False):
    """Check the data reaching the actual branch, including the no-borrow polarity."""
    def last(pc):
        return next(e for e in reversed(events) if e["pc"] == pc)

    # The second assignment in the photograph reloads A6 and B8. Inspect
    # their values at the first expression's guard, before that reload.
    start = next(i for i, e in enumerate(events) if e["pc"] == "1210")
    stop = next(i for i in range(start, len(events)) if events[i]["pc"] in ("1219", "121E"))
    events = events[:stop + 1]
    limit = (kib * 4) & 255
    probes = [e["ram"][-1] for e in events if e["pc"] == "000D"]
    require([(r[1], r[0], r[-1]) for r in probes] ==
            [(p << 8, 0 if p < kib * 4 else 2, 255 if p < kib * 4 else 0)
             for p in range(255, kib * 4 - 2, -16)], probes)
    page = (limit - int(scanned or edited)) & 255
    low = 0xFE if edited else 0xDF if scanned else 0
    writes = [("0018", 0x50, limit), ("02E8", 0x2A, limit),
              ("27FA", 0x46, 0), ("27FD", 0x47, limit)]
    if scanned:
        writes.extend([("1416", 0x46, low), ("141D", 0x47, page)])
    if edited:
        writes.extend([("21BD", 0x46, low), ("21C0", 0x47, page)])
    writes.extend([("14EC", 0x1E, page), ("14EF", 0x28, low)])
    for pc, addr, value in writes:
        row = last(pc)
        require(row["retained"] == (pc != "21C0") and row["ram"][-1][:3] == [1, addr, 255]
                and row["ram"][-1][-1] == value, row)
    if scanned:
        top = last("1429")["ram"][-1]
        require(top[0:2] == [1, kib * 1024 - 1] and top[-1] == 0x2C, top)
    compare = last("1210")
    require(all(e["retained"] for e in events[start:]), events[start:])
    require(compare["before"]["acc"] == 4 and compare["ram"][-1][1:] == [0x1E, 255, page, page],
            compare)
    for event in events[start:]:
        if event["pc"] in ("1210", "1216"):
            a, b = event["before"]["acc"], event["ram"][-1][-1]
            expected = ((a - b) & 255, int((a & 15) >= (b & 15)), int(a >= b))
            require(tuple(event["after"][k] for k in ("acc", "w1", "w2")) == expected, event)
    fail = page == 0
    require(last("1211")["next"] == ("1215" if fail else "1213"), events[-6:])
    if fail:
        require(last("1216")["before"]["acc"] == 0 and last("1216")["ram"][-1][-1] == 0xA6
                and last("1217")["next"] == "1219" and last("1219")["next"] == "13DD", events[-6:])
    else:
        require(last("121E")["ram"][-1][:2] == [1, 0x4A0], last("121E"))
    return f"{page:02X}{low:02X}"


def peer_cases(sessions, rom):
    """Project real SUB/BW2 pairs onto the existing memory and logic adapters."""
    for run in sessions:
        kib = run["ramKiB"]
        for e in run["trace"]:
            pc = int(e["pc"], 16)
            before, after = e["before"], e["after"]
            registers = [before[k] for k in ("acc", "w1", "w2")]
            result = {k: after[k] for k in ("acc", "w1", "w2")}
            op = e["op"]
            if pc in (0x1210, 0x1216):
                cell = e["ram"][-1]
                row = bytes([1, op, 0, pc & 255, *registers, before["page"],
                             0, 0, 0, cell[-1], kib])
                result.update(address_low=cell[1], address_high=0, present=1)
            elif pc in (0x1211, 0x1217, 0x0F):
                dest = rom[pc + 1]
                row = bytes([op, dest, pc >> 8, pc & 255, *registers, 0])
                result.update(taken=int(int(e["next"], 16) & 255 == dest))
            else:
                continue
            yield row, result

    # Synthetic ST [A0] / ADD [A0]. Only C and Rattle model remote presence
    # and contents. RTL participates in full 16-bit address selection.
    for kib in (48, 64):
        for addr in (0xBFFF, 0xC000, 0xFEFF, 0xFF00, 0xFFFF, 0):
            hi, lo = divmod(addr, 256)
            for op in (0xF8, 0xB8):
                row = bytes([1, op, 0, 0, 0x5A, 0, 0, hi, 0, 0, lo, 0xA5, kib])
                present = int(addr < kib * 1024)
                result = dict(address_high=hi, address_low=lo, present=present)
                if op == 0xB8:
                    result.update(acc=255 if present else 0x5A)
                elif present:
                    result.update(stored=0x5A)
                yield row, result
    # Carry from incrementing the top page does not widen the page register.
    yield bytes([1, 35, 1, 0, 255, 0, 0, 255, 0, 0, 0, 0, 64]), dict(acc=0, w2=1)
    yield bytes([1, 63, 0, 0, 0, 0, 1, 255, 0, 0, 0, 0, 64]), dict(page=0)


def peers(sessions, rom):
    model = quorum.restore()
    folder = OUT / "peers"
    quorum.build(folder)
    batches = {8: {}, 13: {}}
    for row, expected in peer_cases(sessions, rom):
        require(batches[len(row)].setdefault(row, expected) == expected, row)
    summary = []
    for batch in batches.values():
        outputs = quorum.execute(list(batch), model, folder)
        for (row, expected), obs in zip(batch.items(), outputs, strict=True):
            fields = dict(quorum.observations(row, *obs))
            for key, values in fields.items():
                require(quorum.verdict(values) in ("unanimous", "two_way"), (row, key, values))
            for key, value in expected.items():
                require(fields[key][0] == value, (row, key, value, fields[key]))
            summary.append(dict(input=row.hex(), observations=fields))
    return dict(model=quorum.digest(model), order=quorum.NAMES, cases=summary)


def investigate():
    OUT.mkdir(parents=True, exist_ok=True)
    _, image, mask = console.command()
    rom, valid = image.read_bytes(), mask.read_bytes()
    probes, cases, circuits = [], [], []
    with TemporaryDirectory(dir=OUT) as work:
        tmp = Path(work)
        path = tmp / "journey"

        def trace(run, scanned, edited=False):
            run["trace"] = checkpoints(path, run, rom, valid)
            run["window"] = guard(run["trace"], run["ramKiB"], scanned, edited)
            return run

        for kib in SIZES:
            cases.extend(controls(kib, tmp))
            for scanned in (False, True):
                prefix = ("СЧЕТ",) if scanned else ()
                photographed = photo(kib, prefix, ISKRA_JOURNEY=str(path))
                cases.append(trace(photographed, scanned))
                run = session(kib, (*prefix, PROBE), ISKRA_JOURNEY=str(path))
                check(run, [ERROR if kib == 64 and not scanned else "= 7.0000000"])
                probes.append(trace(run, scanned))
                if kib in (4, 8):
                    run["id"] = f"ram64-{kib}-" + ("scan" if scanned else "cold")
                    circuit = circuit_library.replay(run, False, run["retired"])
                    require(circuit["matched"], circuit)
                    circuits.append(circuit)
            print(f"{kib:2} KiB   cold {probes[-2]['window']}   СЧЕТ {probes[-1]['window']}")
        for prefix in (("СБРОС",), ("#1=>А00", "СБРОС")):
            run = photo(64, prefix, ISKRA_JOURNEY=str(path))
            cases.append(trace(run, False, edited=len(prefix) == 2))
    traced = probes + [r for r in cases if "trace" in r]
    report = dict(source=SOURCE, rom=quorum.digest(image), validity=quorum.digest(mask),
                  runs=cases, probes=probes, circuits=circuits, peers=peers(traced, rom))
    output = OUT / "report.json"
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2, default=bytes.hex) + "\n")
    print(f"PASS {len(cases) + len(probes)} sessions, {len(circuits)} circuit replays, "
          f"{len(report['peers']['cases'])} instruction cases. See {output}")


if __name__ == "__main__":
    investigate()
