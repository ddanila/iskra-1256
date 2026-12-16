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


def connections(root):
    return {(node.get("ref"), int(node.get("pin"))): net.get("name")
            for net in root.findall(".//net") for node in net.findall("node")
            if node.get("ref").startswith(("D", "J", "X")) and node.get("pin").isdigit()}


def boards(p7, p1):
    rom = connections(p7)
    for group in [[("X1", 30), ("D12", 1), ("J1", 1)],
                  [("D12", 2), ("J1", 3)], [("J1", 2), ("J1", 4), ("D13", 9)]]:
        if len({rom[node] for node in group}) != 1:
            raise ValueError(f"broken BA14 route {group}")
    if len({rom["J1", i] for i in (1, 2, 3)}) != 3:
        raise ValueError("shorted BA14 jumper")
    for pin in (31, 32):
        if not rom["X1", pin].startswith("unconnected-"):
            raise ValueError(f"unexpected X1:{pin} connection")
    ram = connections(p1)
    # Connector order from 5.282.351 sheet 1. P1 ties each pair of
    # corresponding high and low data pins on the backplane.
    for ref, pins, nets in [
        ("X2", [40, 44, 14, 42], ["X1_IN", "X3_IN", "X4_IN", "X5_IN"]),
        ("X1", [36, 6, 40, 38, 8, 10], ["X2_IN"] + [f"Y{i}_IN" for i in range(1, 6)]),
        ("X2", [36, 38, 34, 32, 33, 30, 31, 22], [f"~{{DI}}{i}" for i in range(7, -1, -1)]),
        ("X1", [32, 34, 30, 28, 25, 26, 23, 24], [f"~{{DI}}{i}" for i in range(15, 7, -1)]),
        ("X2", [4, 6, 10], ["~{W}R1_IN", "~{W}R2_IN", "~{CS}1_REAL_IN"]),
        ("X1", [44, 46, 42], ["~{W}R3_IN", "~{W}R4_IN", "~{CS}2_REAL_IN"]),
    ]:
        if [ram[ref, pin] for pin in pins] != nets:
            raise ValueError(f"unexpected P1 route at {ref} pins {pins}")
    for bank in range(2):
        for bit in range(16):
            ref = f"D{13 + bank * 8 + (bit // 8) * 16 + bit % 8}"
            expected = {13: f"~{{CS}}{bank+1}", 3: f"~{{W}}R{bit//4+1}",
                        11: f"~{{DI}}{bit}", 12: f"~{{DO}}{bit}"}
            for axis, pins in [("X", (8, 4, 5, 6, 7)), ("Y", (16, 1, 2, 15, 14))]:
                expected.update({pin: f"{axis}{i}" for i, pin in enumerate(pins, 1)})
            for pin, net in expected.items():
                if ram[ref, pin] != net:
                    raise ValueError(f"{ref}:{pin} expected {net}, got {ram[ref, pin]}")


if __name__ == "__main__":
    for kind, i, pin, wire in check(FIRMWARE.read_text(), ET.parse(sys.argv[1])):
        print(f"{kind[0]}{i:<2} X1:{pin} {wire}")
    boards(ET.parse(sys.argv[1]), ET.parse(sys.argv[2]))
    print("PASS П7 v3 J1 and П1 K507RU1 array")
