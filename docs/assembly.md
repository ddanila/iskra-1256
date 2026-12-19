# Iskra-1256 assembly

Write a program, inspect the ROM it generates and step through the machine one instruction at a time. The same C assembler runs on the command line and in the [DAC machine code lab](https://ddanila.github.io/dac/iskra-1256.html#machine-code).

**Learn** · [First program](#first-program) · [Machine](#machine) · [Language](#language) · [RAM](#ram) · [Projects](#projects)

**Look up** · [Instructions](#instructions) · [Firmware](#firmware) · [Diagnostics](#diagnostics) · [Debugger](#debugger)

## First program

[Open Count to ten in the lab](https://ddanila.github.io/dac/iskra-1256.html?lesson=02-count#machine-code). Press **Run**. Execution stops before the instruction at `done`. The watch for `COUNTER` should read `0A` at RAM address `0020`.

```asm
.reg counter, B0
.equ LIMIT, 10

start:
.loop:
    ADD      counter
    ADDK.ST  1
    ADD      counter
    XORI     LIMIT
    BNW1     .loop
done:
    JMP      done
```

The lab starts with zero-filled RAM and a clear accumulator. The first ADD selects the cell. ADDK.ST adds one, stores into that cell and clears ACC. Reading the cell again lets XORI compare it with LIMIT. A zero result sets W1. The conditional branch clears ACC on both paths. The final self-jump gives the debugger a stable stopping point.

Change LIMIT to 12, press **Assemble & load**, then **Run**. The result should now be `0C`. Loading starts a fresh machine. Editing alone leaves the previous one intact.

### Command line

Use a checkout with the pinned submodules, Make, a C11 compiler, Python 3.9+ and Node.js 20+. Run from the research repository root. The command builds the native encoder on demand.

```sh
git submodule update --init --recursive
make assembler
python3 tools/assembler.py lint examples/assembly/02-count.asm --strict
python3 tools/assembler.py assemble examples/assembly/02-count.asm -o build/asm/count
python3 tools/assembler.py symbols examples/assembly/02-count.asm
python3 tools/assembler.py xref examples/assembly/02-count.asm --json
```

The output prefix gives you a 16 KiB `.bin`, matching `.valid` byte map, annotated `.lst`, versioned `.map.json` and `.xref.json`. Keep the first two together. A zero at an unknown ROM address must still trap.

## Machine

The CPU fetches instructions from ROM. RAM stores data. Numbers below are hexadecimal.

```text
ROM reader offsets                    RAM addresses
0000 ─ power on                       0000 ─ decimal workspace
0100 ─ reset                          0018 ─ A0 … A7
       bank 0                         0020 ─ B0 … BF
2000 ─ bank 1                         0030 ─ other page-zero cells
                                      0100 ─ paged access via [An]
3FFF ─ last ROM byte                  0FFF ─ end of 4 KiB
```

The 8-bit accumulator ACC, two flags W1 and W2 (triggers ω1 and ω2 in the manual), RAM page register and ROM call-bank latch are separate. Arithmetic uses W1 for the low half and W2 for the whole byte. Logical operations set W1 for zero. Both cores model W2 as [the sampled carry](w2.md), which the manual leaves unspecified. See the [flag study](flags.md) for the limits of the hardware evidence.

| Transfer | Rule |
|---|---|
| JMP, BW1, BNW1, BW2 | The target and opcode share the same 256-byte ROM page. A numeric byte can denote the offset. A label denotes a full reader address. |
| CALL target | Push the next PC onto the 16-entry return stack. The bank latch supplies target bit 13. |
| BANK | Select the half opposite the instruction’s physical half. Consecutive BANK instructions in that half select the same bank. |
| RET | Pop the return address and restore the bank from it. |
| CALL13 value | Encode the low 13 bits explicitly when the bank is intentionally left to the running machine. |
| TABLE | Fetch a byte from the current ROM page indexed by ACC. |
| DISPATCH page | Use ACC to index the table immediately after the instruction. Combine the table byte with the supplied six-bit page. |

Sequential fetch wraps within the page. A two-byte instruction beginning at offset FF needs `--wrap`. Its operand occupies offset 00 on that page. Overlap is always an error. For a different page, move the destination or deliberately design a subroutine or dispatch. The assembler never inserts transfers or changes timing.

[Try a cross-bank call](https://ddanila.github.io/dac/iskra-1256.html?lesson=19-symbols#machine-code). Step through BANK, CALL and RET and watch BANK, PC and the stack.

## Language

Names use ASCII letters, digits and underscores, beginning with a letter or underscore. Dots separate name components. Names are case insensitive. A name can contain up to 47 characters after qualification. A semicolon begins a comment. UTF-8 comments are preserved.

`start:` defines a global label. `.again:` defines a local under the preceding global label. Reference it as `.again` in that scope or `start.again` elsewhere. Labels and constants can refer forward. Layout sizes and addresses must be known when used. Define register aliases before their first use.

| Expression | Meaning |
|---|---|
| `42`, `$2A`, `0o52`, `0b101010`, `'*'` | Five representations of the same byte. Character literals contain one printable ASCII character. |
| `$` | Current ROM output address |
| `lo(x)`, `hi(x)` | Low byte and next byte |
| `page(x)`, `bank(x)` | Bits 8–15 and ROM bit 13 |
| `sizeof(name)` | Declared byte count, one for scalar symbols |
| `(x + 1) * 2` | Checked signed 32-bit arithmetic with integer division |

From highest to lowest precedence, use parentheses and functions, unary minus and complement, multiplication/division/remainder, addition/subtraction, shifts, ordered comparisons, equality, bitwise AND, XOR and OR. Operators are `- ~`, `* / %`, `+ -`, `<< >>`, `< <= > >=`, `== !=`, `&`, `^` and `|`. Comparisons return zero or one.

| Directive | Effect |
|---|---|
| `.equ LIMIT, 10` | Define a constant |
| `.org $2100` | Move output and set the assumed call bank from the address |
| `.bank 1` | Declare the expected latch at a join. Emits no instruction. |
| `.byte lo(first), lo(second)` | Emit literal bytes |
| `.fill 8, $FF` | Emit eight known bytes |
| `.hole 8` | Reserve eight unknown ROM locations |
| `.assert sizeof(samples) == 4` | Fail if the expression is zero |
| `.kind 1` or `.kind 2` | Mark ordinary or reconstructed output |
| `.expect $2080, $0D` | Require an existing base byte before applying an overlay |

## Packed selectors

`.nibbles "697F 0B E0"` emits `69 7F 0B E0` in hex. Each pair gives
the high nibble followed by the low nibble. Spaces between pairs are optional.
The assembler rejects partial bytes, non-hexadecimal characters and empty
strings. There is no padding. See [the П7 arithmetic selector stream](../firmware/p7/39_scientific.asm).
The directive describes the packing. Each reader determines how the fields are used.

`.bcd "31 41 59"` produces the bytes $31 $41 $59. It requires decimal digit
pairs. Use `.nibbles` when a field contains a nondecimal digit. Neither
directive inserts a sign, scale, terminator or decimal point.

## Local register and constant names

Pair `.scope` and `.endscope` around a region where registers have a known
role. Aliases apply from their declaration until the matching end. Nested
scopes may reuse a name. The outer binding returns when the inner scope
ends. Keep each pair in one file and expansion block. Labels, RAM allocations
and macro definitions retain their ordinary visibility.

```asm
.scope
.reg column_index, A1
.equ row_width, 11
    ADD column_index
    ADDI row_width
    ST column_index
.endscope
```

Only `.reg` and `.equ` declarations become local. They emit no instructions.
The shared project frontend expands aliases before encoding and preserves
the source location of each instruction.

## Encoding text

The project assembler supports three explicit Unicode string directives.
Choose the one that matches the bytes a routine expects. All three emit
exactly one byte per character, with no terminator or length byte.

|Source|Bytes in hex|Use|
|---|---|---|
| `.bosgi "ПЕЧАТЬ"` | 70 65 7E 61 74 78 | БОСГИ display codes from Table 19 |
| `.iskra "ПЕЧАТЬ"` | F0 45 FE 41 54 F8 | П7 keyboard expansions and messages |
| `.iskra7 "ВЫВОД"` | 42 79 42 4F 64 | Trainer console spellings |

[Table 19 on printed p. 158](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=681)
says the display ignores bit seven. It assigns Cyrillic to $60–7E and Ъ to
$5F. The П7 [keyboard pool](../firmware/p7/03_editor.asm) reuses the Latin
codes for АВСЕНКМОРТХ. It sets the high bit for the remaining letters in
the Cyrillic row. The [trainer dictionary](../firmware/trainer/0a_tables.asm)
uses the same folding with bit seven cleared. These names describe specific
Iskra conventions. They make no assumption about a generic KOI-7 codec.

Use uppercase Latin and Russian letters, digits and display punctuation.
$24 displays ¤. A space inside the quotes is significant. Double a quote
to embed it. Unsupported characters, including Ё and lowercase text, are
errors. Use `.byte` for controls or deliberate byte variants.

```asm
prompt:
    .iskra "СЧЕТ "
    .bosgi "A, ""B"""
    .byte $0D, $0A
```

The shared project front end expands strings into byte directives before
the C assembler resolves labels. Disassembly preserves raw bytes where
the intended encoding cannot be determined.

## RAM

[Try the array lesson](https://ddanila.github.io/dac/iskra-1256.html?lesson=15-variables#machine-code). Allocation does not write RAM or emit startup instructions.

```asm
.ram $40, $7F
.var samples, 4
.var result = $42

start:
    ADDI     42
    ST       [samples + 3]
    ADD      [samples + sizeof(samples) - 1]
    ST       [result]
done:
    JMP      done
```

Fixed allocations take priority even when declared later. The allocator tries addresses in ascending order in the current inclusive range. Here the four-byte array cannot fit below `result`, so it occupies `$43–$46`. Each subsequent variable uses the first free contiguous space large enough for it. A new `.ram` directive changes the active range.

| Declaration | Use |
|---|---|
| `.reg count, B0` | `ADD count` selects physical register B0 |
| `.reg ptr, A2` | `ADD [ptr]` reads through A2 and the current RAM page |
| `.var total = $42` | `ST [total]` addresses a fixed byte directly |
| `.var table[16] = $80` | `ADD [table + 5]` reads a fixed array element |
| `.var scratch` | Reserve a single byte in the active range |
| `.var scratch, 8` | Reserve eight contiguous bytes |

Direct byte addresses must fit in page zero. Only A registers support indirection. A register and indirect forms support nibble selection where the instruction table specifies it. ADD and ST have direct forms. SUB has no direct form.

Automatic allocation below `$30` requires explicit `.ram $00, $2F, workspace` acknowledgement. Fixed declarations can intentionally name hardware work cells. The allocator cannot infer scratch space used by stock firmware. Review any overlay against the firmware first.

[Try paged RAM](https://ddanila.github.io/dac/iskra-1256.html?lesson=18-page#machine-code). To write `$0123`, store `lo(destination)` into A2, load `page(destination)` into ACC, execute PAGE, then use `ST [A2]`. The command-line flag `--kib` accepts 4, 8, 16, 32 or 64. The DAC lab uses 4 KiB.

## Projects

### When an operand is also executed

The project front end can verify a second entry inside a two-byte
instruction. In the [trainer](../firmware/alternate-paths.md), a call to
$0808 enters the low address byte of the preceding conditional.

```asm
.org $0807
    BW2 $0842
.overlap $0808
    SUB B2
    ADDK 4
```

The two statements must agree on $42. Put the directive immediately after
the owner and follow it with a standalone instruction using built-in
operands. The front end assembles that line separately and
rejects a hole, a data owner, an address mismatch, a page wrap or a
different encoding. The one-byte entry above needs no additional space.
The next instruction starts at $0809. A two-byte ORI, ANDI, XORI or ADDI
can also share its opcode. For example, `.overlap $0950` after the jump
at $094F lets `ORI $57` reuse $22 and supply $57 at $0951. Only use
this form with evidence for both entries. A possible branch alone leaves
the operand intact.

With `CALL13` the low byte must also match the **next instruction**.
The trainer uses both bytes again on the ordinary path.

```asm
.org $38B3
    JMP $3809
.overlap $38B4
    CALL13 $0924
    ADD [$38]
```

The resulting bytes are `2F 09 24 38`. The two middle bytes encode
the call. In bank one the destination is $2924. Changing either
neighbor can invalidate the shared instruction. The assembler
checks the following opcode independently and rejects a data byte
in its place. [Follow the measured path](../firmware/trainer-position.md#the-instruction-between-two-instructions)
to see which registers it writes.

### Files and expansion

[Try a macro](https://ddanila.github.io/dac/iskra-1256.html?lesson=16-macros#machine-code) or [open a two-file CRT program](https://ddanila.github.io/dac/iskra-1256.html?lesson=17-library#machine-code).

```asm
.macro send character
    ADDI     character
    CALL     put
.endmacro

.equ STARS, 3
start:
    ADDI     5
    XCHG
    IO
    ANDI     0
.if STARS > 0
.repeat STARS
    SEND     '*'
.endrepeat
.else
    SEND     '-'
.endif
done:
    JMP      done

.include "lib/crt.inc"
```

Save the example beside the [lib directory](../examples/assembly/lib/crt.inc). A macro takes comma-separated arguments and substitutes whole parameter tokens. Parenthesize expression arguments when needed. Declare the macro before calling it. Put a label on its own line before a call. Local labels in each expansion get unique names. Use a global routine label before a local loop.

Includes are relative to the importing file and must stay within the entry file’s directory tree. Conditional and repeat counts use previously defined constants. Cyclic includes, recursive macros, expansion beyond 32 nesting levels and projects of 1 MiB or more are rejected. The browser workspace uses `main.asm` as its entry and a JSON object mapping relative names to source text for **Save project**.

## Instructions

Use the [instruction tables](assembly-reference.md) to look up all 44 documented families, covering 244 byte encodings. Each row gives the ASCII spelling, Soviet equivalent, addressing form, effect and nominal time from 3.030.002 ТО. The functional CPU counts instructions. The timings are reference values.

The CPU accepts six [experimental aliases](undocumented.md). Default disassembly preserves them as raw bytes. Pass `--experimental` or tick **Experimental mnemonics** to use their names. The remaining six encodings stay guarded.

## Firmware

Recover a symbolic program with its source map.

```sh
python3 tools/assembler.py disassemble build/asm/count.bin --valid build/asm/count.valid --symbols build/asm/count.map.json -o build/asm/read
python3 tools/assembler.py assemble build/asm/read.asm -o build/asm/rebuilt
cmp build/asm/count.bin build/asm/rebuilt.bin
cmp build/asm/count.valid build/asm/rebuilt.valid
```

The disassembler uses the supplied instruction starts, names, registers and variable locations. A binary alone cannot recover comments, macro boundaries or original identifier names. The generated cross-reference file lists control transfers. Supply `--firmware p7` or `--firmware trainer` for [reviewed names](../firmware/symbols.json) and `--flow` for measured roles and transfers.

Run the native profiler and round-trip checks with the [restored catalog](../README.md#native-firmware-research). Only the browser check needs WASI.

```sh
make firmware-listings RESTORED=1
make check-browser RESTORED=1 WASI_CC=build/sdk/bin/wasm32-wasip1-clang
```

Inspect `build/asm/p7.asm`, `trainer.asm` and `sparse.asm`. Each uses the
reviewed names and instruction boundaries. The first two mark retirements
from their execution profiles. A `source` marker means that the instruction
comes from the reviewed assembly without a retirement in that profile.
Sparse П7 omits reconstructed bytes and has no execution profile.
Uncertain banked calls keep CALL13. An alias inside an instruction is
declared with `.equ`. A table read can share an operand. For the two
mixed-provenance calls or immediates, `.expect` checks the retained byte
against the base image. The build compares all starts, bytes and validity
flags after reassembly.

The [handwritten П7 reconstruction](../firmware/p7.asm) supplies 455 experimental bytes. It checks retained operands at 2080 and 2280 and preserves 15,872 retained bytes and 57 holes. The audit uses emitted fragment origins. To try the [overlay lesson](https://ddanila.github.io/dac/iskra-1256.html?lesson=08-p7#machine-code) locally, provide `--base build/functional/p7.bin --valid build/functional/valid.bin`.

## Diagnostics

```sh
python3 tools/assembler.py lint examples/assembly/15-variables.asm --json
python3 tools/assembler.py format examples/assembly/15-variables.asm --check
python3 tools/assembler.py format examples/assembly/15-variables.asm --write
```

Lint emits file, line, column, code, message and available expansion locations. Fix the earliest error first. Recovery can cause secondary errors. Warnings are advisory unless you pass `--strict`. Suppress a specific warning with `--disable W100` or a comment `; lint-disable W100` on the same or preceding line.

| Code | Check |
|---|---|
| E1001 | Include, macro or conditional expansion failed |
| E2000, E2001 | Syntax, range, layout or symbol error |
| E2103, E2104 | Branch outside current page or call outside assumed bank |
| E2200 | Invalid RAM declaration, register or variable use |
| E3001, E3002 | Unsafe formatter change or failed overlay expectation |
| W100, W103 | Unused symbol or repeated directive |
| W104, W105 | Repeated numeric RAM address or suspicious retained-cell store |
| W201, W202 | Invalid transfer destination or no static path from startup |
| W203, W204 | Possible stack exhaustion or fall-through into an operand or hole |
| W205, W206 | Wrapped operand or inconsistent incoming call bank |
| W301, W302 | Overlay missing an expectation or changing unguarded retained data |

Control-flow warnings describe possible paths. Indirect dispatch, alternate entry points and data-dependent execution limit static analysis. The formatter uses four spaces, uppercase mnemonics, lowercase directives and aligned comments. It preserves symbol spelling and numeric bases. Without a flag it writes to standard output. It reassembles both versions and checks a second formatting pass before accepting edits.

## Debugger

1. Open the [lab](https://ddanila.github.io/dac/iskra-1256.html#machine-code). Choose standalone, either stock image or a temporary overlay. Press **Assemble & load** or **Load firmware**.
2. Enter hexadecimal breakpoints or names such as `START.LOOP, DONE`. A breakpoint stops before execution. **Step** retires one instruction. **Reset** restarts the loaded ROM.
3. Open **Assembly reference & symbols**. Filter by name and select a definition or reference. Inspect the watches and the RAM or ROM viewer. Click a diagnostic to jump to its source.
4. Use **Disassemble ROM** to inspect and save the current merged image. The letter U denotes a temporary user byte. The recovered source treats it as an ordinary byte.
5. The trace retains up to 256 retired instructions. The lab has its own CPU, memory, CRT, empty cassette and immediate printer. Export your project before reloading the page.
