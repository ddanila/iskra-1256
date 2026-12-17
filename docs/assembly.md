# Iskra-1256 machine code

The shared C assembler and instruction decoder live in dac-emulation under
`machines/iskra1256`. The functional CPU executes their opcode families.
The hardware circuit decoder stays separate. The independent transcription
of 3.030.002 ТО, printed p. 44 table 12, is in tools/logic_manual.py.
`make assembler` emits build/asm/isa.tsv with the 44 families expanded into
244 documented bytes, addressing forms, effects and manual times in µs.
The times are reference values. The functional CPU counts instructions.
The CPU accepts six [experimental aliases](undocumented.md) by default.
Listings preserve their raw bytes. Pass `--experimental` to assemble or
disassemble RET.33, PAGE.37, DISPATCH.38, BANK.39, BCDADD.3D and
BCDSUB.3E. A question mark marks inferred Soviet labels. DISPATCH.38
takes a page operand from 00 to 3F. Example programs 09–14 each use
one alias. Selecting one in DAC enables **Experimental mnemonics**.
Assemble and load to apply a change to this checkbox.

## Reproduce

```sh
make asm-test
python3 tools/assembler.py assemble examples/assembly/11-alias-38.asm --experimental -o build/asm/dispatch
python3 tools/assembler.py assemble examples/assembly/03-hello.asm -o build/asm/hello
python3 tools/assembler.py disassemble build/asm/hello.bin --valid build/asm/hello.valid -o build/asm/read
make firmware-listings RESTORED=1 WASI_CC=build/sdk/bin/wasm32-wasip1-clang
make check-browser RESTORED=1 WASI_CC=build/sdk/bin/wasm32-wasip1-clang
```

Use a local WASI SDK compiler path. Firmware listings run the catalog profiler.
build/asm/{p7,trainer,sparse}.asm are rebuildable sources. The corresponding
.bin and .valid files must match all 16,384 bytes of each input pair.
.map.json records symbols and source lines. .lst shows bytes, addresses,
provenance, ASCII and Soviet notation. Retain the validity map with a binary.
Zero-filled holes must trap. The generated images stay outside Git.

The profiler marks retired opcodes, their page-wrapped operands, indexed
TABLE and DISPATCH reads, and observed control transfers. Listings combine
these with fall-through and page branch inference from power and reset.
Inferred labels do not establish routine semantics. Untested banked calls
are not resolved by guessing a bank. Conflicts and unclassified bytes stay
literal. Sparse П7 gets static analysis alone because the measurements use
the functional reconstruction.

## Source language

Addresses are physical reader offsets from $0000 through $3FFF. Execution
starts at zero. Labels end in a colon. Names are case insensitive. A
semicolon starts a comment. Numbers are decimal, $hex or 0o octal.
Expressions support parentheses, unary minus and + - * / with integer
division. Layout expressions must be known on the first pass.

- `.org address` sets the output address and assumed call bank. `.bank 0`
  or `.bank 1` declares the latch at a control-flow join without emitting code.
- `BANK` selects the opposite half relative to the instruction address.
  `CALL target` checks the physical target against the assumed bank.
  The assembler assumes a returning call restores the caller bank.
  `CALL13 $1234` encodes only the low 13 bits. No implicit BANK is inserted.
- Page branches take an absolute label or numeric low byte. Two-byte
  instructions at offset FF require explicit --wrap. The operand then
  occupies offset 00 on the same page. Overlaps always fail.
- `ADD B0` through BF access RAM 20–2F hex. A0–A7 access 18–1F.
  `ADD [A0]` uses the indirect address and RAM page. `ADD [$42]`
  accesses a direct byte. .L and .H select nibbles. K constants are 1–4.
- `.equ name, expression`, `.assert expression` (nonzero), `.byte a,b`,
  `.fill count,value`, `.hole count` and `.kind 1` (retained) or 2
  (experimental) control layout and verification. `.expect address,value`
  checks a known base byte before applying an overlay. Supply --base and
  --valid for a native overlay.

firmware/p7.asm is the guarded reconstruction source. The two retained
operands at 2080 and 2280 are checked against the dumps and left intact.
The native regression pins both pre-migration hashes. The result remains
15,872 retained bytes, 455 hypotheses and 57 unknowns.

Open **Machine code lab** in DAC for an independent worker. Load an example,
assemble and run to DONE, or select either read-only image. Overlay changes
are private to the lab. Reset restarts the loaded ROM. Loading the stock
image discards edits in memory. Breakpoints stop before execution. The
256-entry trace contains only retired instructions. The lab uses the 4 KiB
configuration, an empty cassette and an immediate printer.
