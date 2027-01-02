# Iskra software survey

Which published П7 programs run on the emulator, where a listing needed
correction, and what still requires hardware. After `make sources`:

```sh
make play PROGRAM=library-03
make compatibility CASE=factory-keyboard
make compatibility-report
make compatibility FETCH=1
```

Open `build/compatibility/report.md` for the outcomes. CASE selects one
session and exits nonzero on a failure, П7 gap or transcription error.
The full survey reports all outcomes and exits normally. FETCH=1 adds the
community listing.

Play includes the worked inputs. For other values, copy the session text,
change the replies after СЧЕТ and feed the file to `python3 tools/console.py`.
For example, the last six lines of [library-03](../software/library-03.txt)
supply the two vectors. The printed product is (−14, 0, 7). The regression
also checks (1, 0, 0) × (0, 1, 0).

See also the [laboratory reconstructions](laboratory.md) based on printed measurements.

## Results and sources

For accounts of installations without surviving listings, see the
[literature guide](literature.md).

A pass covers one particular keyboard session. The handwritten
[transcriptions](../software) use the instructions, input values and
labels in the scans, with the qualifications below. **Restored software**
in DAC includes its source and correction notes. Three restores need
local cached sources to rebuild. No PDF, compiled program or memory
snapshot is bundled.

### [Д14 software library](https://retro-computer.ru/Lists/DocumentList/Attachments/8/ISKRA-1256%281982%29_Software_Library.pdf)

All 17 examples in §§2.1–2.17 match the worked results. Case numbers follow
section order. The regression suite also tests alternate inputs for each example. The [checks](../tools/compatibility.py) compare the ordered
decimal fields at display precision, headings where present and final prompt.
Shared Cyrillic and Latin glyphs follow the device character table. For §2.2
a faint multiplication sign was read using the formula. The angle label
in §2.4 uses the zero glyph. Punctuation in faint headings is uncertain.

* §2.9 runs continuously. The session stops it after ten generator values.
* §§2.10–2.12 wait for another argument at `?`.
* §2.11 on printed p. 18 enters the degree into А00 and later compares
  against И00. The printed example (5, 1) gives 1. Changing only the
  argument to 0.5 still gives 1. As a separate experiment, changing the
  first destination to И00 gave 0.0898437, consistent with P₅(0.5) =
  0.08984375. The checked-in listing keeps А00.

### [Д15 factory diagnostics](https://retro-computer.ru/Lists/DocumentList/Attachments/9/ISKRA-1256%281982%29_Software_Tests.pdf)

| Case | Outcome | Evidence and limits |
|---|---|---|
| 01 | Pass | Success message and strings of 1, 10, 40, 80, 160 and 254 stars. Exercises loops, calls and memory. |
| 02 | Pass | Five precisions of 20/3 and success message. Read ambiguous 6/E glyphs as `123.456+1.23456E+04` using the comparison later in the listing. |
| 03 | Partial | Counts 1 through 20, completion message and two bells. Instruction timing is uncalibrated. |
| 04 | Pass | Insert and list, verify 2829 free bytes, observe the intentional failure, interrupt, delete and edit through contacts, rerun successfully. |
| 06 | Partial | Both column widths, H fills, codes 32–127, bell, grid rows and all six cursor waits checked. Exact lengths of faint control runs, physical cursor position and sound remain uncertain. |
| 07 | Pass | Firmware reports 4 КБАЙТ and successful RAM test. |
| КЛАВ | Pass | Line 7 compiles. The firmware echoes all 214 codes (00–6A and 80–EA) in order and prints ТЕСТ КЛАВ ПРОШЕЛ. A separate wrong contact must stop on line 12. |

Tests 5 and 8 require test media (scans 8 and 10). The index groups
remaining hardware requirements by printer, plotter, analog conversion,
timer, tape, БСОИ interface and integrated endurance tests. A group
represents a dependency and can cover several listings.

### [Programming appendix 681](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=681)

Five sessions cover figure 5, selected numerical examples from figures
10–20 and degree conversions, error handling, figure 28 and figures 31–32.
The recovery session checks errors 1, 25, 28 and 28 followed by a valid
multiplication. Further sessions cover the following material.

