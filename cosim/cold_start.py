"""Check the short address latch separately from a later access pulse."""
import csv
from pathlib import Path
import subprocess

root = Path("build/short")
root.mkdir(exist_ok=True)
entries = (0, 256, 16384, 16640)
for base in (0xf0, 0xf4):
    image = bytearray([0x2e]) * 32768
    for i, address in enumerate(entries):
        image[address] = base + i
    (root / "rom.bin").write_bytes(image)
    trace = subprocess.run(["build/trace", "24", "32768", "1"], input=image,
                           capture_output=True, check=True).stdout
    (root / "trace.csv").write_bytes(trace)
    subprocess.run(["vvp", "build/trace.vvp", "+strict", "+prefix=build/short"], check=True)
    rows = list(csv.DictReader(trace.decode().splitlines()))
    for i, address in enumerate(entries):
        group = [r for r in rows if int(r["reset"]) == i % 2 and int(r["x1_30"]) == 1 - i // 2]
        load, = [r for r in group if int(r["events"], 16) & 1024]
        stop = group[-1]
        # Enumerate open D5..8 inputs. Every completion changes AMP4..7.
        offset = image[address] & 7
        low = int(stop["active_n"], 16)
        residues = {((~(low | high << 4)) & 255) >> 1 for high in range(16)}
        if (stop["resolved_mask"] != "9e0f" or int(stop["resolved_n"],16) != (0x9e00 | low)
                or stop["drive"] != "00ff" or stop["active_mask"] != "000f"
                or stop["rso_enable"] != "1" or stop["write_pin"] != "0"
                or stop["wide_n"] != "0" or low != 7-offset
                or residues != set(range(4+offset//2, 128, 8))):
            raise ValueError(f"short address ambiguity at {address:04x}")
        if (load["phase"] != "1" or int(load["ao_mask"], 16) != 15
                or int(load["ao_n"], 16) != (~image[address] & 7)
                or stop["phase"] != "2" or stop["status"] != "P2_short_access"
                or int(stop["events"], 16) != 2048 or stop["direct_amp_mask"] != "0007"):
            raise ValueError(f"short path at {address:04x} lost data or access timing")
print("PASS F0-F7 low address bits and independent access stop")
