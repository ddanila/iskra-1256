"""Generate a preliminary KiCad carrier schematic and connector placement.

Use the system Python with pcbnew. No fabrication files or FPGA ball map.
"""

import csv
from pathlib import Path
import subprocess
import uuid
import xml.etree.ElementTree as ET

import pcbnew as pcb

OUT = Path("build/slot/carrier")
SOURCE = Path("third_party/hardware/p7-board-v3/p7-board-v3.kicad_pcb")
parts = {}
inputs = [f"A{i}_N" for i in range(15)] + ["CALL_N"]
outputs = [f"D{i}_N" for i in range(8)] + ["ACK_N"]


def part(ref, value, foot, pins, x, y):
    parts[ref] = (value, foot, pins, x, y)


def circuit():
    edge = {n: "GND" for n in (1, 3, 45, 47)}
    edge.update({n: "V5" for n in (2, 4, 46, 48)})
    edge.update(zip([15, *range(17, 31), 13], inputs, strict=True))
    edge.update(zip([*range(33, 41), 16], outputs, strict=True))
    part("X1", "P7 edge", "Soviet_Symbols:Edge_Connector", edge, 556, 189.5)
    for i in range(2):
        pins = {1: "GND", 19: "GND", 10: "GND", 20: "V33"}
        for n, (a, b) in enumerate(
            zip([2, 4, 6, 8, 11, 13, 15, 17], [18, 16, 14, 12, 9, 7, 5, 3], strict=True)
        ):
            signal = inputs[8 * i + n]
            pins[a] = signal
            pins[b] = "F_" + signal
        part(
            f"U{i + 1}",
            "SN74LVC244APW",
            "Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm",
            pins,
            477 + i * 19,
            164,
        )
        pins = {7: "GND", 14: "V33"}
        for n, (a, b) in enumerate(
            zip([1, 3, 5, 9, 11, 13], [2, 4, 6, 8, 10, 12], strict=True)
        ):
            if 6 * i + n < len(outputs):
                signal = outputs[6 * i + n]
                pins[a] = "F_" + signal
                pins[b] = signal
            else:
                pins[a] = "V33"
        part(
            f"U{i + 3}",
            "SN74LVC07APW",
            "Package_SO:TSSOP-14_4.4x5mm_P0.65mm",
            pins,
            530 + i * 17,
            164,
        )
    # Proposed mezzanine contract. It owns 5V conversion, configuration,
    # POR and oscillator. No commercial module pinout is implied.
    header = {1: "V5", 2: "V5", 3: "V33", 4: "V33"}
    for i, net in enumerate(inputs + outputs):
        header[5 + i] = "F_" + net
    header.update({i: "GND" for i in range(30, 41)})
    part(
        "J1",
        "ECP5 module interface",
        "Connector_PinSocket_2.54mm:PinSocket_2x20_P2.54mm_Vertical",
        header,
        511,
        95,
    )
    for i, sig in enumerate(outputs):
        part(
            f"R{i + 1}",
            "10k",
            "Resistor_SMD:R_0603_1608Metric",
            {1: "V33", 2: "F_" + sig},
            522 + 4 * i,
            153,
        )
    for i, x in enumerate([477, 496, 530, 547]):
        part(
            f"C{i + 1}",
            "100n",
            "Capacitor_SMD:C_0603_1608Metric",
            {1: "V33", 2: "GND"},
            x + 4,
            159,
        )


def uid(name):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "iskra/p7-slot/" + name))


