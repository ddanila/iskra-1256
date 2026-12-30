# Программирование на входном языке «Искры-1256». Пятьдесят лет спустя

A Russian introduction to the original П7 for a first-time user. Start at the
colon on a 4 KiB machine. Use 8 KiB for the 1989 [Life](../software/life.txt).
Keep FAST outside this book.

## Sources

[Factory programming appendix, document 681](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=681),
SHA-256 `01d8453ceeca493014529e1911676e75c2efa86c562c3f3dfa6b6439fa827548`.
Scan numbers count PDF spreads from 1. To recreate the local search copy,
use Poppler and Tesseract with Russian data and run
`make book-ocr BOOK_SCAN=/absolute/path/to/681.pdf`. The output under
`build/book/ocr/` is a disposable cache. Read the scan before citing a formula
or a number. The OCR often confuses F with Р and 1 with Т.

The [inventory](inventory.tsv) indexes §§2.3, 3.3, 4 and 5 by stable rule ID.
Chapter numbers give the main teaching location. Examples can introduce a
form earlier. All forms also belong in the reference, with A for the diagnostic appendix. Keys and related spellings
share entries where they have one explanation. Compare the
[keyboard](../firmware/keyboard.md), [editor expansions](../firmware/p7/03_editor.asm),
[grammar](../firmware/p7/24_grammar.asm) and [messages](../firmware/messages.md).
A spelling in the ROM does not establish its semantics.

