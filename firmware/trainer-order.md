# From a comparison to a branch

Start with [`2<3` and `2>=3` at the Boolean store](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3D22&recording=order-lt-lower&step=172156&compare=order-ge-lower&comparePc=3D22&compareStep=172534#machine-code).
Both programs test the same numbers with the same operation in П10.
Both return zero in B4. The first stores one at $42. The second stores
zero. Find the branch immediately before the store to see who selected
the opposite answer.

## Three operations for six relations

A pending numeric operation selects a handler on page $3D of П9.
The table at $39D1 uses the low digit of A5 as an index from $39D3.
The table at $39E4 starts at $39E6. The handlers converge on the
[selector additions](trainer/3d_translator.asm#L855). Entering at
$3FDE, $3FE0 or $3FE2 with zero ACC supplies $60, $50 or $40 respectively.

| Source | A5 | Slot → handler | Selector → П10 | Use W1 at |
|---|---|---|---|---|
| `<` | $3C | $39F2 → $3DF1 | $40 → $033E | $3DAB |
| `>=` | $2E | $39E1 → $3DA5 | $40 → $033E | $3D1F |
| `>` | $3E | $39F4 → $3DFA | $50 → $033C | $3DAB |
| `<=` | $2C | $39DF → $3D9B | $50 → $033C | $3D1F |
| `=` | $2F | $39E2 → $3DA9 | $60 → $0370 | $3DAB |
| `#` | $23 | $39D6 → $3D1B | $60 → $0370 | $3D1F |

For `2<3`, the newly evaluated **right** operand 3 is in group zero.
The stored left operand 2 has to return to group eight.
[The copy at $3F00](trainer/3d_translator.asm#L611) starts with
B0 = $0D and B4 = 6. It decrements A1:A2 before each read, taking
`00 00 20` at $00EB, $00EA and $00E9 to $0D, $0E and $0F. The first
read is at step 172015. Pointer three ends at $00E9. With twelve digits
the copy starts three places earlier in its destination group and
makes six reads. A borrow at source offset zero decrements A1 as well.

At $3FE4, BANK selects П10 for the call to $0847. The selector's high
digit chooses a slot at $0854. A3.low is four for a direct return. After
the comparison this selects $07DE → $07F1, restoring the caller's bank
on RET. Other arithmetic paths can run a comparison with a different
continuation. Inspect A3 before predicting a return to $3FE7.

## Compare the packed fields

[The strict comparison](trainer/01_runtime.asm#L470) asks whether
**group zero is greater than group eight**. That is already the test
for `left < right` in these trainer programs. $033C exchanges the
groups, including B2 and B3, for the opposite question.

1. The headers contain a sign in bit seven and a signed seven-bit
   scale. $00D5 puts the second sign in A0 and the first in B4.
   Equal signs add to zero modulo 256. Opposite signs add to $80.
   In **order-left**, `−2 < 3`, $0343 skips to $0352. Doubling B4
   produces no carry and the test succeeds.
2. With two negative values, $034A exchanges the magnitudes. In
   **order-negative** the comparison for `−2 < −3` then encounters
   $20 in the first high pair and $30 in the second. It fails.
3. $034D subtracts sign-extended scales. For **order-scale**, `9 < 10`,
   the difference is one. Doubling it leaves W2 clear. Equal scales
   instead take $0350 to the digit loop.
4. For a first pair `x` and second pair `y`, subtract `y` and one
   from zero. Adding `x` to the resulting byte `255 − y` carries
   exactly when `x > y`. A conditional branch clears ACC, so the
   reverse test can start from zero. A tie decrements both offsets.
   When the first offset changes from zero to $FF, W1 clears and
   the strict comparison fails.

[The twelve-digit example](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=035D&recording=order-long&step=206912#machine-code)
compares `1.00000000001` with `1.00000000002`. After five tied pairs,
$0A gives $01 and $02 gives $02. $0360 takes $0383. The next store
sets B4 to zero.

[Equality](trainer/01_runtime.asm#L546) has a different stopping rule.
It overwrites the lowest pair of each group with its header. Starting
at zero and eight, it tests the headers first, then the remaining
pairs in ascending order. Subtracting one from the byte difference
leaves W2 set exactly for a mismatch. A1 reaching $10 ends a complete
match. Compare **order-eq-same** with **order-ne-higher**. An edit
that retains extra digits in pair zero would have to account for this
destructive header store as well as the strict comparison.

## Who turns zero into true?

The comparison leaves zero in B4 for success and one for failure.
[Compare the subtractions in П9](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3FE7&recording=order-lt-lower&step=172151&compare=order-ge-lower&comparePc=3FE7&compareStep=172530#machine-code).
$3FE7 subtracts B4 from zero, setting W1 on success. RET and the
intervening jump preserve that flag. A conditional branch clears ACC
on both exits. $3DAB takes the increment on success.
[The complement at $3D1F](trainer/3d_translator.asm#L49) skips it.
$3D22 stores the Boolean and writes $20 to the expression class at $3C.
This is the place to distinguish a changed relation from a changed
arithmetic result.

## Why subtraction shares the adder

[Compare the sign stores](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=3DA2&recording=order-sub&step=111382&compare=order-subnegative&comparePc=3DA2&compareStep=116599#machine-code).
For `3.−2.`, the right header in B2 changes from zero to $80.
For `3.−(−2.)` it changes from $80 to zero. The
[exclusive OR](trainer/3d_translator.asm#L189) leaves the scale
intact. Both go through $3D97 and select the signed adder at $038A,
just as `3.+2.` does. The separate entry at $0386 flips **B3**.
Confusing the two predicts the wrong sign for **order-reverse**.
The [loop-limit test](trainer-bounds.md) uses $0386. Compare the
diagnostic offsets when the sum of magnitudes exceeds the scale limit.

## How П7 uses the same test

The [Iskra programming instructions, §5.7.5, p. 67](https://retro-computer.ru/Lists/DocumentList/Attachments/681/Процессор%20интерпретирующий%20«Искра-1256».%20ТО%20и%20ИЭ.%20Приложение.%20Инструкция%20по%20программированию.pdf#page=34)
describe the conditional ПЕРЕХ with `>`, `=` and `<`. The operands
are evaluated before deciding whether to transfer. The interpreter
implements these operations with slots $1598, $1597 and $1599.

In [the vector product](../software/library-03.txt), `И00<И02ПЕРЕХ М00`
starts with 2 in the first field and 7 in the second. П7 therefore
exchanges them at $1163 before [the strict test](p7/10_decimal.asm#L429).
$1165 returns zero in ACC. $1510 saves that zero in B4. With A3.low
equal to three and the operand indices equal, the result reaches
[the label test](p7/1e_display_adc.asm#L255).

[Compare the first and last decisions](https://ddanila.github.io/dac/iskra-1256.html?firmware=p7&pc=1ECE&recording=library-03&step=386384&compare=library-03&comparePc=1ECE&compareStep=489847#machine-code).
$1ECD subtracts B4 from zero. W1 set lets the program look up М00.
When И00 reaches 7 the fields tie, ACC returns one, and W1 clears.
$1ECE skips the lookup and the program computes the vector product.

In [figure 56](https://ddanila.github.io/dac/iskra-1256.html?firmware=p7&pc=15B2&recording=manual-56&step=467545#machine-code),
`А01>6` goes straight to $1165. The first point (2, 2) also tests
`А00+А01<4`. Equality at the boundary skips that transfer.
The second point (0, 0) takes it. For the header-first test compare
[П7 $1196](p7/10_decimal.asm#L505) with П10 $0370.

## Verify the predictions

Run `make firmware-reader RESTORED=1`. The
[guided recordings](../tools/trainer_order.py) check each operator,
selector and destination, including both П7 programs. For the trainer
IF expressions they also compute the answer directly from the decimal
literals. The [reader](../tools/order-algorithms.mjs) makes an
independent prediction from the pre-entry bytes, retaining the group
order, scales and precise stopping pair. Exercise these checks with
`node --test tools/reader.test.mjs`.
