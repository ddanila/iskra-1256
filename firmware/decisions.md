# Decisions on busy interpreter paths

The inputs below are machine state at the named entry. A bank selects the
upper bit of a call address. PAGE supplies the high byte for indirect RAM.
Neither changes the location of a direct RAM cell. Open the linked address
and choose **Replay** to inspect a recording. The hit counts below are
from the larger [audit](../docs/firmware-audit.md).

## П7 editor and output

### Move the editor limit

[extend_editor_boundary at $0E0F](https://ddanila.github.io/dac/iskra-1256.html?firmware=p7&pc=0E0F#machine-code)
returns with A1 and B2 both equal to the old A1 minus one, modulo 256,
when ACC starts at zero. $0E10 stores to the address retained by the
preceding ADD. $0E11 reads the updated value with ACC cleared. The
addition of zero leaves both carry flags clear. The store to B2 clears
ACC. PAGE is unchanged and RET restores the caller's bank. An initial
A1 of $FF therefore gives $FE in both registers. No device is involved.

### Preserve a mode across the editor call

[set_input_mode at $1810](https://ddanila.github.io/dac/iskra-1256.html?firmware=p7&pc=1810#machine-code)
writes only the low nibble of A4. A caller entering at $1811 skips this
write. Preserve A4.high because the same register later carries transfer
flags. With the lower call bank selected and ACC zero, $00C5 loads BD.
XOR with 1 at $00C6 produces the W1 used after return at $1813.

| Test | True | False |
|---|---|---|
| BD equals 1 | Restore editor position at $1815, 250 visits | Skip to $1817, 65,063 visits |
| A3.high equals 0 after saving work position | Acknowledge and count keys at $1832 | Dispatch on A4.low through $181D |

The second comparison subtracts A3.high from zero. Only zero avoids
a low-nibble borrow. The two tests consume different definitions of W1.

### Detect the end of a stored program

[check_program_end_across_banks at $1845](https://ddanila.github.io/dac/iskra-1256.html?firmware=p7&pc=1845#machine-code)
switches to the upper bank before calling $21D1. That entry calls $2153,
which compares the two cursor components with ACC initially zero.

```text
if BD ≠ BA
    return W1 clear from $2155
else
    return W1 = (A7 equals BC) from $215B
```

Both XOR operations use zero to set W1 without changing the difference.
At $21D3 the observed page mismatches numbered 16,608 and the offset
mismatches 41,187. Both continue at $21E5. The 7,444 equal pairs go
through $21D5 to the return stack check. The comparison writes no RAM.
It leaves the difference in ACC until the conditional clears it.

### Stop sending buffered bytes

[buffered_output at $226C](https://ddanila.github.io/dac/iskra-1256.html?firmware=p7&pc=226C#machine-code)
fetches at $30C2 and sends at $3144 **before** testing A1. At $2270 ACC
is zero in the recordings. Subtracting one from the loaded A1 sets W2
for any nonzero byte. The audit shows 5,403 returns and 59,565 repeats.
The subtraction has no store. Moving it before the send would change
which byte the loop sends last.

## Trainer workspace

### Save the original stack pointer once

[test_workspace_mode_one at $2463](https://ddanila.github.io/dac/iskra-1256.html?firmware=trainer&pc=2463#machine-code)
sees zero and one at $35 in the original catalog. The exact test at
$2466 uses W1 from a low-nibble subtraction. With ACC zero on entry,
the prediction is

```text
if low(RAM[$35]) = 0
    RAM[$8C], RAM[$8D] ← RAM[$66], RAM[$67]
    RAM[$35] ← 1
dispatch via ROM[$2475] into page $23
```

Inspect the two rows at $2466 in the reader to see both outcomes.
A hypothetical value of 2 would skip the save too. A value of $10 would
take it. These last two cases follow from the instruction semantics.

[enable_workspace_flag at $250C](https://ddanila.github.io/dac/iskra-1256.html?firmware=trainer&pc=250C#machine-code)
sets a separate flag at $36 to one with zero ACC. The store clears ACC,
so $250F reads selector zero and reaches $237F. Entering the dispatch
directly skips the flag write.

### Decide which bytes consume a second slot

[classify_workspace_byte at $22D7](https://ddanila.github.io/dac/iskra-1256.html?firmware=trainer&pc=22D7#machine-code)
calls $21B1 before reading the translated byte at $47. Each pass
starts the tests with zero ACC. The table describes the subsequent
pointer adjustment, excluding movement inside the translator.

| Byte | Action | Deciding instruction |
|---|---|---|
| $00–1F | Advance pointer one, then repeat | AND $E0 at $22DB |
| $20–7F or $C0–FF | Repeat directly | XOR $80 at $22E3 after AND $C0 |
| $80–8F or $A0–AF | Return at $22ED | AND $10 at $22E9 is zero |
| $90–9F or $B0–BF | Advance pointer one, then repeat | AND $10 at $22E9 is nonzero |

For example, $81 returns and $91 consumes another slot. A change to bit
four also affects how the [descriptor decoder](trainer/grammar.inc)
interprets the argument. Inspect the two readers independently.

### Route a keyboard event

[route_keyboard_state at $0F18](https://ddanila.github.io/dac/iskra-1256.html?firmware=trainer&pc=0F18#machine-code)
uses selector zero to enter $15F0. The next selector comes from $31.
Values 0 and 1 share $15FA, 2 selects $15FD and 3 returns at $15F9.
The dispatch clears ACC and sets the call bank from the target page.
Changing one of the first two slots can separate two states that now
share a handler.
In [the typed field and the loaded block](trainer-waits.md), the same
state selects $15F9 twice. Look at the saved word to predict whether
its RET will reach $1114 or $2296.

[dispatch_skip_action at $2400](https://ddanila.github.io/dac/iskra-1256.html?firmware=trainer&pc=2400#machine-code)
uses A0 instead. With ACC zero, the slot is $2400 plus the low byte of
3 + A0. The audit pairs 0 with $2409, 1 with $2414, 2 with $241E, 3 with
$2418 and 5 with $2428. [Trace the incoming actions](trainer-skip.md#the-unused-column) to see
why $87 passes over the bias instruction that would produce 4.

### When a recording ends inside a loop

A branch can have two verified exits even if every completed session
took the same one. Compare [RETURN before and after the terminal
statement](trainer-return.md). The last flag writer is $2DA2 in both
cases. At $2DA4 the W1 = 0 exit has a recording through two identical
turns of the copy loop. The W1 = 1 exit has a completed session.
**Bounded recordings only** identifies the first kind of evidence in
the decision view. Its replay starts at the tested branch. The counts
refer only to completed sessions.

For a decision that consumes a flag **across** a RET, compare the
[direct and complemented relations](trainer-order.md#who-turns-zero-into-true).
The arithmetic runs in П10 and the flag that matters is written
after returning to П9.

## When only one outcome has a witness

The **Checked caller condition** in DAC has two parts. Read the
assumptions first. Then follow the linked instructions that force the
observed value. The other successor still says **Unobserved**. These
arguments give no extra credit in the audit. An additional predecessor,
a different store or a new outcome can invalidate the reasoning.

### Can the copy cross back into the first group?

Start at [the CALL at $025E](trainer/01_runtime.asm#L195).
The store at $025B leaves ACC zero. The code at $00CE sets A0 to
7 + 1 + 7 = 15. [The copy](trainer/01_runtime.asm#L1014) steps A1 back
after each byte. It decrements A0 only if the low three bits of
`B1 − A0` differ from zero. The first match must be one of
15, 14, …, 8. Equivalently, A0 is `8 | (B1 & 7)` on exit.
$059C leaves ACC zero. Adding A0 twice always carries through bit three.
Thus [the branch at $05A0](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=05A0#machine-code)
takes $05AA. The existence of a separate dispatch to $05A2 does not
give the copy a fall-through witness.

### Check the most recent writer

* [$08D2](trainer/06_arithmetic.asm#L952) tests the subtraction of one
  from A3.low. $08BF has already diverted zero. On the route through
  $08C5 the digit survives unchanged. Every value from one to fifteen
  therefore sets W2.
* [$2560](trainer/23_workspace.asm#L735) tests a carry from $255D.
  The store to $43 leaves the flag intact. With a digit in BF, the
  [decimal count](trainer-declarations.md) cannot exceed 219. Adding
  $EA to the previous prefix already excluded 22 and above.
* [$36CC](trainer/32_expressions.asm#L1259) looks past **two** returns.
  $20A9 cleared ACC. Adding [one byte at $20AA](trainer/20_pointers.asm#L256)
  to zero cannot carry through bit three. ST, RET and RET leave W1
  clear. DEBUG takes [another route](trainer-record-fields.md)
  through $36C8. No changed comment end can change this flag on
  the copy path.

The harder [quotient test](trainer-quotient.md#can-operation-six-keep-a-nonzero-mode)
requires following two register digits around a loop.

## Verification

Run `make firmware-reader RESTORED=1`. The [decision checks](../tools/check-decisions.mjs)
predict stores and successors from the incoming state across the recorded steps.
The script checks every recorded occurrence of each listed test site and
requires the test sites to occur. Audit totals include sessions outside
those recordings. A site with a single recorded successor can have other
exits. [The caller checks](../tools/decision-proofs.mjs) verify the incoming
edges, instruction bytes, flag writers and preconditions separately.
