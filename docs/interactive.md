# Programming the Iskra from its keyboard

**FAST Interactive** plays the part of П7's input language. You type a program
at the Iskra, run it, stop it, change it and run it again. The language lives in a
replacement 16 KiB ROM and the program in the original 4 KiB of RAM. The processor
is unchanged. All results here come from simulation.

Try the [counted sum in DAC](https://ddanila.github.io/dac/iskra-1256.html?mode=interactive&program=sum)
or use the transcript below. The same file also compiles with [native FAST](fast.md),
which turns a finished program into a ROM of its own. The
[FAST reference](fast.md#language) gives the rules that both share.

## Count to 20, then change the limit

Follow the [checkout instructions](../README.md#reproduce). Try this transcript
on the simulated keyboard.

```sh
make interpreter-tools
python3 -m tools.interactive keys <<'KEYS'
total = 0
for index = 1 to 20
    total += index
end
print total
<LIST><RUN>
2 for index = 1 to 30
<RUN>
KEYS
```

The ROM prints the listing and 210, then 465 after the change to line 2. To type a
file and run it, use `load`. `show` prints the lines that `load` would type.

```sh
python3 -m tools.interactive load examples/fast/common/sum.fi
python3 -m tools.fast run examples/fast/common/sum.fi
```

The second command compiles the same file. Its output appears as `displayHex`.

## Keyboard reference

Type one statement per line and press Enter. Lines are numbered 1, 2, 3 and so on,
and the numbers move when you insert or delete a line. A key enters a whole word of
the language, such as `while`. In a transcript a newline presses Enter, and commands
such as `<RUN>` act at once.

| Type | To |
|---|---|
| `4 print x` | Replace line 4 |
| `4+print x` | Insert after line 4 |
| `4` | Delete line 4 |
| `= total + 1` | Print a value now |
| `? total = 7` | Execute any one statement now, such as a call |
| `<LIST>`, `<LINE>4,12` | List all lines or some |
| `<MEM>` | Show the free bytes for the program and for names |
| `<ERASE>` | Clear the program |
| `<BREAK>4` | Set or clear a pause before line 4 |
| `<RUN>`, `<STOP>` | Start, or pause at the next statement |
| `<STEP>`, `<CONTINUE>` | Execute one statement, or resume |
| `save "LIFE"`, `load "LIFE"` | Keep the program [on tape](#programs-and-data-on-tape), or bring it back |
| `<LINE>"LIFE"` | Write the listing to tape [as a text](#a-listing-on-tape) |
| `verify "LIFE"`, `? rewind` | Compare the tape with memory, or wind it to the start |

A pause shows `!` and the line number. You can look at variables and change them
before you resume. An edit ends the paused run. RUN clears variables and arrays.

An error shows `?`, a code and a line number, which is 0 for a line that is not stored.

| Code | Meaning | Code | Meaning |
|---:|---|---:|---|
| 1 | Not a statement | 7 | Index outside the array, or a wrong kind of name or value |
| 2 | Line too long | 8 | Blocks or parentheses too deep |
| 3 | Number or line outside the range, or not a number | 10 | Recursive call |
| 4 | Memory full | 11 | Division by zero |
| 5 | Blocks do not match | 12 | Name too long, or already declared |
| 6 | Not allowed here | 13 | No space for names |
| 14 | No answer from the tape drive, the printer or another device | 16 | File not found before the end of the tape |
| 15 | The tape is protected | 17 | Damaged on tape, or different from memory |

A line has up to 122 characters. A long table fits if it is written as text, since a character
takes one key and a number up to four. A name has up to 12 Latin letters and digits. Case is ignored. Names at the keyboard
need no declaration and start as a word of zero. A file must declare them, unless you
pass `--relaxed`. `==` and `=` are one key.

A file can use longer names and more variables than the machine has names for. The converter
shortens them, and gives one name to variables of procedures that never run together. It
refuses a program that still needs more than 64.

### Text, keys and time

These statements work in both kinds of common program.

| Statement | Effect |
|---|---|
| `print "SCORE ", n : 5` | Show text and numbers, here in five columns, and end the line |
| `write n, "/"` | The same without ending the line |
| `at 3, 20` | Move the cursor to row 3, column 20 |
| `put 42, "+", board[8 : 16]` | Send codes, text or 16 elements from element 8 |
| `print x : 8.3` | Show a [fraction](fast.md#fractions) in eight columns with three decimals |
| `input n` | Wait for a number and Enter. An `integer` takes a minus first, and a `fraction` also a point and an exponent |
| `input name[0 : 8]` | Wait for a text and Enter, and fill the rest with spaces |
| `key k` | Wait for a key and store its contact |
| `poll k` | Store the last key pressed, or 255 for none. Do not wait |
| `wait 200` | Wait 200 ms, or less if a key arrives |
| `random(6)` | A number from 0 to 5 |

The ROM keeps one key that arrives while the program computes or draws. A second
one replaces it. `wait` ends early on a key and leaves it for the next `poll` or `key`,
so a game with `wait 200` and `poll k` in its loop answers at once.

The language guide describes [whole and negative numbers](fast.md#whole-numbers),
[fractions with their functions](fast.md#fractions) and [comparing and converting text](fast.md#parts-of-a-text).
`field[20] = "44400244"` stores a text in a byte array, from element 20 on. Programs
keep maps this way. A text that does not fit stops the program and changes nothing.

### Programs and data on tape

```text
save "LIFE"
? rewind
verify "LIFE"
load "LIFE"
```

These commands keep the typed program on a cassette in the internal 005-33 drive. A name
has up to 16 characters. `load` without a name takes the next program. The search goes
forward from where the tape stands and shows the name of each program that it passes. It
does not rewind, so wind the tape back to find an earlier file. `OK` ends a command that
worked. STOP interrupts a search at once and a transfer after the current zone.

`save` records where the tape stands and overwrites what follows. To add a file, load
or verify the last one first.

A `load` replaces the program zone by zone. If it fails or you stop it after that has begun,
the ROM shows `ERASED` and clears the memory, so a damaged program never runs. A search
that finds nothing leaves the old program alone. `save` and `verify` check the program as
RUN does, which ends a paused run and clears the arrays.

A program can keep its own data. These statements also [compile](fast.md#data-on-tape).

| Statement | Effect |
|---|---|
| `save "SCORES", best[0 : 40]` | Record 40 elements from element 0 as a file |
| `load "SCORES", best[0 : 40]` | Find the file and read it. A file longer than the part is error 7 |
| `load "", best[0 : 40]` | Read the next data file |
| `rewind` | Wind the tape to its start |

`rewind` alone is a statement, so typing it at the prompt adds a line to the program.
`? rewind` winds the tape now. A `load` that fails stops the program, and what it had
already read stays in the array.

A file consists of zones of 256 bytes, the unit that П12 records. П7 and FAST do not
read each other's files. The first zone is a header.

| Header bytes | Content |
|---|---|
| 0–2 | 70, 73 and the version of the format, now 1 |
| 3 | 0 for data, 3 for a program |
| 4–5 | Length in bytes, low byte first |
| 6–7 | For a program, its last page and the end of its names |
| 8–24 | Length of the name and its display codes |
| 25–38 | The sum of the bytes in each following zone |
| 39 | A byte that makes the sum of the header zero |

Up to 14 zones of contents follow. A program goes to tape in its stored form, so nothing
is translated on the way. The number for a program therefore has to change whenever the
codes of the language do, and a test checks this. Programs saved before FAST had fractions
have 1 there and those from before `device` and `output` have 2, and `load` passes them over. Their data files still load. A zone takes about 1.3 s to record or read.

#### A listing on tape

`<LINE>"LIFE"` records the program as the text of a [native](fast.md#language) one, which a
compiler can read, [the one on the Iskra](unharvard.md#from-the-keyboard-to-a-program) as well. It begins at the present place of the tape and says `OK`.

```text
// LIFE
BYTE CELLS[1024] = 0
WORD N = 0
PROC DRAW
PUT CELLS[65 : 61]
END
PROC MAIN
N = 1
DRAW()
END
```

* The arrays and tables come first. All other variables follow, and those of procedures are
  among them, because the ROM keeps no local ones. Each starts at zero, as after RUN.
* Then come the procedures, and the remaining statements as `MAIN`. A declaration with a
  value becomes an assignment there.
* The characters are display codes. A line ends with code 10 and the text with zeros, which
  fill the last zone. There is no header, so `load` passes over it.
* The ROM builds the zones in the memory of the variables, so a listing needs no room and
  any program can be listed. All variables are 0 afterwards, as RUN makes them too.
* Give a variable another name if native FAST has a use for it, as `page` or `long`.

The compiled text works with 16 bits nearly everywhere, because names at the keyboard are
words. So it runs slower than the file it was typed from, if that declared bytes.

The [tests](../tests/test_interactive_tape.py) save, erase and load every example and
port. They also change bytes, remove zones and pulses, protect the tape, let it run out and
press STOP along the way. Some use whole zones, and others a model of the drive that times
every pulse. No cassette has been recorded on a real drive yet, which is
[an open question](open-questions.md).

### The printer and other devices

These also [compile](fast.md#common-programs).

| Form | Effect |
|---|---|
| `output 12` | Send all that the program shows to the printer |
| `output 5` | Back to the display. So do the end of a program, a pause and an error |
| `device(36, 10, 100)` | Select device 36 and send it command 10 with the byte 100 |

`device` gives a word and does not wait for a busy device. Its high byte is the status, usually 2 for done, 1 for
busy and 0 for a failure. The low byte is what the device sent. П7 does the same with
`F07` and `F08` after `=>И12`, `=>И14` and `=>И13`. A device that does not answer stops
the program with error 14, as error 43 does in П7. For a printer without paper П7 has error 44.

This reads input 1 of the [converter 3.048.115](supplement.md) in millivolts.

```text
a = device(32, 11, 0)
wait 1
a = device(32, 12, 0)
level = (a and 1) * 256 + device(32, 14, 0) mod 256
if (a and 128) != 0
    level = -level
end
```

Command 11 selects the input, counted from 0, and adding 32 to its number selects steps of
10 mV. Command 12 reads the sign and bit 8 and keeps the value until 14 reads the rest. For
the output converters 36 to 39, command 11 sets the step in the same way, 8 sends the sign
and bit 8, and 10 sends the rest and sets the voltage. The [motor](../examples/fast/science/drive.fi)
uses both to reach a position that you type.

`at` moves the paper, since a printer has no cursor. The program waits while the printer is
busy, and STOP works after that. The [tests](../tests/test_interactive_devices.py)
compare the bytes on paper and those of the converters with П7. They use
[models from the manuals](../firmware/printer.md#what-device-12-promises). No
real device has been connected, see [question 225](open-questions.md).

## How a program is stored

Each line is stored once, as code in the order of its source. A variable, an operator
or a number below 96 takes one byte, and other numbers two or three. `total += index`
takes five bytes with its length. LIST turns the code back into text, so spaces,
comments and the spelling of numbers are lost. RUN checks the blocks, fills in the
jump targets and places the arrays. The program then runs from the same bytes.

| RAM pages | Use |
|---|---|
| 0 | Registers and cells of the ROM |
| 1 | Variables and the line being typed |
| 2 | Order and fill of the program pages, and the names |
| 3–15 | The program, and arrays in the space it leaves |

The empty machine has 3,302 bytes free for program and arrays, against 2,912 in П7.
There is room for 64 names within 223 bytes, fourteen nested blocks and eight
nested parentheses. An array of 256 bytes needs a free page, and a larger one needs free pages in a row.

An expression is evaluated from its source order at each execution. This saves the
second copy of the program. The operators therefore had to be quick, and small numbers
take a shorter path in multiplication and division. The ROM reaches the speed of
an earlier design that kept a separate translation in 1 KiB of RAM.

A line is typed before anything runs, so the ROM settles signs then. When a finished
expression turns out to have one, it replaces the codes of `<`, `>`, `<=`, `>=`, `/`,
`mod` and `shr` with a second set. Expressions without a sign run the same code as
before and lose no time. Only `print` looks for a sign, which costs it about 0.03 ms a
number. LIST shows both sets alike.

`make interactive-release` types each [example](../examples/fast/common), compares its
output with that of the compiled program, and replays an edit session, the printer, converters
and transfers to and from tape on both circuit models. The complete 32 by 16 Mandelbrot takes 55.3 s, and its escape pattern
matches an exact calculation.

The ROM itself is packed when it is built. Code that several routines contain is kept once
and called, and a routine that others end in or that only one calls is placed inside
another. A call preserves ACC and the flags, so this is safe anywhere the call stack has
room. The routines in which programs spend their time are left whole and are placed first,
so that the most used statements follow the table that selects them without a further jump,
see [the lists](../tools/interactive/rom/__init__.py). The ports use up to ten of the
sixteen levels of the call stack.

### How fractions fit in

A fraction takes five bytes among the arrays, and its variable holds their address. The
first byte has the sign and the exponent, the others eight decimal digits. П7 stores a
number the same way, so 0.1 is exact in both.

The kind of an expression is settled when the line is typed, as the sign is. A mark in
front of a fractional expression selects a second evaluator. It keeps the value in page zero,
where the BCD instructions of the processor want it, and puts what is still open on the
stack. Expressions of whole numbers run the same code as before.

The [arithmetic](../examples/fast/lib/fraction.asm), the [functions](../examples/fast/lib/functions.asm)
and the [text form](../examples/fast/lib/fractext.asm) are shared with native FAST. Each
function takes the least code we found for it.

* A square root comes digit by digit, from sums of odd numbers.
* `ln`, `exp` and `^` multiply by factors 1 + 10⁻ᵏ and add their logarithms from a table.
  They work with 16 digits, so only the last rounding shows.
* Sine, cosine and arctangent are polynomials that a small interpreter works out. The
  tangent divides two of them, which loses a few units near its poles.

## Comparing real П7 listings

Run `make interactive-p7-check` to compare the [listing extracts](../tools/interactive/workloads.py)
with FAST Interactive and native FAST O2. Open `build/interactive/p7.md`
for timings and source locations. The [saved baseline](../tests/interactive-p7.csv)
guards against a slower ROM.

The [runner](../tools/interactive/corpus.py) reads the original statements
from `software/`. It supplies the operands, skips prompts and headings,
and checks every output against an independent calculation. For example,
the cross product from Д14 program 3 gives (−14, 0, 7). The two FAST
versions store −14 as 65522. Array comparisons check every element,
including untouched entries in the minimum and maximum searches.

These are integer calculations extracted from applications. The game
cases measure operations such as choosing a maze direction and locating
a chess square. They say little about frame rate, graphics or player input.
Inputs must fit both representations. The FAST versions use words and byte
arrays while the П7 listings keep their original И and А registers.

* П7 runs on the reconstructed firmware. Two extra print statements mark
  the boundaries. The [observer](../cosim/fast.c) starts at the statement
  decoder at $21E5 after the first print and stops before decoding the
  second print, identified via $20ED. No result formatting is timed.
* Both FAST versions run the same source, one typed and one compiled. A
  `put` before the statements and one after them mark the interval, and the time of
  the marks is subtracted.

The summary uses a geometric mean over inputs within each kernel, then
a geometric mean over kernels. Interactive runs about seven times as fast as П7.
Native code is far ahead on array work, such as sorting, and two to three times as
fast as Interactive on most divisions. Where multiplication dominates, as in the cross
product, the two are equal, because both spend their time in the same loop.

The check fails on any time increase above 5% in any engine.
`make interactive-p7` reports the same changes without enforcing that
threshold. Both reject changed workloads. To compare with an intermediate
revision, save a copy of the generated `p7.csv` and pass its path to
`python3 -m tools.interactive.corpus --baseline FILE`. Review the source,
inputs and results before replacing the checked-in baseline.

## What П7 programs need

`make interactive-features` runs each П7 feature beside its FAST Interactive
form, requires the same answer from both ROMs and counts the listings that use
it. Open `build/interactive/features.md` for the table and see the
[pairs](../tools/interactive/features.py). Every feature has a counterpart.

* `F07` and `F08` alone take a third of the time of `device`. The three assignments
  that they need first cost П7 more than the difference.
* [Fractions](fast.md#fractions) and their functions are at least as fast as in П7, except
  the tangent. A width such as `8.3` counts all characters here, while `(8.3)` in П7
  gives eight places before the point.
* `input` fills a variable, while `Н=>АИ01` in П7 also fills an element of an array.
* Output differs most in speed. П7 spends about 17 ms on printing `ABC` and 11 ms on
  one control code, against 0.4 and 0.2 ms here. Assignments, jumps, loops and
  calls are 4 to 16 times as fast.

The [2048](game2048.md) and [laser](laser.md) games fill about 2.5 KiB of the memory
that П7 leaves on a 4 KiB machine, so a port has to be about as compact.

## Ports of П7 programs

`make interactive-ports` plays each [port](../examples/fast) as its original,
typed and compiled, and requires the same pictures or scores from all three. It
reports the time of one step, the memory and the keys to type. [This
tool](../tools/interactive/hot.py) shows which procedures the time goes to, in the code of
both compilers: `python3 -m tools.interactive.hot xonix`.

* **[Life](../examples/fast/games/life.fi)** takes 7 s for a generation, 0.9 s compiled
  and 52 s in П7. It fits a 4 KiB machine, while the original needs 8 KiB for its
  two fields of text. The port keeps one field and copies of two rows. The original
  also shows a page of rules, which the port leaves out.
* **[Pong](../examples/fast/games/pong.fi)** moves the ball every 30 ms, as П7 does. It
  spends most of that in `wait`. The original needs keyboard interrupts to notice a
  key in flight, and `poll` replaces them. The port does not ask
  for the names of the players.
* **[2048](../examples/fast/games/game2048.fi)** answers a move in about 0.2 s against 0.82 s.
  Each machine draws its own random tiles, so the check follows the rules of the
  game and the score instead of comparing pictures.
* **[Sokoban](../examples/fast/games/sokoban.fi)** takes a step in 25 ms against 0.12 s.
  The check solves the first level, starts the second and takes back a step. The four
  maps, 512 steps of undo and the program fill a 4 KiB machine almost completely.
* **[Xonix](../examples/fast/games/xonix.fi)** takes a step in 20 ms against 0.1 s, so
  the port waits 80 ms between steps. The report leaves this pause out. The check
  presses each key at the same step of the game on all machines and compares every
  step through a capture and lost lives.

* **[Piton](../examples/fast/games/piton.fi)** needs 8 KiB in П7 and fits 4 KiB here. A
  step takes 18 ms against 200 ms, so the port waits 150 ms. The check steers the
  python to a mouse and into a wall.
* **[Ochko](../examples/fast/games/ochko.fi)** deals a card in 0.54 s against 1.1 s. Its
  random numbers have 26 bits, which takes several statements on 16-bit words.
  П7 keeps eight digits, so its cards come from its own rounding and differ from the
  exact ones here. The check follows the rules and the bank.
* **[Junkyard](../examples/fast/games/junkyard.fi)** moves in 0.09 s against 0.39 s. It
  draws the places that changed, while П7 prints the whole yard as thirteen strings.
* **[Maze](../examples/fast/games/maze.fi)** draws a view in 0.17 s against 0.44 s. It
  makes the same mazes from the same numbers, so the check compares every view on the
  way to the exit.
* **[Laser](../examples/fast/games/laser.fi)** turns a mirror in 19 ms against 138 ms.
  Each machine builds its own boards. The check traces the beam through every picture.
* **[Treasure Island](../examples/fast/games/treasure-island.fi)** lays the same mines
  for the same typed text, so the check compares every step until the player lands on
  one. A step takes 10 ms. The 0.8 s of П7 include the pause that Гангнус chose.
* **[Cascade](../examples/fast/games/cascade.fi)** moves a piece in 38 ms against 78 ms,
  half of it spent waiting between looks at the keyboard. It deals the same pieces,
  and the check compares the pile and the score after each.
* **[Sea Battle](../examples/fast/games/seabattle.fi)** answers a shot in 0.01 to
  0.5 s against 0.1 to 2.2 s. The ships are random, so the middle time varies. The
  [referee of the original](../tools/seabattle.py) checks every shot of a game.
* **[Small chess](../examples/fast/games/chess4.fi)** thinks 9.7 s where П7 needs 44 s, and
  1.6 s compiled, over six moves with the same replies. It is the largest port and fills a
  4 KiB machine. To make room, the position for taking a move back holds two squares in
  a byte.
* **[Motion](../examples/fast/games/motion.fi)** makes a step in 5 ms against 42 ms.

* **[Eclipse](../examples/fast/games/eclipse.fi)** draws a frame in 54 ms against 91 ms.
  Its pictures come from a tape that [another program](../examples/fast/games/eclipse-art.fi)
  records, as in [the original](eclipse.md). The check compares all frames of one showing.

The [calculations](../examples/fast/science) print tables of fractions. Here the time
is for everything between the first key and the last line, without the waits for keys.
The originals also print on paper, and the workbooks plot a graph there. These ports use
only the display, so compare the bytes with that in mind.

* **[Survey 1](../examples/fast/science/survey1.fi)** and
  **[2](../examples/fast/science/survey2.fi)** take 3.7 and 2.2 s against 16 and 13 s.
  For [five markers](applied.md#comparing-with-the-1986-printer-listings) they show
  every settlement, movement, slope, strain and curvature of П7. A table of 11 columns
  does not fit 64 characters, so each interval and marker has a line of its own.
* **[Acid and base](../examples/fast/science/workbook-acid.fi)**,
  **[EDTA](../examples/fast/science/workbook-complex.fi)** and
  **[redox](../examples/fast/science/workbook-redox.fi)** take 1.6 to 2 s against 3.4 to
  3.9 s and show the tables of П7 in every digit. One port titrates an acid or a base,
  which are two programs in [the workbook](compatibility.md#analytical-chemistry-workbook-1993).
* **[Izluchatel](../examples/fast/science/izluchatel.fi)** takes 1.8 s for a frequency
  against 2.4 s. The original asks П7 for ten digits and the port has eight. For a made-up
  emitter near 22 kHz the numbers agree to at least six digits. The [test on the
  paper](../captures/izluchatel/README.md) sets every value to 1. Its last column then depends
  on `sin(2πf)` for whole `f`, which is only the rounding of π, so there the two differ.

* **[The crane](../examples/fast/science/crane.fi)** of [1985](compatibility.md#ship-crane-drive-1985)
  reads the lever and drives the motor in one pass, like the printed fragment. The emulated П7
  stops at the last line, which writes the outputs, because the bytes at $20E8 are missing.
  The check compares what the original has in its cells there with what the port sends,
  for each position of the lever. If nobody touches the lever, the fragment tests the same
  bytes forever, while the port reads again. The commands that the port sends, 8, 9 and 10,
  follow the manual, because `ВЫВОДМ` cannot run.

The typical port runs four times as fast as its original when typed and eleven times
when compiled, as a geometric mean without the three whose steps contain a pause. On
the [small calculations](#comparing-real-п7-listings) the typed figure is seven. Games
spend more of their time on the display, and several ports keep less in memory and
compute more. The typical port takes half the keys of its original.

Every port takes fewer keys to type than its original, from a sixth less for Sokoban to
two thirds less for Life and more for Eclipse. The others are not always smaller in memory. Chess grew most,
by a third, because П7 keeps numbers, texts and cells of any type in its built-in
variables, while a port spends lines on declaring and copying them.

The ports also showed where the notation misleads. `and` works on bits, so
`x mod 12 and y mod 25` is not a test that both differ from zero. Write
`x mod 12 > 0 and y mod 25 > 0`. Both sides are always evaluated, so a test that keeps
an index inside an array needs an `if` of its own.

## Why the notation looks like this

We compared three notations on the same programs. One followed BASIC, with numbered
lines and `END WHILE`. One followed systems languages, with braces and a type at each
first use. The third closes every block with `end`, and it became FAST. It needs
the fewest keys, no extra legends for braces, and stays close to what П7 users know.
The later choices follow from the keyboard. A word of the language is one key, `=` and
`==` share a key, and declarations are optional only where you type.

The first resident ROM kept each line as text with a separate translation, which left
1,020 bytes for the source. Commit `bbb9245` has that ROM, the comparison of notations
and six bytecode designs that preceded it. The fastest of the six ran at
8.75 times the time of assembly on small loops. Fused instructions helped more than
faster dispatch. A counted loop or a compare and branch in one instruction
gained more than repeating the dispatch code after each handler.