def schematic():
    root = uid("carrier")
    libs = []
    items = []
    style = "(effects (font (size 1 1)))"
    for ref, (value, foot, pins, _, _) in parts.items():
        if ref in ("X1", "J1"):
            x, y = (46 if ref == "X1" else 320), 44
        elif ref[0] == "U":
            i = int(ref[1]) - 1
            x, y = 136 + (i // 2) * 92, 44 + (i % 2) * 66
        elif ref[0] == "R":
            i = int(ref[1]) - 1
            x, y = 46 + i % 5 * 70, 191 + i // 5 * 24
        else:
            x, y = 46 + (int(ref[1]) - 1) * 70, 243
        lib = "Slot:" + ref
        props = f'(property "Reference" "{ref}" (at 0 6 0) {style})(property "Value" "{value}" (at 0 3.5 0) {style})'
        body = f"(rectangle (start -14 2) (end 14 {-2.54 * len(pins)}) (stroke (width 0.3)(type default)) (fill (type background)))"
        for i, (number, net) in enumerate(sorted(pins.items())):
            py = round(2.54 * i, 2)
            body += f'(pin passive line (at -19.08 {-py} 0)(length 5.08)(name "{net}" {style})(number "{number}" {style}))'
            items.append(
                f'(label "{net}" (at {x - 19.08} {round(y + py, 2)} 180)(effects(font(size 1 1))(justify right bottom))(uuid "{uid(ref + net + str(number))}"))'
            )
        libs.append(
            f'(symbol "{lib}" (pin_names(offset 1))(in_bom yes)(on_board yes){props}(symbol "{ref}_1_1" {body}))'
        )
        keys = "".join(f'(pin "{n}" (uuid "{uid(ref + str(n))}"))' for n in pins)
        items.append(f"""(symbol(lib_id "{lib}")(at {x} {y} 0)(unit 1)(in_bom yes)(on_board yes)(uuid "{uid(ref)}")
            (property "Reference" "{ref}" (at {x} {y - 6} 0) {style})
            (property "Value" "{value}" (at {x} {y - 3.5} 0) {style})
            (property "Footprint" "{foot}" (at {x} {y} 0)(effects(font(size 1 1))(hide yes)))
            {keys}(instances(project "carrier"(path "/{root}" (reference "{ref}")(unit 1)))))""")
    text = "P7    /    SINGLE-SLOT CARRIER     +     PRELIMINARY     /     J1 includes power conversion, 24 MHz clock and power-on reset"
    path = OUT / "carrier.kicad_sch"
    path.write_text(f"""(kicad_sch (version 20231120)(generator "slot_kicad")(uuid "{root}")(paper "A3")
        (lib_symbols {" ".join(libs)})
        (text "{text}" (exclude_from_sim no)(at 24 22 0)(effects(font(size 1.8 1.8))(justify left bottom))(uuid "{uid("heading")}"))
        {" ".join(items)}(sheet_instances(path "/" (page "1"))))""")
    for fmt in ("netlist", "pdf"):
        args = ["--format", "kicadxml"] if fmt == "netlist" else []
        out = OUT / ("carrier.xml" if args else "carrier.pdf")
        subprocess.run(
            ["kicad-cli", "sch", "export", fmt, *args, "-o", out, path], check=True
        )
    parsed = ET.parse(OUT / "carrier.xml")
    actual = {
        (n.get("ref"), int(n.get("pin"))): net.get("name").lstrip("/")
        for net in parsed.findall(".//net")
        for n in net.findall("node")
    }
    expected = {
        (ref, pin): net
        for ref, (_, _, pins, _, _) in parts.items()
        for pin, net in pins.items()
    }
    if expected != actual:
        raise ValueError(list(expected.items() - actual.items())[:5])


def placement():
    source = pcb.LoadBoard(str(SOURCE))
    board = pcb.BOARD()
    for line in source.GetDrawings():
        if line.GetLayer() == pcb.Edge_Cuts:
            board.Add(line.Duplicate())
    nets = {}
    for ref, (value, foot, pins, x, y) in parts.items():
        lib, key = foot.split(":")
        if ref == "X1":
            fp = pcb.FOOTPRINT(source.FindFootprintByReference("X1"))
        else:
            fp = pcb.FootprintLoad(f"/usr/share/kicad/footprints/{lib}.pretty", key)
        fp.SetReference(ref)
        fp.SetValue(value)
        fp.SetPosition(pcb.VECTOR2I(pcb.FromMM(x), pcb.FromMM(y)))
        board.Add(fp)
        for pad in fp.Pads():
            signal = pins.get(int(pad.GetNumber()))
            if not signal:
                pad.SetNetCode(0)
                continue
            if signal not in nets:
                nets[signal] = pcb.NETINFO_ITEM(board, "/" + signal)
                board.Add(nets[signal])
            pad.SetNet(nets[signal])
    path = OUT / "carrier.kicad_pcb"
    pcb.SaveBoard(str(path), board)
    result = pcb.LoadBoard(str(path))
    assert len(result.GetTracks()) == 0
    for ref, (_, _, pins, _, _) in parts.items():
        actual = {
            int(p.GetNumber()): p.GetNetname().lstrip("/")
            for p in result.FindFootprintByReference(ref).Pads()
            if p.GetNetCode() > 0
        }
        assert actual == pins, (ref, actual)

    def pads(b):
        return {
            p.GetNumber(): (
                str(p.GetPosition()),
                str(p.GetSize()),
                str(p.GetLayerSet().FmtHex()),
            )
            for p in b.FindFootprintByReference("X1").Pads()
        }

    assert pads(result) == pads(source)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True, parents=True)
    circuit()
    schematic()
    placement()
    with (OUT / "bom.csv").open("w") as f:
        writer = csv.writer(f)
        writer.writerow(["ref", "value", "footprint"])
        for ref, (value, foot, *_) in parts.items():
            writer.writerow([ref, value, foot])
