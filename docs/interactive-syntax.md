# How FAST got its syntax

We compared three notations, called BASIC, Minimal and Systems. Minimal won
and is now simply FAST. The [reference](fast.md#language) has the current
rules. This page explains the choice.

The strongest reason is that you can enter meaningful names on the simulated
007-30 keyboard and still run the existing bytecode. The main cost is
editing. For the counted sum, cold entry and execution grow from 87.04 to
107.15 ms. A second RUN takes 30.21 ms in either editor. These are nominal
CPU times with no human typing delay.

The [syntax lab](../tools/interactive/syntax) compares the resident editor
with BASIC and Systems. DAC and the native compiler share the
[parser](../tools/fast/minimal.py). All results use the simulated original
CPU, 4 KiB RAM and a replacement 16 KiB ROM.

## Try it

Follow the [checkout instructions](../README.md#reproduce). Run
`make interactive-syntax-report` to build the resident ROM, run the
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

## Common rules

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
* The study also tests `proc add(amount)`, `let twice = amount * 2`
  and `call add(3)`. FAST has since gained typed parameters and `add(3)`.
  Define procedures before use. Arguments are copied to static slots before
  each call. Locals occupy static slots too. Recursion
  is excluded. The generated listing and source map show every extra
  statement. These extensions have separate measurements and carry no
  promise of free calls.

The resident editor implements the shared examples with up to eight
Latin letters per name. It accepts `+=`, `-=`, `*=` and `/=` with a literal, name or
simple indexed read. Use the host for declarations beyond scalar `byte` and `word`, named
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
the dictionary routines during entry. On the sum, lookup takes 7.23 ms of the
27.49 ms entry time. The editor caches the highest line number in page 15.
The fixed-slot prototype at b4b2659 scanned back from 199 for each append
and took 54.71 ms for entry.

The resident image populates 11,053 ROM bytes against 9,516 in the numbered
control. Source records grow up through pages 10–13. Names grow down in
page 13. Cell 127 holds the first record offset. The header stores the slot
in five high bits and the length minus one in three low bits. The remaining
bytes are letter contacts. The four array and decimal slots and 22 ordinary
slots keep their original bytecode operands. Deleting or replacing a line
reclaims unused records without renumbering surviving slots. A failed
allocation rolls back the dictionary pointer. Bytecode and arrays each
retain 1 KiB.

For the counted sum, line records take 28 bytes. The two names take 12,
leaving 980 bytes free. The earlier prototype reserved a whole page.
The report also models inline spellings and explicit aliases. Neither
alternative has measured ROM timings.

The native compiler checks word indices before converting them to byte
offsets. In the checksum example the common native path takes 340,015
ticks against 237,551 for the single-letter exporter with unchecked
narrowing. The counted sum takes 24,254 native ticks with either path.
The VM executes the same bytecode after name allocation.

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

## Editing and debugging

DAC preserves draft text, comments and physical source lines. The RAM
listing shows the statements typed into the machine. Long names and
static locals get short keyboard aliases. One statement can expand to
several numbered lines. Edit those statements in the source pane.
Use the [keyboard guide](interactive.md) to try a session.
