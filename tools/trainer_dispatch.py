"""Solve local dispatch constraints. A model here is only a suggested input."""

import json
import subprocess

from . import trainer_routes as routes
from .trainer_rom import OUT, load, next_byte, require, rom, save

# All three sequences start with ACC zero on the proposed route.
# Treat loader success, reader entry and RAM contents as hypotheses.
READERS = (0x0F54, 0x10CD, 0x15F2)


def solve():
    image = rom()
    for pc in READERS:
        require(image[pc - 2 : pc + 2] == bytes((0x24, 0x31, 0x30, pc >> 8)), pc)
    require(image[0x6C7:0x6CB] == bytes.fromhex("f2 53 2e db"), "division guard")
    source = OUT / "dispatch.v"
    source.write_text("""module route(input [7:0] state, input [3:0] digit,
        input [15:0] reader, output [15:0] slot, output fallthrough);
      wire [7:0] index = 8'd0 + state;
      wire [7:0] low = reader[7:0] + 8'd2 + index;
      assign slot = {reader[15:8],low};
      // ST clears ACC, SUB A3.low sets W2 on no borrow, BW2 skips $06CB.
      wire [8:0] difference = {1'b0,8'd0} + {1'b0,4'hf,~digit} + 9'd1;
      assign fallthrough = ~difference[8];
    endmodule
""")
    commands = [
        f"read_verilog {source}",
        "prep -top route",
        "sat -verify -set digit 0 -prove fallthrough 0",
        "sat -verify -set fallthrough 0 -prove digit 0",
    ]
    queries = []
    for h in load("routes.json"):
        if h["pc"] in READERS and h["role"] == "L":
            queries.append((h["pc"], h["address"], routes.materialize(h)[41]))
    for h in load("media.json")["records"]:
        medium = routes.block.input_block(h["run"])
        queries.append((0xF54, h["address"], medium[41]))
    require({pc for pc, _, _ in queries} == set(READERS), "missing dispatch family")
    paths = []
    for pc, target, _ in queries:
        path = OUT / f"sat-{pc:04x}-{target:04x}.json"
        path.unlink(missing_ok=True)
        commands.append(
            f"sat -set reader {pc} -set slot {target} -show state -dump_json {path}"
        )
        paths.append(path)
    subprocess.run(["yosys", "-q", "-p", "; ".join(commands)], check=True, timeout=30)
    solutions = []
    for (pc, target, recorded), path in zip(queries, paths, strict=True):
        (signal,) = json.loads(path.read_bytes())["signal"]
        value = int(signal["data"][0], 2)
        require(
            signal["name"] == "state"
            and value == recorded
            and next_byte(pc, value + 2) == target,
            (pc, target, value),
        )
        solutions.append({"pc": pc, "address": target, "state": value})
    save("dispatch.json", {"conditional": True, "solutions": solutions})
    print(
        "Conditional dispatch solutions checked against recorded inputs", len(solutions)
    )


if __name__ == "__main__":
    solve()
