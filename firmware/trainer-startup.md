# Two commands before BEGIN or PROGRAM

Start at power on. Try `?9+3`. On a fresh machine, try `ВЫВОД(9+3)`
and press DISPLAY. The first prints `011 014 003`. The second prints
twelve. The difference is already visible at
[the first alternatives](trainer/16_startup.asm#L170).

## Question mark starts a keyboard test

$16C6 reads $3F at $1688, matching the question mark. The following
$90 asks for an argument. Zero selects the
[first offset at $2521](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2521&recording=instant-matrix-primary&step=1131#machine-code).
Read $26 from $2523, keep page $25 and enter $2526 with ACC zero.
BANK and CALL reach $0CA5 on П10 for a new line.

The [wait](trainer/23_workspace.asm#L594) is now just three instructions.
POLL at $2529 samples a request in W2. When quiet, $252A falls through
to $252C, which jumps back to $2529. **instant-probe** ends here.
Even DISPLAY is data in this loop. In **instant-keys**, DISPLAY,
RUN, DEBUG, TAPE and RECALL print `123 115 116 047 124`.

On a ready poll, the CALL at $252F enters $0C00. The raw value returned
by the keyboard goes into BA. ST leaves ACC zero, so the next ST
clears the ninth bit at $41. [The digit routine](trainer/0d_editor.asm#L82)
can also print a diagnostic with a leading bit. Here it prints
`BA >> 6`, `(BA >> 3) & 7` and `BA & 7`, retaining initial zeros.
$2538 emits a space. Each key takes four columns. Compare
[the sixteenth key](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2531&recording=instant-matrix-primary&step=5415#machine-code)
with [the next line](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2531&recording=instant-matrix-primary&step=5743#machine-code).

| Key after `?` | Device value | Three digits | Recording |
|---|---|---|---|
| S1 | $00 | 000 | **instant-pad** |
| S27 | $1A | 032 | **instant-row** |
| Shift S1 | $80 | 200 | **instant-shift** |

Each becomes the **same zero** in the [normal keyboard map](keyboard.md#where-the-raw-contact-disappears).
No lookup at $0E6C intervenes here. Follow the
[primary](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2535&recording=instant-matrix-primary&step=1263#machine-code) and
[shifted](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2531&recording=instant-matrix-shifted&step=30928#machine-code) recordings
to S107. These are controller inputs in the emulation. The test
cannot determine the legends on a particular keyboard.

## How the right parenthesis finishes a program

The ВЫВОД( key includes the opening parenthesis. The grammar matches
$E7 at $168C. The following bytes `05 69` call the output list at
$1B69, using the grammar base page $16 plus five. A closing $29
matches $168F. The next descriptor $B4 requests argument $0F.

[The dispatch at $2D02](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2D02&recording=instant-print-sum&step=35324#machine-code)
reads $F2 from $2D13. [ADDI $24](trainer/28_execution.asm#L1513)
supplies a dollar sign. JMP enters the second append of a shared pair
at $2D1A. Follow $21EB to [the store at $223F](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=223F&recording=instant-print-sum&step=35343#machine-code).
The translator wrote $24 at $00AF. The input contained neither a dollar
sign nor END.

**instant-print-before** stops at the RUN prompt. Compare the
[wait at $2294](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2294&recording=instant-print-sum&step=37008#machine-code) with
[the first fetch after DISPLAY](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=290A&recording=instant-print-sum&step=37073#machine-code).
In **instant-print-then** a second RUN and DISPLAY evaluates the same
list again. **instant-print-pair** prints `2 12` from `2,3*4`.
The list also accepts a string, a Boolean and a conditional expression.
For `3.**12`, use **instant-print-exp** and **instant-print-round**.
Pressing D-RUN before DISPLAY changes 531440 to 531440.999999.
The [power comparison](trainer-power.md) follows the discarded pairs.

## When IF supplies a Boolean

For a separate test, enter this complete program and press DISPLAY.

```
BEGIN
REAL A;BOOLEAN B;
B:=IF TRUE THEN TRUE ELSE FALSE;
A:=IF B THEN 1 ELSE 2;
ВЫВОД(A)
END
```

The second assignment uses a numeric conditional. The first has a
Boolean on **both** sides of ELSE. Compare **choose-simple**, where
`B:=TRUE` takes the direct grammar call at $1991. It still runs the
second assignment. It never needs the [rule at $1994](trainer/17_algol_tables.asm#L478).

The [grammar reader](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=192F&recording=choose-yes&step=58231#machine-code) takes the low
byte $94 of the call at $198E. Action eleven precedes the call to
$19A3 for the test. The $DB and $DA options match THEN and ELSE.

| Expression | Called rule | What to check |
|---|---|---|
| Test | $19A3, then $1986 | In **choose-inner**, another IF precedes the first THEN |
| THEN value | $19AA | The first alternative has its own entry |
| ELSE value | $1986 | In **choose-chain**, the last arm can start another IF |

Action two at $19A2 returns from this rule. During execution,
[$3F80](trainer/3d_translator.asm#L666) reads the one-byte value at
$42. Follow [the store of one](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=223F&recording=choose-yes&step=185363#machine-code)
to [the next read](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=2133&recording=choose-yes&step=187265#machine-code).
Changing just the condition to FALSE
[stores zero](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&firmware=trainer&pc=223F&recording=choose-no&step=185807#machine-code). Reading B then
selects two for A. **choose-save** uses `B:=IF B THEN C ELSE B`
after setting B true and C false. It also stores zero.

[The checks](../tools/trainer_prompts.py) connect each choice to a
particular grammar read, key contact or assignment. For a different use
of $1688, compare [the entry one byte early](trainer-waits.md#how-tape-reaches-2296).
