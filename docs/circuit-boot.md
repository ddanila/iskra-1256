# Independent 4 KiB circuit boots

The C edge model fetches each instruction from the ROM and advances the
sequencer through half cycles, RAM service and peripheral replies. Its link
line excludes the functional CPU. The playable museum still uses the fast
core. Both engines use the same keyboard and screen components. This
comparison checks CPU behavior with modeled peripherals.

| Zeroed RAM | Armed PC / instructions | Contact / code | CRT bytes | Rearmed PC / total | Additional bus accesses¹ |
|---|---|---|---|---|---:|
| Guarded П7 | 183A / 9,958 | S2 / 01 | 3A 31 | 02BA / 12,301 | 12,701 |
| П10 + П9 | 0F10 / 745 | S100 / 63 | 03 then ` PROGRAM ` | 0F10 / 3,016 | 2,954 |

¹ Operand, table and RAM events beyond opcode fetches. Counts exclude
the final waiting instruction. The terminal sends exactly one press and
release after an armed wait. Poll detection requires a repeated PC and,
for the trainer, two successive five-instruction gaps. An armed blocking
keyboard read also qualifies. The expected PCs and screen bytes are
assertions in the comparison tool, never inputs to the edge executable.

## Reproduce

From the repository root with the pinned submodules initialized, run

```sh
make circuit-boot FIRMWARE=trainer
make circuit-diff circuit-matrix
make circuit-memory circuit-dispatch circuit-io
make circuit-report RESTORED=1 WASI_CC=/path/to/wasi-sdk/bin/clang
```

Omit FIRMWARE to run both. The last target includes the full
[CPU report](accuracy.md) and needs the [museum inputs](../README.md#museum-browser-build).
Raw traces and JSON are in build/circuit. The browser report includes the
ordered terminal events, input and trace SHA-256 digests and all 78 outcomes.
For example, reproduce the П7 trace alone with

```sh
cat build/functional/p7.bin build/functional/valid.bin | build/circuit/edge p7 1 0 1
```

Input is the 16 KiB image followed by its presence map. Arguments select
image fixture, seed index, Reset stage and verbosity. R records contain
hexadecimal PC, opcode, successor, accumulator and known mask, W1 and W2
(0 unknown, 1 low, 2 high), RAM page and mask, bank, SP, live stack mask,
normalized return address at top, address latch, armed/request/ready,
input, output and cumulative edge count. Remaining fields give kind,
address, data, mask and known bits. Kinds 1 through 4 are operand, lookup,
read and write. Add four for an absent transaction. B records carry
device, command, output, status and input. D gives PC, byte, width, height,
cursor, bell count and the entire screen in the raw trace. K gives key
code and keyboard flags. I gives PC, decimal retirement count and flags.
S gives PC, bus, counts and stop reason. On a difference inspect
difference.json and the native state.bin replay snapshot at the last
available retirement. The snapshot is specific to the C build.

## What agrees

The harness compares ordered records including known state, masks, stack
top, terminal traffic and all screen cells at every display write. Edge
counts have no instruction-level equivalent. Initial W latches remain
unknown for 1 and 9 retirements, respectively. RAM page is unknown for 2
and 86. The tool pins those prefixes. Logical operations leave W2
unspecified (3.030.002 ТО, appendix §1.7). The trainer has 111 different
samples in those intervals. A branch consuming that value fails the test.

The manual ties W1 to Ответ ВВ (§1.9). At 1854 П7 selects absent device
zero four times. The fast CPU previously returned W1 high. Both engines
now separate timeout from an answered zero status. The next logical
operation replaces W1. Three extra wait calls per transaction leave the
trace unchanged. Removing all devices prevents both boots. Removing the
П7 reconstruction stops at reader offset 216A. Removing the trainer
opcode, operand or slot at 0003–0005 stops on the respective missing byte.

## Hypotheses and limits

The default research profile remains conservative. The named
`iskra_circuit_boot()` settings extend the [flag trials](flags.md) with
the FC/E0/D0 address biases, released-high bus, empty expansion timeout,
read-plus and preset K paths. The experiment switches are in machine.h.

- `fields` selects reversed physical nibble enables and right-justifies
  reads. `subtract` selects the П3 subtract path.
- `indexed_rom` uses П6 M2 preset for 26 and 30. The former restores AP
  after the lookup. The latter adds the accumulator and carry-in to the
  page operand address within the current page, then loads target low
  byte, page and bank. Save latches and strobe placement are provisional.
- `peripheral` enables exchange, poll and command. Device 1 preserves an
  unread interrupt on a repeated read. Device 5 acknowledges immediately.
  Device service freezes the CPU until reply. No physical wait length,
  raster timing or refresh rate is inferred.
- `retire` marks the completion boundary and guards unlisted opcodes
  except the experimental 39 alias. Unknown conditions still stop.

SystemVerilog independently exercises 1,024 RAM transfers, 65,536 pairs
through П3 subtraction and indexed П6 presets, and 35 + 68 I/O events
from the reference runs with delayed acknowledgment. The HDL checks
components. Only the C edge model performs the complete circuit boot.

The matrix uses unknown RAM, 00, FF, AA, 55 and xorshift seeds 1–8.
For each seed the cold run includes the key. Immediate Reset starts at
the Reset vector before initialization. Reset after run preserves RAM
from a separate run to the first wait or stop. Both Reset stages end at
the next wait or stop without injecting a key. All cold and post-run
trials reached a wait. Immediate Reset reached a wait in 9 of 26 cases,
hit an unknown condition twice and exhausted the 50,000-instruction or
1,500,000-tick bound 15 times. A wait alone does not establish a correct
screen or initialized workspace. Only the two zero-filled cold runs gate
the boot claim. See [open questions 71–74](open-questions.md).
