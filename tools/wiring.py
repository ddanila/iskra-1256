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
            if node.get("pin").isdigit()}


def boards(p7, p1):
    rom = connections(p7)
    # Candidate removable adapter isolation point, ROM call and return.
    for group in [[("X1", 13), ("D3", 2), ("D3", 14), ("D12", 3)],
                  [("D12", 4), ("D13", 10), ("D13", 12)],
                  [("D13", 8), ("D12", 5)],
                  [("D12", 6), ("D14", 3), ("D14", 6), ("D14", 8), ("VD2", 2)],
                  [("D13", 13), ("VD1", 1), ("R4", 2), ("C38", 2)],
                  [("D14", 9), ("VD2", 1), ("C39", 2)],
                  [("D14", 10), ("R7", 2), ("VD3", 2), ("D13", 1), ("D13", 2), ("D13", 4)],
                  [("D13", 5), ("VD3", 1), ("C40", 2), ("C41", 2)],
                  [("C40", 1), ("J3", 2)], [("C41", 1), ("J2", 2)],
                  [("D27", 11), ("D27", 14), ("R2", 2)],
                  [("D13", 6), ("D14", 11), ("D14", 12), ("D27", 2)],
                  [("D14", 13), ("X1", 16)]]:
        if len({rom[node] for node in group}) != 1:
            raise ValueError(f"broken P7 call or reply route {group}")
    for key in [("D27", 1), ("D27", 13), ("J2", 1), ("J3", 1), ("C38", 1), ("C39", 1)]:
        if rom[key] != "GND":
            raise ValueError(f"expected grounded pin {key}")
    for key in [("R2", 1), ("R7", 1)]:
        if rom[key] != "+5V":
            raise ValueError(f"expected pull-up at {key}")
    for bit, pin in enumerate((4, 6, 8, 10, 15, 17, 19, 21)):
        if rom["D27", pin] != rom["X1", 33 + bit]:
            raise ValueError(f"unexpected D27 data pin {pin}")
    for group in [[("X1", 30), ("D12", 1), ("J1", 1)],
                  [("D12", 2), ("J1", 3)], [("J1", 2), ("J1", 4), ("D13", 9)]]:
        if len({rom[node] for node in group}) != 1:
            raise ValueError(f"broken BA14 route {group}")
    if len({rom["J1", i] for i in (1, 2, 3)}) != 3:
        raise ValueError("shorted BA14 jumper")
    for pin in (31, 32):
        if not rom["X1", pin].startswith("unconnected-"):
            raise ValueError(f"unexpected X1:{pin} connection")
    # BA6 is common to all sixteen 1 KiB devices in the v3 drawing.
    if rom["D2", 3] != "BA6" or rom["D2", 4] != "A6":
        raise ValueError("P7 BA6 inverter")
    for chip in [*range(4, 12), *range(15, 23)]:
        if rom[f"D{chip}", 20] != "A6":
            raise ValueError(f"P7 A6 route at D{chip}")
    # Reader 2000-23ff drives A12..10 high and BCS low at X1.
    # D3 output 1Y3 enables the D4/D6 pair. Inverted BCS selects D6.
    for group in [[("X1", 26), ("D3", 13)], [("X1", 27), ("D3", 3)],
                  [("X1", 28), ("D3", 1), ("D3", 15)],
                  [("D3", 4), ("D4", 11), ("D6", 11)],
                  [("X1", 29), ("D12", 9), ("D14", 2)],
                  [("D12", 8), ("D14", 5)], [("D14", 4), ("D6", 10)],
                  [("D14", 1), ("D4", 10)]]:
        if len({rom[node] for node in group}) != 1:
            raise ValueError(f"broken P7 select route {group}")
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
