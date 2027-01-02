# Who made what, and when

This project mixes software from the 1980s with modern software.
Every program, manual and kit carries a notice that says which it is.

* **original** is a period program or document. The credit goes to its author
  and year. We only transcribed it, or read it from the ROM.
* **adapted** is a period work with modern repairs or additions. The notice
  names both.
* **modern** is new work credited with its actual year. Danila Sukharev
  made it with a large language model (LLM).

An unknown author stays unknown, and an estimated year is marked “c.”.
Rights in period works remain with their authors or successors. Our credit
covers the transcription, comments, reconstruction and tools.

The [international laboratory programs](laboratory.md) are modern. Their
[generator](../tools/international.py) and museum entries identify the
publications behind each calculation.

## Where the notice is

| Artifact | Notice |
|---|---|
| Listings and source files | A comment that starts with `; ©` or `// ©`. It is not a keystroke, and the tools skip it. |
| Modern games and films | `(C) LLM, DANILA SUKHAREV, 2026` on the screen, so it is on the cassette too |
| Instruction set manual, card | A statement after the cover, every page footer and the PDF properties |
| Typing guides | The first page, every printed header, the JSON and the checksum manifest |
| Firmware sources | The first lines of each module |
| ROM dumps and recovered cassettes | Unchanged bytes. The credit is in the table below and in their [catalogue](../captures/cassettes/recovered/README.md) |

## Magazine lessons

The [school lab](ino.md) uses **modern** for new code based on a report
and **adapted** for translations of published algorithms. The two ЯМБ runs
share a listing. For period work a second year after a slash dates our
contribution. Older entries without a second year were prepared in 2026.

## Works

`make credits` writes the notice at the top of each file from this table.
A [test](../tests/test_credits.py) fails when a listing has no row here
or its notice disagrees.

