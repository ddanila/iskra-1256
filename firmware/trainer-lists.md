# How a list chooses its next address

The ALGOL declaration below changes its answer if the order of A and
B is reversed. Neither name occurs in the initializer. The explanation
is in the address calculation after the last store.

```
BEGIN
REAL A,B;BOOLEAN ARRAY X[1:2]:=FALSE,TRUE;
A:=IF X[2] THEN 1 ELSE 2;
ВЫВОД(A)
END
```

## Four bytes between one-byte values

Use **init-bool-ab** and **init-bool-ba**. Both place the first byte
of X at $010D and write TRUE to $0111. The first prints two. The
second prints one. Check these addresses in order.

1. [Allocation](trainer/32_expressions.asm#L285) uses bit five of
   control $21. Each call from $3300 appends a single $FF. The two
   reserved cells are $010D and $010E. Pointer three now points at
   $010F.
2. The assignment at $3BF6 pops the saved control and address and
   writes FALSE at $010D. For the next item $3FC0 advances pointer
   seven by the **numeric** stride, four at the default precision.
   [The second store](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=223F&recording=init-bool-ab&step=193913#machine-code)
   writes $01 at $0111. The Boolean control still limits the write
   to one byte.
3. $3694 appends the block’s saved stack pointer, $0FF9, through
   pointer three. This occupies $010F and $0110. Preparing the
   assignment to A then appends A’s address at $0111 and $0112 via
   $388C. Its high byte replaces the second initializer.
4. [Indexing](trainer/3d_translator.asm#L714) also uses four bytes.
   Offsetting the base by four lands at $0111. The [Boolean
   load](trainer/32_expressions.asm#L196) copies that byte to $42.
   Zero selects the second arm of IF. One selects the first.

| Declaration | Address of A | Last write before the condition | Read through X[2] | A |
|---|---|---|---|---|
| `REAL A,B` | $00FD | [$00](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=223F&recording=init-bool-ab&step=194892#machine-code) | [step 198164](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2133&recording=init-bool-ab&step=198164#machine-code) | 2 |
| `REAL B,A` | $0101 | [$01](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=223F&recording=init-bool-ba&step=194464#machine-code) | [step 197736](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2133&recording=init-bool-ba&step=197736#machine-code) | 1 |

Open [both stores at $223F](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=223F&recording=init-bool-ab&step=194892&compare=init-bool-ba&comparePc=223F&compareStep=194464#machine-code)
and compare the write to $0111. Select **Read X for IF** and use
**Last writers** on the read to find that same instruction.

Changing the second initializer to FALSE in **init-bool-ab-zero** and
**init-bool-ba-zero** leaves both answers unchanged. The high address
byte still decides the result. In **init-bool-one** and **init-bool-none**
read the first element instead. Its byte survives.

### Why repetition changes the answer

Use only `REAL A` and compare **init-bool-both** with
**init-bool-repeat**. The first supplies `TRUE,TRUE`. The second
supplies `2*TRUE`. Here are the relevant pointer values.

| Quantity | Two separate values | A repeat count |
|---|---|---|
| First reserved cell | $0103 | $0104 |
| Second store | $0107 | $0108 |
| Start of the saved stack address | $0105 | $0109 |
| Start of the reference to A | $0107 | $010B |
| Byte read for X[2] | $00 | $01 |

The [repeat loop](trainer-declarations.md#from-the-asterisk-to-the-last-copy)
calls $33C9 for **each** store. It bypasses the pop of the saved
address and control at the ordinary first assignment. Three more bytes
therefore remain below the block record. In the repeated case the
[second store](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=223F&recording=init-bool-repeat&step=184515#machine-code)
overwrites the old control byte, and [the read](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2133&recording=init-bool-repeat&step=188786#machine-code)
still finds one. **init-bool-clear** repeats FALSE and reads zero.

Other aliases distinguish a nonzero Boolean from an unassigned value.

* In **init-bool-triple** the middle of three FALSE values shares
  $010A with the [low byte](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=223F&recording=init-bool-triple&step=191933#machine-code)
  of $0FF9. The [read](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2133&recording=init-bool-triple&step=196013#machine-code)
  supplies $F9. The trainer takes the true arm. **init-bool-third**
  reads the expression flag $80. **init-bool-triple-count** moves
  the saved pair up and the middle FALSE survives.
* In **init-bool-five**, A is at $00FF. Its low byte occupies $0113,
  also the third indexed address. The [load](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2133&recording=init-bool-five&step=204097#machine-code)
  sees $FF. [The test](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=32CB&recording=init-bool-five&step=204105#machine-code)
  clears $42 and reports 0102, followed by two on DISPLAY. Replacing
  every TRUE with FALSE gives the same error. In **init-bool-five-count**
  $0113 is no longer the address in question. The third read gets the
  high byte $0F of the saved stack pointer at $010E.

These are results of the supplied ROMs with 4 KiB of RAM. The examples
identify the stores that explain the outputs. They do not establish an
intended layout for Boolean arrays.

### When precision or a procedure changes the answer

Use the same initializer for both runs. The values in the source are
deliberately identical.

```text
BEGIN
REAL A;BOOLEAN ARRAY X[1:2]:=FALSE,FALSE;
A:=IF X[2] THEN 1 ELSE 2;
ВЫВОД(A)
END
```

[Compare the second reads at $2133](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2133&recording=stride-direct-clear-six&step=191384&compare=stride-direct-clear-twelve&comparePc=2133&compareStep=192858#machine-code).
$3F67 tests bit **six**. A Boolean sets bit **five**. The indexing
path therefore reaches $3F6D, which selects a distance of four for
RUN and seven for D-RUN. Allocation still reserves two single bytes.

| Key and reference | Base | Address selected | Final byte and origin | A |
|---|---|---|---|---|
| RUN, `X[2]` | $0103 | $0107 | $00 from the address $00F7 of A | 2 |
| D-RUN, `X[2]` | $010C | $0113 | $80 from the expression flag | 1 |
| D-RUN, `T[2]` in P | $0133 | $013A | $0F from the saved stack address $0FF1 | 1 |

[Compare the two nonzero writes](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=223F&recording=stride-direct-clear-twelve&step=189743&compare=stride-formal-clear-twelve&comparePc=223F&compareStep=267959#machine-code).
The direct case starts its block at $010E. The stack address and
A’s address each take two bytes, followed by A’s control byte. The
[next append](trainer/32_expressions.asm#L1814) places the expression
flag at $0113.

In the procedure case, replace the assignment with the lines below.

```text
PROCEDURE P(T);BOOLEAN ARRAY T;A:=IF T[2] THEN 1 ELSE 2;
P(X);
```

The first block starts at $0135. Before P starts, the trainer has
appended two bytes of saved stack address, two of call address and
one control byte. The second [call at $3694](trainer/32_expressions.asm#L1213)
now starts right at $013A. It writes $0F and $F1 in that order. Both
$80 in the direct test and $0F through P select the first arm of IF.
The bytes have different origins even though the two answers agree.

With `2*FALSE` the start of the block moves three extra bytes beyond
the reserved cells. At twelve digits the array now starts at $0134,
the block at $0139. The [high byte of the call address](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=223F&recording=stride-formal-repeat-twelve&step=262779#machine-code)
$00A9 overwrites $013B with zero. At six digits in
**stride-formal-repeat-six**, the second store at $012F actually
survives. Both print two. Checking just the result would miss one
of the collisions.

## Where ALGOL joins the FORTRAN initializer

**init-pair** declares `ARRAY X[1:2]:=1,2`. After the bounds,
[the ALGOL grammar](trainer/17_algol_tables.asm#L167) matches $DD
for the assignment sign. The [call pair](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=1744&recording=init-pair&step=54277#machine-code)
is `06 1B`. Add $16 to the first byte to get the page. It enters
[the same list](trainer/1c_fortran_tables.asm#L26) used after a
FORTRAN array declaration. The steps below separate parsing, storage
and use.

* For **init-pair**, the first packed pair is $10 at $00F1.
  [The next item](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=33CD&recording=init-pair&step=177821#machine-code) still has one
  free slot. It writes $20 four bytes later. $3E9A reads $20 there
  when evaluating `X[2]`. **init-first** reads $10 at $00F1.
  **init-lower** starts the bounds at zero and reads the first
  element with `X[0]`.
* In **init-repeat**, the same $30 reaches both destinations and
  the count at $48 falls from two to zero. The separate space test
  at $33CD sees two, then one.
* An empty list fails during translation with position 3076, or
  $063E. An extra entry in **init-long** reaches [a zero slot
  count](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=33CD&recording=init-long&step=185717#machine-code) and gives 0101.
  In **init-short** the missing value remains $FF until
  [the indexed read](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3E9A&recording=init-short&step=173934#machine-code). Only
  then does $32DB subtract three from the $45 base to give 0102.

## A loop inside a READ or WRITE

For comparison, [IBM Series/1 FORTRAN IV, sequential I/O](https://www.bitsavers.org/pdf/ibm/series1/GC34-0133-0_FORTRAN_IV_Language_Reference_Feb77.pdf#page=40)
describes an implied DO as a form of I/O list. In the trainer,
[the grammar at $1E0A](trainer/1d_selectors.asm#L200) emits $CF for
the list. The first item uses $1DE5. A further expression can enter
$1DED through $1E2B. A further parenthesized list instead calls
$1E0A recursively [through $1E20](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=1E5E&recording=io-inner&step=165241#machine-code).
The comma emits $96. $97 introduces the index control at $1D46.

At [the shared exit](trainer/3d_translator.asm#L100) control $96
requests another selector. $97 returns to the precedence comparison.
In **io-inner** the [first X](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3D52&recording=io-inner&step=321632#machine-code)
takes the former path and [the first Y](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3D52&recording=io-inner&step=329153#machine-code)
takes the latter. The I and J updates at $3277 include the terminal
candidate three.

Assign `1.,2.` to X and `3.,4.` to Y. Compare the output with
a READ of the same list into fresh arrays. The input values are the
consecutive integers starting at one. Both nested orders reuse the
two addresses of Y on the second outer turn.

| List | WRITE order | Last X(2) and Y(2) on READ | Sum |
|---|---|---|---|
| `(X(I),Y(I),I=1,2)` | 1 3 2 4 | 3 and 4 | 7 |
| `(X(I),(Y(J),J=1,2),I=1,2)` | 1 3 4 2 3 4 | 4 and 6 | 10 |
| `((Y(J),J=1,2),X(I),I=1,2)` | 3 4 1 3 4 2 | 6 and 5 | 11 |
| `((X(J),J=1,2),(Y(J),J=1,2),I=1,2)` | 1 2 3 4 1 2 3 4 | 6 and 8 | 14 |

In **read-inner** the first Y(2) store puts
[$30 at $016F](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3E55&recording=read-inner&step=349715#machine-code).
The next puts [$60 there](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3E55&recording=read-inner&step=373589#machine-code).
In **read-first**, [the final Y(2)](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3E55&recording=read-first&step=382092#machine-code)
is $50 at that same address. X(2) at $015F receives
[$60 last](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3E55&recording=read-first&step=389082#machine-code).

Open [the second stores to Y(2)](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3E55&recording=read-inner&step=373589&compare=read-first&comparePc=3E55&compareStep=382092#machine-code).
Choose **Store Y(2)** to see the first pair and **Store Y(2) · 2** for
the second. **Link to both steps** preserves the two instruction
numbers, even when both visits have the same address.

## Check the predictions

Run `make firmware-reader RESTORED=1`. The [list guide](../tools/trainer_lists.py)
checks the address and the leading pair of every field against the
order of the two loops. For Boolean examples it checks the reserved
bytes, every initializer and the last writer of the byte read by
IF. The [list checks](../tools/list-algorithms.mjs) and [repeat
checks](../tools/declaration-algorithms.mjs) separately predict the
width and stride from the pre-instruction state.
