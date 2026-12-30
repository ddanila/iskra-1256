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
against П7 sources. Keep the decimal comma in Russian prose, the point in
input, and the original spelling on keys. Read the rendered lesson aloud
and follow the steps once, watching for accidental repeated instructions.

## Editorial sequence

1. Index the scans, keyboard forms and diagnostics. Verify the prototype against the ROM.
2. Build offline HTML, A4 PDF, card and native replay from shared inputs.
3. Teach data and control flow through the workshop lessons. Review the
   inspection program and reference articles with a reader at the keyboard.
4. Extend the reference and alphabetical index. For each entry give syntax,
   purpose, limits, a runnable example, result, common mistake and related entries.
5. Write the remaining tutorial, exercises and applications. Teach with working
   programs from the first page, as in *The AWK Programming Language*. Model
   reference entries on the *BBC Micro User Guide*.
6. Review the Russian edition from cold start through cassette reload. Check
   page breaks, examples, glossary, BASIC comparison and single-page card.
7. Translate under the same rule IDs. Keep the keyboard and programs in their
   original notation. Release both PDFs, searchable HTML files and cards, then
   link them beside the DAC mode selector.

| Russian manuscript | A4 page budget |
|---|---:|
| Cover, contents and preface | 3 |
| 1. Первые десять минут | 4 |
| 2. Числа и вычисления | 8 |
| 3. Как машина хранит данные | 6 |
| 4. Как машина принимает решения | 9 |
| Решения задач | 1 |
| 5. Диалог с машиной | 4 |
| 6. Работа с программами | 4 |
| 7. Пять программ | 8 |
| Справочник и алфавитный указатель | 14 |
| Errors, BASIC comparison, evidence and sources | 5 |

Aim for 50–60 pages. Allow extra pages for complete listings and legible tables.
Write a table of squares,
sample statistics, root finding and a guessing game for 4 KiB. Explain the
credited Life listing through excerpts and distribute its full text electronically.

## Build the prototype

With the normal native prerequisites, Chrome and Poppler installed, run
`make book`. Set `CHROME` to select a different Chrome executable. Open
`build/book/iskra-p7-ru.html`, `iskra-p7-ru.pdf` or `iskra-p7-card-ru.pdf` in
that directory. The factory scan and a DAC checkout are unnecessary. The
HTML shares the ISA manual’s [stylesheet](../isa/templates/manual.css) and
[search](../isa/templates/search.js). Type a phrase to find pages, press Enter
to open the first result or Escape to clear. The cover uses the display
model’s dot patterns for `:СЧЕТ` in the ISA cover’s grid.

In HTML, hide all answers before attempting the exercises and reveal each
one as you go. Printing always includes the answers. On a timed stop, the
catalogue link supplies the interruption. The printed listing omits the
emulator delay and the text explains when to press ОСТАН by hand.

- `make book-check` validates the register and example links and renders
  the HTML. `make book-html` is an alias. See `build/book/coverage.json`
  for entries still to write. A rule used in a lesson may lack its own article.
- `make book-test` starts each example on a fresh 4 KiB П7. The
  [example records](examples.json) with a scan number select sessions from
  `build/workloads.json` and link to those programs in DAC. The build checks
  their key contacts and compatibility oracle. Original exercises supply
  keyboard lines directly in the example record. Copy them into DAC’s
  keyboard session editor with numbered listing mode off. Both kinds replay
  the displayed input and check printed rows and return to keyboard wait.
  Echoes and right padding are omitted. Leading spaces in tables and plots matter.
- `make book-pdf` and `make book-card` use the ISA manual's Chrome print
  pipeline. Check the A4 pages visually after changing layout.
- `make book-translation` reports missing English pages until translation
  starts. Once `en/` exists, missing pages, changed example IDs and stale
  Russian source hashes fail the check. See `build/book/translation.json`.

Each Russian Markdown file is an A4 page. Separate the single title,
subheadings, paragraphs, callouts and example markers with blank lines.
Use `<!-- example: manual-05 -->` for a session. Begin each chapter
with a numbered title such as `# 3. Как машина хранит данные`. The build
derives chapter navigation, running heads and the contents from those titles.
Start a line with `→ ` and separate steps with ` → ` for a simple flow diagram.

A reference filename `ref-ID.md` names its primary inventory row. List
the primary ID and any related forms in `REFERENCES` in the book builder,
in reading order. An index term links to its first example and its reference
page. Each example has one printed location. Start the English counterpart with
`<!-- source-sha256: DIGEST -->` after reviewing the corresponding Russian page.
