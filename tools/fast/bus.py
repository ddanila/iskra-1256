"""Replay a cold load and a self-modifying upper-bank program on the RTL mux."""

from .projects import build
from .runtime import execute, ROOT

# Replace the immediate byte of the next ADDI before it is fetched.
SOURCE = """.org $2000
ADDI 32
PAGE
ADDI lo(patched)+1
ST A0
ADDI 42
ST [A0]
patched: ADDI 1
ST B0
done: JMP done
"""


def main():
    image = build(
        dict(entry="start.asm", files={"start.asm": SOURCE}, target="ram-exec")
    )
    debug = image["debug"]
    _, ram, trace = execute(
        image["bytes"],
        image["kind"],
        bytearray(16384),
        8192,
        debug["done"],
        bus=True,
        boot=debug,
        tape=bytes(debug["tape"]),
    )
    if ram[32] != 42:
        raise ValueError("self-modification failed")
    (ROOT / "bus.txt").write_bytes(trace)
    (ROOT / "boot.hex").write_text("".join(f"{n:02x}\n" for n in debug["loader"]))


if __name__ == "__main__":
    main()
