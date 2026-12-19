# How the trainer passes arguments

Start with [the two array calls in DAC](https://ddanila.github.io/dac/iskra-1256.html?firmware=trainer&pc=3B21#machine-code).
In **Follow execution**, select **array-parameter** and compare it with
**short-argument**. Select **Compare extents** to put both runs at the
same branch. Open **Program, input and terminal output** to see the full
decks. All the named inputs below are in [trainer-replays.json](trainer-replays.json).

The addresses in this guide are hexadecimal offsets into П10 followed by
П9. Numbers printed after `!` are octal. A pointer number designates two
bytes, high first, starting at $66 + twice the number. For example, pointer
twelve uses $7E and $7F. Its meaning here lasts only until the next use.

## Why one fewer element restarts RUN

Both programs call P with an array X. Both declare T with two elements in
the function. Its only read is T(1). The difference is the extent declared
in the main program.

```fortran
PROGRAM
DIMENSION X(2)
X(1)=1.0
A=P(X)
WRITE(7,1)A
1FORMAT(E14.6)
STOP
END$
FUNCTION P(T)
DIMENSION T(2)
P=T(1)
RETURN
END$
```

1. **Declare T.** In [the execution code](trainer/28_execution.asm),
   selector three at $2E8C reads $2E91 and enters `select_formal_array`.
   Adding one selects $313F at the next dispatch. This reaches
   `bind_array_parameter` at $307E. The low digit of B7 is $F. Adding one
   carries, so $3080 falls through to the record update. It copies pointer
   six into five, advances four by two, writes the untagged byte and
   appends the pair from $70. An ordinary dimension can enter $313C
   directly and use selector zero instead.
2. **Choose the comparison.** The first visit to $3B13 in
   [the expression code](trainer/32_expressions.asm) goes to $3B2B.
   Follow the *second* visit. Bit seven is now set in the control byte.
   The code saves the requested size in pointer thirteen, retrieves the
   actual size, increments it and passes $DC to `compare_pointer_order`.
   Register A1 addresses the first pair and A0 the second.
3. **Compare.** The high bytes agree here. At $208D the processor
   subtracts the low byte of pointer twelve from that of thirteen.
   If this borrows, $208F clears ACC, $2091 subtracts one and $2092
   adds one. W1 is set. Otherwise $2094 just adds one to zero, leaving
   W1 clear. The branch at $3B23 uses the returned W1.

| Recording | Required | Supplied plus one | W1 | Next instruction |
|---|---:|---:|---:|---|
| array-parameter | 2 | 3 | 1 | $3B25 restores two to pointer twelve |
| short-argument | 2 | 2 | 0 | $3B39 subtracts one from zero |

For X(2), $32B2 later falls through and loads the argument tag through
pointer six. The first DISPLAY leaves a blank line. The second prints
`0.100000E+01` and the machine stops. For X(1), the call at $3B3A passes
$FF to `report_adjusted_result`. Subtract four at $33D3 and add $45 at
$34C6. The byte wraps to $40, printed as 0100. The entry at $3B3C reads
slot $3B3E and restarts RUN. The failure occurs even though only the first
element would have been used.

**array-constant** fails earlier. B6 is nonzero and the formal class is
three. The scalar check at $2ACB rejects the literal. It reports 0073,
clears pointer four and goes to $3B3C through $3B96.

## Which checks apply to ALGOL names

At `check_argument_class` the low digit of $51 describes the actual
argument and B7 the formal. The check subtracts the formal from the
actual, then subtracts one. W1 at $2A7A comes from that second operation.
It is set exactly when the low digits differ. A mismatch selects $30
and reports 0060. The following table describes these call sites.

| Class | Actual passed to P | Recording | Result |
|---:|---|---|---|
| 2 | R for a scalar | value-integer | 2.5 plus one gives 3.5 |
| 3 | X, Y or C for an array | pass-array, pass-integer-array, pass-boolean-array | 3, 2 and 1 |
| 4 | F for a typed procedure | pass-function | T(1) doubles one |
| 5 | Q for a procedure | pass-procedure | T(1) assigns three |
| 6 | S for a switch | pass-switch | T[1] selects L |
| 7 | L for a label | pass-label | GO TO T selects L |

**argument-sine** first changes mode one to four at $2AD7. The formal
expects class two. **value-function** reaches the same mismatch after the
selector count test. **nested-forward** passes an earlier comparison with
two on both sides before four and two disagree. Passing the array itself
instead of a scalar fails with three against two in **argument-array**
and **value-array**. **label-scalar** fails with two against seven.

The test at $2A86 has a separate purpose. Add the cached Boolean bit at
$3C to the formal control byte at $44 and examine bit five. Two set bits
carry into bit six, so only one set bit yields a mismatch. In
**pass-boolean-array**, $20 + $A1 gives $C1 and the test succeeds.
In **value-boolean**, $20 + $10 gives $30. Bit five is set and $2A8E
adds one to the diagnostic bias, giving 0061. For **argument-element**
the zero B6 test at $2AC6 goes straight to 0073 instead.

### A label makes two bank crossings before the first marker

Follow **pass-label** at $2F57. B8 is nonzero and B9 is zero.
`prepare_reference_span` saves one in $43 and moves pointer ten back
by that count. At $2F87 B8 is now zero. BANK and CALL select П10
$1F6E. Another BANK and CALL enter П9 $20A2 with $A4, copying pointer
ten into four. Back in П10, $1F73 loads the saved count. The return
at $1F76 re-enters П9 at $2F8C.

The loop writes $A2 through pointer four at $00D4, advances the pointer,
then decrements A3. This example writes one marker. In
[long-formal](trainer-transfers.md) the six letters of TARGET cause six
writes and five branches back at $2F95. $3022 stores class seven at
$51. When GO TO uses the formal, BA is nonzero at $3565 and pointer six
recovers the jump target. L adds one and M adds two to the initial one.

In **pass-switch** B9 is $40 and $2F57 takes the other path. Subscript
one reaches L. **switch-negative** and **switch-zero** report the same
0103 for S through different tests at $3B44 and $3B48 respectively.

### Counting names, checking calls and formatting positions

In **value-list** the three visits to $1F95 compare zero, one and two
with three. Each borrows and permits the next field. In **argument-comma**
the second comparison is one against one. Slot $1F99 dispatches to $2EF5.
**argument-self** uses $2D49 to reach the same place after two pointers
compare equal.

`report_pointer_position` puts the low byte of pointer one in BA and
`mark_diagnostic_position` puts its high byte in editor_control. The
number after the exclamation mark is a position on these paths. The
following examples stop on the very contact that triggers the report.

| Recording | High byte | Low byte | Display |
|---|---:|---:|---|
| argument-comma | $04 | $BD | 2275 ERROR T |
| argument-self | $04 | $C1 | 2301 ERROR P |
| bad-constant | $05 | $4D | 2515 ERROR |
| real-function | $00 | $F0 | 0360 ERROR FUNCTION |

In contrast, **argument-missing** calls a parameterless Q using T(1).
At $3FAA a nonzero BA.low enables the selector comparison. The count
difference sets W1, so $3546 takes $3552. Adding one and then $32 selects
the fixed diagnostic 0063. **argument-none** invokes the same Q using
T without a selector and passes the comparison.

## Does INTEGER remove the fraction?

Two examples start with R = 2.5. They exercise different paths.

* **value-integer** declares `VALUE T` and `INTEGER T`. The named R
  goes through $2AE3 on entry and $3BC7 at execution. The class is two,
  so $3BCB falls through to the typed load. The entire replay contains
  no $3F9B. The result of T + 1 at $0107 is `35 00 00 00`, printed as
  3.50000.
* **integer-result** declares `INTEGER PROCEDURE P(T)` with a real T.
  Assigning T to P enters $3F9B. The call at $3FA3 selects the ALGOL
  conversion at $0878. The shared byte at $0950 is an ORI. With the
  $57 bias, six digits and exponent zero, the test at $0926 sees $5C
  and returns. **Stored value** and **Stored value · 2** show the same
  `25 00 00 00` at $010E and $0106. The display is 2.50000.

For **parameter-limit** the literal 1000.0 also bypasses $3F9B. In D-RUN
the program adds one and writes `10 01 00 00 00 00 03` without error.
Compare [count-limit](trainer-fields.md), which uses an integer assignment
and reports 0104. These examples establish when this particular check
applies. They do not establish the language designers’ intended rounding.

## Which value reaches the caller?

The [return examples](trainer-calls.md#after-error-0104) repeat the
INTEGER procedure with larger inputs. Compare **return-small** with
**return-inferred**. Both store the value after 0104. They reach the
second DISPLAY on opposite sides of the result read at $3A21.

For a procedure parameter compare **call-abs** with **call-abs-empty**.
The [link from T to ABS](trainer-calls.md#how-many-arguments-does-abs-take)
preserves the arity in $4E when the function index replaces $44.
For a scalar VALUE parameter, [passing F and passing (F)](trainer-calls.md#a-function-name-passed-by-value)
select different bodies before either result check.

## Where the circuit model stops

Run `python3 -m tools.trainer_limits` after building the firmware reader.
The [control programs](../tools/trainer_limits.py) start with ordinary
contacts. Both engines match through the stated number of instructions,
including the display stream and RAM snapshot. The next decimal operation
contains an input nibble above nine.

| Control | Completed steps | Next instruction | Source bytes in RAM |
|---|---:|---|---|
| procedure-sine | 210,771 | $0738 | $16–17 contain F0 0F |
| function-sine | 198,877 | $0738 | $16–17 contain F0 0F |
| array-scalar | 236,654 | $03CE | $0F contains FF |
| repeat-below | 153,461 | $03EA | $0F contains 0F |
| revisit-one | 425,283 | $0738 | $16–17 contain F0 0F |

### Where the invalid digits come from

In the SIN controls, $3303 marks an unassigned value with $FF
at $07. The extra entry to [multiplication](trainer/01_runtime.asm)
at $0300 exchanges just the digits. The final store at $06F6 moves
the marker to $0F. The header swap at $06E9 has been bypassed.

In **revisit-one**, add one more space to [revisit-zero](trainer-cursors.md#the-low-byte-at-00cb).
The scan accepts the $81 in $0181. Selector one at $360D enters
$363C, and $3303 again supplies $FF. This time $075C copies it
through $A1 and $0595 brings it back to $0F. The next copies
leave it at both $07 and $0F. Moving the declaration or printing
W alone reproduces the same digit pair.

At [$0310](trainer/01_runtime.asm), multiplication calls
[finish_shifted_digit_pair](trainer/00_decimal.asm) with A0 and
A1 at $08 and A2 at $10. For the original bytes S at $08…0F,
extend S with one zero. For each i from zero through seven the
whole pair is S[i+1]. The other output has S[i+1]’s low digit on
the left and S[i]’s high digit on the right. The low digit of S[0]
is discarded. For a final $FF preceded by zero, $0008 copies $FF
to $0E, $000C puts $F0 at $16 and $0010 puts $0F at $17.
Division at $060F reverses the output groups. [П7 $1308](p7/10_decimal.asm)
uses the same shift. The [reader](../tools/trainer-algorithms.mjs)
checks each partial store in both images.

In **array-scalar** and **repeat-below** the invalid digit takes
a shorter route. The [paged read](trainer/3d_translator.asm) at
$3E9A gets $FF from $011A and $0F from $00FE respectively. The
page-zero store at $3E9E writes the byte intact to $0F.

The circuit guard stops before completing the operation. None of these
runs contributes to the audit. See [question 110](../docs/open-questions.md)
and [the separate scale examples](trainer-scales.md).
