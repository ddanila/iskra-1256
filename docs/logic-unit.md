# Logic unit 3.030.002 ТО

[Комплекс вычислительный «Искра 1256». Устройство логическое.
Техническое описание](https://q.fractr.xyz/file/2764931/), Курская правда,
order 4555, 31.08.84. The supplied 507633-byte DjVu has 26 scans, often
two printed pages per scan. SHA-256
`f66d5ef0b0ae7899ac4dad9583640b95df43a9f60f10bb30e59fda7cc9c504c7`.
The original has no embedded text layer. Use printed page numbers below.
The [original scan, OCR text and searchable copy builder](https://github.com/ddanila/iskra-1256-schematics/tree/40e49b3/Документация/3.030.002%20ТО)
are pinned under `third_party/schematics/Документация/3.030.002 ТО`.
The instruction appendix has been checked by hand. Verify other OCR
against the images, especially diagrams and signal names.

Section 1.2 names the processor manual 3.050.187 ТО and the individual
circuit drawings. The system manual 1.320.118 ТО describes the larger
installation.

## Hardware and execution

* Printed pp. 3–5 (§§3–4) specify 6 MHz, 8-bit and 4-bit operations and
  instruction times in microseconds (table 1). The note on p. 5 adds
  1 μs for RAM refresh after continuous RAM accesses over 46 μs.
  Instruction counts alone do not measure elapsed time.
* Section 4.2 lists the common logic, control and ROM interface boards,
  including 3.055.150. Item 7 distinguishes the memory configurations
  of executions 1–7 and 8–9. This supports a common ISA with different
  ROM provision. It does not identify a particular dumped board's host,
  the wiring of X1:30, or a software bank switch between images.
* Printed p. 7 (§§5.7–5.9) distinguishes initial setup at page 0,
  cell 0 from Reset at page 1, cell 0. Both clear the accumulator.
  The functional entries 0000 and 0100 agree. Initial carry and RAM
  contents require separate evidence.
* Appendix 1 pp. 36–37 specifies 64 ROM pages of 256 bytes, 16 RAM pages
  expandable to 256, and up to 16 return levels. The printed addresses
  are **octal**. In hex the three decimal registers occupy 00–07, 08–0F
  and 10–17. The manual's A cells occupy 18–1F and В cells 20–2F.
  The RAM page register participates only in indirect addressing.
  A 16-level depth alone does not establish stack overflow behavior.
* Pages 40–43 define branch conditions, the I/O reply timeout (5 μs),
  packed decimal operations, calls, returns, lookup and dispatch.
  Page 43 describes УСП as complementing the page-bit latch.
  Scan 24 contains the execution chart (appendix 3) and block diagram
  (appendix 2). Use the chart for future comparisons with the HDL.

[The control signal tables](control-signals.md) give the strobe conditions
of printed pp. 14–17.

## Reset and missing answers

Section 6.8.5 (p. 27) combines three sources into one setup signal: the front
НУ button, the test bench and the НУ line of the I/O bus. Reset on the keyboard
uses that line and takes effect only when no memory call is in progress.
Section 6.8.4 starts a counter on every memory or device call. If no answer
arrives within 5 μs it releases the processor. The manual does not say what
the data lines carry then.

## Cassette interface

For the П12 cassette board 3.055.146, read §6.9 on pp. 28–35.
Table 10 (scans 16–17) gives the hexadecimal command codes. $0B
takes a motion code, $0F supplies extended status and $04 polls
the unfinished request. The information and state lines are separate.
On a read, $0C seeks the separator before $0D requests a byte.
Status three reports a framing fault. An unanswered request is a
[processor timeout](circuit-boot.md), a different condition.

Section 6.9.3 (p. 33) gates the input bus with the third command
bit. In §§6.9.9–11 and table 11 (scan 18), the forward direction
selects bits 2…9 of Рг2 for ordinary data. ВУС selects the extended
status instead. Compare the [trainer block](../firmware/trainer-block.md)
at $1F53, $1561 and $158F. On writes, table 10 specifies 5.5 ms for
the first request and ties the next completion to the preceding byte.
Section 6.9.16 specifies 100 μs pulses with a 500 μs period.

| Point | Documented behavior | Source |
|---|---|---|
| Motion codes after $0B | $04 record forward, $0C play forward, $0D play backward, $0E and $0F wind forward and back, $00 and $08 stop recording and playback. The reply is always 2 | Table 10, item 3 |
| Start of a zone | A separator, then ten erased bits, then the first byte. 5.5 ms is eleven bit periods | Item 4 |
| Next byte | Accepted when the preceding one is on tape. Without another $09 the board finishes the current byte and keeps erasing | Item 5 |
| Fault, status 3 | The first pulse of a zone is not a separator, or the separator after a byte is not the tenth pulse. The board checks nothing else | Item 8 |
| Extended status, bits 1–8 | Ready, start reached backward, end reached forward, moving, write protected, marker bit, start marker while moving forward, end marker while moving backward | Item 9 |
| End of tape | The optical marker, or no reel pulse for about 300 ms | §6.9.14 |
| Data register | Рг2 holds the byte offered to the processor. $0F switches the output to status without disturbing it | §§6.9.10–11 |

The ninth position of a word is therefore the **marker bit**. The board
returns it in the extended status and does not compare it with the data.
[The recovered recordings](../captures/cassettes/recovered/README.md#how-the-tracks-fit)
show the same framing, with the low data bit first and the marker bit zero.
Any checksum belongs to the firmware.

The byte experiment varies the number of busy polls independently of
these durations.

## Table 12 and the measured workloads

Scan 23, printed p. 44, left half rotated clockwise, is the binary
encoding table. [The transcription](../tools/logic_manual.py) records
the fixed prefix and variable low bits of each visible row.

The text states **45** micro-operators in §3.4 and on p. 37. We count
**44** rows on p. 44 (24 left, 20 right), covering 244 possible byte
encodings when variable fields are expanded. The [profiled workloads](isa-profile.md)
(`make isa-profile RESTORED=1`) together exercise 214 of these bytes. Each of the
three workload groups (П7, FORTRAN, ALGOL) reaches all 44 visible rows.
No observed opcode is outside the table. The other 30 listed encodings
and individual operands, data paths and flag conditions remain separate
coverage questions. Do not equate reaching a row with correctness.
Nothing here assigns [an unlisted encoding](undocumented.md) to the missing
45th operation.

## Rules checked in the shared core

Both firmware configurations use the following rules since
[core ad470b89](https://github.com/ddanila/dac-emulation/commit/ad470b89).

1. **Latched stores, 58–5F.** Page 39 §1.5 retains the cell address
   and writes to page zero. The test follows an indirect access on
   another page and checks both destinations. None of the 15,180,137
   П7 stores or 851,521 trainer stores tested this distinction.
2. **Packed decimal, 35 and 36.** Pages 41–42 §1.10 limit the operand
   length to eight bytes minus the offset. The core leaves higher bytes
   untouched, applies the rounding unit on addition or subtraction
   when bit 7 selects it and propagates the final carry to the flags.
   Bit 7 was set 47,538 times on П7 and 413 times on the trainer.
   Across the original 76 sessions the visible screens and printer output stayed
   unchanged. The instruction counts changed. Circuit-level validation
   of carry timing remains open.
