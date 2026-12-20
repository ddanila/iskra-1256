# What the next product executes

In [the first ENTIER example](alternate-paths.md#what-entier-does-with-a-negative-fraction)
the trainer raises a value to a power inside an integer conversion.
Change the number of digits before the decimal point and the return
from a product can enter another **instruction**, still on page seven.
The display may show the same error repeatedly. The product counter
survives that error.

Use D-RUN and DISPLAY from power on with 4 KiB. Replace the literal
in this ALGOL program with the values below. The [full input file](trainer-replays.json)
also records the lines left visible on the screen.

```text
BEGIN
REAL A;
A:=ENTIER(-1000000.01);
ВЫВОД(A)
END
```

| Magnitude | Index at $07D8 | First continuation | Products with first and last 0115 | Reports |
|---|---:|---|---|---:|
| 1000000.01 | 14 | [$0730](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=07D8&recording=fraction-million&step=135573#machine-code) | 10 and 252 | 31 |
| 1234567.01 | 14 | [$0730](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=07D8&recording=fraction-seven&step=135661#machine-code) | 9 and 251 | 32 |
| 100000000.01 | 12 | [$0702](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=07D8&recording=fraction-hundred-million&step=137117#machine-code) | 7 and 255 | 32 |
| 123456789.01 | 12 | [$0702](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=07D8&recording=fraction-nine&step=137205#machine-code) | 7 and 254 | 32 |

## An index can read a neighbouring instruction

$0949 calls [the alternate entry at $0808](trainer/06_arithmetic.asm#L703).
It subtracts B2 from zero, adds four and stores only the low digit
in A3. The headers $86 and $88 give indices $0E and $0C. The high
digit at $0F is zero, so the first decrement wraps to $FF and there
are 255 calls from $0836.

At $07D8 the index is added to $DA. The resulting byte selects a
slot on page seven. Dispatch reads an offset there, clears ACC and
continues on page seven. Nothing limits this index to the ordinary
entries.

* At $07E8 the opcode DISPATCH is $30. Enter
  [$0730](trainer/06_arithmetic.asm#L402) **after** the ADDK 3.
  Zero in ACC clears A1.high. Toggling bit three leaves $08.
  B3 is $FF. The loop adds the second group to the first 255
  times, discarding each carry beyond sixteen digits. One more
  decrement borrows and leaves B3 at $FF again.
* At $07E6 the page operand of the preceding DISPATCH is $02.
  Enter [$0702](trainer/06_arithmetic.asm#L336) **after** the load
  of A0 from B1. A0 still holds $FF. The high digit there is zero.
  Adding eleven produces no digit carry. The fill writes zeros to
  $FF…$F8 and stops with A0 at $F7, leaving $00…07 alone.

In both cases RET resumes at $0838. The [prediction checks](../tools/fraction-algorithms.mjs)
compare every packed addition with a decimal sum modulo 10¹⁶, or
every fill with the expected address and value. Compare the inner
255 additions on **one** visit to $0730 with the outer 255 products
across the whole calculation.

## Why an error does not end the loop

$0666 selects the error path when `(B2 + $C0) & $C0` is zero.
That includes $40 through $7F. Such a product bypasses $07D8.
A3.low is nonzero and A3.high is zero, so [the message lookup](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=0059&recording=fraction-million&step=152207#machine-code)
reads $4D from $0047. This is octal 115. $2143 sets the error flag
at $5E. The RET at $02FA still resumes at $0838. By $083F the
saved scale in A4 is $10 and becomes the next B3.

Compare [the last report on product 255](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=0059&recording=fraction-hundred-million&step=355167#machine-code)
with [the last one on product 254](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=0059&recording=fraction-nine&step=418035#machine-code).
The screen shows eight errors on alternating rows in both examples.
Count visits to the lookup to distinguish a short visible history
from the actual output. The loop finally leaves through $0835 and
$094B. $092B returns to $3A48 with the error flag set.

## When the same call does not reach a wait

These are [bounded recordings](../docs/firmware-audit.md#bounded-circuit-recordings).
The input generator and [period checks](../tools/trainer_fraction.py)
keep them separate from completed sessions. In the repeated cases
use **Next pass** to compare the same point in the two passes.
The comparison covers each retirement and memory access, and checks
the installed RAM, return slots and processor state at both starts
and the following boundary. There is no I/O within those periods.

* [**tail-columns**](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=05E6&bounded=tail-columns&step=134485#machine-code) uses
  −10000.01. Mode zero re-enters the selector at $0094. With stride
  eleven the columns $64, $6F, $7A, $85 and $90 lead to $9B.
  TABLE reads the ANDI mask at $059B and stores $07 at $0A.
  Further passes reach the BW1 opcode at $05CC. The loop returns
  to its state at step 134420 after 71869 instructions.
* [**tail-zero**](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=01F5&bounded=tail-zero&step=193438#machine-code) adds
  `X:=2.*3.;` before that assignment. B5 = $FF makes B5 + 3
  wrap to two. The reset offset at $0102 supplies a pair of zeros.
  [The digit choice](trainer/06_arithmetic.asm#L1066) toggles A4.high
  between eight and nine. Only a change to zero would take the low
  digit and increment B5. From step 193680 the period is 242.
* [**tail-link**](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2919&bounded=tail-link&step=190023#machine-code) uses
  `X:=1+2;` before ENTIER of −1234567.01. BE starts at one, so
  there are no products. [The changed destination](trainer-operands.md#why-the-address-changes)
  puts $10 at $00E4. The class-one dispatch through $291C reaches
  $29BE and follows the address $1000. Both bytes are uninstalled.
  The links then cycle from $0000 to $0100 to $1010 and back to
  $0000. From step 190213 the period is 261.
* [**tail-shift**](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=05E6&bounded=tail-shift&step=139675#machine-code) uses −100.01.
  The pair $0A from $0523 goes to $0F and $15 from $0544 goes to
  $0C. $0785 replaces the high half of $0C with A, giving $A5.
  At step 139934 the next fetch is $03EA. The circuit model stops
  before the decimal subtraction on that digit. The [guard
  check](../tools/trainer_limits.py) verifies the group
  `07 57 81 80 A5 00 00 00` in ascending address order. No
  result of the subtraction is claimed.

The [related programs](trainer-operands.md) show how changing a
digit or the position of a name can turn a link traversal into
a completed session with a very different display.
