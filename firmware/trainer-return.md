# Why RETURN can stop the keyboard

Type the following on the FORTRAN trainer. The last line is one keyword
contact. Leave off the final ENTER.

```text
PROGRAM
DO1I=1,2
RETURN
```

The machine has already entered a loop. It has not read an END marker,
started RUN or tried the first value of I. Inserting `1CONTINUE` before
RETURN changes what the translator finds in its list of names. The
completed control continues through STOP and END to `!0017 STOP`.

[Compare the decisions at $2DA4](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2DA4&bounded=route-main-early&step=55389&compare=route-main-after&comparePc=2DA4&compareStep=70064#machine-code).
The upper trace is bounded. The lower trace is a completed session.
To test the same question inside a subroutine, use **route-call-early**
and **route-call-after**. Both begin with a main program containing
`CALL P`, followed by the heading `SUBROUTINE P`.

## Which record reaches the test?

1. At step 17868 in the main program, [the DO action](trainer/28_execution.asm#L1585)
   takes $40 from the current byte. At step 17885 the writer at $223F
   puts it at $0E07. The next two bytes hold $00AB, the value of
   pointer thirteen. Above this record the translator retains the
   reference to label 1 and the variable I.
2. On RETURN, dispatch $2D02 reads $94 from $2D0E. The
   [translation action](trainer/28_execution.asm#L1484) writes $8A
   through pointer nine, leaving two address bytes to supply. It copies
   thirteen to six and three to eight. Pointer eight now marks the top
   of the name list.
3. Each call to $2BCC retreats eight by three, reads the address into
   four and the tag into the name register. It skips $80 internally.
   $2D9F repeats the call for any nonzero length in the low digit.
   The main program gives $01, $81, then $40 at $2BDC. The last tag
   has length zero. $2DA2 masks bit six and clears W1, so $2DA4
   branches to $2DAA.

With `1CONTINUE`, the closing action finds that same $40 at step
63163. At 63512 it starts replacing the three bytes at $0E07 with
`11 00 C5`. These now describe a label of length one. RETURN encounters
$01, $11, then the $00 marker for the enclosing unit. The mask gives
zero and sets W1. At 70064 $2DA4 falls through to $2DA6. Pointer six
still contains $00AB. The two stores at 70087 and 70142 complete
`8A 00 AB` at $00CC. Translation resumes at $2D1C.

## Why the copy repeats

Follow [the byte at $2DA0 in two programs](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2DA0&bounded=route-main-early&step=55414&compareBounded=route-call-early&comparePc=2DA0&compareStep=112858#machine-code).
As an operand it is the low byte of the branch to $2D9C. As an opcode
it is $9C, **ADD.L [A4]**. The first visit to the bit test went past
this byte as part of the branch. Subsequent visits execute it.

```text
$2DAA   six ← four                   selector $46, call $20A2
$2DAE   jump to $2DA0
$2DA0   digit ← RAM[PAGE:A4] & $0F  ACC is zero after the copy
$2DA1   sum ← digit + name_tag
$2DA2   W1 ← (sum & $40) = 0
$2DA4   if W1 is clear go to $2DAA
```

In **route-main-early**, [the overlapping entry](trainer/28_execution.asm#L1500)
reads $00 at $0031. In **route-call-early** it reads $EB at $0050.
The latter contributes $0B and gives $4B before the mask. Any possible
low digit added to $40 leaves bit six set. Pointer eight never changes
and the loop never fetches a new tag. For a change to the translator,
check the **destination of $2DAE** before changing the mask. Redirecting
it to $2D9C would consume another record, a different operation whose
effects on the pending link would need separate verification.

The first copy can change six. Starting with step 55418 in the main
program the state repeats every 28 retirements. The recording includes
a second complete turn and the first instruction of the next. The
[period check](../tools/trainer_periods.py) compares RAM, the hardware
return slots, the packed processor state, every instruction and every
bus access. It rejects I/O during the cycle.

## Controls

- **route-main-inside** numbers the RETURN itself. Its label has yet
  to close the DO when the translation action starts.
- **route-main-outer** closes the inner loop. The open outer marker is
  enough to send the scan back to the copy. **route-main-double** closes
  both loops and returns to the grammar.
- **route-call-never** uses `IF(I<0)RETURN`. Neither 1 nor 2 would pass
  the test. The loop starts while entering the statement, just as in
  **route-call-logical** with `IF(I=1)RETURN`.
- **route-call-jump** transfers to a RETURN after the loop. Compare
  [jumps across loop boundaries](trainer-transfers.md) and
  [what END does](trainer-calls.md#does-end-return).

The [IBM Series/1 FORTRAN IV reference, p. 4-8](https://www.bitsavers.org/pdf/ibm/series1/GC34-0133-0_FORTRAN_IV_Language_Reference_Feb77.pdf#page=35)
permits transfer out of a DO. It separately
[excludes RETURN as the terminal statement, p. 4-9](https://www.bitsavers.org/pdf/ibm/series1/GC34-0133-0_FORTRAN_IV_Language_Reference_Feb77.pdf#page=36).
That distinction motivates the two tests. The Iskra recordings establish
the translator behavior. The intended Iskra language rule remains open.

## Reproduce the two paths

Run `python3 -m tools.trainer_prefixes` for the bounded circuit checks,
or `make firmware-reader RESTORED=1` for both types of recording. The
[inputs and stops](../tools/trainer_returns.py) use the same headings
as the [completed controls](trainer-replays.json). The
[reader predictions](../tools/return-algorithms.mjs) start from the
bytes before each operation. Inspect the second branch outcome under
**Bounded recordings**. Only completed sessions contribute to coverage.
