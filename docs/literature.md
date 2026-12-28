# Contemporary accounts of the Искра-1256

Published accounts of the machine and what a replay on the existing
ROMs can test. Other sources are in the [engineering](engineering.md)
and [applied](applied.md) studies, with file locations in
[additional sources](literature-extra.md).

[Try the applications](https://ddanila.github.io/dac/iskra-1256.html#literature)
or start with `make sources literature-test`. The examples use keyboard
contacts, the existing ROM images and 4 KiB RAM. Reconstructed examples
are modern implementations. The two Dushanbe programs have separate
[printed sources and adaptations](fortran-1986.md).

- `make literature-fetch literature-verify` downloads and checks the
  [pinned editions](literature.json).
- `make nord4-test rostov-test` runs the native checks without PDFs.
  `make literature-diff` repeats them on the edge model.
- `make cassette-fetch cassette-analyze basic-identify` rebuilds the
  Side 2 evidence from [audio](../captures/cassettes/recovered/).
- `make literature-report` combines comparisons and source claims in
  `build/literature/report.md`. The [deeper studies](literature-deep.md)
  have their own target.
- `make literature-export` prepares `build/browser/literature.json` for
  DAC's `src/iskra-literature.json`. Run it after
  [firmware-export](firmware-audit.md#publish-to-dac) on the same
  committed revision.

The reports label each claim. **Documented** describes a publication.
**Observed** means a specified experiment produced the result.
**Reconstructed** marks supplied software, data or interpretation.
A **contradicted** reading fails a stated test.
**Unresolved** identifies the missing evidence. Matching CPU implementations
can share an incorrect assumption about a peripheral or run the same faulty ROM.

## Side 2

[Sverdlov, Микропроцессорные средства и системы, 1988 № 2, printed p. 21](https://www.netvalley.com/library/book2004_w051411/mpss_pdf/1988/mpss-1988-02.pdf#page=12)
distinguishes the native ROM interpreter, the ALGOL 60 and FORTRAN trainers
on executions 8 and 9, and his Vologda team's cassette BASIC. The latter
occupied about 14 KB and accepted the Д3-28 interpreter's input language.
That footprint exceeds the 4 KiB base RAM. Keyword keys, syntax checks at
line entry, cursor placement on an error, line recall and Russian runtime
messages describe that software. The [007-30 keyboard variants](museum.md)
do not establish its key assignments. The [trainer](trainer.md) runs both
languages. Its keyboard execution number identifies a keyboard, not a system
execution. The author's warning about FORTRAN translator defects names no
failing program. Our formatting and array-rank differences remain independent
observations.

The material before 531.5 seconds has an alternative explanation.
A [Поиск-1 recording report](https://phantom.sannata.org/viewtopic.php?start=44&t=10641)
gives the same type 80 hex and 0060:081E address. Read the A5 header's
length, segment and offset at bytes 10, 12 and 14 as little-endian words.
Each complete 256-byte block carries the big-endian complement of CRC-16
with polynomial 1021 hex and initial FFFF. The check includes padding,
the headers and the repaired block of `dop`. The short tail of `nomer9`
has no such check. Its incomplete line stays outside the listing.

Subtract the offset from each next-line pointer. Require a zero before the
next line, increasing line numbers and a null final link. Preserve the final
extra byte. Compare [PC-BASIC token values](https://github.com/robhagemans/pcbasic/blob/master/pcbasic/basic/base/tokens.py)
and [numeric operand widths](https://chebucto.ns.ca/~af380/GW-BASIC-tokens.html).
The resulting WIDTH, SCREEN, COLOR, CLS and KEY OFF sequence reads coherently.
The Cyrillic range B0–EF is rendered using the ISO-8859-5 mapping as a
reading aid. The raw bytes, unknown operands and offsets remain in `basic.json`.

The [Д3-28 archive, p. 44](https://d3-28.ru/wp-content/uploads/2018/11/imitator_D3-28_rukovodstvo_11-11-2018.pdf#page=44)
distinguishes several BASIC versions, including a loader with 256-byte blocks.
Block length alone cannot establish compatibility. Sverdlov describes source
syntax, leaving the cassette representation unspecified. The evidence supports
PC cassette BASIC compatibility. No identified Iskra BASIC interpreter or
recording machine follows from it. Keep these files read-only.

## НОРД-4

[ВИМС 249-Ф, printed pp. 8–10 and appendix pp. 15–21](https://files.stroyinf.ru/Data2/1/4293753/4293753384.pdf#page=10)
describes the ДРОН-УМ1, 4 KB Iskra and Robotron 1154. The appendix offers
listings separately. The experiment reconstructs Д4 in stages. Д1–Д3,
the physical instrument and motor control are outside this model.

* **Acquisition.** The fixture supplies the calibrated position. The
  historical array contains d, coefficient K, mode, point count and start
  angle for mode 2. Enter array zero for keyboard setup or select tape
  arrays 1–255. Enter the internal standard, up to 25 reflections in
  descending d, and a zero terminator. The model uses inclusive degree
  intervals, a minimum of three degrees, 5° through 79.95° and a 0.05°
  step. The example scans 5–7, skips 8–10 and repeats the standard in
  11–13. §3.5 describes П2, manual or automatic positioning, and П1 to
  finish. Repeated standard readings are averaged.
  A [synthetic listing](literature-deep.md#норд-4) tests СЧЕТ 80 in §3.6.
  The original restart code remains missing.
* **Background.** The Decimal reference chooses the earliest minimum
  five-sample window wholly inside each degree. It applies the signed
  slope test (3) with F = 0.75 and retains the smallest rejected slope
  at the end if necessary. The first point seeds the fit. Linear
  interpolation uses the left angle as origin in §2.6. Ties and edge
  handling are reconstruction choices.
* **Peaks.** Compare both neighbours at a maximum, follow both slopes,
  retain crests, and require width greater than six. Equation (8)
  prints a less-than sign where the prose discusses exceeding a threshold.
  Report both decisions with S = 3. The synthetic acquisition uses the
  exceeding interpretation. Positions stay on the sample grid pending
  resolution of the multiplier in (10). Mode 0 subtracts half the two
  endpoint counts from the sum per (9). Mode 1 sums the n strongest
  points. Mode 2 includes every sample even without a peak. The test
  window has nine points. The host chooses windows and samples. П7
  performs the arithmetic stages, including the repeated-standard ratio.
* **Concentration.** Compute K × (J − Φn) / (Jstd − Φstd nstd).
  A zero denominator gives П7 error 25. For the [table 4 transcription](../examples/nord4/table4.csv)
  also test the hypothesis that J already has the background removed.
  Quartz gives 28.72 × 415 / 1982 ≈ 6.01352, printed as 6.0.
  The blanket hypothesis is contradicted by row 6, where 40 × 2927 / 1982
  gives about 59.07 against 21.2. Preserve each printed number, including
  disagreements. The report uses half a printed tenth for the paper and
  one final displayed unit for the ROM's eight-place output, counting
  the zero before the decimal point. The paired mineral means are checked
  before rounding.
* **Media.** On this П7 image the literal §3.4 command
  `ВЫВОД("ИК",СА00,2)` returns error 1. Adding А after ВЫВОД lets
  two synthetic fields survive a cold reload with ВВОДА. This verifies
  the fields, leaving the original packing open. Device 12 receives a
  concentration. Printer glyph shapes remain a [separate question](open-questions.md).

## Rostov

[Оптика атмосферы, 1988 № 3, pp. 125–126](https://ao.iao.ru/ru/content/text?issue=03&num=20&vol=1)
places the disk on Электроника-60. Octal 164374 and 164376 are local
bus status and data registers on the controller. They are outside the
Iskra CPU address map. КМН-87 has separate hardware.

| П7 probe | Observed location | Boundary |
|---|---|---|
| F07 / F08 | 1F26 / 1F35 | Send / receive. Device 32 disconnected gives error 43. |
| ВВОД П / ВЫВОД П | 3F00 / 3F7E | Error 43 without media. Save and cold-load a real program through the cassette model. |
| ВВОД М | 3757 | Error 43 disconnected. With the synthetic ADC selected, read channel zero and recover the second sample, 2. |
| ВЫВОД М | 20E8 | Both models stop before executing the missing byte. |

The auxiliary link moves a complete cassette image and a synthetic array
between host endpoints. It logs the two addresses with logical busy,
absent and ready states. A bounded poll and a short payload exercise failure
handling. These events are a test convention. The DAC demonstration
uses the existing 015-11 surrogate. It cannot establish the historical protocol.

The paper omits the controller wiring, status encodings, timing and file
framing. The author's [1987 host programs](../captures/rostov/README.md) supply
the ready test, the end-of-transfer timeout and the disk format. The wiring
and the Искра side of the exchange remain unknown.

## Leningrad classroom

[И. Старостин, 17 September 1986, p. 3](https://elib.spbstu.ru/dl/2/ed-1713_130012_0000704181pn_23.pdf/download#page=3)
describes sixteen machines, FORTRAN IV and six labs done alone or in pairs.
The article gives topics without a numbered syllabus. We chose expression
evaluation, a branch, a summation loop, a free-fall calculation, a table of
squares and a text triangle. The trainer checks the output through STOP.
For printer routing see the Dushanbe channel 6 checks.

[В. Пальмов and Л. Петухов, 18 February 1987, p. 2](https://elib.spbstu.ru/dl/2/ed-1733_130012_0000704180pn_05.pdf/download#page=2)
report published programming instructions and prepared computational
mathematics instructions. Their statement about error detection while typing
does not specify when validation runs. Bisection and Simpson integration
come from Dushanbe. The LPI originals remain unidentified.

Bibliographic leads include the departmental teaching indexes for
[1985–86](https://elib.spbstu.ru/dl/2/ed-3811_100012_0000891865bx.pdf/info),
[1987, entry 223, С. И. Репин](https://elib.spbstu.ru/dl/2/ed-3810_100012_0000891834bx.pdf/info)
and [1988](https://elib.spbstu.ru/dl/2/ed-3809_100012_0000891837bx.pdf/info).
An index mention alone does not identify a lab sheet.

## English sources for the Iskra in use

### A 64 KB machine at the Crimean Astrophysical Observatory

K. K. Chuvaev reports that an Iskra-1256 connected to a microphotometer
processed spectra of the galaxy NGC 5548 taken in 1985
([IAU proceedings, 1987, p. 204](https://doi.org/10.1017/S0074180900155135)).
The observatory also published an [English abstract and Russian technical
paper](https://jncrao.ru/index.php/izvcrao/issue/download/61/64#page=226)
by V. P. Malanushenko, A. G. Shcherbakov and V. I. Shuteyev
([vol. 72, 1985](https://jncrao.ru/index.php/izvcrao/issue/download/61/63#page=2),
pp. 226–231, dated November 1983). Their instrument used a GII
microphotometer. The two papers establish the same application at the
same observatory. They do not identify a common machine by serial number.

**Page 228 is the place to start.** Figure 1 connects the scanner to the
converter on the common bus of a [64 KB system](ram64.md). Figure 2
follows the program from dark current measurement through a choice
of density or calibrated intensity to output. Pages 229–230 describe
printing, plotting on an Н-306 and saving arrays on cassette. A separate
package could align spectra by cross-correlation and average them.

Page 227 gives three useful checks on a reconstruction.

* The 32-channel converter had nine magnitude bits and a sign bit.
  Software could switch from ±5 V at 10 mV per step to ±0.5 V at
  1 mV per step for weak signals. A spare channel supplied a zero
  reading that the program subtracted to correct drift.
* The reported 50 µs is conversion time. The scan step was 4 µm,
  set by polling and carriage speed. The [015-11 manual](supplement.md)
  gives matching ranges and allows 100 µs on a channel change at ±0.5 V.
  The paper leaves the module number and polling interval unspecified.
* At 23,000 samples the authors report 92 mm of travel. At two bytes
  per sample the array would take 46,000 bytes. Three would require
  69,000 bytes, exceeding 64 KiB before the program itself. The actual
  packing remains unknown.

### Other full papers in English

| Source | Evidence for the 1256 |
|---|---|
| [Fernández et al., IFAC 2002, §1](https://skoge.folk.ntnu.no/prost/proceedings/ifac2002/data/content/00698/698.pdf#page=1) | Havana used multiple 1256s for solar radio data collection in the early 1980s. The authors cite the programming language and difficulty of upgrades as limitations. The PC network described later belongs to the replacement system. |
| [B. D. Belan, Atmospheric and Oceanic Optics 6, 1993, p. 15](https://ao.iao.ru/en/content/text?issue=01&num=1&vol=6#page=15) | An IL-14 operated by the Main Geophysical Observatory carried a 1256 for recording measurements. The review distinguishes it from the Estonian IL-14 equipped with a Д3-28. |
| [Ivashov et al., 1987, p. 151](https://digicomst.ie/wp-content/uploads/2020/05/1987_03_16.pdf#page=1) | A study of chilled hides used the machine for statistical calculations. It does not claim that the computer controlled refrigeration. |

### English abstracts and equipment descriptions

V. V. Bulatnikov’s [greenhouse control abstract](https://deals.eurekamag.com/research/002/060/002060266.php)
(1991, no. 10, pp. 8–10) gives four software search terms. **Korund**
controlled humidity, **Sarych** ventilation, **Svet-1** shading screens
and **Svet-2** lighting. An [Omsk compressor test bench](https://eurekamag.com/research/105/890/105890453.php)
(1986, no. 9, pp. 7–9) combined digital meters with a 1256 and
program-controlled graphing. [PubMed](https://pubmed.ncbi.nlm.nih.gov/3631936/)
identifies two laboratory systems, LICS-10 and LICS-11. These records
identify software without providing listings.

For the earlier [1250](#which-machines-used-the-125-language), an
[English hardware catalogue](https://www.mirebs.com/fozu/en/book.html)
describes two 4096-byte core rope units per calculator and the diode
decoder. That is a lead for locating original firmware hardware.
The catalogue gives no ROM image for comparison with П7.

## Real-time analog recording

The [CIA Reading Room copy of LN169-93](https://www.cia.gov/readingroom/docs/CIA-RDP96-00792R000500560007-5.pdf#page=13)
identifies Igor Smirnov as the source of the report. Printed p. 12
([scan 13 of 27](https://documents2.theblackvault.com/documents/cia/stargate/STARGATE%20%232%20174/Part0002/CIA-RDP96-00792R000500560007-5.pdf#page=13)) describes an Iskra-1256
presenting words on a display or through an audio tape recorder while
analyzing two channels of physiological signals in real time. The account
does not identify the [analog converter](conversion.md), its sampling
rate or the program language.

A handwritten “Missing” beside the references to Appendix 1 (source
code) and Appendix 2 (sample protocol) on scan 13 matches the contents
of the release. Neither is present. The diagram in Appendix 7 (scan 19)
lists equipment for a separate procedure without identifying an Iskra.

In [Психотехнологии](https://ru.scribd.com/document/1067625626/%D0%98-%D0%A1%D0%BC%D0%B8%D1%80%D0%BD%D0%BE%D0%B2-%D0%91%D0%B5%D0%B7%D0%BD%D0%BE%D1%81%D1%8E%D0%BA-%D0%9F%D1%81%D0%B8%D1%85%D0%BE%D1%82%D0%B5%D1%85%D0%BD%D0%BE%D0%BB%D0%BE%D0%B3%D0%B8%D0%B8),
Смирнов, Безносюк and Журавлёв describe a related installation in the
passage introducing figure 7 (search for `Искра-125б`). It used analog
I/O, digital control outputs, a response timer and a display with a
100 Hz vertical scan. The book does not identify that display as either
[terminal modeled here](scanout.md#two-sweep-candidates). The authors
date their display experiments to 1983. The date of the two-channel
program remains unknown.

## Did the 1256 inherit the 125 language?

[Русская версия исследования](iskra125-ru.md)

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

| Operation | 125 evidence | 1256 П7 |
|---|---|---|
| Store a product | Numbered А registers, result on the right | Same, e.g. `А02*А00=>А12` |
| Copy to several registers | Successive destinations in one expression | One destination per assignment |
| Read a number | Н immediately before the destination | Н acts as an operand in `Н=>А01` |
| Show a result | S pauses for the operator | ПЕЧАТЬ can group results and text |
| Branch | Comparison followed by a transfer symbol and М label | Comparison followed by ПЕРЕХ and the same label form |
| Apply functions | Postfix square root, degrees to radians and tangent | Postfix functions retained, grouping matters |

The 1256 also handles indexed strings. Run `python3 tools/console.py --program manual-strings`
to store ИСКРА through САИ01 and read it back through СА01. The 1251 paper below shows
how a search program represented the same kind of data numerically.

### Which machines used the 125 language?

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
  [ФИАН preprint 263, 1978][fian125]. They give three search variants
  (pp. 9, 15, 20) and cite a 1976 Kursk manual for the 1251 on p. 22.
  [The СП-22 expedition account](https://journals.rcsi.science/2076-6734/article/view/259602/ru_RU)
  also names the 125 and 1251 in observation processing.
* **1252 and 1255.** The museum lists both as systems based on the 125.
  The available evidence does not establish their exact equipment or
  a distinct interpreter for either. There is no basis yet for placing
  either between the 125 and 1256 as a language revision.

### What changed in the interpreter?

Compare the 125 manual §§6.6–6.9 with the 1256 manual §§3.3, 5.7–5.8.
The strongest similarities are in how control returns and how labels
are scoped. The same operation can have different spelling, and a
familiar code can change meaning.

| Feature | 125 | 1256 |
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

### Four replays on the 1256

* [Nested loop](../examples/iskra125/handbook.txt), 125 manual pp. 52–53.
  Expanding F00 into decrement and branch preserves the original
  И00 save in И01 and the two local М00 labels. Ten calls each add
  2 a hundred times. Printing before each call gives 0, 200, …, 1800.
* [1251 search input](../examples/iskra125/query.txt), preprint p. 9.
  The М00 loop writes three test values through АИ00. At М07 the added
  diagnostic prints registers А28–А30 as 4, 12, 19 and indices 31 and 3.
  This tests query entry only. The tape search and printer are outside
  the replay.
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

### Two checks beyond the filter arithmetic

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

### How the programs choose what to do next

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
