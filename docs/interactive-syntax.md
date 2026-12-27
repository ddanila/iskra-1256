# A readable language for FAST Interactive

**I recommend Minimal**, with optional type declarations from Systems.
The strongest reason is that you can enter meaningful names on the simulated
007-30 keyboard and still run the existing bytecode. The main cost is
editing. For the counted sum, cold entry and execution grow from 87.04 to
138.26 ms. A second RUN takes 30.21 ms in either editor. These are nominal
CPU times with no human typing delay.

The three prototypes live in the [syntax lab](../tools/interactive/syntax).
They leave the [regular editor](interactive.md), native compiler and DAC
unchanged. All results use the simulated original CPU, 4 KiB RAM and a
replacement 16 KiB ROM.

## Try it

Follow the [checkout instructions](../README.md#reproduce). Run
`make interactive-syntax-report` to build the experimental ROM, run the
comparisons and generate `build/interactive/syntax/report.md`. The same
directory contains the three sets of source files, `metrics.csv`, detailed
`results.json` and the assembly, ROM and validity mask.

```sh
python3 -m tools.interactive.syntax keys <<'KEYS'
total = 0
for index = 1 to 20
    total += index
end
print total
<LIST><RUN>
4 for index = 1 to 30
<RUN>
KEYS
```

The ROM prints the listing, 210 and 465. The adapter sends one contact per
letter in a name and one per keyword. The ROM groups letters, looks up the
name, assigns a register, stores the line and reconstructs names for LIST.
It also numbers new lines 2, 4, 6 and so on. Use 3 to insert between 2 and
4, enter 3 alone to delete, or give an existing number to replace that
line. A bare assignment appends a statement. Use `?total=9` for an
immediate assignment and `=total` to inspect it. Use `<BREAK>4` on its own
line to toggle a breakpoint before line 4. Editing cancels a pause.

English and Russian keyword legends can use the same switches. Try
`ДЛЯ index = 1 ДО 20`, `КОНЕЦ` and `ПЕЧАТЬ total`. The adapter translates
the legends. The ROM displays English keywords and Latin identifiers.
The text adapter also removes comments, converts literal bases and maps
`==` and `!=` to the existing comparison keys. A physical user would press
the equivalent keys. No hardware modification or physical test was performed.

## Three ways to write Euclid's algorithm

Modern BASIC makes the kind of closing statement explicit. Numbers help
when correcting a particular line at a terminal. They take up space and
can distract from the algorithm. The host parser also accepts unnumbered
BASIC.

```text
10 INPUT left, right
20 WHILE left <> right
30     IF left > right THEN
40         left -= right
50     ELSE
60         right -= left
70     END IF
80 END WHILE
90 PRINT left
```

Minimal uses a single closing word. Indentation helps distinguish the
two adjacent endings. It avoids additional keys for braces and lets a
reader see the calculation without declarations.

```text
input left
input right
while left != right
    if left > right
        left -= right
    else
        right -= left
    end
end
print left
```

Systems shows the representation at first use. Its explicit declarations
catch misspelled names, a particular advantage when an implicit global
would otherwise silently start at zero. It needs extra legends for braces
and ranges.

```text
word left = input()
word right = input()
while left != right {
    if left > right {
        left -= right
    } else {
        right -= left
    }
}
print(left)
```

To inspect the host translation or run a native project, use a generated
example. The other dialect names are `basic` and `systems`.

```sh
dir=build/interactive/syntax
python3 -m tools.interactive.syntax lower minimal < "$dir/minimal/gcd.txt"
python3 -m tools.interactive.syntax export minimal < "$dir/minimal/gcd.txt" > "$dir/gcd.fast.json"
python3 -m tools.fast run "$dir/gcd.fast.json"
```

## Proposed common rules

* Use case-insensitive names, one statement per line, optional indentation
  and `//` comments. Assignment uses `=`. Test equality with `==` and
  inequality with `!=`. Comparisons produce 0 or 1. From low to high,
  precedence is OR, XOR, AND, comparisons, shifts, addition, multiplication
  and unary operators. Use parentheses for grouping.
* Keep unsigned 16-bit arithmetic, explicit `byte` narrowing, checked byte
  arrays, packed decimal operations and Q4.12 primitives. Use `for i = 1 to n`
  for an inclusive loop. Reserve `until` for the end of `repeat`. Systems
  also tests `1..=n` and a positive constant exclusive bound such as `0..<16`.
* The host accepts alphanumeric names with underscores starting with a
  letter, `true`, `false`, `0xff`, `0b1010`, digit separators and folded
  integer constants such as `const width = 8 * 4`. Array declarations use
  `byte pixels[256]`. Compound assignment has a scalar destination.
* The host study also tests `proc add(amount)`, `let twice = amount * 2`
  and `call add(3)`. Define procedures before use. Arguments are copied to
  static slots before each call. Locals occupy static slots too. Recursion
  is excluded. The generated listing and source map show every extra
  statement. These extensions have separate measurements and carry no
  promise of free calls.

The direct-entry prototype implements the shared examples with up to eight
Latin letters per name. It accepts `+=` and `-=` with a literal, name or
simple indexed read. Use the host for declarations beyond `byte`, named
constants, general compound expressions, local scope and procedure arguments.
The ROM retains the original parameterless `PROC` and `CALL` forms.
LIST shows the expanded form, including the original single equality sign.
A long name gives error 12 and a full slot group gives error 13.

## What the measurements mean

The [study](../tools/interactive/syntax/study.py) compares independent
readable fixtures with the [existing П7 controls](interactive.md#comparing-real-п7-listings).
With the original letter assignments restored, every matched variant must
produce identical keyboard tokens. The actual runs use newly allocated
slots. The resident and host translations of Minimal must agree byte for
byte across all four code pages. Slot changes can change operand bytes
relative to the old program. The study checks emitted size, execution ticks,
retired instructions and answers on both execution paths. Application checks
also compare cached runs, device output and the resident Mandelbrot grid.

The other dialects reach the original ROM through host translation. Their
entry and translation times cover the compact listing, excluding host
processing. Only Minimal has direct named entry. The circuit comparison
replays the counted sum edit session on the reference and edge models,
including display and RAM. It does not cover every program.

The benchmark separates keyboard processing from RUN to dispatch, which
includes program initialization. The name lookup column is the time in
the dictionary routines during entry. On the sum, only 5.60 ms of the
54.71 ms entry time goes there. Automatic numbering currently searches back
from line 199 for each append. Caching the last line is worth testing
before making name lookup more complicated.

The experimental image populates 10,851 ROM bytes against 9,516 originally.
Page 13 holds 26 eight-byte slots. Four slots serve array and decimal names
and 22 serve ordinary names, including procedure names. Replacing or deleting
a line triggers a scan of stored references to release unused slots. Names
used only at the prompt can be reclaimed then. The scan buffer reuses the
64 bytes reserved for block translation before compilation begins. Source
records now have 765 usable bytes. Code and array storage each retain 1 KiB.

For the counted sum, records use 28 bytes. Adding the whole dictionary
page costs 284 bytes in total. Storing a length and spelling at each
reference would take an estimated 58 bytes in total. Explicit letter
aliases with a slot and length per spelling would take 42. Inline names
need resolution again on translation. Aliases require users to maintain
a second notation. Both alternatives are storage and lookup models.
Only the fixed dictionary has measured ROM timings. A packed dictionary
sharing free source space would be a useful follow-up.

## How to interpret the ranking

The [scoring model](../tools/interactive/syntax/metrics.py) weights
readability at 30%, keyboard effort at 25%, memory at 20%, implementation
simplicity at 15% and native compatibility at 10%. Keyboard scores use
average contacts plus one Shift press per consecutive run of high-bit
contacts. BASIC and Systems assume custom legends, including single keys
for braces. Removing BASIC line numbers nearly closes the keyboard gap.
Memory scores assume the same dictionary and packed records for all
three, so they tie. Character counts, repeated expressions and punctuation
are supporting evidence.

Readability, simplicity and native fit are editorial judgments on a
ten-point scale. BASIC gets 8, 8 and 7 for familiar blocks, extra ending
rules and numbered editing. Minimal gets 9, 9 and 9 for a compact grammar
close to native FAST. Systems gets 8, 7 and 9 for explicit types, additional
syntax and direct type mapping. The report doubles each weight separately.
This sensitivity test holds the judgments fixed. There was no user survey.

## Migration proposal

Keep the numbered format as the machine interchange and debugger address
space during development. Start with names, optional numbering, `to` and
scalar updates. Preserve the editable text and map diagnostics back to
the original statement. Do not silently replace a named draft with LIST.

In DAC, keep original text, slot names and line mappings together. Show
the compact machine listing separately and use the same mapping for
breakpoints, variable inspection and native export. Share the tested
grammar with the browser before enabling the mode. Keep named constants
and richer literals in the host until resident support is measured.
Evaluate static arguments and locals separately against the existing
procedure ABI. Defer recursion, new numeric representations and larger
arrays until there is a measured memory and execution budget.
