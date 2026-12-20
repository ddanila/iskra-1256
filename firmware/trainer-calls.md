# Which value reaches the caller?

Open [the trainer at $3A21](https://ddanila.github.io/dac/iskra-1256.html?firmware=trainer&pc=3A21#machine-code).
In **Follow execution**, choose **return-small**. Compare **Write the
header** with **Read the same header**. The first is a store in the
function, the second is a read on return. Both use $011D, even though
the terminal has already reported an error.

The starting state, source, additional keys and output are in
[trainer-replays.json](trainer-replays.json). Each example starts at
power on. Addresses and bytes here are hexadecimal. Diagnostics after
an exclamation mark are octal. A pointer number means a big-endian
address at $66 + twice that number in page zero.

## After error 0104

Start with **resume-single**. The source asks for the following operations.

```text
BEGIN
INTEGER I;REAL A;I:=1.0E6;A:=I;ВЫВОД(A)
END
```

1. At [the range check in П10](trainer/06_arithmetic.asm#L966), six
   minus one is less than exponent six. The branch at $08E4 falls
   through. $08EC calls the diagnostic routine with $44, which prints
   0104, sets the pointer flag and clears the console mode.
2. $08EE returns to $3FA5 in П9. The store still takes place. I at
   $00DD now contains `10 00 00 06`. A poll at $0F10 waits for a key.
3. Pressing DISPLAY again supplies $0F. The path through $100C and
   $10E2 sets console mode three. Interpreter state **two** at
   [$15F2](trainer/10_translation.asm#L1514) selects $15FD. That
   dispatch reads $0A from $15FF and goes directly to $290A. Pointer
   two still designates the next execution byte. The saved return
   address $2296 plays no part in this continuation. Compare [the
   same stack after TAPE changes the state](trainer-waits.md#how-tape-reaches-2296).
4. `A:=I` reads $00DD through $00E0, then writes $00E1 through
   $00E4. The display says `A=100000E+01`. This establishes that a
   later statement can use the bytes written during the error.

[Compare `1` with `1.0`](trainer-links.md#what-survives-a-conversion-error)
to see how the type of either operand can request another conversion.

Now put the assignment in an INTEGER function. In each row, compare
**Recover the result** with the second DISPLAY. A function result has
its own storage, distinct from the caller’s destination.

| Example | Function result | First reload | Final destination and output |
|---|---|---|---|
| **return-limit** | P at $0110, header $06 | Before DISPLAY | A at $0108, `100000E+01` |
| **return-small** | P at $0117, header $03 | Before DISPLAY | A at $0109, `1000.00000000` |
| **return-caller** | P at $0139, header $06 | Before DISPLAY | Q at $013D after DISPLAY, then A at $0131 |
| **return-inferred** | I at $0108, header $06 | After DISPLAY | A at $010F, `0.100000E+07` |

The ALGOL examples use `P:=T` as the entire body. They reach the
return marker before waiting. The FORTRAN example assigns `I=T`
and has a separate `RETURN` statement. The poll comes before that
statement. Both returns use class four to call $32BD at $3A21.

**return-small** uses D-RUN. Here $0926 takes the
[separate count failure](trainer-fields.md), then $0928 dispatches
to the same diagnostic. In **return-left** and **return-add**, adding
one on either side of the call yields 1001. **return-whole** assigns
P’s result to another INTEGER. $3F99 sees that the earlier conversion
has already cleared $3D. There is no second conversion on this route.

### Why the header comes last

[load_packed_field](trainer/3d_translator.asm#L463) reads from a
storage record in ascending order into one of two groups in descending
order. ACC supplies the final offset of the group, either $07 or $0F.
The number of useful digits comes from $5B. The program can request
six digits in either group.

```text
source ← word at RAM[A2] in page zero
group_end ← ACC
for k from 0 to precision / 2 − 1
    RAM[group_end − k] ← RAM[source]
    source ← (source + 1) modulo 65536
clear the rest of the group through group_end − 7
restore the page of source
header ← RAM[source]
if group_end = 7 then B2 ← header else B3 ← header
```

$3EA1 tests the full carry out of the low byte. $3EA9 uses the
subtraction of one from the remaining count as a zero test. The
clearing loop at П10 $0725 leaves A0 one below the group. Adding
eight to $FF at $3EB0 carries out of the low digit, while adding eight
to $07 does not. This selects the header register without saving the
original group number.

In **return-small**, the six packed bytes start at $0117, so the
header is at $011D. The reader checks the addresses and values of
each pair, the carry path, the unused places and the final header
against the RAM image at entry. It also checks the complementary
[write path](trainer-fields.md).

## Which name can be used in a bound?

Compare `INTEGER I;REAL A;ARRAY X[1:I]` in **bound-same** with
**bound-actual**, where I is assigned two before entering a nested
block declaring X. The first reports 0057 when the closing bracket
is entered. The second stores and reads seven at X[2]. The ALGOL 60
[Revised Report, §5.2.4.2](https://www.cs.csustan.edu/~mmartin/teaching/CS4100S21/Lectures/ReadableAlgolReport.pdf#page=32)
restricts the variables and procedures used in bounds to those
non-local to the block. The following test shows how far the trainer
can make this distinction.

The grammar at $17E1 introduces marker $60. The [backward scan](trainer/28_execution.asm#L873)
keeps its $20 bit in BD at $2B50. The $40 bit lets the scan continue.
An intervening block boundary clears BD. At [$3100](trainer/28_execution.asm#L2341),
subtracting the unresolved bit from zero takes $3111 for a resolved
name. Subtracting BD from zero then has two outcomes.

* BD zero leaves W2 set and jumps straight to $3119. This includes
  the outer I and the second ABS in a single bound in **bound-double**.
* BD $20 leaves W2 clear. At $3114 the class in B7 must be one.
  I has class two and fails. Declaring a local `REAL ABS` in
  **bound-shadow** fails too. By contrast, the ABS in the second
  declaration in **bound-builtin** passes. Both declarations refer
  to the same built-in.

An unknown M in **bound-undeclared** fails a different test. The
directory search runs out of spellings at $2B8B, leading to 0050.

## How many arguments does ABS take?

The [directory](trainer/28_execution.asm#L826) stores the spellings
consecutively from $2B00. Each entry at $2B37 has a length in the low
digit and a result type bit at $10. The [search](trainer/28_execution.asm#L939)
accumulates lengths in B5. At index twelve the offset is $2A and the
length byte is $13. Comparing A, B and S succeeds. The control byte
is the type bit plus the index, $1C. SIGN follows at offset $2D with
control byte $0D.

| Reference | Route to $351A |
|---|---|
| First occurrence of ABS | $360D selects $363C. $3640 reads $1A from $3642 and goes directly to the push. |
| Second occurrence in **bound-builtin** | $3504 selects $350F. BA is zero, so $3510 skips the count check. |
| `T(-3)` in **call-abs** | The link from T to ABS sets BA. At $3510 the subtraction borrows and $3516 checks the count. |

In **call-abs**, P takes a `REAL PROCEDURE T`, assigns `A:=T(-3)`
and is called as `P(ABS)`. The [link reader](trainer/32_expressions.asm#L17)
sees `84 91 00 EB` at $00C2. It saves class four and argument count
one at $51 and $4E before following the address. The actual record
begins `81 1C` at $00EB. Its low control digit is twelve, the ABS
index. Reusing that digit as an argument count would reject the
call. Instead, [check_builtin_call](trainer/32_expressions.asm#L789)
compares the saved count with one. **call-abs-empty** and **call-abs-two**
both name T in error 0063 and restart RUN.

## A function name passed by value

In **nullary-number** F has no arguments. P accepts a real value.

```text
BEGIN
REAL A;REAL PROCEDURE F;F:=3;PROCEDURE P(T);VALUE T;REAL T;A:=T;
P(F);
ВЫВОД(A)
END
```

The translation test at [$2ADD](trainer/28_execution.asm#L792)
accepts a class-four name with count zero after comparing the Boolean
flags. During execution, [bind_actual_argument](trainer/32_expressions.asm#L2495)
restores the formal record into pointer four. In this example T is
at $00DC.

Follow **Named function** and **Use the saved formal**. The test at
$3BCB branches to [$3BDC](trainer/32_expressions.asm#L2559). Retreating
the stack restores marker $0C. The store of one to $33 clears ACC, so
the following store clears the name flag $3A. Slot $3BE5 enters
[save_call_context](trainer/32_expressions.asm#L830). The pointer
still addresses T. Advancing by five puts it at $00E1. The body
search finds P at $00E9. F’s body at $00C3 has not run.

| Next operation | Evidence in **nullary-number** |
|---|---|
| Read T | Pointer seven leads to the translated program header at $00A9. The packed reader obtains `01 0E A2 E1`. |
| Write A | The store at $010E copies those bytes. The first two bytes of the program header themselves encode $010E. |
| Return | Class four survives. $3A21 reads the result slot of F at $0112. Its leading $FF triggers 0102 at $32DC. |

In **resume-nullary-number** a second DISPLAY prints
`A=-0.010>:2E-30`. The characters `>` and `:` are exactly what
adding $30 to the nibbles E and A gives. The read at $00A9 explains
the appearance of those characters. It does not give the resulting
text a numerical meaning.

Try these changes separately.

* **nullary-group** changes the call to `P((F))`. F runs first,
  writes three at $0113 and returns it. The evaluated argument at
  $3BC5 takes $3BCF. P then writes three to A. **nullary-expr**
  gets the same result with `P(F+0)`.
* **nullary-declared** declares T as a real procedure. P calls F
  through the formal link. The result is also three.
* **nullary-prior** adds `A:=F` before `P(F)`. F’s slot at $0118
  already contains three, so the final check passes. A moved to $0114
  and now prints `-0.0114:2E-30`. This separates the result check
  from the earlier read through T.
* **resume-nullary-unused** replaces `A:=T` with `A:=7`. The
  unset result alone suffices for 0102. A second DISPLAY shows seven.

[Moving the declarations](trainer-links.md#where-00a9-comes-from)
shows that $00A9 is the enclosing block link left in the formal.
Compare **inspect-inner** and **inspect-action** after a second
DISPLAY. The saved selector initiates another body search, and the
last name read determines where the search starts. See also
[the question about a bare function name](../docs/open-questions.md).

## When is a destination chosen?

Before execution the grammar checks whether the destinations can
share a value. Compare [two orders of REAL and BOOLEAN](trainer-debug.md#why-a-mixed-assignment-fails-at-the-second-sign).
The following examples pass that check.

In **chain-two**, `A:=B:=2` supplies $DD twice. $384C saves the
low digit D and forms $3D. The priority at $393D is two. On the second
assignment the [comparison](trainer/32_expressions.asm#L1923) finds
equal priorities. A tie normally processes the stacked operator.
Here that operator routes through $39F3 and $3DF7 to
[reduce_assignment](trainer/32_expressions.asm#L2584).

```text
if incoming priority = 2
    put the popped stack byte back by retreating pointer zero
    dispatch using the pending continuation at $4D
else
    restore the control byte and destination
    store the current value
    unpack the next flags
```

Slot $3BFF leads to the [same retreat](trainer/32_expressions.asm#L1944)
as a lower priority. The stack byte is still in RAM. The first
destination remains pending while the firmware reads the second.
Once the value is available, B at $00D9 receives two before A at $00D5.

The array controls start with I = 1, X[1] = 7 and X[2] = 8. The
subscript is fixed before the first store, including when I changes
before the array write.

| Example | Source | First store of two | Second store of two |
|---|---|---|---|
| **chain-index** | `I:=X[I]:=2` | X[1] at $0124 | I at $0118 |
| **chain-next** | `X[I]:=I:=2` | I at $0118 | X[1] at $0124 |

Both print ten. Reading X[2] at $0128 still gives eight. This agrees
with the subscript rule in the [Revised Report, §4.2.3–4.2.4](https://www.cs.csustan.edu/~mmartin/teaching/CS4100S21/Lectures/ReadableAlgolReport.pdf#page=22).
The report prescribes `entier(E + 0.5)` for transfer from real to
integer. **chain-all** instead writes `25 00 00 00` to each INTEGER
in `I:=J:=2.5` and prints five for their sum. The manual comparison
helps distinguish the language rule from these observed bytes.

In **chain-low**, the first conversion reports 0104. J at $00F3 and
I at $00EF both receive `10 00 00 06` before another key is needed.
In **resume-chain-low**, the later addition reads both records and
reports a second 0104 through $34C6. Use **resume-single** to isolate
the assignment from the addition.

## Does END return?

**implicit-twice** contains a FORTRAN function whose final assignment
is followed by END. It omits RETURN. The calling expression
`P(3.)+P(4.)` gives nine. Compare **explicit-function** and
**implicit-function** at **Remove the marker**.

* The explicit [RETURN path](trainer/32_expressions.asm#L1816)
  supplies priority zero and continuation five. Marker $28 has
  priority zero too. $39D1 selects $3D07. The pending continuation
  uses $3966 to reach $3999.
* END supplies $34, priority zero and continuation one. After the same
  marker, $397A uses the saved low digit four to reach
  [finish_block_or_subprogram](trainer/32_expressions.asm#L1703).
  The language byte $80 selects the offset at $3874.
* Both paths reach [$3598](trainer/32_expressions.asm#L930), store
  priority one and continue with selector two. Now a stacked zero
  leads through $39A6 to [the return at $3A00](trainer/32_expressions.asm#L2135).
  A function reloads the value via $3A21. **explicit-sub** and
  **implicit-sub** return from a subroutine without that reload.

The main program in **implicit-main** uses marker $20 and stops.
An ALGOL block in **implicit-algol** uses $21, pops a pair and takes
the zero-language route to $380B. Neither control reads $3874.

The [IBM Series/1 FORTRAN IV reference](https://www.bitsavers.org/pdf/ibm/series1/GC34-0133-0_FORTRAN_IV_Language_Reference_Feb77.pdf#page=86)
requires a RETURN in a subprogram. It is a useful historical comparison.
The Iskra behavior above is established by its execution paths.

A RETURN in an open DO can stop **during translation**. Follow
[the name records](trainer-return.md#which-record-reaches-the-test)
before interpreting a missing result as a problem with the runtime
stack. The closed-loop control **route-call-after** reaches STOP.

## Verify the predictions

Run `make firmware-reader RESTORED=1`. The
[ordered stops](../tools/trainer_calls.py) check each named example.
The [algorithm checks](../tools/call-algorithms.mjs) compare predictions
against all trainer step recordings that reach these entries. They
also check the directory bytes and priorities used in the comparisons.
The [publication check](../docs/firmware-audit.md#publish-to-dac)
adds a WebAssembly replay of the retained key contacts.
