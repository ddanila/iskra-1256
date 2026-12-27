# 1982 museum reference

What the museum's photographs and manuals establish about startup,
expected results, printers and display, and what they leave open.

The [museum entry](https://retro-computer.ru/home.aspx#/item/ISKRA1256_1982)
is item 359, serial record 217 (20906). The museum marks it nonworking.
Use the photographs for appearance and revision comparisons. Use the
manuals for expected behavior. The catalog covers several executions
and does not establish the version of the reader dumps.

## Local archive

`make museum` downloads the photographs, manuals and cover images for
the 1982 entry to `build/retro/`. Open `index.html` there. The script
reuses cached originals, so move the archive aside before refreshing it.
The museum retains its photo credits.

`make museum OCR=1` adds searchable text per page and needs Poppler,
ImageMagick and Tesseract with Russian data (`TESSDATA=` selects a local
model). OCR of tables, circuit labels, two-page spreads and microfilm is
unreliable. Verify against the PDFs.

## Checks for the original firmware

1. **Start.** Factory tests 1.2.3–1.2.7 (9.pdf, scan 4) specify all
   rear mode keys released, power on, wait one minute, then press front
   НУ. Processor manual §12.3 gives a separate readiness check within a
   minute of power and initial setup. Keep both procedures distinct from
   the existing unattended power experiment. The programming appendix
   (681.pdf, scans 4–6, §§2.1.3 and 2.2) shows a colon in the upper left
   and an underline cursor in the next cell. It documents 16 rows of 64
   symbols and a smaller 8 by 32 mode. Start with 16 by 64.
2. **Check free memory.** With no program, press ЛИСТ (S81, code 50 hex).
   Look for `СВОБОДНАЯ ПАМЯТЬ = 2912` and another prompt. The factory
   test gives the following values. They imply 1,184 bytes unavailable
   at every size. This arithmetic does not identify their allocation.
   The raw П7 bytes at `0512–0522` encode the label through the equals
   sign without a space before it. Trace the reader of that string once
   execution reaches the keyboard handler. Test 7 (9.pdf scan 10) also
   checks the installed capacity by program.
3. **Calculate.** Follow 681.pdf printed p. 12, fig. 5. Enter
   `36*8.25+35 SQR⇒A00`, then ПУСК. SQR applies to 35. Expect
   `= 302.91608` and a new prompt. Use the SQR legend on S44 with
   НИЖНИЙ РЕГИСТР held, then release it. The spacing in the figure
   separates tokens. The probe assumes no explicit space key.
4. **Keyboard RESET.** With a stored program and known data, press
   the keyboard's separate RESET (S108). According to §2.2.5 it stops
   computation and I/O, resets attached devices, unlocks the keyboard,
   clears the display and restores the prompt while retaining program
   and data. Verify retention by listing the program and checking its
   data. Trace how both buttons reach the hardware before assigning
   either procedure to a specific emulator reset path.

| Installed KiB | 4 | 8 | 16 | 32 | 48 | 64 |
|---|---:|---:|---:|---:|---:|---:|
| Free bytes | 2912 | 7008 | 15200 | 31584 | 47968 | 64352 |

`make keyprobe` checks the contacts for ЛИСТ and the example on the C
device, and the label and SQR (`0324`) in the pinned ROM. The
[software survey](compatibility.md) checks the firmware output.

## Document inventory

IDs are local filenames and museum DocumentList IDs. Scan numbers count
PDF pages from one. Some scans include two printed pages.

| ID | Scans | Evidence and use |
|---|---:|---|
| 1 | 17 | Passport, configurations and supplied equipment. Check the execution before inferring attached hardware. |
| 2 | 13 | System operating manual. §11 links setup to the factory diagnostics. |
| [3](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=3) | 23 | Processor, §12.3 initial setup and §14 failure symptoms. Matches the existing manual digest. |
| [4](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=4) | 7 | 015-93-П ROM interface, §§2.1, 3.1–3.2 and 3.13–3.18. 4096 eight-bit words, inverted address and data, active-low call and reply, 450–550 ns reply delay. |
| [5](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=5) | 13 | 007-30, appendix 1 pp. 16–19. Key legends vary by execution. Matches the existing keyboard PDF. The alternate [DjVu](https://ru.djvu.online/file/7erjlkQ0PFdIe) (SHA-256 `295ef690f4474a9d5a886c1d9c481d8ae08b519735af13dceaffbfe403a4f846`) has the same 13 scans and is not duplicated here. |
| 6 | 12 | 015-30 interface for DARO 1154 printing. Peripheral handshake reference. |
| 7 | 27 | 015-12 interface for the Н306 plotter and coordinate equipment. |
| 8 | 16 | Program library. Vector operations and quadratic equations supply later arithmetic cases. |
| [9](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=9) | 37 | Factory tests Д15. Scans 4, 10 and 12–13 cover startup, capacity and keyboard checks. The test listings target the interpreter. |
| [153](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=153) | 349 | ТУ 25-01.1125-79 and changes. Scan 10 §1.2.2 gives 4 KiB minimum. Check amendment dates when comparing hardware. |
| [681](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=681) | 89 | Programming appendix. Startup, editing, calculation, display and free memory (§10.4). |
| [920](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=920) | 2 | 3.061.014 Э3 memory schematic associated with 015-93-П. |

## Physical evidence and recovery limits

The archive groups 6 general views, 27 system unit, 66 processor board,
13 interface board, 23 monitor, 19 display board, 32 power supply,
12 tape, 47 keyboard and 8 miscellaneous photos. Use
[700](https://retro-computer.ru/photo/ISKRA1256_1982/ISKRA1256_1982-700.jpg)
for the key layout and separate RESET. Photograph
[228](https://retro-computer.ru/photo/ISKRA1256_1982/ISKRA1256_1982-228.jpg)
shows КР556РТ4 packages. Document 4 describes 256 × 4 PROMs of this type.
Do not assign those timings or contents to the reconstructed П7 v3
D6 without a verified mapping. The photos show package markings only.

No binary dump, D6 byte listing or usable D6 checksum was identified.
The [512 missing bytes in П7](p7.md) remain.

## Additional museum scans

See the [peripheral checks and revision comparison](supplement.md) for reproduction.

The following attachments are available separately from the item 359
download. Use the document ID as the local PDF name under `build/retro/`.
Scan numbers count PDF pages including covers and two-page spreads.

| Record | Contents | Scans |
|---|---|---:|
| [932](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=932) | БОСИ-1024 and logic unit 3.030.002 | 25 |
| [531](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=531) | 015-11 ADC, 3.048.115 ТО | 32 |
| [533](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=533) | 015-10 DAC, 3.048.114 ПС | 28 |
| [532](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=532) | Installation and acceptance, Искра 226 and 1256 | 17 |
| [933](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=933) | 005-33, 3.060.048 ТО drawings | 8 |
| [1010](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=1010) | 005-33, 3.060.048 ИЭ operating instructions | 5 |
| [934](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=934) | External 005-36-01, 3.060.058 ТО drawings | 7 |

**CPU drawings inside the display album.** Record 932 names both
БОСИ-1024 (5.104.068 ТО) and the [logic unit](logic-unit.md) on its cover.
Scan 16 shows interconnect 5.282.170 Э3. Compare it with the 5.282.350
and 5.282.351 drawings before transferring pin assignments. Scans 21–25
show 3.093.356 (П3), 3.055.148, 3.055.150 (П6), 3.093.358 (П5) and
3.093.357 (П4), in that order. These give another printed reference for
the [flag paths](flags.md) and [ROM interface](p6.md). Matching drawing
numbers alone do not establish revision equivalence.

**Acceptance sequence.** In record 532, scan 7, §8.8 specifies test 8
before and after a ten-hour run of test 10 for the 1256. The adjacent
twenty-hour procedure belongs to the 226. Section 7.9 pairs 015-10
and 015-11 for test 4 «Аналог». The converter passport (533, scan 6,
tables 4–5) gives output device addresses 36–39. The [input device
at address 32](compatibility.md#two-channel-acquisition-1988) uses a
different protocol.

**Separate cassette paths.** Record 532 §7.8 assigns test 6 «КНМЛ»
to the external 005-36 with interface 015-22. The
[configuration table](configurations.json) lists 005-36-01 with 015-22
for execution 6. Keep record 934 separate from the [П12 and 005-33
model](p12.md). Record 933 is the drawing album and 1010 covers operation
and maintenance. Neither title alone establishes a new bit rate.

## Printer evidence

The [museum item description](https://retro-computer.ru/home.aspx#/item/ISKRA1256_1982)
(cached in `build/retro/detail.json`) names the ДАРО 1154-0454 and
Н306 plotter and records the Искра 015-30 interface, 7.105.157 Р6,
3.055.160. That combination corresponds to execution 4 in [passport
table 5, p. 10](https://retro-computer.ru/Lists/DocumentList/Attachments/1/ISKRA-1256%281982%29_Passport.pdf#page=6).
The note at the end of the passport records the Robotron 1154 name.
Other executions used the narrow Искра 001-41 with the 015-32 interface.
Both printers use address 12. The current model captures a byte stream
and DAC presents a text transcript. It does not emulate printer mechanics.

* [015-30 manual, pp. 12–13](https://retro-computer.ru/Lists/DocumentList/Attachments/6/ISKRA-1256%281982%29_BIF_015_30-DARO%20Printer%20Interface.pdf#page=8)
  gives handshake and codes. 08 is backspace, 09 horizontal tab,
  0A line feed, 0D carriage return, 11 black and 12 red (hex).
  The interface sends printable bytes in 20–7F and C0–FF.
  Use printer tables 20 and 21 on scan 80 of 681.pdf for character
  assignments. The CRT mirror rule does not apply here.
* [Factory test figures 7 and 9](https://retro-computer.ru/Lists/DocumentList/Attachments/9/ISKRA-1256%281982%29_Software_Tests.pdf#page=11)
  supply both listings and the sample Искра 001-41 output. [Figures 8
  and 8а](https://retro-computer.ru/Lists/DocumentList/Attachments/9/ISKRA-1256%281982%29_Software_Tests.pdf#page=37)
  show ДАРО printouts with alphabet rows. Use these to validate pitch,
  mapping and gross shapes. Ink spread limits dot recovery.
* [Robotrontechnik SD1154](https://www.robotrontechnik.de/html/drucker/sd11xx.htm)
  describes TTL control without a CPU and identifies the character
  generator as U401. A [print sample](https://www.robotrontechnik.de/bilder/Drucker/SD1154/SD1154_Druckbild_2_k.jpg)
  shows the family’s dot structure. The exact Soviet-market mask and
  its contents have not been verified. Seek a marked chip and readout
  from a matching Cyrillic 1154-0454 before claiming original glyphs.

## Display hardware

The [БОСГИ-1024 drawings](https://github.com/ddanila/iskra-1256-schematics/tree/40e49b3/Терминал%20(БОСГИ))
include 5.104.144 Э3. Item 359 identifies the processor as 3.050.187
and lists five installed display modules including character generator
board 7.105.059 Р1 (3.093.354) and 1 KiB RAM 3.065.101. This supports
the base character display on this reference machine. Processor manual §8.4, pp. 32–33, describes
screen RAM and a 5×7 raster and points to a separate 5.104.144 ТО.
We have the schematic. The [БОСИ album](#additional-museum-scans) carries a different assembly
number. The dedicated 5.104.144 technical description remains unverified.

Drawing 3.093.354 Э3 and its parts list identify D18, D19, D20
and D16 as К155РЕ21, К155РЕ22, К155РЕ23 and К155РЕ24 respectively.
[Лебедев, Знакогенератор на микросхемах ПЗУ](https://www.computer-museum.ru/books/radio/mrb1152.pdf#page=154)
describes the character generator built with these ROMs. The board
receives seven address bits from 3.065.101. We have no dump of these
four chips and no evidence of a separate executable display program.
DAC uses the [shared character generator](bosgi.md). Check the
mask tables against this board’s wiring and photographed characters.

## Keyboards of an early and a later 1256

A contributor photographed both keyboards on 22 December 2026. The labels
read Искра-007·30, 1982, and Искра 007·30М1, 1989, month 05. The contributor
assigns them to an early and a later 1256. The copies here are reduced,
turned upright and stripped of camera metadata.

* [007-30, whole](../captures/keyboards/007-30-whole.jpg)
* [007-30, label](../captures/keyboards/007-30-label.jpg)
* [007-30М1, whole](../captures/keyboards/007-30m1-whole.jpg)
* [007-30М1, label](../captures/keyboards/007-30m1-label.jpg)
* [Slide switch showing Т](../captures/keyboards/007-30m1-switch-t.jpg)
* [Slide switch showing В](../captures/keyboards/007-30m1-switch-v.jpg)
* [Close-up of the В](../captures/keyboards/007-30m1-switch-v-detail.jpg), cropped from a separate photograph supplied later
* [Keypad and end of the strip](../captures/keyboards/007-30m1-keypad.jpg)
* [Right side of the letters, S25 and S26](../captures/keyboards/007-30m1-letters-right.jpg)
* [Left side of the letters](../captures/keyboards/007-30m1-letters-left.jpg)
* [Right column and RESET plate](../captures/keyboards/007-30m1-right-column.jpg)

The [comparison](../firmware/keyboard.md#two-keyboards-in-photographs) lists
the differences.

[ТУ 25-01.1125-79](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=153)
shows that the М1 belongs to a machine with two modes. In change 13 of 1985
(document еГ2783-85), table 6 on sheet 17, scan 258, supplies system
execution 1 with processor 3.050.210-01 and keyboard 007-30М1,
еГ3.040.109-02. Executions 2–7 receive processor 3.050.210 and keyboard
007-30М, еГ3.040.109. Note 7 on sheet 20а, scan 264, replaces the pair in
exported execution 1 machines with 3.050.210 "работающим только в режиме
вычислителя" and the 007-30М. Scans 231, 253 and 318 require execution 1
"в режиме тренажера" to run the ALGOL 60 and FORTRAN IV subsets.
The specification does not mention the switch or its letters.

## Additional keyboard photographs

[Osta.ee lot 261751351](https://www.osta.ee/ru?fuseaction=item.info&id=261751351)
has nine photographs of a 1987 [Искра 007-31М](https://img-osta.ee/item/orig/8888/135348888.jpg).
The [overhead view](https://img-osta.ee/item/orig/8907/135348907.jpg)
shows the stagger, wide space bar, round numeric keys, red side columns
and two-row legend strip. See also the close-ups of the
[letters](https://img-osta.ee/item/orig/8904/135348904.jpg),
[keypad](https://img-osta.ee/item/orig/8900/135348900.jpg) and
[arrows and RESET](https://img-osta.ee/item/orig/8897/135348897.jpg).

Use these as visual comparisons. RUN, CLEAR, LIST, PRINT, LOAD and SAVE
in the row above the digits match S35–S40 in the 007-30 manual's
execution 2 column (Искра 126, §2.2). The photographs do not establish
electrical compatibility or BASIC support on the 1256. Keep execution 1
legends for П7 and execution 3 for the [trainer](trainer.md). The 007-30М1
above prints both sets.
