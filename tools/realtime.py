"""Reproduce the 4 KiB motion probe on both CPU models."""

import json
from pathlib import Path
import subprocess

root = Path("build/functional")
rom = (root / "p7.bin").read_bytes() + (root / "valid.bin").read_bytes()
probe = json.loads(Path("build/workloads.json").read_text())["motion"]
keys = probe["contacts"]
ram = probe["ramKiB"]


def run(events, end, step=50000, *, contacts=keys, profile=False, tape=None, kib=ram, image=rom):
    args = [kib, len(contacts), step, end, len(events), *contacts]
    for ms, code in events:
        args.extend([ms, code])
    data = image + " ".join(map(str, args)).encode()
    cmd = [root / "realtime"]
    if tape is not None:
        cmd.extend(["--tape", tape])
    elif profile:
        cmd.append("--profile")
    return subprocess.check_output(cmd, input=data).decode().splitlines()


def circuit(lines, contacts=keys, prefix=root / "motion", kib=ram, image=rom):
    stop = int(lines[-2].split()[2])
    schedule = [*contacts, "continuous"]
    for row in lines:
        if row.startswith("K "):
            _, _, retired, code, accepted = row.split()
            assert accepted == "1"
            schedule.extend([retired, f"{int(code):02x}"])
    raw = image + " ".join(schedule).encode()
    args = ["0", "0", "0", str(kib), str(stop), "0", "0", "0"]
    outputs = []
    for model in ["reference", "edge"]:
        data = subprocess.check_output(
            [f"build/circuit/library-{model}", *args], input=raw
        )
        prefix.with_name(f"{prefix.name}-{model}.log").write_bytes(data)
        assert data.endswith(f"S {stop} budget\n".encode())
        outputs.append(data)
    assert outputs[0] == outputs[1], f"compare {prefix}-*.log"


def check(events, end):
    lines = run(events, end)
    assert lines == run(events, end, 7311), "host slice affected execution"
    frame = bytes.fromhex(lines[-1])
    assert frame[0] == ord("I") and frame[520:522] == b"++"
    output = [list(map(int, row.split()[1:])) for row in lines if row.startswith("D ")]
    blocks = [(t, x, y) for t, _, value, x, y in output if value == 88 and x % 2 == 0]
    _, ticks, steps, writes, *_ = lines[-2].split()
    assert int(writes) == len(output) and int(ticks) >= end * 10000
    print(f"{ticks} ticks, {steps} total instructions, {writes} live CRT bytes")
    if not events:
        assert [y for _, _, y in blocks[:8]] == [1, 2, 3, 4, 5, 6, 7, 0]
        assert all(x == 10 and y < 8 for _, x, y in blocks)
        return
    assert {y for _, _, y in blocks} == set(range(16))
    assert all(x != 10 or y != 8 for _, x, y in blocks)
    for (ms, key), column in zip(events, [12, 10], strict=True):
        latency = (
            next(t for t, x, _ in blocks if t >= ms * 10000 and x == column) / 10000
            - ms
        )
        print(f"Key {key} at {ms} ms to visible pair: {latency:.2f} ms")
        assert latency <= 100
    circuit(lines)
    print("Circuit replay agrees through the last retirement.")
    result = snapshot(lines)
    (root / "motion.json").write_text(json.dumps(result) + "\n")


def snapshot(lines):
    _, ticks, steps, writes, pc, x, y, armed, ready = lines[-2].split()
    return dict(
        ticks=int(ticks),
        steps=int(steps),
        pc=int(pc),
        x=int(x),
        y=int(y),
        armed=int(armed),
        ready=int(ready),
        cells=lines[-1],
        writes=int(writes),
    )


if __name__ == "__main__":
    check([], probe["durationMs"])
    check(probe["events"], probe["durationMs"])
    for ms in [60000, 600000]:
        lines = run([], ms)
        assert int(lines[-2].split()[1]) >= ms * 10000
        assert int(lines[-2].split()[3]) > ms // 4
        print(f"{ms // 1000}s without contacts: {lines[-2]}")
