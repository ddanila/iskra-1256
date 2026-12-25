# Functional Iskra-1256

The guarded instruction model boots П7 from reader offset zero, runs the
firmware initialization, emits a colon on device 5 and waits for the
keyboard at `183A`. It depends on 455 reconstructed bytes. Every example
below enters through 007-30 contacts. The firmware parses and stores the
statements, performs the arithmetic, formats the numbers and writes the
display. The host supplies no compiled program, results or register state.
RAM defaults to 4 KiB and is [configurable](media.md).

## Run

After `make sources`, use `make play`. Enter one line at a time.
Enter sends ПУСК automatically except for ЛИСТ, which acts immediately.
Ctrl-D exits. Host input and machine echo are both visible on a terminal.

```text
LIST
36*8.25+35 SQR=>A00
A00*2=>A01
```

The first command reports 2912 free bytes. SQR takes the square root
of 35. The displayed sum is `302.91608`. The next expression reads the
stored value. Use `=>` or `⇒` to assign a result. Spaces outside quoted
strings are ignored. The command keys have ASCII aliases.

| Key | Alias | Use |
|---|---|---|
| ЛИСТ | LIST | Check free memory |
| СБРОС | CLEAR | Clear the stored program |
| № | # | Start a numbered statement |
| ПЕЧАТЬ | PRINT | Print values, e.g. `#PRINT(A00,)` |
| СЧЕТ | RUN | Execute, optionally from a numbered statement |

`make demo` types [the five-line program](../examples/figure32.txt) from
the [museum programming appendix](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=681),
§§5.4.3–5.4.4, printed pp. 50–51. The program and commands are transcribed
as printed. The initial СБРОС clears the machine. The fifth line zeroes
A00 after printing. Starting the same program at line two then skips
the assignment of 10 to A00.

| Check | Device 5 output |
|---|---|
| Figure 5, p. 12 | `= 302.91608` |
| Figure 31, СЧЕТ 1 | `10.000000 22.000000 8.1830695` |
| Figure 32, СЧЕТ 2 | `0.0000000 22.000000 7.6912861` |

[Figure 28](../examples/figure28.txt) is the four-line version. The
[museum archive](museum.md) contains the figures in 681.pdf, scans
25–26.

## Evidence and bounds

`make functional` exports a guarded pair under `build/functional/`.
`p7.bin` is meaningful only with `valid.bin`. A validity byte of 1
identifies one of 15,872 surviving bytes under the [A6-low hypothesis](p7.md).
A 2 identifies one of 455 experimental bytes in [the assembly source](../firmware/p7.asm).
Zero marks one of 57 unknowns. The core stops on unknown opcode, operand,
table and dispatch reads. Never program this experimental image into a PROM.
The archived reads and sparse HEX exports remain unchanged.

| Reader offsets | Hypothesis and evidence |
|---|---|
| 2049, 204A | Provisional returns for small line numbers and output cleanup. Side effects unknown. |
| 204B, 207B, 20C0 | Enter ЦИКЛ and compare the updated counter with the limit using the step sign. Follow the stored exit or repeat pointer. See Д15 test 1 and the descending accumulator regression. |
| 20EA, 20EF, 21CE, 21EC | Use surviving direct and computed branch routines. Check for pending subroutine returns at statement end. Д15 tests 1, 2 and 7 exercise these paths. |
| 216A, 21E7, 22C7, 22E4, 22F3, 23E3 | Reposition the program tail, edit and redisplay a line, and restore the program start. Д15 test 4 exercises insertion, deletion and editing. Power also enters 216A. |
| 22C0, 23C7 | Compare the saved string length pointer with B7 at the closing quote. Empty strings run cleanup at 3400 and report error 32 via 13D1. |
| 2140, 215E–2169, 21FA | Compile ВВОД М. At grammar cursor 2740, R1=0 means no count. Skip A8 by advancing B0 and decrementing R9. At 2745 save start presence in RAM 58. Derive end presence from RAM 06 and assemble R5 (count 1, start 2, end 4). |
| 20DE, 20E0, 20E4, 20E6 | [Logical cassette transfers](media.md) dispatch А and П in both directions. Numeric output remains guarded at 22F1. |
| 20E2, 2067, 205C | Dispatch input through 3757, supply count minus one to 32F4 and report a missing end delimiter via 13CC (37). See appendix 681 p. 97. |
| 20FB | Report error 7 via 13EA when 20A3 sees a negative index result. Rejecting every negative step would break Д15 test 6 (И04 descends from 53 by 4). Compare Table 16 p. 145. |
| 21D8, 2153 | Keep the memory exhaustion entry from 2A04/2A0F free for cleanup and error 2 via 0713. The end check at 21D1 uses a relocated helper at 2153. |
| 207E, 20ED | Complete a call through the surviving byte at 2080 to 180D. The two-byte PRINT slot in the 1550 dispatch calls the surviving formatter at 3416. |
| 217F | Load R6 before the surviving register restore at 2180. |
| 21C0, 21C7 | Complete the line pointer update and advance the counter, or start immediate execution at the current end of the program via 151D. |
| 21D1, 21E2, 21E5, 21F5 | Compare R13:B7 against R10:R12, return to the warm prompt, initialize RF for the next statement or dispatch a command. RF needs resetting after PRINT for a following variable read. |
| 226C, 23EC, 23F5 | Select the device and loop over the surviving buffer reader and sender at 30C2 and 3144. Restore the saved cursor via 3DA7 before clearing the buffer. Placement of the loop is conjectural. |

