"""Exercise each possible first latch value through the bounded control model."""
from pathlib import Path
import subprocess

path = Path("build/sweep")
path.mkdir(exist_ok=True)
for base in range(0, 256, 4):
    image = bytearray([0x2e]) * 32768
    for offset, address in enumerate((0, 256, 16384, 16640)):
        image[address] = base + offset
    (path / "rom.bin").write_bytes(image)
    trace = subprocess.run(["build/trace", "60"], input=image, capture_output=True, check=True)
    (path / "trace.csv").write_bytes(trace.stdout)
    result = subprocess.run(["vvp", "build/trace.vvp", "+prefix=build/sweep"], capture_output=True)
    if result.returncode:
        raise SystemExit(f"first bytes {base:02x}..{base+3:02x}\n" +
                         (result.stdout + result.stderr).decode())
print("PASS all 256 initial latch values through stop or 60 edges")