Table 16 spans printed pp. 145–146, scans 73–74. Its left numbers are row
numbers. Use the right column, including gaps. Preserve the overlap between
22 and 31 pending [E43](../docs/open-questions.md). The firmware's
[error ladder](../firmware/p7/10_decimal.asm) shares instructions between
codes, so a call address alone cannot identify the diagnostic. In particular
the description of 28 is narrower than its use for invalid function arguments.
Keep [reconstruction limits](../docs/p7.md) visible throughout. Check disputed
results on the circuit model before interpreting them. Compare Артюхов's
[1988 booklet](../docs/compatibility.md#other-leads) if it becomes available.

## Russian prose

Write as if the reader were sitting at the keyboard. In a lesson, propose a
calculation together («Найдём…», «Сравним…»), address the reader directly
for keystrokes, then explain a detail they can see on the screen. Give a
reason to try the next example. A reference entry can state the rule first.

Use the factory appendix §§2.3.5, 5.3–5.4 and 5.13.12 for terminology and
the progression from keys to results. The [Dushanbe notes](../docs/fortran-1986.md),
pp. 6–7, show how to set ordinary mathematical notation beside machine input.
Borrow the teaching technique and write fresh sentences. Check П7 semantics
against П7 sources. Write «символ» for any character and «знак» for signs, operations, punctuation and decimal places. Write `ПУСК` only for the key that ends a line and «запуск» for starting
a program with `СЧЕТ`. Keep the decimal comma in Russian prose, the point in
input, and the original spelling on keys. Read the rendered lesson aloud
and follow the steps once, watching for accidental repeated instructions.

## Editorial sequence

1. Index the scans, keyboard forms and diagnostics. Verify the prototype against the ROM.
2. Build offline HTML, A4 PDF, card and native replay from shared inputs.
3. Teach data and control flow through the workshop lessons. Review the
   inspection program and reference articles with a reader at the keyboard.
4. Extend the reference and alphabetical index. For each entry give syntax,
   purpose, limits, a runnable example, result, common mistake and related entries.
5. Keep applications and historical notes independent of the core lessons. Teach with working
   programs from the first page, as in *The AWK Programming Language*. Model
   reference entries on the *BBC Micro User Guide*.
6. Review the Russian edition from cold start through cassette reload. Check
   page breaks, examples, glossary, BASIC comparison and single-page card.
7. Publish the Russian trial edition beside the DAC configuration selector.
   Invite [corrections](https://github.com/ddanila/iskra-1256/issues/new) with
   page, input and actual result. Review the workshop exercise and reference
   pages with readers before freezing the Russian source.
8. Translate the corrected edition under the same rule IDs. Keep the keyboard
   and programs in their original notation. Publish the English edition separately.

## Reading routes and page budget

There is no page limit. Give each lesson one idea. Keep the six core chapters
short enough to work through at the keyboard. Readers can go straight to
chapter 1 and finish with the save and reload exercise in chapter 6.

The historical notes draw on the [keyboard photographs](../docs/museum.md#keyboards-of-an-early-and-a-later-1256)
and [laboratory accounts](../docs/literature-ru.md). The [007-30 drawing](figures/desk.svg.in)
and interactive keyboard share the [operator guide](../tools/distribution.py)
switch positions. The [head drawing](figures/head.svg) follows the
[archive photograph](../captures/drives/005-33-head.jpg). The direction
arrows come from the [recordings](../docs/p12.md#where-the-two-tracks-lie).
Both drawings are inline SVG in the offline edition.

On the interactive map, select a key for its legend and a link to a lesson.
Colours and key sizes are schematic.

Chapter 7 is a collection of independent programs. The seven new projects
cover piecework, sample statistics, resistance, quadratic equations, plotting,
a calendar and a guessing game. The HTML embeds the credited [Life listing](../software/life.txt)
as a download. See the [transcription notes](../docs/compatibility.md#жизнь-1989)
for its memory requirements and timed stop.

Chapter 8 translates two short examples from the 1977 Iskra-125 manual.
Keep the [family comparison](../docs/iskra125-ru.md) and [parallel
listings](../docs/iskra125-programs-ru.md) as the detailed companions.

The experiments, troubleshooting guide, factory codes, BASIC comparison
and reconstruction epilogue are optional. Keep the limits of the [ROM
recovery](../docs/p7.md) clear. The [cassette catalogue](../captures/cassettes/recovered/)
preserves the two different values printed for March 1989.

## Build the book

With the normal native prerequisites, Chrome 131 or later and Poppler installed, run
`make book`. The printer looks for `google-chrome` on PATH and on macOS
checks the system and user Applications folders. Set `CHROME` to override it. Open
`build/book/iskra-p7-ru.html`, `iskra-p7-ru.pdf` or `iskra-p7-card-ru.pdf` in
that directory. The factory scan and a DAC checkout are unnecessary. The
HTML shares the ISA manual’s [stylesheet](../isa/templates/manual.css) and
[search](../isa/templates/search.js). Type a phrase to find pages, press Enter
to open the first result or Escape to clear. The cover uses the display
model’s dot patterns for `:СЧЕТ` in the ISA cover’s grid.

The page breaks depend on letter widths, so the HTML embeds its [fonts](fonts/).
They are subsets of Liberation Sans 2.1.5 and DejaVu Sans Mono 2.37 under their
own licences. To add a character, extend the ranges in the
[font script](../tools/book_fonts.py) and run it on the unpacked releases.

In HTML, hide all answers before attempting the exercises and reveal each
one as you go. Printing always includes the answers. On a timed stop, the
catalogue link supplies the interruption. The printed listing omits the
emulator delay and the text explains when to press ОСТАН by hand.

- `make book-check` validates the register and example links and renders
  the HTML. `make book-html` is an alias. See `build/book/coverage.json`
  for the article or diagnostic table and the worked examples for each rule.
- `make book-test` starts each keyboard session on a fresh 4 KiB П7. It also
  saves the square program, rewinds, clears the memory, reloads it in the
  same session and again on a fresh machine, and checks the new answer. It runs the attached Life program at 8 KiB and checks the second generation
  against the compatibility test. The
  [example records](examples.json) with a scan number select sessions from
  `build/workloads.json` and link to those programs in DAC. The build checks
  their key contacts and compatibility oracle. Original exercises supply
  keyboard lines directly in the example record. Copy them into DAC’s
  keyboard session editor with numbered listing mode off. Both kinds replay
  the displayed input and check printed rows and return to keyboard wait.
  Echoes and right padding are omitted. Leading spaces in tables and plots matter.
- `make book-pdf` and `make book-card` use the ISA manual's Chrome print
  pipeline. Check the A4 pages visually after changing layout. The PDF build
  prints twice to put the reference page numbers in the contents and the index.
  `make book-check` alone shows a dash there, so run `make book` before
  sharing the HTML.
- Run `make book-export` to refresh the [trial edition](https://ddanila.github.io/dac/iskra-1256/book/iskra-p7-ru.html)
  in a sibling DAC checkout. Override `BOOK_DEST` for another staging directory.
  Review the HTML, PDF and card together before pushing DAC. Raise the edition
  number and date on the [title page](ru/00-title.md) first. The export refuses
  to replace a published edition with different text under the same number.
- `make book-translation` reports missing English pages until translation
  starts. Once `en/` exists, missing pages, changed example IDs and stale
  Russian source hashes fail the check. See `build/book/translation.json`.

Each Russian Markdown file is an A4 page, except that the `ref-` entries
run on from one another in print. Separate the single title,
subheadings, paragraphs, callouts and example markers with blank lines.
Use `<!-- example: manual-05 -->` for a session. Begin each chapter
with a numbered title such as `# 3. Как машина хранит данные`. The build
derives chapter navigation, running heads and the contents from those titles.
Start a line with `→ ` and separate steps with ` → ` for a simple flow diagram.
Indent literal text by four spaces. In prose or the second column of a table,
link to a local Markdown filename for internal navigation. Use a
`<!-- plate: keyboard -->` marker for a [generated illustration](../tools/book_plates.py).

Group three to five short entries on a page. Keep longer worked articles where
the explanation depends on several screenfuls. The build rejects missing or
duplicate language forms. The diagnostic tables remain separate.
[reference.md](reference.md) introduces the reference above its first entry.
Put an entry's example before the text that explains it.
A reference filename `ref-ID.md` names its primary inventory row. List
the primary ID and any related forms in `REFERENCES` in the book builder,
in reading order. An index term links to its first example and its reference
page. Each example has one printed location. Start the English counterpart with
`<!-- source-sha256: DIGEST -->` after reviewing the corresponding Russian page.
