"""Line-oriented keyboard and device 5 transcript for the functional machine."""

import argparse
import os
from pathlib import Path
import select
import subprocess
import sys
import tempfile

if __package__:
    from .credits import MARK
    from .functional import OUT
    from .rom import charset
else:
    from credits import MARK
    from functional import OUT
    from rom import charset

KEYS = {
    **{ch: i for i, ch in enumerate("0123456789.-+/*")},
    "=>": 0x21,
    "⇒": 0x21,
    "=": 0x9B,
    ",": 0x1E,
    "(": 0x2A,
    ")": 0x2B,
    "A": 0x3A,
    "А": 0x3A,
    "M": 0x44,
    "H": 0x31,
    "^": 0xAA,
    "SQR": 0xAB,
    "RUN": 0x4C,
    "СЧЕТ": 0x4C,
    "CLEAR": 0x4D,
    "СБРОС": 0x4D,
    "LIST": 0x50,
    "ЛИСТ": 0x50,
    "#": 0x53,
    "№": 0x53,
    "PRINT": 0xC2,
    "ПЕЧАТЬ": 0xC2,
}
LETTERS = dict(zip("ЙЦУКЕНГШЩЗХФЫВАПРОЛДЖЭЧСМИТЬБЮЯ", range(0x2C, 0x4B)))
LETTERS.update({c: LETTERS[r] for c, r in zip("ABCEHKMOPTX", "АВСЕНКМОРТХ")})
LETTERS.update(
    dict(
        zip(
            "DFGIJLNQRSUVWYZ",
            [
                0xBF,
                0xB7,
                0xB2,
                0xC5,
                0xAC,
                0xBE,
                0xB1,
                0xCA,
                0xBC,
                0xC3,
                0xAE,
                0xC0,
                0xC9,
                0xBA,
                0xB5,
            ],
        )
    )
)
KEYS.update(LETTERS)
KEYS.update(
    dict(
        PI=0x9A,
        ЗН=0x22,
        SIN=0x23,
        COS=0x24,
        TAN=0x25,
        ARC=0x26,
        HIP=0x27,
        LN=0x28,
        EXP=0x29,
        ГР=0xA6,
        РГ=0xA7,
        ABS=0xA8,
        INT=0xA9,
        ЦИКЛ=0xAD,
        ПЕРЕХ=0xBB,
        HEX=0xB6,
        СТОП=0xC6,
        РЕД=0x54,
        ПРОГР=0x4B,
        ВВОД=0xB9,
        ВЫВОД=0xB8,
    )
)
KEYS.update(
    {
        "СЕЛЕКТ(": 0xB0,
        "STR(": 0xC4,
        ">": 0x9D,
        "<": 0x9E,
        '"': 0x92,
        "'": 0x97,
        " ": 0x20,
        ":": 0x1C,
        ";": 0x10,
        "?": 0x9F,
        "!": 0x91,
        "&": 0x96,
        "[": 0xB3,
        "]": 0xB4,
    }
)
TOKENS = sorted(KEYS, key=len, reverse=True)
GLYPHS = charset()
GLYPHS[0x19] = "♦"  # approximate pirate marker in Остров сокровищ
GLYPHS[3] = ""  # clear screen leaves the preceding transcript visible


def display(data):
    return "".join(
        GLYPHS.get(x, chr(x) if 32 <= x < 127 or x in (9, 10, 13) else f"<{x:02X}>")
        for x in data
    )


def screen_text(data):
    """One character per display cell. Leave printer and transcript codes alone."""
    return "".join(SCREEN[b & 127] for b in data)


# Programming appendix p. 158. Shared Latin shapes have distinct Cyrillic codes.
SCREEN = (
    " " * 25 + "♦" + " " * 6
    + " !\"#¤%&'()*+,-./0123456789:;<=>?"
    + "@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^Ъ"
    + "ЮАБЦДЕФГХИЙКЛМНОПЯРСТУЖВЬЫЗШЭЩЧ "
)


def encode(line):
    if MARK.fullmatch(line):
        return b""
    line, marker, after = (
        line.rstrip().rpartition(" ~") if " ~" in line else (line, "", "")
    )
    if marker:
        if not after.isdigit() or not 1 <= int(after) <= 999999999:
            raise ValueError(f"invalid stop delay {after!r}")
        data = encode(line).rstrip()
        if not data:
            raise ValueError("stop delay needs a preceding contact")
        return data + f"+{int(after)} ".encode()
    if line.startswith("@"):
        return bytes.fromhex(line[1:]).hex(" ").encode() + b" "
    line = line.rstrip("\r\n").upper().replace("Ё", "Е")
    keys = []
    quoted = False
    while line:
        if not quoted and line[0].isspace():
            line = line[1:]
            continue
        token = (
            line[0] if quoted else next((t for t in TOKENS if line.startswith(t)), None)
        )
        if token not in KEYS:
            raise ValueError(f"unknown key at {line!r}")
        # Inside a string $53 leaves nothing and $93 enters the sign itself.
        keys.append(0x93 if quoted and token == "#" else KEYS[token])
        if token == '"':
            quoted = not quoted
        line = line[len(token) :]
    if not keys:
        return b""
    if keys[-1] != 0x50:
        keys.append(0x51)  # ПУСК
    return "".join(f"{key:02x} " for key in keys).encode()


def command():
    return [OUT / name for name in ("terminal", "p7.bin", "valid.bin")]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--program")
    args = parser.parse_args()
    initial = b""
    if args.program:
        path = OUT.parent.parent / "software" / (args.program + ".txt")
        if args.program in ("manual-28", "manual-32"):
            path = (
                OUT.parent.parent / "examples" / ("figure" + args.program[-2:] + ".txt")
            )
        if args.program in ("bottles", "bottles-adapted", "workbook-error", "workbook-fit"):
            path = OUT.parent / "compatibility" / (args.program + ".txt")
        if not path.is_file():
            parser.error("program unavailable, see make software-index")
        initial = b"".join(encode(line) for line in path.read_text().splitlines())
    env = os.environ.copy()
    if args.program == "adc":
        env.setdefault("ISKRA_ADC", "demo")
    if args.program == "pong":
        env["ISKRA_RALLY"] = "1"
    if args.program in ("life", "piton", "vocabulary"):
        env.update(ISKRA_RAM_KIB="8", ISKRA_LONG_RUN="1")
    if args.program in ("survey1", "survey2"):
        if "ISKRA_PRINTER" not in env:
            folder = tempfile.mkdtemp(prefix=args.program + "-", dir=OUT)
            env["ISKRA_PRINTER"] = str(Path(folder) / "device12.prn")
        print("Printer output", env["ISKRA_PRINTER"], file=sys.stderr)
    with subprocess.Popen(
        command(), env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE
    ) as cpu:
        if not sys.stdin.isatty():
            data, _ = cpu.communicate(
                initial + b"".join(encode(line) for line in sys.stdin)
            )
            print(display(data))
            return cpu.returncode
        cpu.stdin.write(initial)
        cpu.stdin.flush()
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
