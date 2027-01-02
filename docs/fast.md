# FAST for the Iskra-1256

By default FAST compiles structured programs to native code for a replacement 16 KiB
ROM. The target is the original processor. A program owns the machine from
power-on, including page zero and the peripherals. There is no П7 runtime
in the generated image.

From the repository root with the [checkout prerequisites](../README.md#reproduce),
try the greatest common divisor of 119 and 34.

```sh
python3 -m tools.fast run examples/fast/gcd.fast --arg 119 --arg 34
python3 -m tools.fast build examples/fast/gcd.fast -O2 -o build/fast/gcd
python3 -m tools.fast dump-ir examples/fast/gcd.fast
python3 -m tools.fast run examples/fast/gcd.fast --arg 119 --arg 34 --profile
```

The result is 17. The runner preloads arguments into the cells assigned to
`main`. Its JSON includes the result, retired instructions, nominal 100 ns
ticks and raw device 5 output in hexadecimal. The run stops before the
`done` self-jump. A 200 million step budget bounds runaway programs.

Open [the examples](../examples/fast) to compare each program with its
handwritten control. The compiler emits readable assembly, a listing, a
ROM image and validity mask, the assembler symbol map and a `.debug.json`
file mapping ROM addresses to source lines and variables to RAM cells.
Line zero denotes startup. Keep the validity mask with the image. The
intermediate listing groups instructions by source line before page layout.

## Language

A file holds either a **common program** or a **native program**. Both follow
the same rules, and a statement means the same in both. Native programs can use
[more of the language](#native-programs).

| | Common | Native |
|---|---|---|
| Starts at | The first statement outside a procedure | `proc main` |
| File | `.fi`, or `.fast` without `proc main` | `.fast` |
| Runs in | Native FAST and [FAST Interactive](interactive.md) | Native FAST |

```text
word total = 0
for index = 1 to 20
    total += index
end
print total
```

```sh
python3 -m tools.fast run examples/fast/common/sum.fi
python3 -m tools.interactive load examples/fast/common/sum.fi
```

The first command returns 210 as the characters in `displayHex`, the second
prints it. The [common examples](../examples/fast/common) all run both ways.

### Rules for every file

* Write one statement per line and start a comment with `//`. Indentation is
  optional. A line that ends with a comma continues on the next one.
* `=` assigns and `==` compares. Use `!=` for inequality. `+=`, `-=`, `*=` and
  `/=` update a variable or an array element.
* Declare a name before you use it, as `word total`, `byte count = 0` or
  `byte data[256]`. A `for` loop declares its own counter. In a common
  program `--relaxed` accepts undeclared names, which start at zero.
* Never let two names differ only by case. Common programs treat them as one
  name. Native programs reject the second. A source without small letters outside texts
  and comments may be [a listing from tape](interactive.md#a-listing-on-tape), and counts as
  written in small ones.
* A `byte` holds 0 to 255 and a `word` 0 to 65535. [Arithmetic](#whole-numbers) has 16 bits
  for both, and a variable keeps the bits that fit.
* Write numbers as `20`, `0xff`, `0b1010` or `1_000`, and constants as
  `const limit = 12`.
* From low to high precedence use `or`, `xor`, `and`, comparisons
  (`== != < > <= >=`), `shl shr`, `+ -`, `* / mod`, `^`, then
  unary `not` or minus. Operators within a group associate left. `and`, `or` and `xor` are
  bitwise and evaluate both sides. `not` gives 1 for zero and 0 for anything else.
* Everything is worked out from left to right, which matters if a procedure changes a
  variable that the same statement reads. In `x + f(2)` the value of `x` is the one before
  the call. In `t[i] = f(2)` the index comes first and then the value, and `t[f(1)] += 2`
  calls `f` once. Both compilers and FAST Interactive keep to that, and
  [random programs](../tests/test_fast_order.py) compare them.
* Close `if`, `while`, `for` and `proc` with `end`. Close `repeat` with
  `until condition`. `for i = 1 to 20` includes 20. Write `downto` to count down in a
  native program. Bounds are evaluated on entry.
* An `if` may have `else if` branches and an `else`. One `end` closes them all.
* `break` leaves the innermost loop. `continue` starts its next pass, after
  the step of a `for` or the test of a `while` or `repeat`.
* `restart` does what the Reset key does. The program starts again, and RAM keeps its
  contents. On the UnHarvard card the monitor then loads the next program from cassette.
  Only native programs know it.
* Define a procedure as `proc add(amount: byte)` and run it with `add(3)` or
  `call add(3)`. A parameter without a type is a word, and `proc draw` needs no brackets.
  A variable declared inside a procedure is local to it and may hide a global one.
  Recursion is rejected.

### Whole numbers

Arithmetic uses 16 bits, whatever the operands are. After `byte a = 200` the test
`a + a > 300` is true. Assigning 400 to a `byte` keeps the low eight bits, which is 144.
Write `byte(a + a)` where a sum has to wrap inside an expression.

The compiler works with bytes wherever the result is the same, for instance in `a = a + b`,
`(a + b) and 15` or `a / 3 + 1`. It follows the least and the greatest value of each part,
and those of a loop counter inside its loop.

`integer a = -5` declares a variable from −32768 to 32767. An expression has a sign if it
contains an integer, `abs(x)`, `integer(x)` or a minus before a value. Then `print`,
comparisons, `/`, `mod` and `shr` follow the sign in the whole expression. An index, the
argument of a function and the right side of `+=` are expressions of their own.

* `print a - 5` can show −10, but `print 3 - 5` shows 65534, because nothing in it has a
  sign. Write `print integer(3 - 5)` for −2.
* A `word` above 32767 counts as negative beside an integer, so keep such words out of
  signed expressions.
* Division truncates toward zero and the remainder has the sign of the dividend.
* The minus binds before every operator, so `-2 ^ 2` is 4.
* A loop counts in the variable of that name, which keeps the last value afterwards. Without
  one it gets its own, a byte if both limits fit and a word otherwise. The variables of an
  imported file do not count. A loop below 0 needs a declared counter, as `integer i`.
* `a ^ b` raises to a whole power from 0 to 32767 and wraps like `*`.
* `random(6)` gives a number from 0 to 5.

A program keeps an integer in the two cells of a word, and assigning one to the other
copies the bits.

### Screen, keyboard and devices

`print`, `write`, `put`, `at`, `input`, `key`, `poll` and `wait` are described
[with the keyboard](interactive.md#text-keys-and-time). `device(36, 10, 100)` sends a command
and a byte to [a converter or another device](interactive.md#the-printer-and-other-devices)
and gives its answer. `output 12` sends all that is shown to the printer.

```text
proc main()
    byte name[8]
    print "WHO?"
    input name[0 : 8]
    put "HELLO, ", name[0 : 8]
end
```

The compiler links the display and keyboard routines that they need, from
[one library](../examples/fast/lib/common.fast). Give the key contacts for `input` and `key`
with `--key`. A native program may have a procedure with one of these names, as `proc put`,
and then calls its own.

### Common programs

Array indices are checked. A procedure may be defined after the statement that calls it.
`return` leaves it early.

* An array has a constant size, up to 256 elements as `byte board[64]` or 127 as
  `word score[10]`. A larger byte array takes whole pages, as `byte field[1024]`.
  `integer change[10]` holds as many as a word array. Arrays start at zero.
* `table shape = 5, "ABC", 0` stores bytes that a program only reads.
* A local variable keeps its value between calls until you assign it.

The limits on names and memory of the keyboard machine apply only when you load the program
there.

#### Fractions

`fraction x = 0.5` holds eight decimal digits and an exponent from −64 to 63, and
`fraction t[20]` up to 50 of them. `2.0`, `.5` and `1.5E-3` are fractional numbers.

An expression is fractional if it contains a fraction, a fractional number or one of
`sqrt`, `ln`, `exp`, `sin`, `cos`, `tan` and `atan`. All of it is then worked out in
fractions. A value that goes to a fraction is fractional too.

```text
fraction x = 1 / 3      // 0.33333333
print 1 / 3, " ", 1.0 / 3    // 0 0.33333333
word n = integer(x * 10)     // 3
```

* A fraction goes to a whole variable, a parameter, a loop or `wait` only through
  `integer(x)`, which cuts the digits after the point. An index, a condition and
  `random( )` cut it themselves, so `if x` is false for 0.9. Write `if x != 0`.
* A number above 65535 needs a point or an exponent: `1.5E6` or `1500000.0`.
* Angles are in radians. `^` takes any power, but a negative number needs a whole one.
* `and`, `or` and `not` join conditions here and give 1 or 0. `mod`, `xor`, `shl` and
  `shr` need whole numbers.
* `print x : 8.3` shows three decimals in eight columns, and `x : 8` as many as fit
  the value. Further digits are cut, not rounded, as in П7. Without a width, numbers
  outside 0.0001 to 99999999 appear as `1.5E12`.
* `input x` and `number(text[0 : 8])` in a fractional expression accept a point and an
  exponent. `text[0 : 8] = x` writes the digits.
* A result above 9.9999999E63, a division by zero, `ln(0)` and `sqrt(-1)` stop the
  program. One below 1E−64 becomes 0.
* `save` and `load` take byte arrays only. A constant can be one fractional number, as
  in `const g = 9.81`.

The four operations give the exact result rounded to eight digits. For the
functions this table counts the greatest error in units of the last digit, for random
arguments. The times are for one call.

| Function | Error | ms | П7 error | П7 ms |
|---|---:|---:|---:|---:|
| `sin` | 1.1 | 58 | 0.5 | 71 |
| `cos` | 0.9 | 58 | 0.5 | 74 |
| `tan` | 7.7 | 94 | 0.5 | 57 |
| `atan` | 1.9 | 62 | 0.5 | 64 |
| `sqrt` | 0.5 | 10 | 0.5 | 43 |
| `ln` | 0.5 | 38 | 0.5 | 68 |
| `exp` | 0.5 | 32 | 0.5 | 51 |

`make interactive-fractions` measures both.

#### Parts of a text

`name[from : count]` stands for so many elements of a byte array from element `from` on.

| Statement | Effect |
|---|---|
| `if name[0 : 8] == "YES"` | Compare with a text. The shorter side counts as if spaces followed it |
| `if a[0 : 3] != b[5 : 3]` | Compare two parts. Tables work too |
| `n = number(name[0 : 6])` | Read a number, with spaces around it and a minus if it has one |
| `name[0 : 6] = n` | Write a number, aligned to the right after spaces |

A text that is no number, or a number that does not fit, stops the program. `number(...)`
itself gives no sign to an expression, so print a value that may be negative as
`integer(number(name[0 : 6]))`.

#### Data on tape

`save "SCORES", best[0 : 40]` records a part of a byte array on the cassette and
`load "SCORES", best[0 : 40]` reads it back. `rewind` winds the tape to its start. A typed and
a compiled program write the same [format](interactive.md#programs-and-data-on-tape), so
one can read the files of the other. A compiled program jumps to `trap` where the ROM would
show an error. `save` and `load` without a part, and `verify`, are commands of the keyboard machine.

### Native programs

Native programs add return values, calls inside expressions, `downto`, other
array sizes, tables, signed and fixed-point types, records, strings, imports
and assembly.

```text
byte values[256]

proc checksum(p: page): byte
    byte sum = 0
    for i = 255 downto 0
        sum += p[i]
    end
    return sum
end

proc main(): byte
    values[0] = 9
    values[255] = 3
    return checksum(values)
end
```

[Fractions](#fractions), [parts of a text](#parts-of-a-text) and [data on
tape](#data-on-tape) work as in common programs. The arrays and tables whose parts take
part stand outside the procedures. A program with `fixed` or `decimal` numbers gives `0.5`
and `sqrt` to these, and only the name of a fraction makes an expression there fractional.

To make a common program native, put its statements inside `proc main`. The results stay
the same. Only a wrong index is no longer noticed, except in a table, a string or an array of
several pages. `--checked`, or `"checked": true` in a project, tests every index and jumps to
`trap`.

The Reset key enters the ROM at [0100](fetch.md). The compiler puts a jump to
the start there, so the program begins again and RAM keeps its contents.

The runner supplies zero-filled RAM before loading the arguments. On
hardware initialize every cell you read, including the remaining 254
elements in this example. The compiler clears ACC at entry. It leaves
uninitialized variables and arrays alone so the loader can supply data. `byte data[20] = 7` gives
every element a number when the program starts or, inside a procedure, when it gets there.

* Globals precede procedures. Initializers run at their declaration.
* A `word` is little-endian. Comparisons produce `bool`, which counts as 0 or 1 in arithmetic.
  Conditions also accept numbers other than 0. A `const` behaves as the number that it stands for.
* Integer division truncates. Zero divisors cause a compile error when known
  or a jump to `trap` at runtime.
* A byte array occupies one
  aligned RAM page and accepts 1–256 elements, or a multiple of 256 on several pages. A `page` argument carries
  the page number by value. An index that is wrong for certain is a compile error. `word scores[64]` and `integer scores[64]` accept 1–128
  elements, stored low byte first, and also fill a page. A word
  element takes 21–22 µs to read or write and a byte about 6 µs. An element of `long` or `fixed`, and
  each field of a record in an array, keeps its first bytes side by side, then all the second
  ones and so on. So one index reaches every byte of it. Use `--kib` for 4, 8, 16, 32, 48 or 64 KiB.
* Declare a result as `proc square(x: byte): word`. Every way to
  the end needs a `return`, except behind `while true` without a `break`. Omit the result type for a procedure
  without a value. Arguments are passed by value. Frames are static,
  siblings share storage and the maximum call depth is 16. Use `main` without arguments for standalone ROMs unless
  a loader supplies the argument cells.
* `peek(address)` reads a byte and `poke(address, value)` writes one.
  `io(command)`, `xchg(output)` and `poll()` expose device status, input
  and request state. The display is selected whenever your program runs, and `put` only sends
  the character. So after you have selected another device, go back with `xchg(5)` and `io(0)`
  before you show anything. Raw memory and assembly can overwrite compiler cells.
  Inspect the map before using them. For example, `asm ADDI 23 | ST B0`
  writes 23 into B0, and [this program](../examples/fast/projects/assembly.fast) adds
  numbers of 16 digits. A sequence starts and ends with ACC clear. The
  compiler forgets PAGE after inline assembly. Only straight-line arithmetic,
  logic, stores, PAGE, decimal and device instructions are accepted.

## Signed and fixed-point arithmetic

[Signed distance](https://ddanila.github.io/dac/iskra-1256.html?lesson=fast-6#machine-code)
widens two sensor readings to `long` before subtracting them. That matters because 32767 minus −32768 needs 17 signed bits.
[Fixed-point distance](https://ddanila.github.io/dac/iskra-1256.html?lesson=fast-7#machine-code)
computes a squared distance using two calls to one multiplication routine.

```sh
python3 -m tools.fast run examples/fast/projects/signed.fast --arg -32768 --arg 32767
python3 -m tools.fast run examples/fast/projects/fixed.fast --arg -1.25 --arg 0.5
```

The results are 65535 and 1.8125. Supply fractional project arguments
as decimal strings, for example `"args": ["-1.25", "0.5"]`. The CLI
returns a fixed result as an exact decimal string. Integer arguments
and results remain JSON integers.

| Type | Bytes | Minimum | Maximum |
|---|---:|---:|---:|
| `sbyte` | 1 | −128 | 127 |
| `integer` | 2 | −32768 | 32767 |
| `long` | 4 | −2147483648 | 2147483647 |
| `fixed` | 4 | −32768 | 32767.9999847412109375 |

Signed storage is little-endian two's complement. Values wrap to the
destination width, including the minimum value under negation or `abs`.
Use `min(a,b)`, `max(a,b)` and `isqrt(n)` for the smaller value, larger
value and floor of the square root. If one of `a` and `b` has a sign, both are compared as
signed numbers. Negative square roots trap. Signed
division truncates toward zero and the remainder has the dividend's sign.
Right shift extends the sign. Use an unsigned shift count.

Representable literals take their signed operand or destination type.
`long`, `fixed` and `decimal` keep the width of their operands. Mixing them with unsigned
variables, narrowing them and crossing between integer and fixed-point arithmetic require
explicit conversions such as `long(x)`, `fixed(x)` or `byte(x)`. Widening a signed
integer extends its sign. Narrowing drops high bits.

A `fixed` has four bytes, two before the point and two behind it. So it counts in units of
1/65536, and sums and comparisons are those of a `long`. Decimal literals are scaled with
integer arithmetic. Conversion, multiplication and division truncate toward zero, and a
result that is too large wraps.

Products and quotients of `fixed` and `long` come from [one set of
routines](../examples/fast/lib/long.asm), which a program has once however often it uses them.
A product takes 1 to 3 ms, a quotient of `fixed` 4 to 10 ms and one of `long` 2 to 4 ms. A
power of two as a constant only moves bits. Where time matters and the numbers are small,
choose the units yourself: `long(x) * long(y) / 4096` multiplies two `integer` values that
count in 1/4096. Compiled with `-O2` it takes 1.2 ms, because 16 bits hold each factor.
The [Mandelbrot](../examples/fast/projects/mandelbrot.fast) does that. Over the
[common one](../examples/fast/common/mandelbrot.fi) the same products make compiled code
faster than the ROM, 44 s against 56 s.

## Packed decimal and application data

`decimal` stores 16 unsigned digits in eight bytes, least significant
pair first. Supply large arguments as strings to preserve all digits.

```sh
python3 -m tools.fast run examples/fast/projects/decimal.fast --arg 9999999999999999 --arg 1
```

The sum wraps to zero. Test `add_carry(a,b)` or `sub_borrow(a,b)` for
overflow or underflow. Addition and subtraction use the processor's
BCD instructions. Multiplication also wraps modulo 10¹⁶. Division gives
the integer quotient and `mod` gives the remainder. Zero divisors trap.
Use `digit(a,0)` for units and a constant index up to 15. Convert
explicitly with `decimal(n)`, `byte(a)` or `word(a)`. Narrowing from
decimal checks the range.

* `long total[64]`, `fixed place[64]` and `decimal amount[32]` fill one page. A smaller array
  still reserves a page.
* `byte grid[8, 8]` uses row-major order. The dimensions must fit 256
  bytes altogether. Each index in `grid[row,col]` is checked separately.
* `record point(x: byte,y: word)` packs three adjacent cells. Address
  the fields as `point.x` and `point.y`.
* `record ball[8](height: fixed, speed: fixed, touches: byte)` is an array of records, used as
  `ball[i].speed`. It may have 2 to 255 of them, and all together take up to 256 bytes, as they
  share one page. [This example](../examples/fast/projects/balls.fast) drops eight balls. A
  record as a whole cannot be copied or passed on.
* `string text[32]` holds a length byte and up to 32 bytes. Initialize
  with `clear_string(text)`, then use `append(text,65)`, `length(text)`
  and zero-based `text[i]`. The maximum capacity is 255.
* `table squares = 0,1,4,9` places bytes in ROM. Read them as
  `squares[i]` with an index, which is checked. The type of a value is
  `byte`. Write `table step: sbyte = -21,8` for signed values.
  The compiler keeps one copy and calls a short routine to read it. A table
  with few reads and values is copied beside each read, which saves the call.
  A table of more than 224 values, up to 7936, takes a word as its index and
  spreads over several ROM pages. A read then costs about 0.1 ms.
* One procedure can read several tables: `proc draw(rows: table, n: byte)` is called as
  `draw(weak, 0)`, and `rows[i]` reads the table that it got. `rows` can go on to another
  procedure and take another table, as in `rows = boss`. It has to be a table of bytes with up to
  224 values. An index that is too large reads something else, as with a page. A read takes the same
  time however many tables there are, because [`DISPATCH`](../tools/fast/aggregate.py) jumps
  to the right one.
* Text in quotes stands for its characters, as in `table hello = "ИСКРА",0`.
  The display has capital letters only. Latin and Cyrillic letters of the
  same shape have codes of their own.

Import procedures with `import "lib/format.fast"`. Paths are relative
to the importing file. Declare each imported procedure with `export proc`.
An imported file may declare variables and tables before its procedures. All
files share one namespace. Keep `main` in the entry.
[This example](../examples/fast/projects/imports.fast) shows a number of 16 digits, and [the
compiler on the Iskra](unharvard.md#files-that-a-program-imports) takes it too. So
it does the [calculator](../examples/fast/projects/calculator.fast), which uses the same file.

```sh
python3 -m tools.fast run examples/fast/projects/calculator.fast --key 7 --key 14 --key 9 --key 76
```

These contacts enter 7 × 9 and RUN. The display ends in 63. CLEAR
resets both operands. SQR takes the integer square root of a word.

The [dungeon](dungeon.md) uses arrays of records, `fixed` numbers, strings and segments in one game.
The [chess program](chess.md#chess-in-machine-code) is the largest example. It
fills the ROM and all 4 KiB of RAM.

## Compilation targets

| Target | Program window | Data RAM | Startup |
|---|---|---|---|
| `rom` (default) | 16 KiB at $0000 | Selected machine configuration | ROM entry |
| `unharvard` | 8 KiB at $2000 | Selected machine configuration | Direct load or cassette |

[UnHarvard](unharvard.md) models a replacement П7 card. Use a
parameterless entry and start standalone assembly at `.org $2000`.
Ordinary stores affect data RAM. Use the card library to patch code.

```sh
python3 -m tools.fast build examples/fast/projects/mandelbrot.fast --target unharvard -o build/fast/grid
python3 -m tools.fast run build/fast/grid.iskra.json
python3 -m tools.fast run build/fast/grid.iskra.json --cassette build/fast/grid.tap
```

The first run initializes program SRAM directly. The second runs the
monitor from `.boot.bin` and reads the tape through device 8. Both start
timing at the application. In DAC, **Boot from cassette** selects the
monitor and **Program SRAM** shows the live bytes. Try
[patch.asm](../examples/fast/projects/patch.asm) and rewind the change at $203F.
The saved image and byte map describe the original build.

### A text behind the program

A program can read a text from its own cassette. `--data` puts a file there, in whole
zones and with a zero byte at its end. The first command here writes the text of the
[compiler](unharvard.md#compile-fast-on-the-iskra), which reads such a text:

```sh
python3 -m tools.fast.selfhost
python3 -m tools.fast run build/fast/self/compiler.fast --target unharvard --kib 32 -O s --data examples/fast/self/gcd.fast --key 1
```

In a project, `"data"` names one of its files, and any other FAST file that the
program does not import may take its place. The files that such a text imports go
before it. The monitor stops the tape right behind the program, so `io` or the [tape
library](../examples/fast/lib/tape.asm) continues with the text. In DAC, **Behind the
program** chooses the file.

### Segments

A program that needs more than the 8 KiB of the card can have **segments**, which stand on
the cassette one after another. The word `segment` on a line of its own begins one.

```text
byte data[256]
byte n = 7

proc count()
    n += 1
end

segment
proc main()
    for i = 0 to 9
        data[i] = i
    end
    count()
    restart
end

segment
proc main(): byte
    count()
    return data[9] + n
end
```

* What stands before the first `segment` belongs to all of them. Its variables and arrays
  keep their places and values, and each segment holds a copy of its procedures and tables.
* The first segment sets the first values of these variables, and leaves those without one as
  they are. A segment sets those of its own variables when it starts.
* Whatever else stands in a segment is unknown to the others, so the same name may return.
* Each segment ends with its own `main`. `restart` loads what comes next on the cassette,
  so a program that has moved the tape must first bring it to the right place. The result
  is that of the last segment.
* Put `import` and `extern` before the first segment.

The build shows the size of all segments together. Each must fit the card by itself.

With `--target rom` all segments go into one 16 KiB ROM instead, in the place of П7. `restart`
then jumps to the next segment, and from the last one to the first. The variables stay where they
are, so the program needs no more RAM than on the card.
The [linker](../tools/fast/united.py) keeps a procedure, a table or the end of a procedure once
if it comes out the same several times. The constant `unharvard` is `true` in a program for the
card and `false` in one for the ROM, and the compiler leaves out the branch that cannot run. A
program that stands on no cassette has none to rewind:

```text
    if unharvard
        rewind
    end
    restart
```

[Two segments](../examples/fast/projects/segments.fast) counts primes in one segment after
the other has marked the products. Open it
[in DAC](https://ddanila.github.io/dac/iskra-1256.html?lesson=fast-13#machine-code) to stop
in both of them and step back through the load. The lab compares program RAM with the
compiled segments whenever the monitor starts a program, so the source line, the variables
and the generated assembly are those of the running one. **Break on line** stops in a
segment, or in all of them if the line stands before the first `segment`. A breakpoint
such as `2:2010` is an address in the second segment.

The [compiler that runs on the Iskra](unharvard.md#compile-fast-on-the-iskra) is the longest
program in segments here.

A part of the language can also be
[compiled on the Iskra itself](unharvard.md#compile-fast-on-the-iskra).

## Linking assembly and FAST

[Open Mixed arithmetic in DAC](https://ddanila.github.io/dac/iskra-1256.html?lesson=fast-2#machine-code)
or build it locally. Node.js 20 or later runs the same macro and include
expander as the browser. The existing C assembler encodes every instruction.

```sh
python3 -m tools.fast build examples/fast/projects/mixed.fast --asm examples/fast/lib/math.asm
python3 -m tools.fast run build/fast/mixed.iskra.json
python3 -m tools.fast build examples/fast/projects/standalone.asm --asm examples/fast/lib/math.asm
python3 -m tools.fast build build/fast/standalone.iskra.json -o build/fast/relinked
```

The [FAST program](../examples/fast/projects/mixed.fast) declares an
assembly function with `extern proc multiply(a: byte, b: byte): byte`.
The [assembly entry](../examples/fast/projects/standalone.asm) uses
`CALL multiply` directly. Both put 7 in B0 and 9 in B1 and get 63 in B2.

For a new routine, declare the signature in FAST and put the implementation
in a separate assembly file. For example, `extern proc twice(x: byte): byte`
can use this module.

```asm
.proc twice
.param x, byte, B0
.result byte, B1
    ADD B0
    ADD B0
    ST B1
    RET
.endproc
```

* Parameters are positional. Bind each to an A or B cell or a page-zero
  address such as `$32`. Give one binding per byte, low byte first. A `fixed` or a `long` takes four.
  A result may reuse input cells. Declare all other writable cells with
  `.clobber A0, B3`. The caller must expect parameters to change.
* FAST stages arguments before filling registers. It reserves external
  cells, including nested scratch use, across the FAST program. The
  assembly routine enters with ACC clear. ACC, flags, retained address
  and PAGE are volatile. FAST clears ACC after the call. Assembly callers
  supply arguments and clean up their own state.
* Use a unique procedure name, local labels such as `.loop`, a matching
  `.endproc` and a RET on each exit path. Use symbolic `CALL name` for
  module calls. Names at the project boundary are case-sensitive.
  Procedure declarations describe bindings. Use the actual register
  names or explicit `.reg` aliases in instructions.
* The linker checks direct stores and simple retained-address writes.
  Indirect writes, data emitted as opcodes and execution paths that
  bypass RET remain the assembly author's responsibility. Calls to FAST
  from assembly are outside this ABI. Use the original assembler for
  firmware overlays or manually banked code.
* Each relocatable procedure including its tables must fit a 256-byte
  page. Fixed entry code and data live outside `.proc`. Use explicit
  `.org` reservations alongside FAST, leaving room at zero for startup.
  Keep a `done` label for standalone runs. The linker uses code size
  and static call sites to place routines and insert cross-bank transfers.
  It reports failure when the layout cannot stabilize or fit.

### Project and debugger files

`--asm` is repeatable. Each `.asm` file is a translation unit. Use
`.inc` files for includes. A portable `.iskra.json` contains `version` 1,
`entry`, a `files` object mapping relative names to source strings,
`opt`, `kib` and `args`. The optional target is `rom` or `unharvard`. Pass the JSON
to `build` or `run` or open it in DAC. The source is editable in both
environments. FAST editors in the browser run the same Python compiler
in a dedicated Pyodide worker. Plain assembly needs no Python download.

`.link.json` shows placement, occupied cells, array pages, free bytes and
call depth. `.debug.json` maps instruction starts to source ranges,
procedures, inlined code and generated transfers. Only the active frame's
cells are shown as variables. Use **Step into** on the call, **Step out**
to return or **Step over** to finish the statement. **Break on line**
uses executable ranges. Editing leaves the loaded ROM intact until
**Compile & load** succeeds.

In DAC use Ctrl+Space for completion and F12 for a declaration. Save the
project to keep source and breakpoints. Reverse stepping replays from
recent checkpoints. Pin a profile before changing optimization levels
to compare instruction costs. Export CSV for analysis or JSON for the
full profile.

```sh
python3 -m tools.fast trace examples/fast/sum.fast --arg 20 --steps 130
```

Import `build/fast/trace.json` against the same program and arguments
to inspect a native comparison of the functional and circuit models.
The trace records the first differing event within the step budget.

### Library contracts

| Library | Entry points and effects |
|---|---|
| [Math](../examples/fast/lib/math.asm) | `multiply`, `divide` and `remainder` use B0 and B1. Arithmetic wraps to a byte. Division requires a nonzero divisor. |
| [Memory](../examples/fast/lib/memory.asm) | `fill_page` writes 256 bytes. `copy_page` copies source to destination. `checksum` sums one page modulo 256. Keep writable pages away from page zero. |
| [Display](../examples/fast/lib/display.asm) | `clear`, `cursor` and `put` use device 5. Cursor coordinates are zero-based. Stay within the active screen. |
| [Keyboard](../examples/fast/lib/keyboard.asm) | `arm` enables requests. `requested` polls. `read_key` waits for a contact and returns its scan code, as `key` does. |
| [Fractions](../examples/fast/lib/fraction.asm) | `fr_add`, `fr_sub`, `fr_mul`, `fr_div` and `fr_compare` work on two numbers in page zero. [Functions](../examples/fast/lib/functions.asm) and [text](../examples/fast/lib/fractext.asm) build on them. The compiler of common programs calls them through [these bindings](../examples/fast/lib/fractcall.asm). |
| [Device](../examples/fast/lib/device.asm) | `choose` selects any device and tells whether it answers. `exchange` sends a command with a byte and returns the status and the reply. |
| [Tape](../examples/fast/lib/tape.asm) | `tape_state` reads the drive and `tape_move` starts or stops it. `tape_put` and `tape_get` transfer a byte, and `tape_seek` finds the start of a zone. The FAST Interactive ROM uses the same routines. [Files](../examples/fast/lib/tape.fast) for both FAST compilers build on them. |

For a deterministic keyboard replay on the CLI, send one contact each
time the program arms the keyboard. In [Move](../examples/fast/projects/move.fast) each one but 0
moves the X. This run draws two.

```sh
python3 -m tools.fast run examples/fast/projects/move.fast --key 1 --key 0
```

The library multiply uses a loop to save ROM. On the 4 KiB model the
two-argument FAST wrapper for 7 × 9 took 254.4 µs. Its argument copies,
call, return and result handling cost 19 µs in total. The inline multiply
benchmark below uses unrolled code. Compare the separate measurements
in `make fast-bench`.

### Publishing the browser package

Run `make fast-export` at a committed revision with the pinned core.
Copy `build/fast/export/compiler.json` to DAC's `public/iskra-1256/fast/`,
`targets.json` to `src/iskra-fast-targets.json`,
`lessons.json` to `src/iskra-fast-lessons.json` and `mandelbrot-keys.json` to
`src/iskra-mandelbrot-keys.json`. Copy the exported `iskra-toolchain.js` to `src/`. Keep the lab's assembler core in sync.
The DAC build copies the pinned Python runtime from npm. Its Playwright
tests compare all lesson ROMs and debug and link maps with native output.

## Code generation

[One pass](../tools/fast/meaning.py) settles the width and the sign of every part of an
expression first. The [compiler](../tools/fast/compiler.py) allocates A0–A5 for indices
where possible, B0–BF for hot variables and the rest of page zero from
0030 for spills. A register is two to three times faster than page zero, so
only the global variables used most get one and the rest stay free for locals.
A6 stages indirect addresses and A7 handles discarded
results and spilled subtraction. The first 24 bytes stay available for
decimal operations. The linker packs groups that end with ACC clear. Table
routines go where the end of a page is left over.
Cross-page jumps use a single-entry DISPATCH vector. A conditional one
has its vector after the last group of the page, so it costs nothing unless taken. Calls across the
8 KiB boundary use BANK. A return restores the calling bank.

`-O0` materializes arithmetic results in temporary cells. `-O1` folds
constants, removes unreachable procedures and simplifies assignments.
The default `-O2` also uses retained-address stores, carries for loop
tests, constant PAGE hoisting, short inlining, direct indexed operands
and selected constant-multiply tables. A condition made of comparisons
becomes branches. FAST still evaluates both sides of `and` and `or` where
skipping one could hide a call, a trap or a device access. An element whose index cannot be out of
range hides nothing. `a[i] += x`
computes the address once. An ascending sum from zero can
run backwards. Unsigned byte division uses repeated subtraction.
Words use bounded binary long division. Nibble loads and stores rescale products through A7. Repeated
wide operations can share a procedure-local helper with a disjoint
33-byte workspace. Variable bit operations can be expensive.

O2 puts the condition of a `while` at the end of the loop, which saves a jump in each pass. It [leaves
out](../tools/fast/repeats.py) the load of a page or an address that is still in its register, and
moves one out of a loop if each pass would load the same. A shift of a word by 8 only renames its
bytes.

A jump to another page takes three to four times as long as one inside it. So O2 [chooses the order
of the procedures](../tools/fast/ordering.py), one after another, and takes the one whose loops cross
the fewest pages from the place that comes next. In a ROM with several segments each byte counts as
well. Tables with more than 64 bytes get a routine of their own, which goes wherever there is room.
What the segments have in common comes out the same in each of them, so the ROM needs it only once.

O2 can reuse a local result cell, transfer arguments directly unless a call follows in the
same list, end a procedure at each `return` without a jump, leave out
[temporary cells](../tools/fast/temporaries.py) that nothing reads again, and
rotate a pair of byte registers across two iterations of a countdown loop.
A shift by a constant copies whole bytes and half-bytes where it can. A shift
by a variable loops.
For a subtraction loop with complementary updates it retains the trial
difference for both comparison and assignment. The [flow pass](../tools/fast/flow.py)
tracks live cells and constant PAGE definitions through branches in the
main procedure. Calls and instructions with unknown effects stop this pass.
Raw memory access, page parameters and inline assembly disable the new
frame transformations. The debugger uses half-open PC ranges in
`debug.locations` to override a variable's home cells. A null location
means the compiler cannot give a reliable value.

Use `-Os` or `"opt": "s"` in a project to assemble and link the O2, O1
and O0 candidates and select the fewest occupied bytes. Ties use static instruction time, counting
a paired loop body at half cost per source iteration. This estimate cannot
predict loop counts.
The debug map records the selection and other transformations in
`decisions`. If O2 runs out of layout space the linker retries O1.

Run `python3 -m tools.fast.search` to reproduce the bounded arithmetic
search. It considers up to four instructions, checks the accumulator,
both flags and retained register for every applicable input, and verifies
the [reviewed rules](../tools/fast/rules.py) for small multipliers and
large byte constants. These instructions overwrite both flags before
reading them. The browser only needs the selected rules.

The [checksum](../examples/fast/checksum.fast) uses this seven-byte loop.

```asm
again:
    ADD B0
    ADD [A0]
    ST B0
    ADD A0
    SUBK.ST 1
    BW2 again
```

The final subtraction wraps zero to 255 and clears W2. The loop costs
14.8 nominal microseconds per byte. The full 256-byte run includes setup. The dead loop
index needs no restoration and the sum stays in its return cell.

## Reproduce the comparison

```sh
make fast-test
make fast-bench
```

The [tests](../tests/test_fast.py) exercise every pair of byte operands,
word boundaries, calls, branches across ROM halves and both circuit
runners on short generated programs. The [benchmark](../tools/fast/bench.py)
writes the complete table to `build/fast/bench/report.md` and raw counts,
revision, firmware digests and results to `results.json` alongside the
generated assembly and keyboard listings. Values are from the
[functional timing model](functional.md), with the partly reconstructed
П7 image. They do not measure physical hardware.

The reference workloads give these nominal
microseconds on the 4 KiB model. Each row uses the larger input where
two sizes were tested.

| Kernel | Hand assembly | FAST O0 | FAST O2 | П7 |
|---|---:|---:|---:|---:|
| Sum through 20 | 270.8 | 544.4 | 274.8 | 120303.0 |
| Fibonacci 12 | 185.3 | 470.6 | 185.3 | 99250.2 |
| GCD of 119 and 34 | 103.6 | 147.2 | 103.6 | 24857.3 |
| Prime count through 16 | 4917.1 | 6440.7 | 5038.6 | 1367392.8 |
| Sort 8 bytes | 1158.5 | 2110.5 | 1178.1 | 319990.4 |
| Multiply 15 by 16 | 110.8 | 118.8 | 110.8 | 3289.0 |
| Checksum | 3796.7 | 9118.9 | 3796.7 | — |
| Copy one page | 6044.9 | 8984.9 | 6044.9 | — |
| Sieve through 127 | 7397.5 | 11249.6 | 7474.7 | — |

Across the original 16 inputs the geometric mean of O2 time divided by
assembly time is 1.010. Fibonacci, GCD, multiply, checksum and copy
match the handwritten controls. Sorting four bytes takes 303.9 µs
against 304.9 µs for assembly. With eight bytes the extra address
arithmetic outweighs the saved initial loop tests. The largest relative
gap is the four microseconds spent copying the initial index for sum(5).

`make fast-bench` fails if any original case slows down relative to the baseline
at `2b02b96` or if the geometric mean exceeds 1.03. The separate `extended` results cover edge values,
sorting distributions, spills, page changes, shifts and calls. These
additional workloads have their own mean of 1.007 against a limit of 1.10.
The signed and fixed group has a limit of 1.20. Each decimal case must
also stay within 1.20 times assembly time. The Mandelbrot limit is 1.25.

### Fixed-point comparison

The [numeric benchmark](../tools/fast/number_bench.py) evaluates
x = 0.75, y = 0.5 and c = 0.125 + 0.25i. These inputs and all expected
outputs are exactly representable in both formats. The assembly calls the [same
routines](../examples/fast/lib/long.asm) as FAST, with [its own code](../examples/fast/numeric/complex.asm)
around them, so the difference is what the compiler adds.
П7 uses its own decimal arithmetic. The table gives nominal microseconds
on the same 4 KiB model with core `c1cc0c05`.

| Kernel | Assembly | FAST O2 | П7 |
|---|---:|---:|---:|
| x × y | 943.2 | 998.8 | 3738.4 |
| x² | 1011.0 | 1047.8 | 3738.4 |
| x / y | 4275.8 | 4337.0 | 4432.8 |
| x × y + 0.125 | 950.6 | 1049.0 | 4597.0 |
| (x + yi)² + c | 3228.9 | 3316.7 | 15840.9 |

The complex step checks both outputs, 0.4375 and 1. The geometric
mean of FAST O2 time divided by assembly time across these five cases
and signed addition and subtraction is 1.034. For packed decimal add
and subtract, FAST takes 181.4 µs each versus 188.6 µs for assembly.
FAST retains six result bytes in registers. Assembly stores all eight.
П7 takes 2620.9 and 2877.2 µs respectively.

### Mandelbrot comparison

Run `make fast-mandelbrot` for a 32 × 16 grid with a 32-iteration limit.
The [FAST program](../examples/fast/projects/mandelbrot.fast) stores
escape counts in RAM pages 1 and 2. Zero means no escape within the
limit. On the 4 KiB model FAST O2 takes 23.857 simulated seconds and
1511 program bytes. Hand assembly takes 24.336 seconds and 469 bytes.
Both match the [integer reference](../tools/fast/mandelbrot.py) at
every point. П7 takes 225.593 seconds summed over individual points,
excluding input and output. It agrees with the 70-digit decimal
reference everywhere. Eight counts differ between the two arithmetic
models because units of 1/4096 truncate intermediate products.

### Timing boundaries and inputs

Native code runs from the first instruction of `main` or the hand kernel
to the address of `done`. The runner supplies identical inputs before the
timer starts. Sorting, copying and checksumming use a pseudorandom page
with seed 1256. Check the entire output range for sorting and copying.
The sieve needs a cleared page and a limit at most 127 so the marking
index cannot wrap. GCD expects positive arguments. The Python oracle
checks every output before publishing a report.

For П7 the runner types a stored program, initializes inputs and brackets
the work with two ПЕЧАТЬ statements. After the first entry at 20ED,
measurement starts at the next statement boundary at 21E5. The runner
keeps the last 21E5 snapshot preceding the second 20ED entry. This
excludes both prints, boot, editing and translation. The second print
supplies the result. See the [firmware listing](../firmware/p7.asm).
The measured speedups include interpreter and numeric representation
costs. П7 uses И variables for integer work and indexed А variables for
sorting. Page-level kernels have no matching П7 control here.
