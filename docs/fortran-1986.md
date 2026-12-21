# FORTRAN on the Искра-1256, Dushanbe 1986

М. И. Ильясов and Э. Г. Самандаров, [Краткий конспект по ФОРТРАНУ для
программирования на ЭВМ «Искра-1256»](https://retro-computer.ru/Lists/PrintedMediaList/DispForm.aspx?ID=60).
Tajik State University, Dushanbe, 1986, 44 printed pages. The introduction
on p. 3 distinguishes this machine's dialect from general FORTRAN.
The bibliography on p. 43, item 4, points to an earlier primary source,
*Инструкция по программированию КВ «Искра-1256»*, Kursk, 1984, 54 pages.
That reference has not been used as evidence here.

## Reproduce the comparison

After `make sources`, run these from the repository root.

```sh
make trainer-manual-test
python3 -m tools.trainer examples/trainer/f86-root.txt
make trainer-manual-diff CIRCUIT_JOBS=4
make keyboard-rtl
```

The first command runs the original П10 + П9 image with 4 KiB RAM and the
keyboard contact checks. `make trainer-manual-report` runs the same checks
and refreshes the matrix in `build/trainer-coverage/manual.md`
and its JSON companion. The circuit command produces separate
`manual-circuit.md` and `manual-circuit.json` reports in the same directory.
Each JSON row identifies the printed page, scan link, contacts and observed
output. Circuit replay compares the functional and edge models, including
waits, display, memory and peripheral traffic. Shared ROM behaviour can
differ from a textbook even when the models agree.

For the optional scan use `python3 tools/archive.py fortran` or `make manual`.
The [pinned edition](../tools/archive.py) goes to `build/fortran-1986.pdf`.
Printed pages 2–43 occur in pairs on PDF pages 3–23. The contents are on
printed p. 44. Read listings from the images. OCR confuses I with 1,
the decimal point with a comma, and the end marker with several symbols.
The automated checks need neither the scan nor OCR.

## What to compare first

* **Formatting, pp. 20–22.** The first three examples of §13 check spaces,
  decimal rounding, overflow, the exponent field and the repeated underline.
  In example 4 the book prints `789.602` for `789.6016`. RUN prints
  `789.601` and D-RUN prints `789.602`. The example does not name a mode.
  Compare `write-4` with `write-4-double` before changing any rounding code.
* **Array rank, p. 10.** §7.3 gives seven indices as the limit. The `rank-8`
  trial declares eight extents of two. It stores 1 at the origin, 2 at the
  next first index and 3 at the next last index. All three values survive.
  This tests three locations only. It does not establish a general maximum.
* **SHIFT/LOCK, p. 34.** §18.11 describes a toggle. Two presses of S110
  leave the model shifted until S109 is pressed and released. Compare
  [the keyboard reference](../firmware/keyboard.md#what-the-switch-numbers-mean)
  and [007-30 §6.2.10, pp. 9–11](https://retro-computer.ru/Lists/DocumentList/Attachments/5/ISKRA-1256%281982%29_Keyboard-007-30.pdf#page=5).
  The diagram describes execution 1. The trainer uses execution 3.
  `make keyprobe` tests the latch across S1–S107. `make keyboard-rtl` compares
  repeated LOCK and SHIFT release on S100. Question 171 remains open.
* **Recursion, p. 25.** §15.4 explicitly prohibits a function calling
  itself. `self-call` reports 2251 at the opening parenthesis. This answers
  the FORTRAN function case only. See [the other recursion trials](../firmware/trainer-recursion.md).

## Reading the evidence

[The experiments](../tools/trainer_manual.py) distinguish printed answers
from calculations with supplied data and observed ROM transcripts. A pass
means the stated check succeeded. Only the circuit report also tests both
CPU models. The display decoder uses Latin letters for identical Cyrillic
glyphs and `$` for the currency sign. Spaces, CR/LF and printer routing
are significant. A second DISPLAY advances a full screen where necessary.

| Sections | Printed pages | Reproduction |
|---|---|---|
| 1–3 · Алфавит, константы, переменные | 4–6 | Mixed alphabets, decimal and exponent forms, six and twelve digits, implicit I–N types, explicit declarations, 15 and 16 character names |
| 4–6 · Операции, логические выражения, функции | 6–10 | The four expressions on p. 7, left-associative powers, both outcomes of the conjunction, NOT/OR and the function table. SQRT also appears on p. 12. |
| 7–8 · Массивы, присваивание | 10–12 | Three declaration examples, repeated initializers, rank and truncation. Chain the three formulas on p. 12, then update Z in place. |
| 9–10 · Управление, цикл | 12–15 | Complete the jump fragments with identifiable destinations. Try all arithmetic IF branches, the 95-term sum, a stride of two and the product through 18. |
| 11 · Ввод | 16–17 | `read-1` through `read-6` supply consecutive numbers. The two 5×7 traversals return different off-diagonal elements. |
| 12 · FORMAT | 17–20 | Three supplied layouts with values chosen to expose positioning, blank lines, text, fixed and exponent fields |
| 13 · Вывод | 20–23 | Seven examples, including both forms of example 5, all 50 paired rows of example 6 and the nested traversal of example 7. Check channel 6 separately from screen channel 7. |
| 14–15 · Оператор-функция, подпрограмма-функция | 23–27 | Three statement functions, SAM, ALFA called with BETTA and GAMMA, and the forbidden self-call |
| 16–17 · Подпрограмма, COMMON | 27–30 | RES returns two values. TOM uses differently named variables in the same two storage slots. |
| 18 · Пульт управления | 30–34 | See the operator checks below. |
| 19–23 · Примеры | 35–42 | Run the five catalog programs below. |

Fragments omit declarations, data or output in the book. Drivers supply
these, usually reserving label 99 for FORMAT. The jump tests substitute
distinct branch markers for unrelated arithmetic. The intrinsic tests
compare with host math at six significant digits, allowing relative error
6 × 10⁻⁶ or absolute error 10⁻⁶. The p. 14 sum gives 1.634500 in RUN
and 1.634463 in D-RUN. Its independent reference is the sum of 1/k²
for k from 1 to 95. Exact layout tests do not use a numeric tolerance.

## Operator checks

| §18 | What the replay checks |
|---|---|
| 1 | TRAN translates while typing. EDIT stores the text for subsequent TRAN and DISPLAY. |
| 2 | One unit ends with `$$`. For multiple units place one `$` after the main END and one after the final END. See ROOT for an intermediate END. |
| 3 | STOP skips a later WRITE. A nonempty main program falling through END also reports 0017. An empty main is rejected. |
| 4 | DISPLAY versus D-RUN then DISPLAY on one third |
| 5 | LIST, TRAN and DISPLAY copy the listing and results to paper. LIST with RUN prints results. SUPPRES restores screen-only output. |
| 6–7 | EDIT, LINE, CHAR, DELETE, RECALL and ERASE. Check the echoed characters, cursor controls and messages. |
| 8 | TRACE shows labels, DEBUG shows assignments, EXEC cancels tracing. A second contact scheduled after 6,000 instructions produces 0015 PAUSE. This is a repeatable schedule. Physical timing remains unverified. |
| 9 | After idle RESET, two RUN contacts and DISPLAY recover the program. The first contact is consumed on warm entry. The book gives no retention guarantee during execution. |
| 10 | CR/LF terminates numeric input. Compare with the space-delimited READ samples. |
| 11 | Shifted INTEGER on the trainer. The latch requires separate physical contact tests. |
| 12 | RECORD and a cold TAPE load both report 0022 END OF FILE. A fresh CPU receives the block, checks it and prints 12 after DISPLAY. See [cassette evidence](../firmware/trainer-block.md). |
| 13 | COMMENT accepts ordinary text. The PROGRAM key inside a comment gives 3200. |
| 14 | During numeric input, X after 4 gives 0111 before the documented 0012 ERASE. Entering 2 then produces 2.0. |

## Run the listings

Each link opens the keyboard source. Its adjacent `.in` file supplies our
sample inputs. The browser catalog offers the same contacts. For §§19–20
the terminal starts in translation mode, so the printed TRAN is implicit.
Comments use uppercase Cyrillic. Joined lines and compact operator spacing
follow the trainer keyboard. For §§21–23 the book supplies subroutines.
We added a main program, output formats and the indicated functions.

| Page | Example | Independent check |
|---|---|---|
| 35 | [Function table](../examples/trainer/f86-table.txt) | x² + 2.6 ln x for x = 1, 2, 3. Check all rows and rules. |
| 36 | [Series](../examples/trainer/f86-sum.txt) | Sum (k² + 3)/(k + ln(k + 1.9)) for k = 1 through 3. Expect 6.6349. |
| 37 | [MAX](../examples/trainer/f86-max.txt) | The first of two equal maxima wins. Also try an all-negative array. |
| 38–39 | [ROOT](../examples/trainer/f86-root.txt) | Supply F(x) = x² − 2 on [1, 2]. Check against √2 within 0.001, the residual, and INF = 0 with a one-step limit. |
| 40–42 | [SIMP](../examples/trainer/f86-simp.txt) | Supply F(x) = x². Integrals from 0 to 1 and 0 to 3 exercise absolute and relative convergence. A four-subdivision cap gives INF = 0. |