* Figures 33–41 exercise editing with added runs before and after deletion.
  Figures 48–50 trace execution and reach error 28 at exponent 210.
  Figures 53–54 branch before overflow. Figures 56 and 58 cover point
  classification and nested loops.
* §5.8 includes added array readback. The string, computed branch and
  nested call sessions assemble fragments from §5.2 and pp. 64–66 with
  setup and output checks.
* Two probes based on p. 97 feed raw keyboard contacts and test a missing
  delimiter. Table 16 motivates deliberate errors 32, 31, 7, 8, 13, 9,
  16 and 33 followed by recovery.

* The p. 86 sine plot checks all seven star positions. Figure 59 and the
  two tabulation examples check field widths and column alignment.
* §§5.11.2–4 exercise F00 search, F03 numeric serialization and F02
  decoding. The 15-field and 30-field sessions use the printed array
  shapes with added values and readback. The latter clears numeric
  storage before reading the strings. Other probes check fixed-point
  and scientific fields and decode ABCD as four bytes or two words.
* §§5.13.1, 5.13.12, 5.13.14–15 and 5.13.22 cover buffered substring
  movement, integer truncation, a zero step interrupted by ОСТАН,
  powers at the overflow boundary, shifting FA and four-digit rounding.
  The p. 147 F01 example recovers from X and accepts 12.
* An additional probe, `manual-binary-output`, enters the p. 90
  F03 example with 20 values and a four-character readback. Format 50
  stops at the guard at 22FF. Only passing sessions ship in the museum.

The survey samples the manual. Other examples and the
full error table remain to be checked. External I/O in §8 is catalogued.

### Two-channel acquisition, 1988

