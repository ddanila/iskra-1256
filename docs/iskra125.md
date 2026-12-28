# The Iskra 125 (1250) and Iskra 1256 languages

[Русская версия исследования](iskra125-ru.md) · [Historical sources](literature.md)

**125 and 1250 mean the same language here.** The Iskra 125 is the whole
system and the 1250 is its [central calculator](#which-machines-used-the-125-language),
the unit that runs the programs. This page writes 125, as the operating manual does. A listing
for the 1250 is therefore a listing for the 125. The 1256 is a separate machine.

* [Every program of the 125 / 1250 manual next to its 1256 translation](iskra125-programs.md)
* [Signs of the 125 / 1250 and their 1256 equivalents](#test-program-4-token-by-token)
* [Differences between the interpreters](#what-changed-in-the-interpreter)

## Did the 1256 inherit the 125 language?

**Very likely at the language design level.** The [processor manual](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=3)
§3.1 explicitly names the 125 as the basis. Two participants in a joint account
confirm a shared design team. In [Из истории развития в СССР клавишной
вычислительной техники](https://retro-computer.ru/Lists/DocumentList/Attachments/346/%D0%9A%D0%B0%D0%BD%D0%B5%D0%B2%D1%81%D0%BA%D0%B8%D0%B9%20%D0%95.%D0%90.%20%D0%9B%D0%B5%D0%B7%D0%B8%D0%BD%20%D0%93.%D0%92.%20%D0%98%D0%B7%20%D0%B8%D1%81%D1%82%D0%BE%D1%80%D0%B8%D0%B8%20%D1%80%D0%B0%D0%B7%D0%B2%D0%B8%D1%82%D0%B8%D1%8F%20%D0%B2%20%D0%A1%D0%A1%D0%A1%D0%A0%20%D0%BA%D0%BB%D0%B0%D0%B2%D0%B8%D1%88%D0%BD%D0%BE%D0%B9%20%D0%B2%D1%8B%D1%87%D0%B8%D1%81%D0%BB%D0%B8%D1%82%D0%B5%D0%BB%D1%8C%D0%BD%D0%BE%D0%B9%20%D1%82%D0%B5%D1%85%D0%BD%D0%B8%D0%BA%D0%B8.PDF#page=5),
Е. А. Каневский and Г. В. Лезин credit В. Е. Кузнецов’s department and
their own participation in designing the 124, 125 and 1256 languages and
architectures (p. 92). They describe work on the 125, 1256 and 226 as
almost parallel (p. 93). This allows features to have evolved together.
It leaves the order of individual changes and any interpreter code reuse
unresolved.

The [filter listings](#iskra-125-filter-programs) show a distinctive combination
of conventions. Three of the worked examples share one calculation, so
they count as one pattern. Programs 1 and 23 add control flow.
The [1256 programming manual](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=681)
§§3.3.6–3.3.7 supplies the grammar for comparison.

| Operation | 125 / 1250 evidence | 1256 П7 |
|---|---|---|
| Store a product | Numbered А registers, result on the right | Same, e.g. `А02*А00=>А12` |
| Copy to several registers | Successive destinations in one expression | One destination per assignment |
| Read a number | Н immediately before the destination | Н only as a statement of its own, `Н=>А01` |
| Show a result | S pauses for the operator | ПЕЧАТЬ can group results and text |
| Branch | Comparison followed by a transfer symbol and М label | Comparison followed by ПЕРЕХ and the same label form |
| Apply functions | Postfix square root, degrees to radians and tangent | Postfix functions retained, grouping matters |

The 1256 also handles indexed strings. Run `python3 tools/console.py --program manual-strings`
to store ИСКРА through САИ01 and read it back through СА01. The 1251 paper below shows
how a search program represented the same kind of data numerically.

## Which machines used the 125 language?

The model numbers alone give no chronology of language changes.
The [museum catalogue](https://retro-computer.ru/item/ISKRA-1250.html)
calls the system **125** and the central calculator **1250**. Early
front panels say 125. The [1977 operating manual][ie125] also says
125 on its cover (1Ц1.320.096 ИЭ). Its §2.6 describes the cassette
unit and printer as attachments. The museum files this scan under
1250, so both names matter when looking for programs.

* **1250.** [Российские полярные исследования, 2023, № 4, p. 39](https://data.aari.ru/publicat/rpr/sources/54/RPR-54p_37-42.pdf#page=3)
  describes a 1975 program for locating satellite ice maps geographically.
  The account documents an application without giving its code.
* **1251.** Ф. Г. Богатов and colleagues explicitly list a 125 processor,
  cassette unit, magnetic card reader/writer and printer on p. 1 of
  [ФИАН preprint 263, 1978][fian125]. Its [search programs run on the 1256](iskra1251.md).
  The authors cite a 1976 Kursk manual for the 1251 on p. 22.
  [The СП-22 expedition account](https://journals.rcsi.science/2076-6734/article/view/259602/ru_RU)
  also names the 125 and 1251 in observation processing.
* **1252 and 1255.** The museum lists both as systems based on the 125.
  The available evidence does not establish their exact equipment or
  a distinct interpreter for either. There is no basis yet for placing
  either between the 125 and 1256 as a language revision.

## What changed in the interpreter?

Compare the 125 manual §§6.6–6.9 with the 1256 manual §§3.3, 5.7–5.8.
The strongest similarities are in how control returns and how labels
are scoped. The same operation can have different spelling, and a
familiar code can change meaning.

| Feature | 125 / 1250 | 1256 |
|---|---|---|
| Local labels and indexed registers | М00–М15 local to each routine, И00–И15 select registers through АИ | Same conventions |
| Subroutines | ▷П01 through ▷П99, automatic return, recursion explicitly allowed. Each nested call costs three bytes (§6.7.5) | ПЕРЕХ П01 through П255, automatic return. Manual p. 67 specifies up to 32 levels |
| Computed jump and call | Operand followed by F12 or F13 | ПМ and ПП take the selector in parentheses |
| Counted loop | F00 decrements И00 and jumps to М00 while positive. An inner loop needs a subroutine and a saved outer count | ЦИКЛ specifies variable, step and limit. ЦИКЛ* ends the body. Manual p. 71 allows 127 levels |
| F01 | Formatted printing, used on p. 9 of the preprint | Error handling (§3.3.24) |
| Text | The 1251 search encodes letters as two digits each, six per 12-digit register (p. 17) | Indexed strings and string comparisons |

The 125 has a specific recovery path for end of tape (АС9, scan 33).
The operator can resume at М15, with rewind as the next tape operation.
On the 1256, the [input error example](../software/manual-trap.txt)
uses F01 to select its own handler at М05.

The 125 packs common forms such as АИ00 and ▷М00 into a byte
(pp. 53–54). Each magnetic card track holds up to 125 bytes (§7.2.10).
A missing subroutine can be loaded during execution (§7.3.4).
These are 125 storage rules. Matching source constructs alone cannot
establish binary compatibility.

## Four replays on the 1256

* [Nested loop](../examples/iskra125/handbook.txt), 125 manual pp. 52–53.
  Expanding F00 into decrement and branch preserves the original
  И00 save in И01 and the two local М00 labels. Ten calls each add
  2 a hundred times. Printing before each call gives 0, 200, …, 1800.
* [1251 search input](../examples/iskra125/query.txt), preprint p. 9.
  The М00 loop writes three test values through АИ00. At М07 the added
  diagnostic prints registers А28–А30 as 4, 12, 19 and indices 31 and 3.
  This tests query entry only. The [whole program](iskra1251.md#variant-1-one-digit-per-feature) is translated separately.
* [Recursive call](../examples/iskra125/control-recursion.txt), a modern
  test. П255 calls itself until А00 reaches zero, then increments А01
  on each return. The result is 3. This exercises the extended routine
  number range without testing maximum stack depth.
* [Complete filter 23](../examples/iskra125/filter-23.txt),
  [Микшис, p. 311](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=347).
  Both paths retain the original registers and jumps. With selector 0,
  А10 is 1000 Ω and А15 is 12.190591, consistent with the book.
  With selector 1, А10 is 8127.0607 Ω and А15 is 1.5. The book gives
  results for 0 only. Both sets of 13 outputs were checked against
  the formulas using R₀ = 1/(2πfC).

After `make functional`, run the four sessions from the project root.

```sh
for name in handbook query control-recursion filter-23
do
    python3 tools/console.py < "examples/iskra125/$name.txt"
done
```

[ie125]: https://retro-computer.ru/_layouts/15/spellabs_shared/retro-computer/download/Models/ISKRA-1250/%D0%9C%D0%B0%D1%88%D0%B8%D0%BD%D0%B0%20%D0%B2%D1%8B%D1%87%D0%B8%D1%81%D0%BB%D0%B8%D1%82%D0%B5%D0%BB%D1%8C%D0%BD%D0%B0%D1%8F%20%D1%8D%D0%BB%D0%B5%D0%BA%D1%82%D1%80%D0%BE%D0%BD%D0%BD%D0%B0%D1%8F%20%D0%BA%D0%BB%D0%B0%D0%B2%D0%B8%D1%88%D0%BD%D0%B0%D1%8F%20%D0%BF%D1%80%D0%BE%D0%B3%D1%80%D0%B0%D0%BC%D0%BC%D0%BE%D1%83%D0%BF%D1%80%D0%B0%D0%B2%D0%BB%D1%8F%D0%B5%D0%BC%D0%B0%D1%8F%20%D0%98%D1%81%D0%BA%D1%80%D0%B0%20125%20-%20%D0%98%D0%AD%20%28%D0%BA%D0%BE%D0%BC%D0%BF%D0%B0%D0%BA%D1%82%D0%BD%D0%BE%29.pdf
[fian125]: https://retro-computer.ru/Lists/DocumentList/Attachments/348/%D0%9E%D0%B1%20%D0%B8%D1%81%D0%BF%D0%BE%D0%BB%D1%8C%D0%B7%D0%BE%D0%B2%D0%B0%D0%BD%D0%B8%D0%B8%20%D1%8D%D0%BB%D0%B5%D0%BA%D1%82%D1%80%D0%BE%D0%BD%D0%BD%D1%8B%D1%85%20%D0%BA%D0%BB%D0%B0%D0%B2%D0%B8%D1%88%D0%BD%D1%8B%D1%85%20%D0%BC%D0%B0%D1%88%D0%B8%D0%BD%20%D1%82%D0%B8%D0%BF%D0%B0%20%D0%98%D1%81%D0%BA%D1%80%D0%B0%20%D0%B4%D0%BB%D1%8F%20%D1%80%D0%B5%D1%88%D0%B5%D0%BD%D0%B8%D1%8F%20%D0%B8%D0%BD%D1%84%D0%BE%D1%80%D0%BC%D0%B0%D1%86%D0%B8%D0%BE%D0%BD%D0%BD%D0%BE-%D0%BF%D0%BE%D0%B8%D1%81%D0%BA%D0%BE%D0%B2%D1%8B%D1%85%20%D0%B7%D0%B0%D0%B4%D0%B0%D1%87.pdf

## Test program 4, token by token

The 125 manual ends with [five factory tests][ie125]. The
[other programs from the manual](iskra125-programs.md) are translated side by side. Number 4 (p. 99) times the
arithmetic and expects 0.006 098 334 51 within 32 s.

```text
ВПр 1 ⇒ А01 ␣ 1,2 ⇒ А02 ␣ М01
1+(+(+(+(+(+(+(+(+(+(+(+(+1) arctg)
sin —) cos) Р—Г) × π) : ln10) √) Ц) Г—Р)
h sin) h cos) ↑) xʸ 2) ⊣ 2) × 100) Зн)
‖) ln) eˣ ⇒ А03 ␣ А03 Σ А01
А01 > А02 ▷ М02 ▷ М01 М02 А03 S
```

The same program for the 1256. It prints 0.00609833451.

```text
#СЕЛЕКТ(2,12,32)
#1=>А01
#1.2=>А02
#М01
#((((((((((((А01+1)ARCTAN+А01)SIN-А01+А01)COS+А01)РГ+А01)*PI+А01)/(10LN)+А01)SQR+А01)INT+А01)ГР+А01)HIPSIN+А01)HIPCOS+А01)^2+1=>А03
#((((2/(А03^2)*100)ЗН)ABS)LN)EXP=>А03
#А01+А03=>А01
#А01>А02ПЕРЕХ М02
#ПЕРЕХ М01
#М02
#ПЕЧАТЬ(А03,)
СЧЕТ
```

Two abbreviations hide most of the formula. Where an operand is missing
between two operations, or between an operation and a closing bracket,
the 125 takes А01 (§5.5.3). Opening brackets at the start of a statement
may be left out (§6.5.4). So `1+(+(+1)` begins 1 + (А01 + (А01 + 1), `sin —)`
subtracts А01 from the sine, and seven opening brackets are missing from
the count. П7 rejects both abbreviations, so the translation writes them out.

| 125 / 1250 | 1256 | Note |
|---|---|---|
| `ВПр`, `СПр` | `#` before each line, `СЧЕТ` | Enter and run a program |
| Digits switch at 12 | `СЕЛЕКТ(2,12,32)` | The second parameter sets the digits |
| `␣` | New line | Ends a statement |
| `1,2` | `1.2` | |
| `⇒ А01` | `=>А01` | |
| `×`, `:` | `*`, `/` | |
| `x ⊣ 2` | `2/x` | Reverse division |
| `↑`, `xʸ 2` | `^2` | A second `↑` on the 125 gives the cube |
| `√`, `‖`, `Ц`, `Зн` | `SQR`, `ABS`, `INT`, `ЗН` | Postfix on both |
| `sin`, `cos`, `arctg` | `SIN`, `COS`, `ARCTAN` | Postfix on both |
| `h sin`, `h cos` | `HIPSIN`, `HIPCOS` | |
| `ln`, `eˣ`, `π` | `LN`, `EXP`, `PI` | |
| `ln10` | `(10LN)` | One key on the 125 |
| `Р—Г`, `Г—Р` | `РГ`, `ГР` | Degrees, minutes and seconds packed as D.MMSS on both |
| `А03 Σ А01` | `А01+А03=>А01` | |
| `А01 > А02 ▷ М02` | `А01>А02ПЕРЕХ М02` | |
| `▷ М01` | `ПЕРЕХ М01` | |
| `М01` | `М01` on its own line | |
| `А03 S` | `ПЕЧАТЬ(А03,)` | `S` also pauses the program |

Two results support this reading of the scan. The packing rules on
pp. 53–54 give the 84 bytes stated in the test. The formula gives the printed
result only with D.MMSS. Decimal degrees give 0.00614761.

* [Twelve digits](../examples/iskra125/speed-test.txt) prints 0.00609833451,
  as in the manual, after about 10 s on the functional model. Each
  А01 + (…) becomes (…) + А01 and the formula takes two lines.
* [Original order](../examples/iskra125/speed-test-literal.txt) keeps
  the formula in one statement and prints 0.006098334 at ten digits.

At twelve digits the original order stops with error 28. The cause is
narrower than the length of the formula. `1/(1+3^3)` also fails at twelve
digits and works at ten. Whether the original ROM does this is
[open question 224](open-questions.md).

```sh
for name in speed-test speed-test-literal
do
    python3 tools/console.py < "examples/iskra125/$name.txt"
done
```

### Side by side

Here x is А01 and y is А03. The formula is cut after each operation, so
a row shows the same step on both machines. The right column is the
[original order](../examples/iskra125/speed-test-literal.txt) listing. Join its formula
rows into one statement to enter it.

| Iskra 125 / 1250 | Iskra 1256 | Step |
|---|---|---|
|  | `СЕЛЕКТ(2,10,32)` | Digits, a switch on the 125 |
| `1 ⇒ А01` | `1=>А01` | x = 1 |
| `1,2 ⇒ А02` | `1.2=>А02` | Limit |
| `М01` | `М01` | Loop starts |
|  | `((((2/(((` | Brackets the 125 leaves out, and the 2 of ⊣ 2 |
| `1+` | `1+` |  |
| `(+(+(+(+(+(+` | `(А01+(А01+(А01+(А01+(А01+(А01+` | Six levels of x + (… |
| `(+(+(+(+(+(` | `(А01+(А01+(А01+(А01+(А01+(А01` | Six more |
| `+1)` | `+1)` | x + 1 |
| `arctg)` | `ARCTAN)` |  |
| `sin —)` | `SIN-А01)` | Sine, then subtract x |
| `cos)` | `COS)` |  |
| `Р—Г)` | `РГ)` | Radians to D.MMSS |
| `× π)` | `*PI)` |  |
| `: ln10)` | `/(10LN))` |  |
| `√)` | `SQR)` |  |
| `Ц)` | `INT)` | Integer part |
| `Г—Р)` | `ГР)` | D.MMSS to radians |
| `h sin)` | `HIPSIN)` |  |
| `h cos)` | `HIPCOS)` |  |
| `↑)` | `^2)` | Square |
| `xʸ 2)` | `^2)` | Square again |
| `⊣ 2)` | `)` | Divide 2 by the result, the 2/ is above |
| `× 100)` | `*100)` |  |
| `Зн)` | `ЗН)` | Change sign |
| `‖)` | `ABS)` | Absolute value |
| `ln)` | `LN)` |  |
| `eˣ ⇒ А03` | `EXP=>А03` | Term y |
| `А03 Σ А01` | `А01+А03=>А01` | x = x + y |
| `А01 > А02 ▷ М02` | `А01>А02ПЕРЕХ М02` | Past the limit, leave |
| `▷ М01` | `ПЕРЕХ М01` | Otherwise repeat |
| `М02` | `М02` |  |
| `А03 S` | `ПЕЧАТЬ(А03,)` | Show y |

## Two checks beyond the filter arithmetic

[Ю. К. Мелюшев, Основы автоматизации химических производств и техника
вычисления](https://djvu.online/file/3nWuImbC47BOu), table XIV-1, shows
the 125 in manual mode. Two successive power keystrokes take 5 through
25 to 125 before the square root. Adding the tangent of 31 degrees gives
11.7812. П7 needs explicit grouping around the cube when translated
to binary exponentiation. The first expression below takes the root
of 3 instead and gives 16.843312. The second gives 11.781201.

The remaining lines reproduce the two jumps in program 23 using ПЕРЕХ.
Each branch prints a distinct number in place of the filter calculation.
Input 0 prints 2 and input 1 prints 1 on П7.

```sh
python3 tools/console.py <<'KEYS'
(2+3)^3SQR+31ГРTAN=>А00
((2+3)^3)SQR+31ГРTAN=>А00
#Н=>А13
#А13=0ПЕРЕХ М00
#1=>А14
#ПЕРЕХ М01
#М00
#2=>А14
#М01
#ПЕЧАТЬ(А14,)
СЧЕТ
0
СЧЕТ
1
KEYS
```

## How the programs choose what to do next

Filter program 1 (p. 289) implements a retry loop on the **125**.
The operator instructions say that an unrealizable filter brings up
another set of input prompts starting at Н05. The listing places М00
before the five inputs and branches back when А00 is below 2. Program
23 (p. 311) illustrates the other direction. A test on А13 selects
one calculation, and an unconditional jump skips the alternative.

On the **1256**, a jump to М changes the next instruction. A call to П
also saves a return point. The [manual](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=681)
covers transfers and loops in §§3.3.7–3.3.8 and operation in §§5.7–5.8.
Run these sessions on П7 after `make functional`.

| Session | What to look for |
|---|---|
| [Retry](../examples/iskra125/retry.txt) | Only the input check from program 1 is reconstructed. The first five replies give about 1.02 and trigger a second pass. The second set reaches the print statement with 2300 and 2.8409091. |
| [Computed jump](../examples/iskra125/control-switch.txt) | `ПМ(А00)` selects М01 or М02. Input 1 takes a string comparison to М03 and prints 3. Input 2 prints 2 because an unconditional jump skips М03. |
| [Call and return](../examples/iskra125/control-call.txt) | `ПП(А01)` calls П02, which appends 1 and calls П03 with `ПЕРЕХ П03`. П03 appends 2. The two automatic returns append 3 in П02 and 4 in the main program, producing 1234. |
| [Counted loops and indexing](../examples/iskra125/control-loop.txt) | `ЦИКЛ` through `ЦИКЛ*` writes squares 1, 4, 9 via АИ00. A step of −1 reads them backwards and sums to 14. СТОП halts at line 11. Explicitly starting at line 12 prints 14 again. |
| [Nesting and exit](../examples/iskra125/control-nested.txt) | Two passes of three iterations give 6. Starting at 9 with step +1 and limit 3 still runs the body once, giving 7. П7 checks after the body. A jump leaves the last loop at 3 before its limit of 9. |
| [Input error](../software/manual-trap.txt) | `F01(И01,М05)` sends invalid input X to a handler. It jumps back for 12, prints it and waits for more input. |

In this table only the retry uses a 125 algorithm. Both capacitances
use the same units because only their ratio enters the test. The first
data set is synthetic. The
`control-*` sessions are modern probes and the error example comes
from the 1256 manual.

```sh
for file in examples/iskra125/retry.txt examples/iskra125/control-*.txt software/manual-trap.txt
do
    python3 tools/console.py < "$file"
done
```

## Iskra 125 filter programs

The [1256 processor description](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=3),
§3.1 (scan 4), calls the input language with keyboard 3.040.259 an extended
version of the Iskra 125 language. A direct comparison is possible using
М. Н. Микшис, «Программы для ПЭКВМ “Искра-125”», supplement to Г. Мошиц
and П. Хорн, [Проектирование активных фильтров](https://djvu.online/file/SCyvn1ZSI13az)
(Мир, 1984), pp. 288–311. See the [scanned supplement](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=347).
The supplement gives 23 listings with operator instructions and check
values. The preceding TI calculator listings belong to a different machine.

Programs 17–19 share a calculation. Enter frequency in Hz, quality factor
and capacitance in farads. Read the nominal resistance R₀ before choosing
a standard resistor Rд. The program then calculates R₀²/Rд and Q×R₀.
The last two programs exchange the output positions of А08 and А12.

| Page and П7 adaptation | Hz | Q | nF | Rд (Ω) | R₀ (Ω) | R₀²/Rд (Ω) | Q×R₀ (Ω) |
|---|---:|---:|---:|---:|---:|---:|---:|
| 305 [17](../examples/iskra125/filter-17.txt) | 2200 | 25 | 22 | 3300 | 3288.3252 | 3276.6918 | 82208.130 |
| 306 [18](../examples/iskra125/filter-18.txt) | 1900 | 20 | 68 | 1500 | 1231.8494 | 1011.6353 | 24636.988 |
| 307 [19](../examples/iskra125/filter-19.txt) | 2000 | 25 | 68 | 1200 | 1170.2569 | 1141.2510 | 29256.423 |

Replay on the functional П7 machine after `make sources` (tested at `30694d7`).

```sh
for file in examples/iskra125/filter-1*.txt; do make -s play < "$file"; done
```

The table shows emulator results for the reconstructed programs.
Truncating program 18’s results to four significant digits gives
1231, 1011 and 24630 Ω, matching the book.

To isolate the syntax differences, enter each form as a separate program
line. The final multiplication is a positive control.

```sh
printf '#НА01\n#А01S\n#А03=>А06=>А08\n#А02*А00=>А12\n' | python3 tools/console.py
```

П7 reports error 1 for the first three lines and accepts the fourth.
The adaptations use `Н=>А01` for input, split chained stores and replace
the 125’s individual S display stops with grouped ПЕЧАТЬ output.
СЕЛЕКТ keeps small capacitances visible. The test uses a literal S in
the 1256 console, while p. 288 describes a dedicated operator action.
The shared register names, expression order and assignment direction
support the manual’s account of the language family. Direct entry of
the printed notation fails. Magnetic card compatibility remains untested.
