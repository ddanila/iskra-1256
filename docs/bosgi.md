# БОСГИ-1024 character display

[Run Д15 test 6](https://ddanila.github.io/dac/iskra-1256.html?program=factory-06)
or [compare the 96 character slots](https://ddanila.github.io/dac/iskra-1256/bosgi.svg).
Choose **Start manual display test** and press ПУСК four times. Each press
advances one pattern, from the 64-column alphabet and H fill to their
32-column counterparts. Reset after the second fill. **Restart & run**
also advances through the final X grid and sends ОСТАН.

## A moving silhouette in 4 KiB

Run `make night-verify` in a terminal at least 64 columns wide and 16 rows
high. [Night crossing](../software/night.txt) is an original silent П7
experiment. The moon and shore move one column for every two columns
of water and boat. Twelve 100-character strips supply the entire scene.
The program prints three rows at a time to stay under the 255-byte limit.

The [replay](../tools/night.py) checks every 60 × 12 view against the
strips, compares the circuit and functional logs, then shows whole frames
at the nominal intervals between home commands. The physical display
would receive characters successively. Neither the speed nor the appearance
of those partial updates has been measured on hardware.

## Circuit and evidence

The [terminal drawings](https://github.com/ddanila/iskra-1256-schematics/tree/40e49b3179ac1166a57a04dc1a2707f0773bb647/Терминал%20(БОСГИ))
and [processor manual](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=3)
§8.4 describe a character RAM and a 5×7 raster. [Programming appendix](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=681)
§2.2 specifies 64×16 and 32×8. Table 19, printed p. 158, gives the
codes, including the mirror of 00–7F at 80–FF. The core decodes this
mirror before acting on commands. The screen text has one character per cell,
including ¤ at 24, Ъ at 5F, Cyrillic В at 77 and a space at 7F.

The firmware sends display bytes to device 5 using command 9. The
immediate ready response and deferred wrap at the right edge
are functional approximations. The model exposes 1,024 cells with a
fixed stride of 64. Scrolling moves rows in memory. The implementation
preserves the observed editor and Д15 behavior including clear on mode
change. The physical counter sequence and cursor timing remain open.

3.065.101 supplies seven address bits to 3.093.354. The latter drawing
and its parts list identify the following chips. [Бирюков, pp. 98–100,
table 5 and figs. 122–123](https://djvu.online/file/8udgtpDlgDjuJ)
describes the standard connections and slot assignments.

| Code | Four left columns | Fifth column via D17 |
|---|---|---|
| 20–3F | D20 К155РЕ23 | D16 К155РЕ24 output 1 |
| 40–5F | D19 К155РЕ22 | D16 output 2 |
| 60–7F | D18 К155РЕ21 | D16 output 3 |

The [estimated masks](https://github.com/ddanila/dac-emulation/blob/4a634bcc/machines/iskra1256/bosgi.h)
use addresses 8 × slot + scanline, rows 1–7 from top to bottom. Row
zero is unused. Pin 12 supplies the leftmost dot. The active-low data
outputs share the first four columns. On 2.050.007, D2 accepts 4РС
through 1РС in parallel and 5РС serially, feeding D3.2.

* **60 Ю** uses the matrix printed in [Лебедев, p. 154](https://www.computer-museum.ru/books/radio/mrb1152.pdf#page=155).
  From top to bottom the lit dot masks are 17 15 15 1D 15 15 17 hex.
  The two spaces at 20 and 7F are documented blanks.
* **2A, 31, 36, 3A** are photographic estimates for the asterisk,
  one, six and colon. The six agrees with the previous approximation.
* **89 other slots** use approximations derived from DAC 1e829a1,
  including redrawn ¤ and Ъ. The drawings establish a circuit. No
  authenticated chip dumps or complete dot tables have been located.
  Gold in the atlas marks changes against that earlier DAC release.
* **19** is outside the three banks. Table 19 groups 10–1F as service
  operations. Остров сокровищ emits 19 for its five pirates. DAC
  retains the provisional diamond for this code and ignores 1F.

DAC displays five dots in an eight-dot pitch, using the manual's 2 mm wide
characters and at least 1 mm spacing as a guide. Twelve lines per cell,
underline on line 10, brightness, color and glow are presentation choices.
The text area is 230 by 150, as [explained below](#proportions-of-the-text-area).
The museum reference is a nonworking machine, so its photos cannot
calibrate lit phosphor. No simulated CRT oscillator drives CPU execution.

See the [sweep candidates](scanout.md#two-sweep-candidates) for the two board revisions.

## Proportions of the text area

Two pages of ТУ 25-01.1125-79, section 1.3.4,
give the working area of the CRT. An early page says 210 × 150 mm with
10% tolerance both ways. A revised page says 230 × 150 mm, with 10% either
way vertically and only 10% less horizontally. DAC uses the revised size.
A character is then 3.6 mm wide and a row 9.4 mm high, so two characters
side by side are narrower than one row is high.

The two photographs of working screens described below test this. For each,
run `python3 -m tools.bosgi_pitch PHOTO` with numpy and Pillow after `make bosgi`.
[The tool](../tools/bosgi_pitch.py) registers the characters, fits a
gently curved grid and removes perspective with the focal length.

| Photograph | Fit | Width to height | Angle between axes |
|---|---|---:|---:|
| Nzeemin, 2024 | flat | 1.47 | 85.1° |
| Nzeemin, 2024 | curved | 1.53 | 85.7° |
| Frolov | flat | 1.35 | 92.4° |
| Frolov | curved | 1.64 | 96.6° |

The 2024 result agrees with 230 × 150. The other photograph cannot decide.
Its text fills only the upper left part of the tube, and the answer moves
with the assumed curvature. Neither excludes 210 × 150 within tolerance.
A straight-on photograph of a full screen would settle it, see
[question 200](open-questions.md).

## Working screens

[Nzeemin, 24 November 2024](https://commons.wikimedia.org/wiki/File:Iskra_1256_computer_20241124.jpg)
shows an error and a successful multiplication. Download the
[3753 × 2933 original](https://upload.wikimedia.org/wikipedia/commons/7/76/Iskra_1256_computer_20241124.jpg)
and run `python3 tools/bosgi_photo.py /path/to/Iskra_1256_computer_20241124.jpg`
with Pillow installed. The script samples the green channel at 35
manually registered centers per character. At these centers the darkest
lit value is 228 and the brightest background value is 216. Threshold
222 separates them. These readings depend on the assumed grid and are
subject to bloom, perspective and lens distortion.

[Sergei Frolov’s 2592 × 1944 close-up](https://commons.wikimedia.org/wiki/File:Soviet_made_computer_ISKRA-1256%27s_display_with_internal_interpreter_in_progress.JPG)
shows all ten digits, Latin and Cyrillic text, arithmetic and an underline
cursor. The [museum gallery](http://www.leningrad.su/museum/show_calc.php?n=438)
includes a smaller copy of the same view. Both Commons photos display
64352 free bytes. This does not establish that the hardware revisions
match. Neither screen shows the entire repertoire.

## Verification

Run `make bosgi` for the SystemVerilog comparison. It shares the four
mask inputs with C and independently checks bank selection, open
collector outputs, fifth column, serialization and cursor comparison.
Both modes cover all byte values, with the service marker excluded from
the electrical comparison. These tests cannot authenticate estimated dots.
[Browser checks](../README.md#museum-browser-build) compare native and
WebAssembly raster output for the same cells.

## Configuration boundary

The [3.055.162 Э3 interface drawing](https://github.com/ddanila/iskra-1256-schematics/blob/6749c4c3f8a7d5751302bee5dd6a17efa2816667/Терминал%20(БОСГИ)/3.055.162%20Э3%20Блок%20интерфейсный.jpg)
shows the eight information lines at D5…D8 and separate state and
answer lines at contacts 30, 65 and 31. This distinction matters
when [RECORD sends a cassette command to the CRT](../firmware/trainer-block.md#two-reports-of-0143-in-one-record).
The CPU checks the low information bit after $0F. The model
leaves the input latch clear. Predicting that bit from the
drawing also requires the bus enable conditions and the
receiver state on П11. An answer on contact 31 alone cannot fix it.

Table 6 of 3.050.187 ТО (printed p. 21) assigns addresses 4–7 to
character CRTs and 16–19 to character/graphics CRTs. The functional
diagram labels a separate graphics path. Drawing 5.104.144 Э3 shows
the second interconnect absent on 5.104.144 and lists 5.282.360 on
5.104.144-01. The collection includes 5.282.359. Neither the installed
variant nor a pixel protocol follows from these labels alone. Only
device 5 is active. Seek 5.104.144 ТО, 5.282.360 Э3, and a trace of a
known program before implementing an additional device.
