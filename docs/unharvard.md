# UnHarvard on the Iskra-1256

The Iskra executes machine code only from program memory, which is ROM.
A program in its RAM is data to the processor. UnHarvard is a replacement
for the П7 ROM card that adds 8 KiB of program RAM. It loads a program from
cassette and the unmodified processor executes it at full speed. The
machine's own RAM, 4 to 64 KiB, stays available for data.

**The card exists only in simulation.** There is an unrouted circuit study and
no tested hardware. The [checks before hardware](#decision-before-hardware)
list what must be measured on a real machine first.

An ordinary store still goes to data RAM, so software has to send each program
byte to the card explicitly. A [second design](#the-alternative-shadow-writes)
copies ordinary stores instead, but needs a connection to the П1 memory board.

## How it works

The processor can read program memory and has no way to write it. The card
turns reads into commands. The TABLE instruction reads one byte at an address
chosen by the accumulator. When it reads $0700 plus a number, the card takes
that number as a command, called a token below.

For example, to store $5A the program reads two addresses.

| Read | Token | The card |
|---|---|---|
| $078A | 8A | Remembers the low half, A |
| $0795 | 95 | Adds the high half, 5, stores $5A and moves to the next byte |

From power-on to a running program:

1. The processor starts at $0000 as usual and finds the card's monitor there
   instead of П7.
2. The monitor reads the header from cassette without waiting for a key.
   If no drive answers or there is nothing to read, it switches to the
   [firmware that the card holds](#the-firmware-on-the-card). It stops if the header is wrong.
3. It sends each program byte to the card with two tokens, reads it back with
   a third and adds it to a checksum. Data RAM holds only the current byte
   and the counters.
4. It locks the card against writes and compares the checksum. A mismatch
   stops it before the program runs.
5. It clears the cells it used and jumps to $2000.

The program then drives the screen and keyboard itself, without П7. СБРОС
enters $0100, where the monitor starts loading from the cassette again.

### The firmware on the card

The card also has 16 KiB for the program that the machine would run without a cassette,
either a copy of П7 or [FAST Interactive](interactive.md). It starts if there is nothing to
load, and software can switch to it as well. That lasts until the power is turned off, and
program RAM is lost at the same moment.

| Program address | With the monitor | After switching to the firmware |
|---|---|---|
| $0000–1FFF | Monitor. $0780–07FF answers tokens | Firmware |
| $2000–3FFF | Program RAM | Firmware |

## Build a program

The [FAST guide](fast.md#compilation-targets) covers the language and this
target. A program starts at $2000 and can use 8 KiB. Rebuild machine code that
was written for another address. `--kib` tells how much data RAM the machine has. From
the repository root with the [checkout prerequisites](../README.md#reproduce):

```sh
python3 -m tools.fast build examples/fast/projects/slot.fast --target unharvard --asm examples/fast/lib/p7-slot.asm -o build/slot/example
python3 -m tools.fast run build/slot/example.iskra.json --cassette build/slot/example.tap
```

The result is 42. The `.tap` file holds logical tape zones for the
simulator. Recording it on a physical cassette has not been tried. Without
`--cassette` the runner skips the monitor and fills program RAM itself. The
native and browser CPUs use the same [card
model](../third_party/dac-emulation/machines/iskra1256/unharvard.h). The
FAST trace compares the functional CPU and the edge model during a cassette
boot. They share the command decoder. The independent RTL test derives calls
from the simulated program connector.

The [assembly library](../examples/fast/lib/p7-slot.asm) exports
`slot_patch(page_id, offset, value)` and `slot_read(page_id, offset)`.
Use pages 0–31 and byte offsets 0–255. Only the low five page bits
are transmitted. The [FAST example](../examples/fast/projects/slot.fast)
writes and reads 42 at $3FFF. Reserve that byte when using the example.
Inside a relocatable assembly routine, P7TOKEN expands to BANK and
CALL13 $0700 and consumes one extra stack slot. The loader demonstrates
sequential writes. Avoid changing the active routine or a live return
target.

## Compile FAST on the Iskra

A compiler written in FAST runs on this machine and **compiles its own source**. The
result compiles it again to the same bytes. The Python compiler takes part only once, to
build the first copy. `make fast-self` repeats the whole chain in simulation and then
compiles [GCD](../examples/fast/self/gcd.fast) with the compiler that the Iskra made.

Short programs need 8 KiB of data RAM to compile. A long one with segments takes [more
rounds](#a-program-that-needs-more-ram) if there is less RAM, and the compiler itself needs
one in 64 KiB. The programs that it makes run with 4 KiB unless their arrays need more. The compiler is longer
than the card, so it consists of [segments](fast.md#segments). Each has a [file of its
own](../examples/fast/self/compiler), and the [build tool](../tools/fast/selfhost.py) joins
them with the library to the text on the tape. It gives each segment only those of the
[shared procedures](../examples/fast/self/compiler/shared.fast) that it calls and of the
constants that it names. In the common part their names would take RAM all the time.

1. The Iskra starts cold with a cassette that holds the
   [compiler](../examples/fast/self/compiler). The source is behind it or on a
   [cassette of its own](#from-the-keyboard-to-a-program).
2. [`words`](../examples/fast/self/compiler/words.fast) puts the words of the language into
   data RAM, and the monitor loads the next segment.
3. [`reader`](../examples/fast/self/compiler/reader.fast) reads the source zone by zone. It
   knows the words, the names and the blocks, keeps about one byte for each word, called a
   token below, and puts the operators of an expression behind their operands. Then it winds
   the tape back to the next segment.
4. [`types`](../examples/fast/self/compiler/types.fast) moves the tokens to the end of RAM
   and writes them from the beginning again, as the next two and `settler` do. It finds the
   type of each value in a program with fractions, `long`, `fixed` or `decimal`, and
   [`values`](../examples/fast/self/compiler/values.fast) [turns their work into
   calls](#how-fractions-become-calls). Other programs skip both.
5. [`typer`](../examples/fast/self/compiler/typer.fast) checks types and arguments, gives
   the variables their cells and turns statements for the screen into calls of the library.
6. [`ranges`](../examples/fast/self/compiler/ranges.fast) finds the [words that need only a
   byte](#words-that-need-only-a-byte).
7. [`settler`](../examples/fast/self/compiler/settler.fast) [settles each
   expression](#how-an-expression-is-settled). A `for` loop becomes an `if` and a `repeat`.
8. [`calls`](../examples/fast/self/compiler/calls.fast) refuses a program that nests more
   than 16 calls and notes what each segment of the program uses of the library.
   [`fraction_library`](../examples/fast/self/compiler/fraction_library.fast) adds the
   procedures for fractions and [`library`](../examples/fast/self/compiler/library.fast) the
   others.
9. [`writer`](../examples/fast/self/compiler/writer.fast) makes the code. It repeats each
   procedure until its [addresses stay](#what-it-takes), and the program until its calls do.
   This needs no tape, so a wrong program is found before anything is recorded. Of a program
   with segments it makes and records one after the other. So what only the code shows comes
   when the segments before it are recorded: `?2`, `?4`, `?6`, `?18` and `?19`. All other
   errors come before the first one.
10. The screen shows `NEW TAPE Y/N`. To get a cassette with just the program, put in a
    blank one and press any key but `N`. Another round records the program, rewinds and
    shows `OK`. СБРОС starts the monitor, which loads the new program.
11. With `N` the same cassette stays in. The program goes **behind its source and over
    whatever follows there**. Then the tape winds to its start, the compiler skips itself
    and the source, and the program starts by itself.

### A program that needs more RAM

All segments of a program are in RAM as tokens at the same time, and only the common part
has to be. So if RAM does not hold them all, the compiler takes several rounds, each with
the tokens of the next few segments. `reader` stops at the first segment that does not fit
and notes where it begins. The next round reads the common part once more and winds on to
that place. The cassette comes out the same, byte by byte, whatever the RAM.

The rounds go over the program **twice**. First they do everything but record, so every
[error](#errors) shows while the new cassette is still blank. Then they do it again, and
each records its segments behind those of the ones before.

* With one cassette nothing changes but the time. The compiler asks its question once and
  winds the tape itself.
* With separate cassettes it asks for them again in each round, by name: `SOURCE TAPE` and
  `COMPILER TAPE`. `NEW TAPE Y/N` comes in the first round that records, and the later ones
  ask for `PROGRAM TAPE`, which has the first segments already.
* The largest segment and the common part have to fit. For the compiler that is 24 KiB.
* `reader` also collects what the whole program needs of the library, such as whether it has
  fractions. The rounds that record know that from the first segment on.

`reader` guesses how many segments fit from the length of their tokens, which may grow later.
If RAM runs out before the round has recorded anything, it begins again with fewer
segments, and the rounds after it take no more than that. The numbers for the next round stay in variables without a first value, which the
[first segment leaves alone](fast.md#segments). A round has up to 14 segments, and a program up to 254.

### From the keyboard to a program

With [FAST Interactive on the card](#the-firmware-on-the-card) one Iskra does everything:

1. Turn the power on with an empty drive. FAST Interactive starts. Type a program and try it
   with RUN.
2. Put in a blank cassette and write the program to it with
   [`<LINE>"NAME"`](interactive.md#a-listing-on-tape).
3. Turn the power off. Put in the cassette with the compiler and turn the power on again.
4. The compiler finds no source behind itself and shows `SOURCE TAPE`. Put in the cassette
   with the listing and press a key.
5. When it has read the listing it shows `COMPILER TAPE`. Put its cassette in again, as the
   other segments are still to come, and press a key.
6. At `NEW TAPE Y/N` put in a blank cassette and press a key. After `OK` press СБРОС, and the
   program runs.

With `N` at the end the program goes behind the compiler, on the compiler's cassette. The
[test](../tests/test_fast_route.py) does all of it on one simulated machine, key by key.

A program ends at $2002 with the result of `main` in B0. To compile another source and
keep the cassettes:

```sh
python3 -m tools.fast.selfhost examples/fast/self/gcd.fast -o build/fast/self
```

[Watch it in
DAC](https://ddanila.github.io/dac/iskra-1256.html?lesson=fast-14#machine-code). The lab
shows the size of the program that the Iskra records. Put the compiler's own source behind
it, and the lab can start the new compiler with the same source and compare the two
generations. A program that you type goes there from [FAST
Interactive](https://ddanila.github.io/dac/iskra-1256.html?mode=interactive&program=multiply#route).

### Errors

An error stops the compiler and shows `?`, a code and the line of the source. The codes of
[FAST Interactive](interactive.md) up to 13 mean the same here, and these are more:

| Code | Meaning |
|---:|---|
| 18 | The program is too long for the card |
| 19 | A procedure with a result ends without `return`, or `return` has no value |
| 20 | Too few or too many arguments |
| 21 | More than 16 calls inside each other, which is all the processor remembers. Reading a table is one too |
| 22 | The new name is a word of the language |
| 23 | Types that do not go together, as in `decimal d = a` with a `byte a` |

In a program with segments the lines count from the start of the whole source.

### The language it knows

This is a part of [native FAST](fast.md#native-programs). The Python compiler accepts the
same source with the same result. The part is large enough for what FAST Interactive
[writes to tape as a listing](interactive.md#a-listing-on-tape), so **a program can be
[typed, run, listed and compiled](#from-the-keyboard-to-a-program) without a modern
computer**. The
[test of that way](../tests/test_fast_route.py) takes every example and every
[ported program](interactive.md#ports-of-п7-programs) that fits the card from the listing to
machine code. Each shows the same screens as the program that was typed.

* Variables hold a `byte`, a `word`, a `bool`, a page as `page p = data`, or a number with a
  sign: `sbyte` from -128 to 127 and `integer` from -32768 to 32767. Arrays are
  `byte data[256]`, with the sizes that native FAST allows, `word data[128]` and
  `integer data[128]`. An array in a procedure
  keeps its values between calls, unless it begins with one. `table` stands before the
  procedures and has up to 224 numbers and characters, or numbers with a sign as in
  `table steps: sbyte = -1, 1`. A `const` is one number. All elements of an array may begin with one number, as in `byte data[256] = 32`.
* `record point(x: byte, y: word)` declares two variables, `point.x` and `point.y`. The name
  of a field has up to 14 letters, as in [this example](../examples/fast/projects/records.fast).
  `record ball[8](...)` is an [array of records](../examples/fast/projects/balls.fast) on one page.
* [`long`, `fixed` and `decimal`](fast.md#signed-and-fixed-point-arithmetic) with
  `digit`, `add_carry` and `sub_borrow`, and arrays of them such as `long data[64]` and
  `decimal data[32]`. A program has either these types or fractions.
* A `string` with `append`, `length` and `clear_string`. `text[0]` is one of its characters.
* Procedures take and return any of these types, but return no page. A parameter without a
  type is a word. One that gives a result, or takes a table, a `long`, `fixed` or `decimal`, has to
  stand before its calls. One that gives none
  may come later, and then its parameters are words. `main` comes last and has no parameters.
* A [table as a parameter](fast.md#native-programs), as in `proc draw(rows: table, n: byte)`. A
  procedure that takes one has no parameter of four or eight bytes, and only single elements of it
  can be read.
* `print`, `write`, `put`, `at`, `input`, `key`, `poll` and `wait` do
  [what they do in FAST Interactive](interactive.md), and so does `random(n)`.
  `put data[first : count]` shows a part of an array or a table, `input data[first : count]`
  reads one, and `data[first] = "TEXT"` stores a text.
* [Parts of a text](fast.md#parts-of-a-text) are compared with `==` and `!=`, `number( )`
  reads the number in one, and `data[first : count] = number` writes a number into one.
* [Fractions](fast.md#fractions) with all their operators and functions, in arrays, constants
  and parts of a text, for `input` and with `x : 8.3`.
* `save`, `load` and `rewind` keep [parts of arrays on tape](interactive.md#programs-and-data-on-tape).
  `device` and `output` drive [other devices](interactive.md#the-printer-and-other-devices).
* `if`, `else if`, `else`, `while`, `while true`, `repeat` and `until`, `for` with `to` or
  `downto`, `break`, `continue`, `return` and `restart`.
* Expressions have `+`, `-`, `*`, `/`, `mod`, `shl`, `shr`, `and`, `or`, `xor`, `not`, the
  comparisons, `^`, `qmul`, `norm`, `slt`, `true`, `false`, brackets and the conversions
  `byte(x)`, `word(x)`, `sbyte(x)` and `integer(x)`. A text of one character is its
  number, and `0x1F` and `0b1010` are numbers too. [Arithmetic has 16
  bits](fast.md#whole-numbers), as everywhere in FAST.
* `min`, `max`, `isqrt`, `peek` and `poke`. A program may use these names for something else.
* `=`, `+=`, `-=`, `*=` and `/=`, for variables and elements.
* A line that ends with a comma goes on in the next one.
* `segment` splits a program that is longer than the card.
* `io(command)`, `xchg(output)` and `poll()` drive the devices.
* `asm ADDI 23 | ST BF` puts instructions into a program, [the same
  ones](fast.md#native-programs) as with the Python compiler. `ranges` puts their
  bytes in place of their text.

* [`import`](#files-that-a-program-imports) and `export proc` for programs in several files.

Procedures in assembly from other files are missing.

The processor has no instruction for a product, a shift or the bits of two variables, and
the screen and the keyboard need several each. Procedures of a
[library](../examples/fast/self/library.fast) do that, and only those that a program uses
become a part of it. They are FAST, and the segments of the compiler hold their tokens. The
procedures [for the tape](../examples/fast/lib/tape.fast) and [for
fractions](../examples/fast/lib/fractions.fast) also serve the Python compiler, and so does
the [machine code](../examples/fast/lib) for the tape, for devices and for fractions. That
stands in the library as code with marks where it calls something, where it has its own
address and where it takes a parameter. A program with `save` or `load` gives up one page of
RAM for the header of a file. Bits with a number on one side need no procedure, and [most
other numbers](#numbers-known-in-advance) do without one too. So do two values of the type `bool`,
which are 0 or 1: `a or b` becomes `a + b != 0`, `a and b` becomes `a + b == 2` and `a xor b`
becomes `a != b`. `and` and `or` in a condition only jump.

The library cannot read a table, which stands in the code of the program. So a part of a
table goes through a short procedure that the compiler adds to the program. It hands over one
element after another. A table that goes to a procedure is a number there. Reading it calls
`lookup` in the library, for which [`calls`](../examples/fast/self/compiler/calls.fast) writes a
comparison for each table that some call names. So the last of ten takes longer than the first.

A sign needs a procedure only for `/`, `mod` and `shr`. Sums, products, bits and `shl` are
the same with and without one. A comparison first moves both sides up by half their range,
which keeps their order.

| Words 50000 and 570 | Time | Code with the procedure |
|---|---:|---:|
| `a * b` | 1.1 ms | 107 bytes |
| `a * 10` | 0.4 ms | 107 bytes |
| `a / b`, `a mod b` | 1.5 ms | 161 bytes |
| `a / 16` | 0.02 ms | 8 bytes, no procedure |
| `a shl 3` | 0.05 ms | 32 bytes, no procedure |
| `a shr 3` | 0.2 ms | 121 bytes |
| `a and b` | 1.6 ms | 218 bytes |
| `a / b`, `a mod b` as `integer`, -30000 and 570 | 1.6 ms | 317 bytes |
| `a shr 3` as `integer` | 0.3 ms | 238 bytes |

Indent with spaces if you want to. Names have up to 15 letters, digits and `_`, and capital
letters count as small ones. The global variables and those of one procedure may be 148
together, where a word counts twice, and so does the limit of a `for` if it is no number. A
segment has room for 151 procedures, 12 arrays and 19
tables, and a program for 83 fractions outside arrays. A name takes its length and 5 bytes
more at the end of RAM. Blocks may be 16 deep, where a `for` counts twice and each `else if`
once more. With 8 KiB of data RAM the source may have about 420 short statements like `a +=
1` in one segment.

[Code](#errors) 2 stands for a statement with more than 253 bytes of code. A step with a `long`
or `decimal` is a call or two, so a long line with them gets there first. Two lines are the
way out. Code 16 stands for a
tape without a source or one that ends before the source does. A program with too many
variables of four and eight bytes gives 13. An index that turns out to be
outside a string or an array of several pages stops the program, and so does a division by
zero.

### Files that a program imports

The Iskra reads the tape once, in order. So **each imported file stands on it before the
files that import it**, and the program is the last one. Every file is a text of its own
with a zero byte at its end. Its first line gives its name:

```text
export "lib/format.fast"
export proc print_decimal(value: decimal)
```

`import "lib/format.fast"` finds out whether that file has gone by. It compares only the
last part of the path up to the dot, with up to 14 letters, so `import "FORMAT"` means the
same. A missing file gives error 7. An imported file has variables, constants, tables and
procedures, but neither `main` nor segments. All files share one set of names, and what a
file declares belongs to every segment of the program.

The build tools put the files in this order and add the first line. The Python compiler
accepts the line and ignores it. The lines of all files on the tape count as one text when
the Iskra shows an error. This command translates that into a file and its line:

```sh
python3 -m tools.fast.selfhost examples/fast/projects/imports.fast
```

### How fractions become calls

A fraction takes five bytes, so no later segment could treat it like a byte or a word. The
library works on two numbers in page zero, F and G. The compiler writes a call for each
step, and from there on the program has only bytes, words and calls:

| FAST | Calls |
|---|---|
| `x = y * 2 + 1` | Load F with `y` and G with 2, multiply, load G with 1, add, check the result, keep F in `x` |
| `x = (a + b) * (c + d)` | Put the first sum into RAM while F holds the second one. Then that goes to G, and the first one comes back |
| `t[n] = x` | Load F with `x`, find the place of the element and check `n`, keep F there |
| `t[f(1)] = x` | Find the place first, since `f` may change `x` |
| `n = integer(x) + 1` | The call that cuts the digits of F after the point gives a word, which the rest uses like any other |

An operand that follows its operator directly goes to G, so F need not wait. Other numbers
wait in the page behind the fractions of the program, the last one on top. There is room for
51, and a program that needs more stops there.

The program clears the pages of its fractions when it begins. So a first value of 0 takes no
code, unless it belongs to a segment behind the first one or to a procedure.

A [wrong operation](fast.md#fractions) such as a division by zero leaves a mark in page zero,
and the program stops when the value is about to leave F.

### How LONG, FIXED and DECIMAL wait

A `long` or a `fixed` takes four bytes and a `decimal` eight. Their values wait in one page of RAM, the last one on
top, two bytes for each step of the way. The compiler writes calls that put a value
there and calls that replace the last two by a result:

| FAST | Calls |
|---|---|
| `x = y + 1` with `long` | Put `y` there and 1, add, take the sum to `x` |
| `n = byte(x * y)` | Put both there, multiply, and one more call takes the result and gives its lower word |
| `f(x, n)` | `x` goes there and so does `n`. The procedure takes them to its parameters when it begins |

The [procedures](../examples/fast/self/wide.fast) are FAST with a little
[machine code](../examples/fast/self/wide.asm), and a program gets those that it uses. Products
and quotients run in the [same routines](../examples/fast/lib/long.asm) as with the Python compiler. The way through RAM takes longer than what the [Python
compiler](fast.md#signed-and-fixed-point-arithmetic) writes into each line:

| One step | Time |
|---|---:|
| `long`: `x + y`, `x * y`, `x / y` | 1, 2 and 3 ms |
| `fixed`: `x + y`, `x * y`, `x / y` | 1, 2 and 6 ms |
| `decimal`: `x + y`, `x * y`, `x / y` | 2, 50 and 28 ms |

### Words that need only a byte

FAST Interactive has only words, and most of them never pass 255. The processor needs two or
three times as many instructions for a word, so `ranges` looks for those that a byte is enough
for:

1. It goes over the program once and notes the place of each assignment and each `for` loop
   that gives a word its value.
2. It goes over these places and works out the greatest value of each expression from the
   greatest values that its variables have had so far. It repeats this until nothing grows.
   A variable that still grows in the fourth round counts as one without a limit.
3. The assignments to those that stayed below 256 become assignments of bytes. The next
   segment finds in a table that their other uses take a byte too. The variable that holds
   the limit of a `for` loop is a byte as well if its value fits.

| FAST | Greatest value |
|---|---|
| `x mod 10`, `x and 15`, `random(10)` | 9, 15 and 10 |
| `b * 2 + 1` for a byte `b` | 511, so the result needs a word |
| `n + 1` where `n` is the same variable | Grows in each round, so `n` stays a word |
| `a - b`, anything with a sign, `input`, a word from an array or a procedure | No limit |

`ranges` does this for one segment after the other, since the next one uses the same cells
again. It leaves `settler` a bit for each of them. A variable of the common part stays a word
in a program with segments, because other [rounds](#a-program-that-needs-more-ram) may give it
more.

A parameter keeps its width, and so does a variable that has the same cell as one in another
procedure, unless a byte is enough for both. A counter that a condition keeps small also
stays a word, since the segment does not follow conditions.

### How an expression is settled

`settler` gives each token of an expression a row of facts, and works on the rows in three
steps.

1. From the front it works out the greatest value of each part and whether it may be below 0.
   A part with a sign gives one to its neighbours, up to the next index, argument or
   conversion.
2. From the end it tells each part what its user needs, either the lower byte or all of the
   value. A sum whose user takes one byte is a sum of bytes, whatever its operands are.
3. It writes the tokens again and adds conversions where a part has less than is needed. In
   place of an operator that the processor lacks it names the procedure of the library.

A condition with `and` or `or` skips what no longer matters. If one of the later sides calls
something, divides by a variable or reads a string, all sides are worked out as one
expression. The Python compiler does the same, so `random` goes on in the same way in both.

So the last segment finds only bytes and words, and never has to ask about a sign.

### An index that a call could change

`writer` takes the index of an element after its value, which needs no cell for the index.
That is the wrong [order](fast.md) in `t[n] = f(2)` if `f` changes `n`. `reader` sees both
sides, so it notes whether one of them calls something and whether the other one reads a
global variable or an array, or calls something as well. `typer` then puts the index into a
variable without a name first. With `+=` and the like the same happens to an index with a
call, as the element is read and written.

### Numbers known in advance

The same third step looks at an operator whose right side is a number, since a general
procedure works through every bit of it. It writes what the processor does quickly:

| FAST | Becomes |
|---|---|
| `x * 5` | Two sums that double the value, and one that adds `x` |
| `x shl 6` | A move by four places, which the nibble instructions do, and two sums |
| `x / 16`, `x mod 16` | A move by four places, and `and 15` |
| `x shr 13` | A move by a byte, three sums to the left and another move by a byte |
| `x >= 1024` | A comparison of the upper byte with 4 |

Sums of words take more code than a call, so the products and shifts to the left in one
expression get at most three of them, and the rest is left to the library. A shift to the
right is so much slower there that it never counts. With four the [ports](interactive.md#ports-of-п7-programs)
were no faster but larger. A value with a sign keeps its calls for `/`, `mod` and `shr`,
which round differently.

### What it takes

A zero byte ends the source on tape, and more zeros fill the zone.

While the source is read, tokens fill RAM from one end and names from the other. An argument,
the end of its call and the end of the line often follow each other, and most lines begin
with one of five tokens. So such neighbours share a byte until the next segment. So do 1 with the
`+` or `-` behind it, and 0 with `==` or `!=`. When the
compiler reads itself in 64 KiB, there is room for about ten more short statements. If its
source grows beyond that, it takes [two rounds](#a-program-that-needs-more-ram) and about
twice as long. Its own tables for the library are packed in the same way.

The first 13 global variables have cells from the first one up, most of them registers. The
next cells belong to the procedures. Two procedures share them if neither runs while the
other one waits. The rest of the global variables take cells from the last one down. So
those that segments share come to the same place in each. The library for LONG, FIXED and
fractions takes the registers for itself. Then all global variables have other cells, and only
the procedures of segments that do not call it keep registers. An array that the code before has
selected is not selected again. A jump takes two bytes within its
page and three to another one. At first all jumps count as short ones. When a jump leaves
its page or a statement runs over the end of one, the compiler notes that and repeats the
procedure from its beginning. Machine code of the library may go on on another page where the
accumulator is empty and no short jump leads across. The library comes first, so most calls know their address the
first time. One pass settles a procedure unless it calls one further on or an address has
moved, and one more records the program. The compiler itself has no call to a procedure
further on, so each of its segments takes these two passes only. Only one segment has its labels in RAM at a time. The letters
of a name give one of 128 numbers. The last name with each number is known, and leads to the
one before. The last argument of a call goes over in ACC, so that the procedure stores it
once for all its callers. In `f(a, g(b))`
the call of `g` comes between the arguments of `f`. If `g` may lead to `f` again, which
`calls` knows, `a` waits in a cell of the caller until `g` is done.

An element of four or eight bytes, and a record in an array, has each of its bytes in [a part
of the page of its own](fast.md#packed-decimal-and-application-data). `reader` writes where
the bytes of a field begin and how many records there are beside the index. `typer` adds the
first number to the index, so `calls` and `writer` see elements of ordinary arrays.

| | The compiler compiles itself |
|---|---:|
| Source | 366.3 KB |
| Segments by the Python compiler | 1,543, 7,313, 7,087, 6,607, 7,233, 3,185, 6,692, 5,287, 4,480, 4,392 and 7,207 bytes |
| Segments by the Iskra | 2,072, 7,882, 7,730, 7,344, 7,853, 3,717, 7,767, 6,162, 5,023, 4,894 and 7,877 bytes |
| Data RAM written | 65,087 bytes |
| Call depth | 16 of 16 |
| From power-on to `OK` | 317 s of processor time |
| Zones read and recorded | 1,953 and 284 |

The simulated tape moves at once. At the [1.3 s a
zone](interactive.md#programs-and-data-on-tape) of the real drive the tape would add about
48 minutes.

The [tests](../tests/test_fast_self.py) compare random programs with a model of the
language, with two generations of the compiler and with the Python compiler. They check
segments, rounds, the errors, the limits, incomplete tapes, the tokens of the library and the ways with
one cassette and with a source on another one. RAM holds random bytes at power-on.

`make fast-self` also lets the compiler compile itself in 32 KiB, which takes three rounds
to check and three to record, 723 s in all, and expects the same cassette. The [circuit model](circuit-boot.md) repeats the way
with one cassette for GCD, from
power-on to its result. It reads, compiles, takes the key, records, rewinds and starts the
program, and agrees with the functional processor at every instruction and in the RAM and
the cassette at the end. `make fast-self` does the same with a program that takes three
rounds in 8 KiB and with the compiler in 64 KiB.

`make fast-self-rtl` takes all three through the [RTL CPU](../cosim/card_live.sv)
instead. The monitor starts every segment as if power had just come on, so each start
divides the way. The functional processor writes out the data RAM and the cassette there,
and the RTL CPU goes from every start to the next, all of them side by side. Each stretch
must take the same instructions and leave the same RAM, cassette and place of the tape as
the next one begins with. Nothing passes the registers on, so this also shows that no
segment depends on them. The compiler takes about half an hour, so CI leaves this out. Run
it before pushing a change of the compiler.

## Monitor protocol

The [decoder](../rtl/p7_slot.sv) receives only active-low address, call,
local sampling and power-on reset. Contact 30 must be high for this
candidate. Page $02 holds the display and restart routines. $0700 contains
TABLE followed by RET. A command is a pair of qualified reads, first $0700,
then $0700 plus the token. Tokens run from 80 to FF. After $0700 any other
address locks the port.

| Token (hex) | Operation |
|---|---|
| F1, F2 | Unlock and set the SRAM cursor to zero |
| Ax, By, Cz | Set the cursor to $zyx in the lower 4 KiB, low nibble first |
| Ax, By, Dz | The same in the upper 4 KiB |
| 8x, 9y | Write the byte $yx once and advance the cursor modulo 8192 |
| F4 | Return the byte at the cursor without advancing |
| F5 | Return the preceding byte, including across wrap |
| F3 | Lock |
| F6, F7 while locked | Arm the firmware mapping at the next $0000 request |

The cursor is the address of the next byte in program RAM. The letters x, y
and z stand for one hex digit each. Each token uses its own TABLE call.
Other command replies are zero. A malformed token sequence locks the port.
F1 can restart a sequence. The $0000 and $0100 entries discard partial
writes. There is no separate reset wire or protection against deliberate
use. A power cycle returns to the adapter monitor. Software that
deliberately issues the same reads can program the card. A held request must
produce only one acceptance.

The [cassette format](../tools/fast/cassette.py) uses 256-byte zones.
The header begins with ASCII FAST, version 1, two little-endian words
for load address and entry ($2000 each), a one-byte page count (1–32)
and the low byte of the payload sum. The header and final page are
zero-padded. The checksum covers the padded payload.

The [bootstrap](../tools/fast/monitor.py) checks
the header, issues two tokens per byte and sums the actual F5 readback.
A failure locks and stops before dispatch. Only a drive without a first zone leads to the
firmware, with the same tokens as above. The additive checksum can
miss compensating errors. Only read initialized bytes and execute
within the loaded region. Uninitialized block RAM is unspecified.
The functional CPU stops on an uninitialized fetch or lookup.

## What runs on each model

Run `make adapter-report` to build the [experiment](../tools/slot.py) and
open `build/slot/report.md` for the raster, loading cost, synthesis counts,
schematic, BOM and test logs. The Mandelbrot run is the long part.
Alongside the usual project tools this needs Verilator, Yosys with ECP5
support, Icarus, ngspice, ImageMagick, KiCad CLI and the system Python
with pcbnew and KiCad footprints. The carrier generator uses the Linux
installation under /usr/share/kicad. The initial runs used KiCad 10.
The separate targets below need fewer tools.

* `make adapter-8k` checks the [synchronous card](../rtl/p7_card.sv)
  at all 8192 locations, including wrap, 256 addressed patches, a short
  call, held calls, malformed tokens, reset, wrong selection and firmware
  entry. The live CPU loads 32 zones with all 256 byte values in
  each zone. It also loads the FAST example, changes the operand at
  $203F in a separate guest, executes that operand and rejects a corrupt tape.
  With an empty drive and FAST Interactive on the card it types a program and runs it.
* `make adapter-mandelbrot` first runs the unmodified FAST application
  through the functional CPU. It then adds a guest display call and
  executes the entire program through the [RTL CPU](../cosim/slot_live.sv)
  and settled connector decoder. The image is 2082 bytes, padded to
  nine zones after the header zone. The executable is assembled with its
  two output arrays at $0100 and $0200 in **data** memory. All 512 counts are compared with
  the Q4.12 integer oracle after rendering. Device 5 prints two characters
  per pixel at 64 × 16. The raster check separately decodes the БОСГИ
  ROM masks. This is a glyph image without analog beam effects.
* The guest waits on device 1. A simulated ПУСК switches to a guarded
  onboard copy of [reconstructed П7](p7.md) and dispatches to $0000.
  It retains the current RAM contents. The test waits for $183A and
  enters `2+3=>A00` via keyboard contacts, checking for `= 5.0000000`
  and a new prompt. This restarts initialization. It cannot restore a
  previous calculator session. `make adapter-return` repeats the return
  with a short cassette and the synchronous card.
* The short board tests use each buffered response to drive the CPU,
  allowing six local clocks per request and three idle clocks. The long
  run samples the same decoder once per request with a settled byte.
  The reported CPU time counts oscillator half cycles at 6 MHz and
  excludes service stalls. The tape fixture serves logical zones.
  Neither test predicts real tape time or models asynchronous clock drift.

## Decision before hardware

For the single card:

* Compare the $0700 fetch, the TABLE lookup and the return at the connector.
  Each must appear as its own call with a settled address. The whole protocol
  depends on this.
* Compare the supply ramp, the end of FPGA configuration and the first call.
* Select the mode with power off. Isolate both return paths for the
  first trial. Keep call-only isolation as a simplification to test.
* On П7 compare call, D13:5, MD, reply, data release and D20 clocks.
  Use these observations to replace the threshold assumptions and
  the illustrative delays before choosing any live switching interval.

For shadow writes:

* Identify the П2 and backplane together. Before using $2000, rule out
  a second responder by comparing local select, write and reply for
  $0000 and $2000. A shared reply could conceal an alias.
* For passive capture on 3.055.147, observe D28:8, the data pins,
  the write trigger and both byte lanes together. Compare against
  the actual П1 writes, including nibble stores. On 3.055.003, first
  find continuity to pin 9 of the РгИО packages.

## Why a read can transmit a byte

The card sees each program read as an address and a call signal. This section
traces both to the drawings and states what the design assumes about them.

On П6 3.055.150 (1), D11 and D12 drive the low counter, and РгСП
provides the page. Follow the [reader map](p6.md) from X11 to the
program connector. The Тг ПЗУ output at D16 pin 9, line 78, goes to
D25.4. The inverter output at pin 8 is 107, Вызов ПЗУ. The right
margin shows I:42. On 5.282.351 sheet 3, X13:13 leads to X11:42
and X15:13. X13:16 leads back to X5:10 and continues to X15:16.
This is a shared return. Remove the selected program card and
exclude other responders in this experiment.

The [fetch model](fetch.md) sets the request at the end of t3.
П4 D25.3 and П6 D28.3 participate in clearing it. The [П3 pause
model](#how-long-may-the-rom-take) describes the
two waits. For TABLE the [preset trial](circuit-boot.md) substitutes
the accumulator for the low address and restores the continuation.
The bench uses a settled request at the t3/t1 boundary as a candidate
call. The ordinary opcode, lookup and return produced three requests
at $0700, $07xx and $0701. No lookup flag reaches the card. The
model assumes that the connector offers a distinct stable window for
each request. That remains the critical physical question.

The execution alternative in `make adapter-channel` uses five real
BANK/CALL13 pairs to addresses in $0680–06FF, with RET at each target
on a diagnostic ROM. It transmits the same fixed sequence that would
unlock, write 42 and lock. A variable token would need dispatch to
different call sites. TABLE handles a variable at one site and can
also return the addressed byte. The separate [П1 shadow
experiment](#live-cold-boot) remains the alternative when
ordinary stores must change executable memory.

## Preliminary circuit

`make adapter-carrier` builds an [unrouted KiCad study](../tools/slot_kicad.py).
The board outline and X1 footprint come from the pinned П7 v3 board.
The generator compares exported nets, pad layers, positions and sizes.
The v3 reconstruction and the 5.282.351 drawing are separate evidence.
Verify the actual slot population, orientation, supply contacts, select
level and clearance before considering a layout.

| X1 | Carrier connection |
|---|---|
| 15, 17–30, 13 | Inverted address 0–14 and call via two [SN74LVC244A](https://www.ti.com/lit/ds/symlink/sn74lvc244a.pdf) receivers |
| 33–40, 16 | Inverted byte and reply via two [SN74LVC07A](https://www.ti.com/lit/ds/symlink/sn74lvc07a.pdf) open-drain buffers |
| 2, 4, 46, 48 | V5 input for the proposed module |
| 1, 3, 45, 47 | Ground |

J1 specifies a **custom module interface**. It assumes a regulated 3.3 V
return for the buffers, a 24 MHz oscillator, configuration storage,
power-on reset and an [ECP5](https://www.latticesemi.com/Products/FPGAandCPLD/ECP5)
such as LFE5U-25F. Internal block RAM holds monitor, stock bytes,
presence bits and program SRAM. Nine 10 kΩ pull-ups request released
outputs during configuration. Four 100 nF capacitors bypass the buffers.
The carrier BOM excludes the module internals. No FPGA ball assignment,
regulator design, programming interface or routed board is supplied.

`make adapter-synthesis` maps this design into ECP5 primitives. A discrete alternative needs
at least a 32 KiB ROM partitioned between monitor and stock, one SRAM of 8192 × 8, four
cascaded four-bit counters, a low-nibble latch, address multiplexing, command sequencing,
write-pulse generation, output buffering and a firmware-validity map. A small CPLD could
combine the counters and sequencer with external memories. Only the FPGA version has been
synthesized. Its main disadvantage is that it must configure before the first CPU request.
The [processor manual](logic-unit.md#reset-and-missing-answers) releases a memory call that
has had no answer for 5 μs. If that also covers ROM calls, the processor will not wait for a
card that is still configuring. Test the first call with a delayed card.

## Timing limits

The board synchronizes the request, checks adjacent address samples,
accepts once, drives the data and asserts reply one local clock later.
Withdrawal gates both outputs off. `make adapter-electrical` uses
[ngspice](../tools/slot_electrical.py) to vary line capacitance, pull-ups,
supply and buffer delay. The deck assumes four local clocks before data
and another before reply. The roughly 42 ns lead is a consequence of
that choice. It uses identical loads for data and reply, a source model
for one address line and an illustrative 18 Ω switch. It is not a
guaranteed margin. Opposing-driver controls deliberately violate exclusive
selection. Keep all other program responders isolated.

The [reply window](#how-long-may-the-rom-take) below gives the processor side.
Actual call separation, the available setup and hold interval, rail
sequencing, current budget, startup release and bus loading still require
board-specific evidence. No physical machine was modified.

## How long may the ROM take?

[3.030.002 ТО](logic-unit.md), printed p. 8, describes two different
pauses. After t2 a still-asserted ROM reply can prevent t3. After t3
a missing reply can prevent t1. Both conditions matter, including
with a very fast replacement. П3 scan 21 shows reply 110 through
D13 and D34 to D15 pin 15. With the other sources idle, the inverted
multiplexer output on pin 6 holds the D20 pair clear via D9 at the
00 pause. The model uses the manual's ROM-only condition for D15 B6.
It omits DMA, I/O, stand mode and concurrent RAM holds in the sweep.

The sweep clocks the existing [D20/D7 model](../rtl/timing.sv) at a
nominal 6 MHz, starting in 00 at phase 0. This corresponds to an
idealized request at the end of t3 in the [fetch experiment](fetch.md).
Holding the two cleared stages is equivalent to suppressing clock
edges only during 00. Release must precede the rising edge, with ties
deferred to the next rise. The model samples settled levels and assigns
no recovery or metastability margin. First f0 is one half cycle after
the accepted rise. It is the candidate latch closure in that experiment.

| Reply at connector | Additional path to D20 | First accepted rise | First f0 |
|---:|---:|---:|---:|
| 450 ns | 0 ns | 583 ns | 667 ns |
| 550 ns | 0 ns | 583 ns | 667 ns |
| 550 ns | 40 ns | 750 ns | 833 ns |

The first two rows use the limits from the **015-93-П ROM** manual
§3.15. The third uses an illustrative path delay. Forty nanoseconds is
a sweep input, not a component specification. A later reply can cost
a 167 ns clock. An early one can be worse. A 100 ns reply with data
valid only at 550 ns permits f0 at 333 ns, too early for that data.
Make the new card present stable data before asserting reply.

The companion sweep starts at t1 f0 with call withdrawn. Release
through the blocking path at 580 ns permits the first t3 rise at
583 ns. At 590 ns the rise moves to 750 ns. Output disable and
reply release are independent timing constraints. The model makes
no guarantee that a released reply means a floating data bus.

See `build/fast/adapter-timing.csv` and `build/fast/adapter-release.csv`.
Times are in ps using a rounded 83,333 ps half cycle. The column
`data_lead_ps` is f0 minus the specified data-valid time. These
are sensitivity tests. Address settling, logic propagation, analog
thresholds and skew still need a board-specific budget.

## Can one contact disconnect П7?

This matters only if the original card stays installed beside the new one.
Removing it avoids the question.

**After settling, probably yes on the v3 reconstruction.** Hold the
card side of X1:13 high while the processor side continues to issue
calls. This requires separating the two sides. A parallel card cannot
force the common call line high while the processor pulls it low.

The netlist shows two routes from X1:13. One inhibits D3. The other
passes through D12:4 to D13 pins 10 and 12. In the
[К155ТЛ1 NAND model](https://www.kontest.ru/catalog/item/207926)
either low input makes D13:8 high. D12:6 then goes low, disabling both
PROM banks at D14 pins 1 and 4 and releasing D14:10. R7 pulls up the
three joined inputs of the other half of D13.

D13:6 drives both the D14:13 open-collector reply stage and D27:2. D27 is a
[К589ИР12](https://gatchina.pw/datasheets/микросхемы/589/589ИР12.pdf) with
both select pins grounded. Using the [8212 output-enable
equation](https://www.parastream.com/downloads/datasheets/Intel%208212.pdf#page=2),
the select term is false and MD controls all eight outputs. Check the actual
device type before applying this assumption.

| Card call | D13:5 | PROM selects | X1:16 driver | X1:33–40 driver |
|---|---|---|---|---|
| Inactive | High | Both off | Released | High impedance |
| Inactive | Low | Both off | Pulling low | Driving the held byte |

The second row is a counterexample to **instant** isolation. Even with
the PROMs off, a low on D13:5 keeps MD high. The bench connects an
opposing test byte and observes eight unknown bits. This is a simulated
conflict, not a prediction that every card enters that state.
VD3, C40/J3 and C41/J2 affect this input. The reconstruction labels
J2 bridged and J3 open. The model sweeps the three thresholded inputs
at D13:13, D14:9 and D13:5 independently. It cannot infer their actual
waveforms, power-on charge or discharge paths from jumper names.

Select the mode before power-up. Keep the adapter outputs disabled
during startup. For a first prototype, physically disconnect the stock
returns or remove the selected card. Enabling the adapter as soon as
reply rises would also assume that the D27 output-disable delay is no
longer than the separate D14 reply delay. The netlist gives no such
guarantee.

## What the analog experiment establishes

`make adapter-spice` reads the [П7 v3 netlist](../tools/adapter_spice.py)
and checks diode orientation, RC nets and jumper endpoints. The pinned
revision 1 sheets 3.057.006 and 3.061.014 cover a different design.
I found no matching v3 parts list in the archive. Keep the reconstructed
30, 13, 13 and 11 nF values for C38 through C41. The pF runs divide all
four by 1,000 as a sensitivity check. They do not correct the drawing.

The deck assumes the selected bank, a lumped D12/D13 delay, hysteretic
D13 thresholds, open-collector D14, and a delayed D27 enable controlling
one opposing bit. The KD522 substitutes share an illustrative diode
model. TTL input loading, bus pull-ups, power ramp, thresholds and
gate delays are assumptions. Each deck uses two 1 µs calls a microsecond
apart, followed by a competing driver 25 ns after the second withdrawal.
J0 through J3 in filenames are masks. Bit 0 connects C40 via J3 and
bit 1 connects C41 via J2. Cold runs ramp the supply over 100 ns.
Warm runs start at the DC operating point.

The diode networks can retain charge between calls. With the nominal
J2 warm model the second reply arrived about 32 ns after call for
either capacitor scale. With cold nF capacitors the same model failed
to produce separate replies. A simple R times C calculation therefore
cannot identify a ROM access time. These control delays omit PROM
data readiness and cannot be equated to the 450–550 ns specification
for the separate 015-93-П module.

In the warm J2 nF skew case the reply crossed its release threshold
about 57 ns after withdrawal. The D27 model continued to drive until
about 144 ns. This is a counterexample to enabling a replacement as
soon as reply rises. No fixed safe takeover time follows from the
finite sweep, especially with incomplete cold-start releases.

## The alternative: shadow writes

The rest of this page studies a different design. A second memory watches
ordinary stores to data RAM and keeps a copy that the processor can execute.
A program can then change its code with normal instructions. The cost is a
connection beyond the program slot, and data RAM taken by the copied region.
It is worth pursuing only if ordinary stores must change code.

The stores could be observed at the expansion connector or at the П1 memory
inputs. The next two sections explain why the drawings leave the expansion
connector uncertain. The experiments after them use П1.

## Evidence for two sockets

The drawings cover several revisions. A result on П2 3.055.147 cannot
fill an undrawn connection on 3.055.003.

Run `make board-check adapter-paths` for the [KiCad checks](../tools/wiring.py)
and [circuit tests](../cosim/adapter_paths_check.sv). The
[Verilog](../rtl/adapter_paths.sv) uses physical signal levels, with
Z for an inactive driver and X for an unresolved value. It models
selected paths. Neither the simulated CPU nor the FAST ABI changes.

Use the 5.282.171 backplane in [album 932](revision.md), scans 17–21.
The numbers below refer to that drawing. Confirm the installed revision,
card population and connector accessibility before assuming a spare slot.
The processor manual is [record 3](museum.md), §7, tables 7–8.
Record 4, 3.061.013 ТО §2.1, identifies 015-93-П as **ROM**.

| Signal | Program side X13, scan 19 | Data side X23, scan 20 |
|---|---|---|
| Call on 13 | Вызов ПЗУ | Вызов памяти from X5:17 |
| 14 | Unused here | Write/read from X5:19 |
| 15 | Low program address bit | Low/high byte from X4:17 |
| Reply on 16 | To X5:10 | Via X20:12 to X6:12 |
| Address | 17–29 plus contact 15 | 17–32 plus contact 15 |
| Byte data | 33–40 toward П6 | 33–40 bidirectional |

These are separate signals even where pin numbers match. The
[transcription](revision-932.csv) covers the low 14 program bits, the byte
command and АМП1–15. Scan 17 also pairs X3:37 with X23:32 (АМП16). Check its
idle level. The [remaining ROM select](revision.md#the-remaining-bit) on
contact 30 is separate from the program counter.

The manual uses negative logic. For byte transfers the low eight bus
lines carry **either** byte of a word. Form the logical byte address
from the inverted word address shifted left once and the inverted
МЛ/СТ bit. For example $200A and $200B share word $1005. Pin 15 is
high for the first and low for the second. Both use data contacts
33–40. Table 8 gives 8/16 on pin 9, but X23:9 and X25:9 are blank
on scan 20 and the upper eight data contacts are blank at X23.
The experiment assumes byte cycles only. Confirm that assumption on
the actual expansion interface, including any DMA devices.

On scan 21 the ROM reply at П3 net 110 passes through D13, D34 and
the D15 blocking logic. The memory reply is a separate input at 212.
On the [П7 v3 reconstruction](p6.md), X1:16 is called BBUSY and
connects to open-collector D14 pin 13. Treat it as a reply from a
selected card. Pulling it low to request extra time could acknowledge
a fetch prematurely. Record 4 §§3.13–3.18 specifies a low reply
450–550 ns after ROM call, inverted data and open-collector outputs
for that module. This gives a reference waveform for comparison.
Measure the installed card independently. For RAM, §7.2 of the
processor manual specifies the call/reply sequence. The 1 µs bound
there concerns call withdrawal after reply.

## Can an expansion card see a local store?

The [logic unit manual](logic-unit.md) §6.7.3 distinguishes three ports of
the RAM data register РгИО. M1 faces the processor, M2 the memory bus ИМП,
and M3 the internal memory. The [К155ХЛ1 pinout](https://microshemca.ru/XL1)
assigns read control АС2 to pin 9. A valid local write at M3 alone does not
establish the level at M2.

### П2 3.055.147 revision 1

Use the control gates at the upper centre of the drawing and follow
D28:8 to D13–D16. D28 is К155ЛИ1, with a non-inverting AND output.
The following equations use 1 for a high voltage, independent of the
semantic polarity of the commands. The first term uses the sheet's
internal decode line 04 and connector net 137.

```text
06              = NOT (04 AND 137)
local_call_n    = NOT (228 AND NOT 06)
D27:6           = NOT (06 AND 228 AND 239)
D29:6           = NOT (NOT 239 AND NOT 229)
AC2             = D27:6 AND D29:6
```

With local call asserted, 06 is low. The result simplifies to
**AC2 = 239 OR 229**. When 229 is high the selected port presents
the register value for either level of 239. With both inputs low
the port is disabled. The bench checks every byte for all combinations
of the inputs, assuming high АС2 enables output. It does not derive
the register contents from the write strobes. A driven byte could be
old, or could conflict with another source. Capture both the data and
the strobes before trusting an expansion-side mirror. In particular,
an enabled port is not a write event.

### П2 3.055.003 and the 5.282.171 backplane

On [album 932](revision.md) scan 7 the РгИО packages D19, D20,
D22 and D23 show M2 data paths. I cannot identify a driver for АС2
at pin 9. The clearly marked pin 10 is АС3. The manual's figure 7
also shows АЗ3/АС3 for РгИО. The bench tries both АС2 levels and
propagates an unknown instead of assuming an unconnected input is high.

There is a second problem for an active expansion. On scan 17 X3:37
leads to X23:32, but scan 7 skips 137 in the connector list between
136 and 138. Net 228 goes through D1:6 into D4 in the start circuit.
Holding the other D4 inputs fixed, that fragment cannot distinguish
a local address from an expansion address. There is no basis here
to assume a hole at $2000. Check for an upstream qualifier or a local
alias before enabling another responder. A reply alone cannot identify
the responder on the shared return line.

For a shadow design the more reliable observation point remains the
[П1 write inputs](#could-the-write-side-be-passive) on
the matching original board. For a dual-port design require an
uncontested window on the particular configuration.

## Could the write side be passive?

The most promising passive experiment takes writes at the **original
П1 memory inputs**. A shadow SRAM supplies the instruction byte. The
original memory chips continue to serve data. This requires a second
copy of 256 bytes and leaves 3,840 bytes of local RAM for other uses.
It does not give П6 direct read access to the stock memory chips.

A shadow adapter needs only to observe stores. It still needs to drive
the program bus. If local writes are absent at X23 there is a second
place to look. On the original 5.282.351 and K507RU1 П1 combination,
a pass-through under П1 can observe the chip inputs directly. This
is a separate wiring option from the 5.282.171 experiment.

Run `make board-check` to check the [KiCad nets](../tools/wiring.py).
The П1 connectors expose ten address coordinates, two bank selects
(X2:10 and X1:42), four write controls (X2:4,6 and X1:44,46)
and two groups of eight inverted data inputs paired on the backplane.
Capture the four write controls independently. A nibble write must
leave the opposite nibble alone. Verify the [coordinate permutation](datapath.md)
and bank polarity with known stores. The later П1 v2 design has
different signals. Do not apply this pin list to it.

For example, mirror local $0200–02FF to program $2000–20FF. Change both the
loader destination and the patching program's data page to $02 while keeping
the jump target at $2000. Reserve the local page, initialize every byte
before fetching and compare a readback with the observed program bytes. The
[live circuit experiment](#live-cold-boot) tests this alias.

## What the observer learns

`make adapter-capture` drives the [П2 transaction](../rtl/memory.sv)
through a latched request, delayed service, reply and withdrawal.
The [tap](../rtl/adapter_capture.sv) sees only the П1 bank, XY,
strobe and data pins at a simulated sampling edge. It undoes the XY
permutation and byte bit reversal. An enabled strobe updates four
bits, preserving the rest. The bench mirrors the full address space
for coverage. The live configuration stores only page $02.

The [tests](../cosim/adapter_capture_check.sv) compare both copies
with independent expected values at every byte address, including
both nibble selections. They also exercise a word store, repeated
writes, cancellation on reset and changing XY during a stalled
request with writes inhibited. This last test models the effect of
refresh on the pins. It does not derive refresh timing from a DRAM
controller.

For the expansion alternative, grant the observer a visible address,
direction and accepted-write event. Feed the register through the
[3.055.147 port gates](#п2-3055147-revision-1).
A complete byte is visible with 229 high in the tested cycle. During
a low-nibble store of 5 the other four input bits can be unknown.
An observer replacing the entire byte then loses information even
when АС2 is high. A stale register can also silently supply an old
byte. Whether the board ever presents a complete merged byte remains
open. For 3.055.003, preserve unknown АС2 and test the D4 fragment
with and without an upstream qualifier. Both aliasing and exclusive
selection are consistent with that fragment.

## Live cold boot

`make adapter-shadow` runs the [RTL CPU](../cosim/adapter_live.sv)
from $0000. Device 8 supplies two 256-byte zones through the existing
CPU command and exchange path. This is a byte-level fixture. The tape
motor, magnetic waveform and transport delays are outside the model.
The [loader](../tools/shadow.py) accepts a single payload page
in this experiment. It loads and checksums $0200–02FF. Fetches at
$2000–20FF see only captured data. No expansion reply is generated.

The [comparison](../tools/adapter_live.py) starts both processors
independently. Only the functional reference has an ideal page alias.
Every retirement up to entry into the stop loop must agree on PC,
opcode, next PC and accumulator. Ordered byte writes must also agree.
At stop, inspect the chip arrays and the executable page without
driving either. Compare all 4,096 local bytes and 256 code bytes
with the functional write history. Untouched cells must remain
unknown in this cold-start model.
The FAST loop sums 9 through 1 into $0020, giving 45. Loader calls,
returns and conditional branches execute on the circuit. The assembly
program patches the immediate at $200A through the selected data
page. Omitting just that write at the tap yields 1 in place of 42.
The loader checksum covers local readback and cannot detect a later
missed patch. There is no automatic coherence detector in the adapter.
