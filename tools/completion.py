"""Directed П7 start-stop test. Run from reset with physical contacts only."""

from .console import encode

PROGRAMS = {
    "jump-skipped": ["#1=2ПЕРЕХМ01", "#М01", "СЧЕТ 1СТОП"],
    "jump-taken": ["#1=1ПЕРЕХМ01", "#М01", "СЧЕТ 1СТОП"],
    "jump-short": ["#1=2ПЕРЕХМ01", "СЧЕТ СТОП"],
}
SKIPPED = {"jump-skipped", "jump-short"}


def jumps():
    for name, lines in PROGRAMS.items():
        yield {
            "id": name,
            "image": "p7",
            "ramKiB": 4,
            "contacts": b"".join(map(encode, lines)).decode().split(),
        }


def check_jump(name, trace, output, rom):
    """Check chronological evidence that aggregate coverage cannot establish."""
    skipped = name in SKIPPED
    start = 0x507 if skipped else 0x50A
    message = rom[start:0x512]
    if [
        line.strip() for line in output.splitlines() if line.endswith(rom[0x50A:0x512])
    ] != [message]:
        raise ValueError(f"{name} unexpected display")
    ram = bytearray(65536)
    writer = None
    reads = []
    stack = []
    selections = []
    with trace.open() as stream:
        for line in stream:
            if line.startswith("K"):
                continue
            pc, _dest, kind, before, after, sp, next_sp, *extra = map(int, line.split())
            if pc == 0x1827:
                selections.append(
                    (
                        writer,
                        ram[0x1B],
                        ram[0x1C],
                        ram[0x24],
                        before & 255,
                        (after >> 9) & 1,
                    )
                )
            if pc in (0x182A, 0x182E, 0x1A44, 0x1A4F):
                stack.append((sp, next_sp))
            if pc == 0x548:
                reads.append(extra[0])
            # cosim/journey.h prefixes RAM accesses with a lookup or I/O record.
            offset = 2 if kind in (3, 4) else 3 if kind >= 5 else 0
            for i in range(offset, len(extra), 5):
                op, addr, _mask, _old, value = extra[i : i + 5]
                if op == 1:
                    ram[addr] = value
                    if addr == 0x24:
                        writer = pc
    slot = 5 if name == "jump-short" else 3
    if stack != [(slot, slot + 1), (slot + 1, slot)]:
        raise ValueError(f"{name} message call stack changed: {stack}")
    if selections != [(0x1510, 0x23, 0x91, int(skipped), 0, int(not skipped))]:
        raise ValueError(f"{name} selector state changed: {selections}")
    if reads != list(range(start, 0x512)):
        raise ValueError(f"{name} message reads changed: {reads}")


def validate_message(name, events):
    skipped = name in SKIPPED
    caller, target = (0x182A, 0x1A45) if skipped else (0x182E, 0x1A3A)
    edges = [(0x181D, 0x1827), (0x1828, caller), (caller, target)]
    length, offset = (0x52C, 0x537) if skipped else (0x52D, 0x536)
    for i, helper in enumerate([0x540, length, offset, 0x54B, 0x762]):
        edges.append((target + 2 * i, helper))
    edges.append((target + 10, caller + 2))
    if skipped:
        edges.append((0x182C, 0x1830))
    if name == "jump-short":
        edges.append((0x05A3, 0x05A5))
    reads = {e[2] for e in events if e[:2] == ("T", 0x548)}
    if reads != set(range(0x507 if skipped else 0x50A, 0x512)) or any(
        events.get(("E", a, b)) != 1 for a, b in edges
    ):
        raise ValueError(f"{name} message selection changed")


def main():
    from .firmware_search import profile

    for run in jumps():
        fresh, events = profile(run)
        if not events:
            raise ValueError(f"{run['id']} failed to return to the keyboard")
        validate_message(run["id"], events)
        print(run["id"], fresh["retired"], "retirements", *run["contacts"])


if __name__ == "__main__":
    main()