### Conversion and expression regressions

* At 20C6 the result exponent 40 denotes zero. Testing bit 6 alone
  would treat differences smaller than one as equality. Mask the
  step sign before combining it with the result, then use the pointer
  skip at 2053. The p. 86 loop stops after 1.2 with a limit of 1.3.
* At 3860 the compiler calls 23F9 when an exponent beginning with 2
  continues. Advance B0 and decrement R9 by four to skip the two rewinds
  and the square replacement at 2E0E–2E11. Without this, `2^210`
  becomes `22 18 22 30` in the program buffer. With it, the buffer retains
  the three exponent digits and reaches the p. 104 overflow path.
* 205F calls 041F for the numeric index. 2067 checks the requested span
  against B0 for both variable types. The string span uses 32F4. The
  tests at $2241, $2246 and $2258 read A4.H for format and direction.
  In 126 baseline visits to $223F, ACC starts at zero and BD ranges from
  1 to 32. The store at $2240 puts the index in B4. The transfer advances
  BD at $227A. The possible call from $3630 has no baseline witness.
  2240 routes F03 through 3A26, 2CCA and the surviving decimal formatter.
  2340 continues the F02 digit loop from 2319, tracks the decimal point,
  skips leading zeroes, decodes signed exponents and reuses 2300 to store
  the result. 2381 and 23A5 decode signed one- and two-byte values.
  Binary F03 reaches a deliberate hole at 22FF. This address reflects
  the reconstructed dispatch. It does not identify an original entry.
  Malformed fields and precision beyond the checked examples remain open.

To inspect the run, use
`ISKRA_TRACE=build/figure32.csv python3 tools/console.py <examples/figure32.txt`.
The CSV samples before each instruction. Keyboard waits repeat a step.
Count distinct steps below the final instruction count. The trace
measures the exercised path only.

The native runner accepts hexadecimal key bytes on standard input.
Bit 7 holds shift for the contact. Standard output contains raw device 5
command 9 bytes. The Python transcript maps glyphs, retains shared Latin
and Cyrillic letter shapes and ignores screen clear. It does not render a
CRT cursor. The [compatibility runner](compatibility.md)
captures the screen separately.

`make boot-functional` checks unattended startup. `make boot` retains
the independent [circuit experiment](startup.md). The functional core
assumes zeroed initial RAM, a 16-entry circular return stack,
inferred nibble carry rules and
instant device responses. The [logic-unit manual](logic-unit.md) confirms
the A and В ranges at 18h–1Fh and 20h–2Fh respectively. It also
supplies the page-zero store, decimal length and rounding rules. The emulator keeps
a pending key on repeated read commands.
These assumptions still need circuit or hardware checks. Reset retention,
the full language, physical tape transport and the complete factory suite remain
unverified. The missing bytes cannot be authenticated from the two
mirrored reads.

The П7 museum adapter models S108 by retaining RAM, resetting CPU and device
state and entering the [0100 Reset vector](fetch.md) with X1:30 high.
The browser test checks that a stored line and an assigned value survive
at the prompt. Behavior during an edit or transfer and the physical reset
timing remain unverified. The [trainer audit](../firmware/trainer-startup.md#keyboard-reset-after-a-run)
separately pulses S108 at an idle boundary and records the first key read
by the restart path. ОСТАН uses the next armed poll. The worker yields
between instruction batches to accept the interrupt.

## Continuous execution

Run `make realtime-test` to replay the [motion probe](../software/motion.txt)
on a 4 KiB П7. The usual console yields to the host on an idle keyboard
read or repeated POLL. The probe switches to continuous execution at the
first wait after loading. Command 4 then returns status 1 while the
keyboard is armed. The interpreter can read that result, do more work
and check again. Unarmed contacts are lost. There is no synthetic key
to keep the program moving.

Without input the pair returns to the top before the obstacle. A 6 moves
it right so it passes the obstacle and reaches the last row. A 4 brings
it back. The top marker and obstacle should stay fixed. The
[runner](../tools/realtime.py) measures latency through the second X
written to device 5. It replays the accepted contacts at the same
retirement boundaries on the circuit model. The two runs share the
keyboard model. Agreement checks the execution path, leaving keyboard
electronics and physical timing open.

The clock uses tenths of a microsecond from 3.030.002 ТО, table 1.
The model rounds 6.25 μs per decimal byte once per instruction and uses
1.6 μs for an answered I/O instruction or 5 μs on timeout. It omits
RAM refresh stalls, variable response delays and CRT scanning. Absolute
deadlines carry the last instruction's overshoot into the next slice.
Use `make check-realtime-browser` with the [browser toolchain](../README.md)
to compare the same session in WebAssembly.
