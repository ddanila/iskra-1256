# Logic unit 3.030.002 ТО

[Комплекс вычислительный «Искра 1256». Устройство логическое.
Техническое описание](https://q.fractr.xyz/file/2764931/), Курская правда,
order 4555, 31.08.84. The supplied 507633-byte DjVu has 26 scans, often
two printed pages per scan. SHA-256
`f66d5ef0b0ae7899ac4dad9583640b95df43a9f60f10bb30e59fda7cc9c504c7`.
The original has no embedded text layer. Use printed page numbers below.
The scan is kept outside Git.

This is the logic-unit reference behind the processor manual 3.050.187 ТО.
It explicitly names that manual and the individual circuit drawings in §1.2.
The system manual 1.320.118 ТО describes the larger installation.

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

## Table 12 and the measured workloads

Scan 23, printed p. 44, left half rotated clockwise, is the binary
encoding table. [The transcription](../tools/logic_manual.py) records
the fixed prefix and variable low bits of each visible row. Run
[`make isa-profile RESTORED=1`](isa-profile.md) to compare the table
with executed instructions. This does not depend on OCR or the private
scan being present.

The text states **45** micro-operators in §3.4 and on p. 37. We count
**44** rows on p. 44 (24 left, 20 right), covering 244 possible byte
encodings when variable fields are expanded. The 68 П7 sessions and
the trainer sessions together exercise 214 of these bytes. Each of the
three workload groups (П7, FORTRAN, ALGOL) reaches all 44 visible rows.
No observed opcode is outside the table. The other 30 listed encodings
and individual operands, data paths and flag conditions remain separate
coverage questions. Do not equate reaching a row with correctness.

## Checks still needed

1. **Latched stores, 58–5F.** On p. 39 §1.5 the retained cell address is
   used on page zero. The functional core currently retains the entire
   address. Across 13,555,337 such stores on П7 and 851,511 on the trainer,
   none followed a retained address outside page zero. A directed test
   should follow an indirect access on a nonzero page with this store
   and check both possible destinations. Existing workloads cannot
   discriminate these behaviors.
2. **Decimal rounding, 35 and 36.** Page 42 identifies accumulator bit 7
   (MSB) as a rounding control and describes an extra unit when the
   least significant byte participates. The functional decimal helper
   currently uses only bits 0–3. Check bit 7 against the arithmetic
   circuit and the chart, including carry sampling on subtraction.
   The bit was set 45,945 times on П7 and 407 times on the trainer,
   across 31 sessions. In a separate experiment the initial carry in
   `decimal()` was set to +1 for add or −1 for subtract when bit 7 was
   set, otherwise zero. All 31 sessions produced the same display and
   printer streams as before, including both calibration runs. This does
   not test internal state equivalence or settle the rounding rule.
3. **Unlisted alias.** The functional model accepts 39 as an alias of
   УСП (31). The table shows 31 only. Neither workload uses 39. There
   is no evidence here to assign it to the missing 45th operation.
