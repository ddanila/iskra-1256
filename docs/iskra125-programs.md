# Programs from the Iskra 125 (1250) manual on the 1256

[Русская версия](iskra125-programs-ru.md) · [Language comparison](iskra125.md)

The Iskra 125 is the whole system and the 1250 its central calculator, so
both names stand for one language. The left column is written for it, the
middle one for the separate Iskra 1256 with П7. The source is the operating manual 1Ц1.320.096 ИЭ in the
[museum collection](https://retro-computer.ru/item/ISKRA-1250.html). Every translation was run
on the emulator. The [section on test program 4](iskra125.md#test-program-4-token-by-token)
matches the individual signs and explains the abbreviated notation.

On П7 press `#` before each program line and `СЧЕТ` to run. Rows with an empty
left cell were added for П7. The left column omits ВПр, СПр and spaces.

## Test program 1: arithmetic, loops and calls

Pp. 93–94, [listing](../examples/iskra125/test-1.txt).
Inputs 1 and 2 print 865.304388719, the printed 865.304 388 719. The packing
rules give the stated 145 bytes.

| Iskra 125 / 1250 | Iskra 1256 | Note |
|---|---|---|
|  | `СЕЛЕКТ(2,12,32)` | Digits switch at 12 |
| `Н+1 ⇒ А00` | `Н=>А00` <br> `А00+1=>А00` | П7 takes Н only on its own |
| `1 И14` | `1=>И14` | A number before a register is stored in it |
| `6 И00` | `6=>И00` | Six passes for F00 |
| `Н+2 ⇒ А01` | `Н=>А01` <br> `А01+2=>А01` |  |
| `(А00+) ↑↑ √) xʸ 0,25) Г—Р ⇒ А03` | `((((А00+А01)^3)SQR)^0.25)ГР=>А03` | Two ↑ make a cube |
| `(А03 sin + А03 h cos) arctg ⇒ А13` | `(А03SIN+А03HIPCOS)ARCTAN=>А13` |  |
| `А13 Р—Г А16` | `А13РГ=>А16` |  |
| `М00` | `М00` |  |
| `(π+3×(ln10+0,1×(А16 ln+3) eˣ—5) Σ А17` | `(10LN)+0.1*(А16LN+3)EXP-5=>А20` <br> `А17+А20=>А17` | Σ adds only the last bracket, kept here in А20 |
| `⇒ А19` | `PI+3*А20=>А19` | The whole expression |
| `F00` | `И00-1=>И00` <br> `И00>0ПЕРЕХ М00` |  |
| `М02 ▷ П15` | `М02` <br> `ПЕРЕХ П15` |  |
| `И14+1 ⇒ И14<5 ▷ М02` | `И14+1=>И14` <br> `И14<5ПЕРЕХ М02` | Store and compare in one statement |
| `1 И01` | `1=>И01` |  |
| `15 F13` | `15=>А21` <br> `ПП(А21)` | Call П15 by number. П7 wants a register here |
| `5 F12` | `5=>А21` <br> `ПМ(А21)` | Jump to М05 by number |
| `S` | `СТОП` | Never reached |
| `М05 А17+А18+А19 ⇒ А04` | `М05` <br> `А17+А18+А19=>А04` |  |
| `16 F10` | `0=>А17` <br> `0=>А18` <br> `0=>А19` | F10 drops the registers above А16 |
| `М10 АИ03 Σ АИ05` | `М10` <br> `АИ05+АИ03=>АИ05` | И03 and И05 start at zero |
| `И03+1) И03<20 ▷ М10` | `И03+1=>И03` <br> `И03<20ПЕРЕХ М10` |  |
| `АИ05 S` | `ПЕЧАТЬ(АИ05,)` |  |
| `П15` | `П15` |  |
| `7,18 Зн ₁₀ Зн 5 А22` | `7.18E-05ЗН=>А22` | The 125 stores it inside the formula |
| `((π+ln10) Ц+…‖) ⊣ А13 ⇒ АИ14` | `А13/((PI+(10LN))INT+А22ABS)=>АИ14` |  |

## Test program 2: manual calculation

Pp. 95–96, [listing](../examples/iskra125/test-2.txt).
Each line works on the previous result, as the keys do on the 125. The
third column is the printed result. П7 shows the same digits, but at six digits
it cuts results below one after the fifth decimal. The printed 2.921 06₁₀+02 is
a misprint, because the next line, 229.106 to the power 1.3, is 1169.63.
Enter these lines without `#`. They run at once.

| Iskra 125 / 1250 | Iskra 1256 | Printed result |
|---|---|---|
|  | `СЕЛЕКТ(2,6,32)` | Digits switch at 6 |
| `10+1,2 ⇒ А01` | `10+1.2=>А01` | 11.200 0 |
| `8,8 Σ А01` | `8.8+А01=>А01` | 20.000 0 |
| `А01÷5 ⊣ 24×3,5 ⇒` | `24/(А01/5)*3.5=>А02` | 21.000 0 |
| `Зн` | `А02ЗН=>А02` | −21.000 0 |
| `↑ — 4,61₁₀2 ⇒` | `А02^2-4.61E+02=>А02` | −20.000 0 |
| `‖ ⇒ И01` | `А02ABS=>И01` | 20.000 0 |
| `√` | `И01SQR=>А02` | 4.472 14 |
| `Ц` | `А02INT=>А02` | 4.000 00 |
| `Р—Г` | `А02РГ=>А02` | 229.106 (printed 2.921 06₁₀+02) |
| `xʸ 1,3 ⇒` | `А02^1.3=>А02` | 1169.63 |
| `Г—Р` | `А02ГР=>А02` | 20.421 2 |
| `ln` | `А02LN=>А02` | 3.016 57 |
| `÷И01 ⇒` | `А02/И01=>А02` | 0.150 829 |
| `tg` | `А02TAN=>А02` | 0.151 983 |
| `arcsin` | `А02ARCSIN=>А02` | 0.152 574 |
| `cos` | `А02COS=>А02` | 0.988 383 |
| `arctg` | `А02ARCTAN=>А02` | 0.779 556 |
| `h sin` | `А02HIPSIN=>А02` | 0.860 947 |
| `h cos` | `А02HIPCOS=>А02` | 1.394 08 |
| `h tg` | `А02HIPTAN=>А02` | 0.884 065 |
| `eˣ` | `А02EXP=>А02` | 2.420 72 |

## Test program 3: errors and editing

P. 97, [listing](../examples/iskra125/test-3.txt).
The operator starts with a faulty program and repairs it key by key. The table
shows the final state, which prints 26.9013542826 on П7, the printed
26.901 354 282 6.

| Iskra 125 / 1250 | Iskra 1256 | Note |
|---|---|---|
|  | `СЕЛЕКТ(2,12,32)` | Digits switch at 12 |
| `10 ⇒ А02` | `10=>А02` | First 25₁₀64, then 0 |
| `1 ⇒ А01` | `1=>А01` |  |
| `1+` | `1+` |  |
| `(+(+(+(+(+(+(+` | `(А01+(А01+(А01+(А01+(А01+(А01+(А01+` |  |
| `(+(+(+(+(+(+(+` | `(А01+(А01+(А01+(А01+(А01+(А01+(А01+` |  |
| `(+(+(+(+(+(+(+` | `(А01+(А01+(А01+(А01+(А01+(А01+(А01+` | 21 levels in all, first 22 |
| `(+1)` | `(А01+1)` |  |
| `arctg)` | `ARCTAN)` | First arc ln10 |
| `sin —)` | `SIN-А01)` | The minus is added in step 10 |
| `arccos)` | `ARCCOS)` |  |
| `Р—Г)` | `РГ)` |  |
| `: А02` | `/А02` |  |
|  | `)))))))))))))))))` | Brackets the 125 leaves out |
| `⇒ А03` | `=>А03` |  |
| `S` | `ПЕЧАТЬ(А03,)` |  |

Enter the pieces of the formula as one line. At each step the machines answer
as follows.

| Step | Edit | 125 | П7 |
|---|---|---|---|
| 3 | `25₁₀64 ⇒ А02` | АС2, number out of range | Error 26 |
| 5 | Number replaced by 0 | АС4, `arc` before `ln10` | Error 1 when the line is entered |
| 7 | `ln10` replaced by `tg` | АС3, stack overflow | No overflow. The run reaches the next fault, error 28 |
| 9 | One `+(` removed | АС1, arccos of a number above 1 | Error 28 |
| 11 | `—` added after `sin` | АС0, division by zero | Error 25 |
| 14 | 0 replaced by 10 | 26.901 354 282 6 | 26.9013542826 |

## Test program 3, step 15: keyboard input

P. 97, [listing](../examples/iskra125/test-3-input.txt).
The operator first types too many digits and gets АС2.

| Iskra 125 / 1250 | Iskra 1256 | Note |
|---|---|---|
|  | `СЕЛЕКТ(2,4,32)` | Digits switch at 4 |
| `Н ⇒ А03` | `Н=>А03` |  |
| `А03 S` | `ПЕЧАТЬ(А03,)` |  |

## Test program 4: operation times

P. 99. The [language comparison](iskra125.md#side-by-side) has the full program,
the side-by-side table and the result.

## Constants

P. 28, [listing](../examples/iskra125/manual-constants.txt).
Prints 10.3073680752, the printed 1.030 736 807 52₁₀+01.

| Iskra 125 / 1250 | Iskra 1256 | Note |
|---|---|---|
|  | `СЕЛЕКТ(2,12,32)` |  |
| `2,746 А01` | `2.746=>А01` | Stored in the middle of the sum |
| `3,75₁₀—1 А02` | `3.75E-01=>А02` |  |
| `+ … ⇒ А03` | `А01+А02=>А03` |  |
| `А03×ln10+(А01+А02) ⇒ S` | `А03*(10LN)+(А01+А02)=>А04` <br> `ПЕЧАТЬ(А04,)` |  |

## Three inputs

P. 29, [listing](../examples/iskra125/manual-input.txt).
Inputs 1, 2 and 3 print 6.

| Iskra 125 / 1250 | Iskra 1256 | Note |
|---|---|---|
| `Н+Н+Н` | `Н=>А00` <br> `Н=>А01` <br> `Н=>А02` <br> `А00+А01+А02=>А03` <br> `ПЕЧАТЬ(А03,)` | The 125 shows Н00, Н01 and Н02 in turn |

## Arithmetic expressions

P. 30, [listing](../examples/iskra125/manual-expression.txt).
Inputs 1 and 3 print 6.

| Iskra 125 / 1250 | Iskra 1256 | Note |
|---|---|---|
| `Н+Н ⇒ А01` | `Н=>А00` <br> `Н=>А01` <br> `А00+А01=>А01` |  |
| `3,75÷4,48 ⇒ А02` | `3.75/4.48=>А02` |  |
| `А01÷А02 ⇒ А03` | `А01/А02=>А03` |  |
| `А01+(А02×А03)√ ⇒ А17` | `А01+(А02*А03)SQR=>А17` |  |
| `А17 S` | `ПЕЧАТЬ(А17,)` |  |

## Unconditional jump

P. 35, [listing](../examples/iskra125/manual-jump.txt).
Prints 1.

| Iskra 125 / 1250 | Iskra 1256 | Note |
|---|---|---|
| `1 ⇒ А01` | `1=>А01` | Printed 1 + А01. The note beside it says 1 is stored |
| `▷ М01` | `ПЕРЕХ М01` |  |
| `А01+А02 ⇒ А03` | `А01+А02=>А03` | Skipped |
| `А03 S` | `ПЕЧАТЬ(А03,)` | Skipped |
| `М01 А01 S` | `М01` <br> `ПЕЧАТЬ(А01,)` |  |

## Subroutine

P. 35, [listing](../examples/iskra125/manual-call.txt).
Prints 1.

| Iskra 125 / 1250 | Iskra 1256 | Note |
|---|---|---|
| `1+А01 ⇒ А02` | `1+А01=>А02` | А01 is zero after СПр |
| `▷ П12` | `ПЕРЕХ П12` |  |
| `А02×А03 ⇒ А04` | `А02*А03=>А04` |  |
|  | `ПЕЧАТЬ(А04,)` | Added to show the result |
| `П12 А01+А02 ↑ ⇒ А03` | `П12` <br> `А01+А02^2=>А03` |  |

## Conditional jump

P. 35, [listing](../examples/iskra125/manual-condition.txt).
Prints 0, because 103 is greater than 10.

| Iskra 125 / 1250 | Iskra 1256 | Note |
|---|---|---|
| `А01+103>10 ▷ М07` | `А01+103>10ПЕРЕХ М07` |  |
| `И07+5 ⇒ И07` | `И07+5=>И07` | Skipped |
| `М07 А01 S` | `М07` <br> `ПЕЧАТЬ(А01,)` |  |

## Calling subroutines by number

P. 40, [listing](../examples/iskra125/manual-dispatch.txt).
Prints 1, 2 and 3.

| Iskra 125 / 1250 | Iskra 1256 | Note |
|---|---|---|
| `1 А00` | `1=>А00` |  |
| `М00 А00 F13` | `М00` <br> `ПП(А00)` |  |
| `А00+1 ⇒ А00` | `А00+1=>А00` |  |
| `А00<21 ▷ М00` | `А00<4ПЕРЕХ М00` | Three subroutines here instead of twenty |
|  | `П01` <br> `ПЕЧАТЬ(А00,)` <br> `П02` <br> `ПЕЧАТЬ(А00,)` <br> `П03` <br> `ПЕЧАТЬ(А00,)` | Added, the manual does not list them |

## Table of right triangles

P. 43, [listing](../examples/iskra125/manual-triangle.txt).
Prints 1.250, 22.00, 0.505 and 1.348. Table 20 has 1.25, 22, 0.50 and 1.34.

| Iskra 125 / 1250 | Iskra 1256 | Note |
|---|---|---|
|  | `СЕЛЕКТ(2,4,32)` |  |
|  | `1.25=>А01` <br> `22=>А02` | First row of table 20 |
| `А01×А02 Г—Р tg ⇒ А03` | `А01*А02ГРTAN=>А03` |  |
| `(А01 ↑+А03 ↑) √` | `(А01^2+А03^2)SQR=>А04` |  |
| `F01 (1,2 ◇ … F02 (2␣ ◇ …` | `ПЕЧАТЬ(А01,А02,А03,А04,)` | The 125 gives each column its own format |

## Loop with F00

P. 52, [listing](../examples/iskra125/manual-loop.txt).
Prints 2, 4, …, 200.

| Iskra 125 / 1250 | Iskra 1256 | Note |
|---|---|---|
| `100 И00` | `100=>И00` |  |
| `М00 А01+2 ⇒ А01` | `М00` <br> `А01+2=>А01` |  |
|  | `ПЕЧАТЬ(А01,)` | The text says the numbers are printed, the listing has no ◇ |
| `F00` | `И00-1=>И00` <br> `И00>0ПЕРЕХ М00` |  |

## Nested loop

P. 53, [listing](../examples/iskra125/handbook.txt).
Prints 0, 200, …, 1800.

| Iskra 125 / 1250 | Iskra 1256 | Note |
|---|---|---|
|  | `0=>А01` |  |
| `10 И00` | `10=>И00` |  |
| `М00 А01 ◇` | `М00` <br> `ПЕЧАТЬ(А01,)` |  |
| `И00 ⇒ И01` | `И00=>И01` | Save the outer count |
| `▷ П01` | `ПЕРЕХ П01` |  |
| `И01 ⇒ И00` | `И01=>И00` |  |
| `F00` | `И00-1=>И00` <br> `И00>0ПЕРЕХ М00` |  |
| `П01 100 И00` | `П01` <br> `100=>И00` |  |
| `М00 А01+2 ⇒ А01` | `М00` <br> `А01+2=>А01` | This М00 belongs to П01 |
| `F00` | `И00-1=>И00` <br> `И00>0ПЕРЕХ М00` |  |

## Quadratic equation

P. 55, [listing](../examples/iskra125/manual-quadratic.txt).
Prints 3 and 2. The printed (b/2)² − 4ac should be (b/2)² − ac. The stated length of
26 bytes includes the 4, so the error was in the original program.

| Iskra 125 / 1250 | Iskra 1256 | Note |
|---|---|---|
|  | `1=>А02` <br> `5ЗН=>А03` <br> `6=>А04` <br> `ПЕРЕХ П15` <br> `ПЕЧАТЬ(А02,А03,)` | Added: x² − 5x + 6 = 0 |
| `П15` | `П15` |  |
| `((А03÷2) ↑ — 4×А02×А04) √÷А02 ⇒ А04` | `((А03/2)^2-А02*А04)SQR/А02=>А04` | The printed 4 is an error |
| `А03 Зн÷2÷А02 ⇒ А03` | `А03ЗН/2/А02=>А03` |  |
| `А03+А04 ⇒ А02` | `А03+А04=>А02` |  |
| `А03—А04 ⇒ А03` | `А03-А04=>А03` |  |

## Quadratic equation through index registers

P. 55, [listing](../examples/iskra125/manual-quadratic-indexed.txt).
Prints 3 and 2.

| Iskra 125 / 1250 | Iskra 1256 | Note |
|---|---|---|
|  | `СЕЛЕКТ(2,8,80)` <br> `1=>А16` | Added: x² − 5x + 6 = 0 |
| `16 И01` | `16=>И01` |  |
| `33 И02` | `33=>И02` |  |
| `74 И03` | `74=>И03` |  |
|  | `5ЗН=>АИ02` <br> `6=>АИ03` | Coefficients in А33 and А74 |
| `▷ П15` | `ПЕРЕХ П15` |  |
|  | `ПЕЧАТЬ(АИ01,АИ02,)` |  |
| `П15` | `П15` |  |
| `((АИ02÷2) ↑ — 4×АИ01×АИ03) √÷АИ01 ⇒ АИ03` | `((АИ02/2)^2-АИ01*АИ03)SQR/АИ01=>АИ03` | The same extra 4 |
| `АИ02 Зн÷2÷АИ01 ⇒ АИ02` | `АИ02ЗН/2/АИ01=>АИ02` |  |
| `АИ02÷АИ03 ⇒ АИ01` | `АИ02+АИ03=>АИ01` | Printed ÷, the direct version has + |
| `АИ02—АИ03 ⇒ АИ02` | `АИ02-АИ03=>АИ02` |  |

## Recursive factorial

P. 56, [listing](../examples/iskra125/manual-factorial.txt).
Input 5 prints 120 five times. On the 125 the program would stop at S five times.

| Iskra 125 / 1250 | Iskra 1256 | Note |
|---|---|---|
| `Н И00 ⇒ А00` | `Н=>А00` <br> `А00=>И00` |  |
| `▷ П10` | `ПЕРЕХ П10` |  |
| `П10 И00=1 ▷ М01` | `П10` <br> `И00=1ПЕРЕХ М01` |  |
| `И00—1 ⇒ И00` | `И00-1=>И00` |  |
| `И00×А00 ⇒ А00` | `И00*А00=>А00` |  |
| `▷ П10` | `ПЕРЕХ П10` | П10 calls itself |
| `М01 А00 S` | `М01` <br> `ПЕЧАТЬ(А00,)` | Runs once for each return |

## Timing an operation

P. 57, [listing](../examples/iskra125/manual-timing.txt).
Prints 1000. Time the run with and without the middle statement and divide
the difference by 1000.

| Iskra 125 / 1250 | Iskra 1256 | Note |
|---|---|---|
| `М00` | `М00` |  |
| `оператор` | `А01SQR=>А03` | Any statement to be timed |
| `А01+1 ⇒ А01<1000 ▷ М00` | `А01+1=>А01` <br> `А01<1000ПЕРЕХ М00` |  |
| `S` | `ПЕЧАТЬ(А01,)` |  |

## Not translated

* Test program 5 (pp. 100–102) checks magnetic card recording. It reuses
  test program 1 and a run of АИ10 signs.
* The cassette programs (pp. 61–62) address tape zones by number. П7 looks for
  records by name. Writing numbers to tape still [reaches a missing part
  of the ROM](media.md), so a translation could not be checked.
* The single print statements in tables 18, 19 and 21 describe the 125's
  printer and are not programs.
