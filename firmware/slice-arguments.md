# Why does the eighth slice argument stop ПЕЧАТЬ?

A П7 statement can print seven slices whose length is a real variable,
such as `STR(СА01,1,А08)`. The same statement with an eighth slice stops
with error 34, a string length mismatch. Then ЛИСТ shows an empty program,
yet СЧЕТ still runs it. Free memory plays no part. The result is the same on 4, 8
and 16 KiB and with a shorter output field.

The limit counts arguments, not slices. Three slices with a real start and
a real length leave room for one more real argument. Integer variables and
constants do not count, and neither does printing a plain real value.
Those items do not restart the count either. The next statement does.

## A counter that nobody resets

A real argument must become a whole number. [prepare_unit_divisor](p7/10_decimal.asm)
at $1055 divides it by one and adds two to A3 at $105B. The low digit
of A3 then tells the division where to put the quotient. Any nonzero digit
returns it to the caller. Zero is the mode of EXP, which stores the quotient
through BB:B7 and returns the remainder.

INT enters once with $14 and leaves with $16. Statement execution clears
the low digit at $1520, but the items of one ПЕЧАТЬ never pass through there.
A3 therefore runs $02, $04 and so on to $0E for the seventh argument.
The eighth addition gives $10, which has two effects.

- **The low digit is zero.** $109E takes the EXP path. The whole part goes to
  RAM at $05B8 in this program, where the tail pointer $5B:$5C also points.
  The caller receives the remainder, which is zero for a whole number.
  A slice of length zero is error 34.
- **The carry sets the high digit.** The error routine tests this digit
  at $13EE. Zero means a stored program was running, so it shows the failed
  statement. One sends it back to the prompt as if a line had just been
  typed. ЛИСТ then finds no lines.

Two changes in the native model separate the effects. Clearing only the high digit
after the eighth addition keeps error 34 but restores the statement display
and ЛИСТ. Undoing only the writes at $05B8 changes nothing on the screen.
We found no visible damage from those writes in this program. A program
that uses the memory at the tail pointer was not tried.

## Use it

Keep the start and length of a slice in И variables. They are also
faster, as [Cascade](../docs/cascade.md) measured. If А variables are needed,
use no more than seven per ПЕЧАТЬ and continue in another statement.

After this error do not press СБРОС, which clears the program. Run a part
that reaches СТОП without the faulty statement. When line 8 is the final
СТОП, СЧЕТ 8 is enough, and ЛИСТ shows the whole program again.

Run `make p7-slices` to replay the [cases](../tools/p7_slices.py) on the
native and circuit models. It checks each value of A3 and the store at
$10C4. The ROM is left as it was.
