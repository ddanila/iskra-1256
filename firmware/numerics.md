# Decimal storage and the scientific library

Open **Decimal arithmetic** in the DAC firmware browser for the source program,
CRT answer, actual RAM writes and selector sequence. Follow the individual
instruction links to distinguish storage precision from display precision.

## Two short formats

|Value|П7, ascending addresses|Trainer, six-digit real|
|---|---|---|
|0|40 00 00 00 00|00 00 00 40|
|−6|80 00 00 00 60|60 00 00 80|
|0.01|7E 00 00 00 10|10 00 00 7E|
|123.45|02 00 50 34 12|12 34 50 02|
|1/6|7F 67 66 66 16|16 66 67 7F|

Reverse the five П7 bytes before using the following rule. Read each digit
pair high nibble first. Bit seven of the final byte supplies the sign.
Subtract 128 from the remaining seven bits when they are at least 64.
This gives the decimal exponent of the leading digit. For example, 12 34
50 02 represents 1.23450 × 10². The six-digit trainer layout moves with
the declaration and program text. Both readers follow the assignment pointer.

**Zero needs a separate check.** The trainer stores 1E−64 as 10 00 00 40.
Only all-zero digits with this exponent encode zero. A negative literal
−0.0 gives 00 00 00 C0 and a negative zero display. П7 0ЗН returns ordinary
zero. Decoding the unverified П7 edge encodings remains disabled.

Compare **a-edge-4** and **a-edge-5**. The input literals 1.234565 and
1.234569 both store 1.23456. Division by six rounds the last stored digit
up in both machines. П7 prints 0.1666666 despite storing 0.16666667.
The trainer accepts 1E63, diagnoses 0117 when multiplied by ten, and gives
0127 for 1E−63 divided by 100. Both dialects exercise the same boundaries.

## Arithmetic in assembly

* [П7 addition](p7/16_arithmetic.asm) aligns groups before $167B. Carry
  inserts a leading one at $1683 and increments the exponent. The
  opposite-sign path can reach the decimal subtraction at $168F.
* [Trainer arithmetic](trainer/01_runtime.asm) enters the shared addition
  and subtraction path at $038A. Multiplication starts at $0302 with an
  exponent sum plus one before normalization. The digit work at $032A
  uses the packed addition loop. Division subtracts exponents at $0337
  and enters the divisor check through $0600.
* [Normalization](trainer/06_arithmetic.asm) at $0640 skips whole zero
  pairs by removing two exponent places. One leading zero costs one
  place and shifts the remaining digits. In the repeated subtraction
  loop $07A2 tests W2 after $07A1. The fall-through at $07A5 adds back
  the group. Follow counts for the same branch with different inputs.

## Comparing the original selector programs

The [П7 reader](p7/39_scientific.asm) starts at $39F0. The trainer fetches
through [page one](trainer/01_runtime.asm) at $01F5 and alternates halves
at $0930. To compare programs, subtract $3900 or $0103 from each observed
slot, then compare **every** ordered triple of relative offset, selected
half and returned digit. A run can revisit a slot. Only the low half
advances B5 in the normal sequence.

|Expression|П7 reads|ALGOL reads|FORTRAN reads|Ordered triples|
|---|---:|---:|---:|---|
|√9|61|61|61|Equal|
|√2|61|61|61|Equal|
|sin(9)|95|95|95|Equal|
|cos(9)|99|99|99|Equal|
|ln(9)|74|74|74|Equal|
|exp(1)|63|63|63|Equal|
|9 cubed|152|0|0|Different paths, same 729|

The trainer also exercises inverse trigonometric and hyperbolic functions.
The [constant columns](algorithms.md) explain the separate strided reads.
Equal selector streams establish a shared sequence for these inputs.
They do not identify a polynomial family or prove equal intermediate
precision. П7 SQR enters $3E7D, scales the two halves of the exponent
separately, combines the results at $3E90 and retains parity at $3E92.

## Five numerical discrepancies

Use the **search-1987** examples. Each original program, both subexpressions
and a replacement expression using the stored intermediate values are
independently replayed on the fast and circuit engines. Each replacement
reproduces the original stored answer exactly.

|Case|Replacement using six-digit results|ROM answer|High precision, approximate|
|---|---|---:|---:|
|17|SIN(42.9111)|−0.877775|−0.8777601583|
|19|0.785398 + (−0.756803)|0.028595|0.0285956681|
|231|SIN(−3.57891)|0.423511|0.4235013309|
|278|0.391857 − 0.32582|0.066037|0.0660395668|
|359|SIN(−28.2794)|0.00506603|0.0050815940|

The differences are consistent with limited intermediate precision and
cancellation. The replacement values come from separate assignments.
This experiment does not observe every internal register of the original
expression. No CPU rule, firmware byte or search tolerance changed.
The independent reference uses decimal sine and cosine series at 96-digit
working precision and an arctangent series with Machin's identity.

## Live data structures

In the machine-code lab load a stock firmware. Under **Live data structures**
choose a layout and set its breakpoint. Run and supply keys until the
breakpoint fires. **Show bytes** opens the same address in raw RAM.
**Open assembly** opens a separate source view.

|Stop|Verified interpretation|
|---|---|
|П7 $091D, $2C2B|BD:A7 after reading or immediately before storing a byte|
|П7 $17A0|A2:A1 points just beyond a five-byte short result|
|Trainer $2564|A0 is a descriptor when it matches ROM at $1600 plus the $68:$69 cursor|
|Trainer $3959|A5 indexes the stacked priority, A6 holds the incoming priority|
|Trainer $2156|$66:$67 points to the byte just read into ACC|
|Trainer $234D, $2351|$7E:$7F holds the converted dimension or index after any carry|
|Trainer $3E84|A1:A2 points to the sign and exponent after the three digit pairs when $5B is six|

Live interpretation is read-only. Running machines, overlays, arbitrary
programs, uncertain lengths, malformed digits and invalid pointers keep
the raw view. No general variable directory or full array layout is assumed.

Run `make firmware-numerics RESTORED=1` for the whole evidence chain.
The [numeric probes](../tools/numerics.py) check every short assignment
against its return pointer and round-trip the exact stored bytes. The
browser tests replay unmodified contacts in the lab WASM.
