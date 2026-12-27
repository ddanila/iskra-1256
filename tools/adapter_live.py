"""Run a cold cassette boot independently on RTL and the functional machine."""

from pathlib import Path
import os
import subprocess

from .fast.projects import build, check
from .shadow import bootstrap

# Replace the immediate byte of the next ADDI before it is fetched.
SOURCE = """.org $2000
ADDI 2
PAGE
ADDI lo(patched)+1
ST A0
ADDI 42
ST [A0]
patched: ADDI 1
ST B0
done: JMP done
"""

OUT = Path("build/adapter")
SUM = """proc main(): byte
    byte total = 0
    for i = 9 downto 0
        total += i
    end
    return total
end
"""


def reference(image, loader, tape, stop):
    rom, kind = bytearray(image["bytes"]), bytearray(image["kind"])
    rom[:256] = loader
    kind[:256] = bytes([1]) * 256
    env = dict(os.environ, ISKRA_FAST_INITIAL="1")
    env["ISKRA_ADAPTER_SHADOW"] = "1"
    result = subprocess.check_output(
        [
            "build/circuit/library-reference",
            "0",
            "0",
            "0",
            "4",
            "8500",
            "1",
            "1",
            "0",
            "512",
        ],
        input=rom + kind + bytes(256) + tape,
        env=env,
        timeout=30,
    )
    memory = {}
    for row in result.decode().splitlines():
        p = row.split()
        if p[0] == "R":
            if int(p[2], 16) == stop:
                for i in range(4096):
                    yield f"M {i:03x} {memory.get(i, 'xx')}"
                    if i < 256:
                        base = 512
                        yield f"P {i:02x} {memory.get(base + i, 'xx')}"
                return
            yield f"R {p[2]} {p[3]} {p[5]} {p[6][2:]}"
        if p[0] == "w":
            assert p[4] == "ff"
            memory[int(p[2], 16)] = p[3]
            yield f"w {p[2]} {p[3]}"
    raise ValueError("functional CPU missed stop")


def run(case, delays):
    name = "shadow-" + case
    root = OUT / name
    root.mkdir(exist_ok=True)
    entry, source = ("main.fast", SUM) if case == "sum" else ("patch.asm", SOURCE)
    image = build(dict(entry=entry, files={entry: source}, target="unharvard"))
    debug = image["debug"]
    tape = bytearray(debug["tape"])
    assert len(tape) == 512 and not debug["initial"]
    loader = check(bootstrap())
    assert max(loader["starts"]) < 256
    boot = bytes(loader["bytes"][:256])
    stop = debug["done"]
    if case in ("checksum", "length"):
        tape[256 if case == "checksum" else 9] ^= 1 if case == "checksum" else 3
        stop = loader["symbols"]["REJECTED"]
    for title, values in (("tape", tape), ("loader", boot)):
        (root / f"{title}.hex").write_text("".join(f"{n:02x}\n" for n in values))
    reply, release, valid = delays
    proc = subprocess.run(
        [
            "vvp",
            "../passive",
            f"+done={stop:x}",
            f"+miss={int(case == 'miss')}",
            f"+reply={reply}",
            f"+release={release}",
            f"+valid={valid}",
        ],
        cwd=root,
        check=False,
        text=True,
        capture_output=True,
        timeout=240,
    )
    if case == "early":
        assert proc.returncode and "premature reply" in proc.stdout
        return name + " detected premature reply"
    if proc.returncode:
        raise ValueError(name + proc.stdout + proc.stderr)
    expected = list(reference(image, boot, tape, stop))
    actual = (root / "live.txt").read_text().splitlines()
    (root / "expected.txt").write_text("\n".join(expected) + "\n")
    if case == "miss":
        assert "M 020 01" in actual and "M 020 2a" in expected
        assert "M 20a 2a" in actual and "P 0a 01" in actual
        return name + " detected stale operand, 1 instead of 42"
    if actual != expected:
        i = next(
            (i for i, (a, b) in enumerate(zip(actual, expected)) if a != b),
            min(len(actual), len(expected)),
        )
        raise ValueError(
            f"{name} event {i} RTL {actual[i : i + 2]} reference {expected[i : i + 2]}"
        )
    if stop >= 8192:
        assert ("w 0020 2d" if case == "sum" else "w 0020 2a") in actual
    return name + " " + proc.stdout.splitlines()[0]


def main():
    rows = []
    for case in ("sum", "patch", "checksum", "length"):
        rows.append(run(case, (550000, 590000, 450000)))
        print(rows[-1], flush=True)
    rows.append(run("miss", (450000, 100000, 400000)))
    rows.append(run("early", (100000, 100000, 550000)))
    (OUT / "live.log").write_text("\n".join(rows) + "\n")
    print(*rows[-2:], sep="\n")


if __name__ == "__main__":
    main()
