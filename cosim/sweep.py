"""Exercise first latch values, flags and partial bus inputs in both models."""
from pathlib import Path
import subprocess

path = Path("build/sweep")
path.mkdir(exist_ok=True)
entries = (0, 256, 16384, 16640)


def compare(image, strict, edges=60):
    (path / "rom.bin").write_bytes(image)
    trace = subprocess.run(["build/trace", str(edges), "32768", str(int(strict))],
                           input=image, capture_output=True, check=True)
    (path / "trace.csv").write_bytes(trace.stdout)
    command = ["vvp", "build/trace.vvp", "+prefix=build/sweep"]
    if strict:
        command.append("+strict")
    result = subprocess.run(command, capture_output=True, check=False)
    if result.returncode:
        first = [image[a:a+6].hex() for a in entries]
        raise SystemExit(f"{first} strict={strict}\n" + (result.stdout + result.stderr).decode())


for base in range(0, 256, 4):
    image = bytearray([0x2e]) * 32768
    for offset, address in enumerate(entries):
        image[address] = base + offset
    compare(image, False)
    compare(image, True)
print("PASS all 256 initial latch values in both profiles through stop or 60 edges")

# Exercise both branch polarities and a blocked M2 load.
for op, operand in ((0x21, 0), (0x22, 255), (0x21, 1), (0x22, 128)):
    image = bytearray([0x2e]) * 32768
    for branch, address in zip((0x2c, 0x2d, 0x30, 0x26), entries):
        image[address:address+4] = bytes([op, operand, branch, 0x72])
    compare(image, True)

# Feed known logical and arithmetic results into both carry outcomes.
image = bytearray([0x2e]) * 32768
for address, start, add in ((0, 0x21, 1), (256, 0x22, 1),
                            (16384, 0x21, 255), (16640, 0x22, 0)):
    image[address:address+6] = bytes([start, 0 if start == 0x21 else 255,
                                      0x23, add, 0x2e, 0x70])
compare(image, True, 73)
print("PASS computed W1/W2 branches and blocked M2")

# Compare every settled state around the store, including partial masks.
for address, start, operand in zip(entries, (0x21, 0x22, 0x21, 0x22), (0, 255, 0x33, 0x55)):
    image[address:address+6] = bytes([start, operand, 0x25, 0x45, 0x24, 0x45])
compare(image, True)
compare(image, False, 73)
print("PASS accumulator selection and masked RIO loads through the access pulse")

for address, start, operand, load in zip(entries, (0x21, 0x22)*2, (0, 255, 0x33, 0x55), (0x3f, 0x37)*2):
    image[address:address+5] = bytes([start, operand, load, 0x25, 0x45])
compare(image, True, 80)
print("PASS RSO writes from known and partially known RgCM before direct stores")
