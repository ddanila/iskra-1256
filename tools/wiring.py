"""Cross-check the reader firmware's GPIO order against the П7 v3 KiCad board."""
import re
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

FIRMWARE = Path(__file__).resolve().parents[1] / "third_party/hardware/p-rom-dumper-firmware/src/main.c"


def pins(source, name):
    block = source.split(f"k{name}Pins[", 1)[1].split("};", 1)[0]
    return [int(n) for n in re.findall(r"MAKE_PIN\(X1_(\d+)_PORT,", block)]


def check(source, root):
    wires = {int(node.get("pin")): net.get("name")
             for net in root.findall(".//net") for node in net.findall("node")
             if node.get("ref") == "X1"}
    for kind, expected, connector in [
        ("Address", [f"BA{i}" for i in range(10)] +
         [f"B~{{OE}}_B{i}" for i in range(3)] + ["BCS", "BA14"], [15, *range(17, 31)]),
        ("Data", [f"BD{i}" for i in range(8)], list(range(33, 41))),
    ]:
        order = pins(source, kind)
        if order != connector:
            raise ValueError(f"{kind} pin order disagrees with 5.282.351: {order}")
        for i, pin in enumerate(order):
            if wires.get(pin) != expected[i]:
                raise ValueError(f"X1:{pin} expected {expected[i]}, found {wires.get(pin)}")
            yield kind, i, pin, wires[pin]


if __name__ == "__main__":
    for kind, i, pin, wire in check(FIRMWARE.read_text(), ET.parse(sys.argv[1])):
        print(f"{kind[0]}{i:<2} X1:{pin} {wire}")