[А. В. Германенко and Г. М. Миньков, Микропроцессорные средства и системы,
№ 1, pp. 62–63, figure 2](https://www.netvalley.com/library/book2004_w051411/mpss_pdf/1988/mpss-1988-01.pdf#page=37).
In [the session](../software/adc.txt), statement 1 allocates ten 256-byte
strings. Statements 12–21 reproduce the printed subroutine, normalizing
П1 to П01. The other statements are our caller and sample viewer.
The ROM skips the subroutine without a call. Without device 32, the first
F07 reports error 43. The disconnected mooring printer produces the same
code. Earlier builds returned 44 because they set W1 even on timeout.
See [the reply signal check](circuit-boot.md) for the distinction.

[Appendix 681](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=681)
§12.4, table 25 identifies selectors 32 and 33 as channels 1 and 2
on the ±5 V range. [3.048.115 ТО](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=531),
scans 4–5, tables 1–2, specifies 32 channels. Command 11 selects channel
number minus one in bits 0–4 and the range in bit 5. The ranges are
±0.5 V and ±5 V with 1 and 10 mV per step respectively. Table 1 gives
a 100 µs maximum after a channel change and 50 µs on the same channel
for the lower range, and 50 µs for the higher range.

Command 12 returns polarity in bit 7 and magnitude bit 8 in bit 0.
Command 14 returns the low eight magnitude bits. Thus a magnitude of
300 with the polarity bit set gives bytes `81 2C` in hex. Table 2 lists
paired reads, low-byte reads alone, and a first read followed by reset.
The [timed converter](supplement.md) holds a sample until command 14 or reset.
The older two-channel source advances one byte per read and accepts
only selectors 32 and 33. Use the timed model for reconstructed АНАЛОГ.

Run `make play PROGRAM=adc` for two opposite synthetic ramps, or set
`ISKRA_ADC=/path/to/capture.bin` for two consecutive 512-byte blocks in
channel order. The viewer uses F02 format 50 to show selected high-byte-first
positive test words as integers. It makes no claim about signed conversion
or calibration. The native regression sends all four strings to device 12
and checks every byte against a second pattern.

The omitted first parameter in ВВОД М matters. Emitting an explicit zero
selected the count-limited path at 37BA. The firmware read 512 bytes and
then filled the second string with spaces at 38D8. Omitting the count byte
and its flag selects 37E0 and preserves both strings. This is a functional
П7 reconstruction. Original ROM bytes for the compiler gap remain unknown.

### Chemical engineering, 1987

[Steam-heated boiler and drying gases](trainer.md#engineering-examples-from-1987)
are FORTRAN IV adaptations on the П10/П9 trainer. Both run in 4 KiB.
The dryer reproduces the printed furnace temperature and air volumes.
The gas ratios and humidity are unresolved.

### Chemistry handbook, 1988

The [1988 handbook](https://www.centrmag.ru/catalog/product/fiziko-himicheskie-metody-analiza-prakticheskoe-rukovodstvo/)
contains two Искра FORTRAN programs on printed pp. 368–371.
[Both calibration examples](trainer.md) run with abbreviated reports
on the П10/П9 programming trainer in 4 KiB. They use a separate ROM
and keyboard configuration and are excluded from the П7 session count.

### [Жизнь, 1989](https://hobot.pdp-11.net/BIBLIOTEKA/VTP/1989.rar)

Е. Шушарина, Вычислительная техника № 12, printed pp. 40–41
(1989/1989-12.djvu, scans 41–42). [Life](../software/life.txt) keeps
all 92 statements including both branches to М03. We normalized STR and
assignment glyphs, particularly the decrement at line 50. The 4 KiB
configuration reports error 20. Both `make play PROGRAM=life` and the
browser demo select 8 KiB. The program updates rows 1–14 and columns
2–61. Each 1 reply introduces a column and row. The final 2 starts
continuous evolution. The demo sends ОСТАН after 1800 display bytes
during the second redraw, when the three horizontal stars have turned
vertical. The stop count depends on the display layout.

### [Ship crane drive, 1985](https://www.netvalley.com/library/book2004_w051411/mpss_pdf/1985/mpss-1985-04.pdf#page=43)

С. А. Михайлов, «Система управления электроприводами судовых грузовых
комплексов», Микропроцессорные средства и системы № 4 (1985), printed
pp. 83–85. Figure 2 on p. 84 is a [56-statement fragment](../software/crane.txt)
for a reversible three-speed motor. It reads a hand controller through
device 32 and writes thyristor switches to device 36. We read the faint
label on line 46 as М08, which line 28 defines and nothing else uses.

The unchanged listing is accepted and stops at line 2 with error 43,
because no ADC is attached. `СЧЕТ 3` skips the read, so the
[regression](../tests/test_media.py) can supply the inputs and run the logic
to line 54. The article does not print the setup of И00–И05, which select
the output cells. The fragment runs straight through every speed without
returning. Later blocks overwrite earlier outputs, and first speed
forward ends with every output at zero. The rest of the program must have
handled this. The loop limits on lines 17 and 25 read 3, while the comments
give delays of 1.3 s.

Line 56, `ВЫВОДМ(,,,САИ00,7)`, is a published use of the statement whose
dispatch passes through the [missing bytes at $20E8](literature-deep.md#п7-output-at-20e8).
The emulator stops there.

### [Vocabulary drill, 1990](https://hobot.pdp-11.net/BIBLIOTEKA/VTP/1990.rar)

С. В. Фадеев, «Программа по изучению лексики», Вычислительная техника № 6,
printed pp. 26–28 (1990-6.djvu, scans 27–29). The program was written at
the Leningrad Polytechnic Institute to teach twenty English computing terms.
[The transcription](../software/vocabulary.txt) keeps all 171 statements.
Only typeset spaces around `*` and `#` are removed. The spaces would
otherwise become part of each answer. Use 8 KiB. With 4 KiB line 1 reports
error 20.

Mode 1 shows each pair. Modes 2–4 ask for translations into Russian,
into English or either at random, then print the missed words and a grade.
The [regression](../tests/test_media.py) predicts every question from the
printed generator at lines 158–160 and 169–171. It reaches all four
grades, with the limits at two, eight and nine mistakes that the article
describes. The generator starts from zero after СЧЕТ, so the first test
always asks the words in the same order.

The strings contain a literal #. On the keyboard that is contact $93, next
to ! and ". The line-number key $53 leaves nothing inside a string.

### [Излучатель, undated printout](../captures/izluchatel/README.md)

An engineering program for a piezoelectric sound emitter, transcribed from
photographs. Its author is unknown. The paper includes a test run. The
emulator [reproduces its table and free memory](../captures/izluchatel/README.md#check-against-the-paper).

### [Mine surveying, 1986](https://rags.ru/documents/prod/akt_forma/1/metod_27209.html)

Appendix 7 describes [Искра-1Ш](../software/survey1.txt) as taking
measured lengths for both surveys. [Искра-2Ш](../software/survey2.txt)
accepts a horizontal projection for the first survey. The listings under
tables 20 and 21 appear exchanged by this criterion. We followed the
prose, normalized headings and reconstructed a common ending from the
overlapping lines around 189–201 and the fragment ending at 188. The
last printer row reads the length in А38 because the previous indirect
slot has already been cleared.

Table 22 supplies five sets of elevations and projected lengths. We
reconstructed measured distances as the hypotenuse of each projection
and elevation difference, with zero temperature and calibration corrections.
This checks replay under those assumptions. All five settlements and
horizontal movements match the sample. Some projected lengths differ by
0.001 and deformation by 0.01. The raw measurements remain unknown.
Run `make compatibility CASE=survey1` or `survey2` and inspect
`build/compatibility/<case>/device12.txt`. DAC opens the printer on replay.

### [Analytical chemistry workbook, 1993](https://djvu.online/file/01OsfwuyKHvhp)

Appendix I of Клещев et al., *Задачник по аналитической химии* contains
six listings for this machine. The four titration readings are experimental
reconstructions of §§1.1–1.3. We shortened prompts, restored multiplication
signs and labels and kept LN / 2.3. Each 4 KiB
demo compares all 18 CRT points against a separate evaluation of the
chosen formulas. This tests program behavior only. The readings are
unsuitable for laboratory use.

A [clean scan](http://www.leningrad.su/jj/2012/iskra1256books.rar) of the
same book shows that most odd operators are misprints in the book rather
than OCR noise. The listings also correct each other. Line 105 has plus
signs in the acid program and multiplication in the base program, and
the plot index `И00+2` of the acid program is `И00*2` in the base one. The
complexometric listing on pp. 208–210 prints plus for multiply everywhere,
«2.33H» for 2.3ЗН and no LN on line 62. Our formulas there remain inferences.

* [Acid by base](../software/workbook-acid.txt), p. 189, and
  [base by acid](../software/workbook-base.txt), p. 196. Both use
  25 mL and 0.01 M solutions. The book prints the mirrored pH formulas and
  indicator comparisons for the base and the fixed post-equivalence
  denominator. Lines 33 and 34 trap errors 43 and 44 for an absent and a
  switched-off printer. We rewrote П30 to reprint the left column beside
  the right on the CRT.
  For a weak electrolyte, change reply four to 2 and insert the
  dissociation constant before the output choice.
* [Redox](../software/workbook-redox.txt), p. 202. Lines 20 and 35 use
  powers of hydrogen concentration, as printed. Line 77 uses 2.3 where the
  book prints 3.3. Line 107 combines the two hydrogen flags И08 and И09
  where the book prints И03 and И09. The iron and
  permanganate demo supplies illustrative potentials 0.77 and 1.51 V.
* [Complexometric](../software/workbook-complex.txt), p. 207. We inferred
  the dilution and half-log expressions at 56 and 62, used А04 for pH
  in the heading, widened the pM fields and doubled the plot index at
  130. Line 72 retains an apparent excess volume term inside the logarithm.
  Its units are questionable. The FeCl₃ example uses illustrative logarithms
  25.1 and 10. The original plot range clips pM above 15.

The final demo reply 1 selects CRT output. For paper change it to 2,
then enter 1 to confirm and 1 for the graph. Use DAC or set
`ISKRA_PRINTER=build/curve.prn` for the native console.

Two **corrected readings** from pp. 211–215 ran through the native
terminal and DAC's program library. The [importer](../tools/workbook.py)
records each assumed repair, including the statistics formula, display
variable for the absolute interval, calibration subroutine call and
least-squares expressions. Neither session establishes that the original
printed program works unchanged.

* §1.4 has 87 statements. It rejects 13.10 from the five observations,
  prints mean 12.570, deviation 0.0355, interval 0.056 and relative
  error 0.45%. The independent sample deviation is about 0.03559026.
* §1.5 has 65 statements. For the six printed pairs, the four sums
  are 3.7, 1.888, 3.29 and 1.683. The fitted intercept and slope are
  approximately −0.0025752 and 0.5144463. PRINT shows −0.0025 and
  0.5144. Page 216 prints −0,0008 and 0,508, then writes the line as
  y = 0,0008 + 0,508x. The printed data do not give those coefficients,
  so the disagreement is within the book.

For a replay, save just the numbered OCR lines for each example, from
statement 1 to 87 or 65 inclusive, as UTF-8. Preserve line breaks and
continuations. The importer checks numbering and the final session hash.
This repository keeps the book and corrected sessions in the local cache.
DAC distributes the reviewed keystrokes in its museum manifest.

```sh
python3 tools/workbook.py error build/error.txt
python3 tools/workbook.py fit build/fit.txt
make compatibility CASE=workbook-error
make compatibility CASE=workbook-fit
make play PROGRAM=workbook-fit
```

The same `build/compatibility/workbook-*.txt` files can be pasted into
the museum under **Paste or edit a program** with numbered mode off.

### Community sources

[99 Bottles](https://bolknote.ru/all/99-butylok-vhodnoy-yazyk-pevm-iskra-1256)
fails. The first diagnostic is ОШИБКА 32 on line 19, `""=>СА01`. Execution
then reaches the instruction budget. The listing uses a zero step and
subtracts 99 from the index. The author explicitly describes the listing as untested.
Appendix 681 §5.13.12 confirms that even 0.3 is a zero step for an index
counter. Table 16 assigns error 32 to an empty string. These observations
explain the failure without a special case in the interpreter. The fetcher strips web
numbering and supplies the statement key and СЧЕТ.
FETCH=1 also builds a separate `bottles-adapted` session in the cache.
It uses a step of one, computes 99 minus the index and adjusts the singular
and plural suffixes. The check verifies the countdown through zero.
Only the adapted version passes.

### [Остров сокровищ](https://ru.djvu.online/file/OqY0VCUnFdx93)

Пётр Гангнус, *Вычислительная техника* № 3 (1988), pp. 86–92,
DjVu pages 87–93. The [222 statements](../software/treasure-island.txt)
use the supplied scan. Line 14 assigns 0.3, line 33 closes HEX and
subroutine numbers use two digits. Lines 5 and 6 contain one prefix
and 63 horizontal or 15 vertical steps. The listing moves left on 4
and right on 6, reversing the prose. The CRT interprets 01 as home
and represents 19 hex with ♦. The exact glyph is unverified.

Seed 123 shows 19 visible mines after 20 placements. The browser advances
on each contact at the F08 poll. Optional automatic movement sends 0,
which the program ignores for direction. This is a pacing choice.
The [regression](../tests/test_media.py) reaches the treasure and the next
round with 40 placements. It also cold-loads a ROM-written cassette.

### Photographed games

[Source map, input sequences and reconstruction limits](games.md).
The 4 KiB checks cover a hand of Очко, a two-player serve and a
modern completion of Тараканьи бега. Питон и мыши needs 8 KiB and a
reconstructed ending. The games run as keyboard listings under П7. A
[2014 film](games.md#games-on-a-2014-film) shows four more on cassette.

### Other leads

The [mooring probe](../examples/mooring/README.md) runs separately because
it requires expanded RAM. [Cassette research](media.md) tracks the missing audio and the logical drive. А. В. Покрепо’s
[«Лотерея»](https://djvu.online/file/OsQK5HFyNNoJh), *Микропроцессорные
средства и системы* № 3 (1989), pp. 41–42, describes assessment software.
The [grade replay](ino.md#lottery) uses the printed formula. No executable listing or recording has been verified.

The [Tashkent teaching books](literature.md#programming-books-to-locate)
and the titles below are bibliographic leads. We have not verified
their contents against full copies.

* Артюхов, *Программирование на входном языке процессора ЭВМ
  «Искра-1256»*, Омск, ОмИИТ, 1988, 27 pp. The
  [НЭБ record](https://rusneb.ru/catalog/010003_000061_e67ead7cc88219e5b3fb39633303bc7f/)
  suggests a digital copy, which the site did not serve to us.
* Ещин, Тынкевич, Денискин and Левин, *Работа на персональных ЭВМ
  Искра-1256: практика общения*, Кемерово, КузПИ, 1987, 152 pp.
* Исаков, Кортов, Черлов and Будеев, *Программирование на микроЭВМ
  «Искра-1256»*, Свердловск, УПИ, 1988, 83 pp.
* [*Программирование инженерных задач на ЭВМ «Искра 1256» (Тренажер)*](https://books.google.com/books?id=vec30gEACAAJ),
  Костромской технологический институт, 1987, 82 pp. The catalogue
  credits Ю. П. Приваленков, О. Ю. Толстов and Г. Л. Шаблова.
* *Программирование на Фортране микроЭВМ Искра-1256* is another
  lead for the [trainer](trainer.md).

С. А. Михайлов also describes a
[drawing-office package](https://www.netvalley.com/library/book2004_w051411/mpss_pdf/1988/mpss-1988-04.pdf#page=38)
in Микропроцессорные средства и системы № 4 (1988), written in the input
language in Odessa. It draws sheet frames, title blocks and specifications
on a Н-306 or Н-307 plotter. Its flowchart and routine list support a [drawing exercise](ino.md#drawing-office).

We searched OCR of two magazines for the machine's name and its statements.
Вычислительная техника и её применение for 1988–1991 and
Микропроцессорные средства и системы for 1985–1990 hold no further
listing. Issues missing from the
[main archive](https://www.netvalley.com/library/book2004_w051411/) of the
second magazine are at [oldpc.su](http://oldpc.su/lib/magaz/mpsis/). Neither
archive lists more than four issues for 1985. The scans are photographed and
their small print can hide a listing.

С. Л. Гольдштейн and А. Б. Корчагин describe a Sverdlovsk test stand, ДВ-1,
in [Микропроцессорные средства и системы № 2 (1990)](http://oldpc.su/lib/magaz/mpsis/1990-12.djvu),
p. 92. An Искра-1256 with 015-11, 015-10 and four 015-55 interface blocks
diagnoses electrochemical cells. An unspecified interface joins it to an
Электроника-60, as in the [Rostov complex](literature.md#rostov). The note
prints no program. Follow the [signal paths](ino.md#дв-1) from its diagram.

Павел Ляховский [recalls](http://klip-game.chat.ru/ru/about.htm) writing
games for the machine at an institute in Kherson, among them удав,
виселица and реверси. No copy is known.

## How to inspect a run

Each case starts the [functional model](functional.md) cold. The runner
presses keys at firmware waits. `@` introduces hex contacts without an
implicit ПУСК. A suffix such as `СЧЕТ ~35` schedules ОСТАН at the first
armed opportunity after 35 display bytes from the final contact. This
reproduces operator intervention independently of host speed.

Under `build/compatibility/<case>/`, inspect `display.bin` for the raw
device 5 stream, `console.txt` for readable output and `screens.json`
for screen snapshots at keyboard waits. Each snapshot records the output
offset, rows, dimensions, zero-based cursor and cumulative bells. The C
screen uses 64×16 and 32×8 modes, with x equal to the width while wrapping
is pending. The console transcript retains control codes and key echo.
Failed runs are repeated with a 128-instruction trace in `tail.csv`.

## П7 coverage

`make p7-coverage` writes `build/compatibility/coverage.md` with the
experimental bytes that the survey reads, including operands. Reading a
byte does not establish its correctness. Inspect the per-case maps and
provisional returns when a new program changes coverage.
The failure report includes register state, the last input and recent
contacts. An earlier diagnostic can identify a different line than the
one that exhausted the budget.