| Files | Kind | Author | Year | Source |
|---|---|---|---|---|
| `examples/ino/lottery.txt` | adapted | А. В. Покрепо | 1989 / 2027 | Микропроцессорные средства и системы 1989 № 3, p. 42. Лотерея scoring formula translated into П7 with modern inputs. |
| `examples/ino/ukhta.txt` | modern | LLM, Danila Sukharev | 2027 | New flight model inspired by А. Забалуев’s Лунолет-1, described by О. Туманова and Л. Лихачева, Информатика и образование 1986 № 3, p. 86. |
| `examples/ino/kasmon.txt` | modern | LLM, Danila Sukharev | 2027 | New capacity calculation from В. Левадный, Информатика и образование 1987 № 1, p. 104. |
| `examples/ino/inpo.txt` | modern | LLM, Danila Sukharev | 2027 | New worksheet after Е. Большаков, Н. Перцовский and А. Трушников, Информатика и образование 1991 № 3, p. 41. |
| `examples/ino/miass.txt` | adapted | М. Алексеев, Т. Алексеева | 1988 / 2027 | Информатика и образование 1988 № 2, p. 69. П7 translation of ЗВЕЗДА with new closure measurements. |
| `examples/ino/minimum.txt` | adapted | А. А. Самбиев | 1994 / 2027 | Информатика и образование 1994 № 1, pp. 86–87, fig. 3. ЯМБ example with П7 registers and new input and output. |
| `examples/iskra125/retry.txt` | adapted | М. Н. Микшис, Мир | 1984 | Проектирование активных фильтров, p. 289, input check only, https://djvu.online/file/SCyvn1ZSI13az |
| `examples/iskra125/control-*.txt` | modern | LLM, Danila Sukharev | 2026 | П7 control flow experiments, https://github.com/ddanila/iskra-1256 |
| `examples/iskra125/handbook.txt` | adapted | Искра-125, 1Ц1.320.096 ИЭ, authors not named | 1977 | §6.8.6, pp. 52–53, https://retro-computer.ru/item/ISKRA-1250.html |
| `examples/iskra125/speed-test*.txt` | adapted | Искра-125, 1Ц1.320.096 ИЭ, authors not named | 1977 | Test program 4, p. 99, https://retro-computer.ru/item/ISKRA-1250.html |
| `examples/iskra125/test-*.txt` | adapted | Искра-125, 1Ц1.320.096 ИЭ, authors not named | 1977 | Test programs 1–3, pp. 93–97, https://retro-computer.ru/item/ISKRA-1250.html |
| `examples/iskra125/manual-*.txt` | adapted | Искра-125, 1Ц1.320.096 ИЭ, authors not named | 1977 | Examples in §§6.3–6.9, https://retro-computer.ru/item/ISKRA-1250.html |
| `examples/iskra125/search-*.txt` | adapted | Ф. Г. Богатов, Э. Г. Морозов, В. И. Пелипенко, В. И. Федоров | 1978 | ФИАН № 263, pp. 9, 11, 15, 19–20, https://preprints.lebedev.ru/?p=764 |
| `examples/iskra125/query.txt` | adapted | Ф. Г. Богатов, Э. Г. Морозов, В. И. Пелипенко, В. И. Федоров | 1978 | ФИАН № 263, p. 9, input loop, https://preprints.lebedev.ru/?p=764 |
| `examples/iskra125/filter-23.txt` | adapted | М. Н. Микшис, Мир | 1984 | Проектирование активных фильтров, p. 311, https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=347 |
| `examples/iskra125/filter-1*.txt` | adapted | М. Н. Микшис, Мир | 1984 | Проектирование активных фильтров, pp. 305–307, https://djvu.online/file/SCyvn1ZSI13az |
| `software/library-*.txt` | original | Искра-1256 software library Д14, authors not named | c. 1982 | https://retro-computer.ru/home.aspx#/item/ISKRA1256_1982 |
| `software/factory-0*.txt` `software/factory-keyboard.txt` `software/factory-knml-entry.txt` | original | Искра-1256 factory tests Д15, authors not named | c. 1982 | https://retro-computer.ru/home.aspx#/item/ISKRA1256_1982 |
| `software/factory-analog.txt` | adapted | Искра-1256 factory tests Д15, authors not named | c. 1982 | https://retro-computer.ru/home.aspx#/item/ISKRA1256_1982 |
| `software/manual-*.txt` `examples/figure*.txt` | adapted | Искра-1256 programming manual, authors not named | c. 1982 | https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=681 |
| `software/adc.txt` | adapted | А. В. Германенко, Г. М. Миньков | 1988 | Микропроцессорные средства и системы № 1, pp. 62–63 |
| `software/life.txt` | original | Е. Шушарина | 1989 | Вычислительная техника № 12, pp. 40–41 |
| `software/vocabulary.txt` | original | С. В. Фадеев | 1990 | Вычислительная техника № 6, pp. 26–28 |
| `software/crane.txt` | original | С. А. Михайлов | 1985 | Микропроцессорные средства и системы № 4, p. 84 |
| `software/treasure-island.txt` | original | Пётр Гангнус | 1988 | Вычислительная техника № 3, pp. 86–92 |
| `software/izluchatel.txt` | original | Unknown author | c. 1980s | Photographed printout |
| `software/ochko.txt` `software/pong.txt` | original | Unknown author | c. 1980s | Photographed printout |
| `software/piton.txt` | adapted | Unknown author, lines 1–182 | c. 1980s | Photographed printout. Lines 183 on are from 2026 |
| `software/bega.txt` | adapted | Unknown author, lines 1–72 | c. 1980s | Photographed printout. Lines 73 on are from 2026 |
| `software/survey*.txt` | adapted | Mine surveying guidelines, appendix 7 | 1986 | https://rags.ru/documents/prod/akt_forma/1/metod_27209.html |
| `software/workbook-*.txt` | adapted | Клещев et al., Задачник по аналитической химии | 1993 | https://djvu.online/file/01OsfwuyKHvhp |
| `examples/mooring/listing.txt` | original | РД 31.33.10-87, appendix 2 | 1987 | https://meganorm.ru/Data2/1/4294817/4294817443.pdf |
| `examples/trainer/boiler.txt` `examples/trainer/dryer.txt` | adapted | К. Ф. Павлов, П. Г. Романков, А. А. Носков | 1987 | https://djvu.online/file/cdkbW1J2zGWmd |
| `examples/trainer/calibration*.txt` | adapted | И. П. Калинкин, Н. В. Серова | 1988 | Физико-химические методы анализа, pp. 368–371 |
| `examples/trainer/f86-*.txt` | adapted | М. И. Ильясов, Э. Г. Самандаров | 1986 | https://retro-computer.ru/Lists/PrintedMediaList/DispForm.aspx?ID=60 |
| `examples/trainer/history-ingot-print.txt` | original | Александров, Голод, Лунев, Федотов | 1988 | Математическое моделирование металлургических процессов, p. 33 |
| `examples/trainer/history-ingot-heat.txt` | adapted | Александров, Голод, Лунев, Федотов | 1988 | Математическое моделирование металлургических процессов, p. 33 |
| `examples/trainer/euler.txt` | adapted | Revised Report on ALGOL 60, P. Naur (ed.) | 1963 | https://cseweb.ucsd.edu/~goguen/courses/130/algol60.html |
| `examples/trainer/triangle.txt` | adapted | Gordon College FORTRAN IV reference, author not named | year unknown | https://www.math-cs.gordon.edu/courses/cs323/FORTRAN/fortran.html |
| `firmware/p7.asm` `firmware/standard.asm` `firmware/trainer.asm` `firmware/shared.inc` `firmware/p7/*` `firmware/trainer/*` | adapted | Искра-1256 ROM developers, not named | c. 1982 | https://github.com/radioegor146/iskra-1256 |
| `software/sokoban.txt` | modern | LLM, Danila Sukharev | 2026 | https://github.com/ddanila/iskra-1256. Levels from Sokoban, Hiroyuki Imabayashi, Thinking Rabbit, 1982 |
| `software/*.txt` `software/cascade-geometry/*` `software/film/*` `examples/trainer/*.txt` `examples/assembly/*.asm` `examples/assembly/lib/*` `examples/fast/*.asm` `examples/fast/*.fast` `examples/fast/*/*.asm` `examples/fast/*/*.fast` `examples/fast/*/*.fi` `examples/fast/projects/lib/*` `examples/fast/self/compiler/*` | modern | LLM, Danila Sukharev | 2026 | https://github.com/ddanila/iskra-1256 |

