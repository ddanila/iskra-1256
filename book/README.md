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
Chapter numbers give the first teaching location. All forms also belong in
the reference, with A for the diagnostic appendix. Keys and related spellings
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

## Editorial sequence

1. Index the scans, keyboard forms and diagnostics. Verify the prototype against the ROM.
2. Build offline HTML, A4 PDF, card and native replay from shared inputs.
3. Review the Russian opening, keyboard illustration, ПЕЧАТЬ, ЦИКЛ, ПЕРЕХ
   and error 25 together before extending the manuscript.
4. Complete the reference and alphabetical index. For each entry give syntax,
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
| Preface and emulator | 2 |
| 1. Первые десять минут | 4 |
| 2. Числа и вычисления | 5 |
| 3. Данные | 5 |
| 4. Управление программой | 5 |
| 5. Диалог с машиной | 4 |
| 6. Работа с программами | 4 |
| 7. Пять программ | 8 |
| 8. Справочник | 14 |
| Errors, BASIC comparison, evidence and sources | 5 |

Aim for 50–60 pages. Give completeness priority. Write a table of squares,
sample statistics, root finding and a guessing game for 4 KiB. Explain the
credited Life listing through excerpts and distribute its full text electronically.
