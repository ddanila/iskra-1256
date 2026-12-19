"""Compare the last write, its completion poll and the automatic readback."""

from collections import Counter
from decimal import Decimal
from functools import cache
from pathlib import Path

# The first transfer follows selection, F, B, F, F, F, F, B.
# With one rewind poll and no byte waits, each frame uses request, F, 4.
PAYLOAD = 4096 - 8
LAST_POLL = 8 + 3 * (PAYLOAD + 1)
BASE = "p12-record-fast"


def endings():
    """Expected effects for the same cold RECORD with one varied control."""
    for name, cfg, accepted, readback, messages in [
        ("payload", {"lossAt": PAYLOAD}, PAYLOAD - 1, False, 1),
        ("sum", {"lossAt": PAYLOAD + 1}, PAYLOAD, True, 2),
        ("poll", {"disconnectAfter": LAST_POLL - 1}, PAYLOAD, True, 2),
        ("stop", {"disconnectAfter": LAST_POLL}, PAYLOAD + 1, True, 1),
        ("verify", {"lossAt": PAYLOAD + 2}, PAYLOAD + 1, True, 1),
    ]:
        yield (
            "p12-end-" + name,
            {
                "p12": {"rewindPolls": 1, **cfg},
                "source": BASE,
                "accepted": accepted,
                "position": 0 if name == "verify" else accepted,
                "readback": readback,
                "messages": messages,
            },
        )


CASES = dict(endings())


def validate_end(item, output, steps, report, block, control):
    name = item["id"]
    case = CASES[name]
    if item["p12"] != case["p12"] or item["contacts"] != ["29"]:
        raise ValueError(f"{name} changed cold RECORD input")
    count = case["accepted"]
    written = steps[0x1535] + steps[0x09EC]
    sent = min(count + 1, PAYLOAD + 1)
    if (
        block != control[:count]
        or bytes(s.output for s in written) != control[:sent]
        or report["dispatch"] != [int(name == "p12-end-poll"), 0, count, 0]
    ):
        raise ValueError(f"{name} changed the last accepted byte")
    if (
        len(steps[0x15B2]) != case["readback"]
        or len(steps[0x1557]) != case["readback"]
        or steps[0x159B]
        or steps[0x15C0]
        or report["retries"]
        or report["mismatches"]
        or len(steps[0x1580]) != int(name == "p12-end-verify")
    ):
        raise ValueError(f"{name} changed the readback or retry decision")
    if output.count(b"!0143 ERROR") != case["messages"] or sum(
        s.dest == 0x1F5B for s in steps[0x1F59]
    ) != case["messages"] - int(name == "p12-end-poll"):
        raise ValueError(f"{name} unexpected source or count of 0143")
    return case["messages"]


def delay_visits(n):
    """Dynamic instruction count at each start, from the loop bounds."""
    visits = Counter()
    for times, addresses in (
        (1, (0x14DE, 0x14DF, 0x14E0, 0x14E1, 0x14E7)),
        (n + 1, (0x14E2, 0x14E3, 0x14E4, 0x14E5)),
        (n * 65536, (0x14E8, 0x14EA, 0x14EC, 0x14ED, 0x14EE)),
        (n * (65536 - 256), (0x14F0,)),
        (n * 256, (0x14F2, 0x14F3, 0x14F4)),
        (n * 255, (0x14F6,)),
        (n, (0x14F8, 0x14F9, 0x14FA)),
    ):
        for pc in addresses:
            visits[pc] = times
    return visits


@cache
def delay_time(n):
    """Nominal instruction time from 3.030.002 ТО, printed p. 4, table 1."""
    from .assembler import isa

    times = isa()
    rom = Path("build/trainer/rom.bin").read_bytes()
    visits = delay_visits(n)
    if visits.total() != 9 + 393990 * n:
        raise ValueError("Invalid delay loop bounds")
    micros = sum(
        count * Decimal(times[rom[pc]]["time"]) for pc, count in visits.items()
    )
    # No device call, and a branch or immediate breaks each RAM burst.
    return {"steps": visits.total(), "nominalMicroseconds": str(micros)}


def verify_delays(rows):
    """Check all visits from the delay entry through RET on a successful save."""
    durations = []
    for i, r in enumerate(rows):
        if r[0] != 0x14DE:
            continue
        n = r[3] & 255
        durations.append(n)
        tally = delay_time(n)
        end = i + tally["steps"]
        if (
            end > len(rows)
            or rows[end - 1][0] != 0x14E7
            or Counter(rows[k][0] for k in range(i, end)) != delay_visits(n)
        ):
            raise ValueError(f"Incorrect delay count at step {i + 1}")
    if durations != [1, 5, 1, 1, 2]:
        raise ValueError(f"RECORD delay sequence {durations}")
    return {n: delay_time(n) for n in sorted(set(durations))}