The first matching row applies. The modern games are new listings of older
ideas. Their pages credit the originals, such as [Sokoban](sokoban.md),
[2048](game2048.md), [Xonix](xonix.md) and [Tetris](cascade.md). The complete
[chess](chess.md) programs take their piece values from PeSTO. Those of the
ROM program are fitted further.

These works have no text file to stamp:

| Work | Kind | Author | Year | Source |
|---|---|---|---|---|
| П7, П9 and П10 ROM dumps | original | Искра-1256 ROM developers, not named | c. 1982 | Read by [radioegor146](https://github.com/radioegor146/iskra-1256) |
| [Recovered cassette](../captures/cassettes/recovered/README.md) | original | Unknown author | c. 1989 | The tables name 1989. The recording date is unknown |
| [Электроника-60 host programs](../captures/rostov/README.md) | original | А. П. Ростов | 1987 | The author's archive |
| 99 Bottles, fetched on request | adapted | Евгений Степанищев | 2025 | https://bolknote.ru/all/99-butylok-vhodnoy-yazyk-pevm-iskra-1256 |
| Drawings and manuals | original | Искра-1256 factory documentation | c. 1982 | Scans through [the schematics fork](https://github.com/ddanila/iskra-1256-schematics) |
| Bad Apple!! conversion | adapted | See the [film credits](../NOTICE.md) | 2009 | Converted by LLM, Danila Sukharev, 2026 |
