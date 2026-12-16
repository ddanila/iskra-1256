"""Line-oriented keyboard and device 5 transcript for the functional machine."""
import os
import select
import subprocess
import sys

if __package__:
    from .functional import OUT
    from .rom import charset
else:
    from functional import OUT
    from rom import charset

KEYS = {
    **{ch: i for i, ch in enumerate("0123456789.-+/*")},
    "=>": 0x21, "⇒": 0x21, "=": 0x1b, ",": 0x1e, "(": 0x2a, ")": 0x2b,
    "A": 0x3a, "А": 0x3a, "M": 0x44, "H": 0x31, "^": 0xaa, "SQR": 0xab,
    "RUN": 0x4c, "СЧЕТ": 0x4c, "CLEAR": 0x4d, "СБРОС": 0x4d,
    "LIST": 0x50, "ЛИСТ": 0x50, "#": 0x53, "№": 0x53,
    "PRINT": 0xc2, "ПЕЧАТЬ": 0xc2,
}
GLYPHS = charset()
GLYPHS[3] = ""  # clear screen leaves the preceding transcript visible


def display(data):
    return "".join(GLYPHS.get(x, chr(x) if 32 <= x < 127 or x in (9, 10, 13)
                              else f"<{x:02X}>") for x in data)


def encode(line):
    line = "".join(line.upper().split()).replace("Ё", "Е")
    keys = []
    while line:
        for token in sorted(KEYS, key=len, reverse=True):
            if line.startswith(token):
                keys.append(KEYS[token])
                line = line[len(token):]
                break
        else:
            raise ValueError(f"unknown key at {line!r}")
    if not keys:
        return b""
    if keys[-1] != 0x50:
        keys.append(0x51)  # ПУСК
    return "".join(f"{key:02x} " for key in keys).encode()


def command():
    return [OUT / name for name in ("terminal", "p7.bin", "valid.bin")]


def main():
    with subprocess.Popen(command(), stdin=subprocess.PIPE, stdout=subprocess.PIPE) as cpu:
        if not sys.stdin.isatty():
            data, _ = cpu.communicate(b"".join(encode(line) for line in sys.stdin))
            print(display(data))
            return cpu.returncode
        print("Try LIST or 36*8.25+35 SQR=>A00. Enter sends ПУСК. Ctrl-D exits.")
        while True:
            inputs = [cpu.stdout] if cpu.stdin.closed else [cpu.stdout, sys.stdin]
            ready, _, _ = select.select(inputs, [], [])
            if cpu.stdout in ready:
                data = os.read(cpu.stdout.fileno(), 4096)
                if not data:
                    return cpu.wait()
                print(display(data), end="", flush=True)
            if sys.stdin in ready:
                line = sys.stdin.readline()
                if not line:
                    cpu.stdin.close()
                    continue
                try:
                    cpu.stdin.write(encode(line))
                    cpu.stdin.flush()
                except ValueError as exc:
                    print(exc, file=sys.stderr)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except ValueError as error:
        sys.exit(str(error))
