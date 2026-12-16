# Open questions

One row per unknown that stops strict execution or a projection. Each row
doubles as a request to someone with the physical boards. Update the row
when a drawing, measurement or experiment changes it. The stops and
addresses come from `make boot-progress` at the revisions named in the
[progress snapshot](progress.md). Details live in the linked notes.

## Circuit unknowns

| # | Question | Drawing and pins | Candidates | Blocks | How to resolve |
|---|---|---|---|---|---|
| 1 | Source of the upper mux inputs for select 5 | П6 3.055.150 (1), D5–D8 pin 14 | Open (reads high on К155), or a source missing from the modeled subset | Word address of the `F0` access at power, 16 completions | Continuity from each pin 14. Compare variant (2) |
| 2 | Level of released address lines during a short access | П2 3.055.147, AMP8, AMP13, AMP14 | Pull-up, pull-down, undefined | Same access as 1 | Resistor bank fit and values on the board |
| 3 | Direction and width of the `F0`–`F7` transfer | П3 D5 write trigger, X6:20 to X4:28, D15 inhibit | Byte read, byte write, word | First memory transaction | Trace D5 inputs. Scope the write and width pins on `F0` |
| 4 | Read consumer | П5 D34 read strobe into П3 | Idle ALU (C in logic mode), plus asserted (arithmetic 9) | `NEED_READ_PATH`, hence W1 at `02CB` | Trace the D34 terms to the accumulator write |
| 5 | RSO contents at the first Reset store | П2 D9–D12, П5 D33 via X10:27 and X10:17 | Written on the power path, retained across Reset, written by Reset | `25 45` at `0102` | Find every `37`/`3F` before the store. Check for Reset write pulses |
| 6 | Initial accumulator and carry at Reset | П3 РгСМ, П4 D33.2, D24 presets | Cleared, preset, retained | Data of both Reset stores | Trace asynchronous sets and clears on Reset |
| 7 | Upper mux inputs for select 4 | П6 3.055.150 (1), D3–D8 pin 15 | Open, or untraced source | Group K (`58`, `6C`) data, M4 bits 2–7 | Continuity from each pin 15 |
| 8 | Destination and flag strobes for group K | П5 D3 into D8 and D14, X10:20 to П4 X8:19, D26/D29 | Accumulator write, flag write, neither | `0001 58`, `0108 6C` | Trace the distinct D3 terms |
| 9 | M2 source for the first I.t2 address load | П4 D27, D34 (+8) | Unknown | `4003 30`, `4100 30` with X1:30 low | Trace the TAB and PK terms |
| 10 | Installed ROM selection | X1:30, П7 J1 | High (entries `0000`, `0100`), low (`4000`, `4100`) | Which half boots | Read the jumper on the specimen. See [board evidence](p6.md) |
| 11 | Net 234 | П3 | Unknown | Timing decisions that depend on it | Trace on 3.093.356 |
| 12 | Service timing | П3 D15 delays, call to answer | Uncalibrated | Edge counts, the one-minute window | Scope call, answer and clock together |

## One capture that would settle several rows

A logic analyser on АП, РгМ, the clock and the memory call, answer and
write pins for the first few hundred cycles after power and after Reset
would answer rows 1–6 and 10 together. Record the board revisions
and the X1:30 jumper with the capture.

## Method questions

These do not need the hardware.

- **Completeness of the transcription.** "Lacks a drawn source" in rows
  1 and 7 cannot yet be told apart from "not transcribed". See the
  netlist item in the [plan](../PLAN.md).
- **Uninitialised RAM.** A three-valued power-on RAM will poison any
  sizing or test loop. Decide between unknown cells and several concrete
  seeds with a seed-invariant outcome before the first RAM loop.
- **Instruction table.** The 23 scanned manual pages under `build/` have
  no command table. Check whether a fuller technical description exists
  before deriving every mnemonic from the decoders.
- **Colon on the screen.** Locate the ROM code that sends the colon to
  the БОСГИ and list what it needs from П11. This bounds which rows
  above matter for the boot criterion.
