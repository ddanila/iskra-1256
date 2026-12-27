# Four games from photographed Iskra printouts

Four playable listings restored from eleven photographs of numbered paper
printouts, with the readings and additions that each needed. The
photograph timestamps are in 2025. The original authors, dates and
machine serial number are unknown. The dialect matches the standard П7
interpreter, which runs all the game logic here.

The [source manifest](games.sha256) identifies the files. The originals
contain location metadata and stay in the local archive outside Git.
To verify a copy, run `shasum -a 256 -c /path/to/docs/games.sha256` in
the directory containing the eleven photographs.

Each source file uses one keyboard statement per line up to СЧЕТ.
A leading # enters a program line. The first line of the file is a credit,
so printed statement n is on line n + 1 through the last surviving one. Text after
СЧЕТ is our replay. We normalized spacing, Cyrillic and Latin lookalikes,
line wrapping, subroutine numbers and faint punctuation. The photos are
the primary evidence for exact typography. Regression results below describe
the emulator. Only Очко is also known from [a film of the machine](#games-on-a-2014-film).

On the command line, use `make play PROGRAM=ochko` or another name below.
The native console accepts raw contacts such as `@06` for a single 6
without ПУСК. In DAC, **Start game without sample inputs** begins at the
first prompt. Browser timing is a host choice.

## ochko

[Очко — игра интеллектуалов](../software/ochko.txt) · 4 KiB ·
[Play in DAC](https://ddanila.github.io/dac/iskra-1256.html?program=ochko)

IMG_20250629_152728, 152816 and 152859 cover lines 1–153.
The fold crosses the joke on line 90, so that phrase is an editorial
reading. A tear covers a few letters in the middle of line 139. The strings
on 119 and 139 continue on a second paper row. We pad the first row to 64
characters, which puts the second one on its own CRT row. The card
generator, dealer rule and accounting come from the listing.

The [film](https://www.youtube.com/watch?v=HrmktjO4nE4&t=750s) shows the same program loaded from cassette. The
player enters 212432255, ДА, a bet of 100 and cards 2, 4, 5, 9 and 2. The
machine answers 4, 8, 11, 18 and 27 points. Our listing gives the same five
totals and closing messages, which checks the card generator against
hardware. The [regression](../tests/test_media.py) replays that hand. Line
118 really says ПЛАЧТЕ, on the paper and on the screen.

Enter a seven-digit seed, ДА and a bet. Give a number from 1 to 36 to
draw, or 0 to stand. With 1234567, ДА, 25, 1, 0, the player stands on six,
the dealer busts and the player wins. ДА reveals a bank of 475.00 on the
next hand. НЕТ exits.

## pong

[Two-player table tennis](../software/pong.txt) · 4 KiB ·
[Play in DAC](https://ddanila.github.io/dac/iskra-1256.html?program=pong)

IMG_20250629_152523 and 152554 cover 1–97. The name is descriptive.
Line 25 uses the sign-change key in 2ЗН for the reverse flight.
At 68 and 70 we enter the printed #--# as HEX(232D2D23). A string can also
hold the sign itself through [contact $93](compatibility.md#vocabulary-drill-1990). We preserved the
serve order, changing sides every five points and the looping victory
display from lines 92–96. Press ОСТАН to interrupt it.

Enter two names. Serve and return with the same button. Press as the ball
reaches the other goal. СЕЛЕКТ(17,1,1) and (18,1,1) bracket keyboard
interrupts. Line 14 loops without an ordinary input wait. Only for this
session the host offers a contact after 150,000 quiet instructions with the
keyboard armed and interrupts enabled. The browser allows a key during
flight and draws every 6,000 instructions with a 32 ms delay. These are
pacing heuristics. The terminal can serve with @01 but only the browser
supports a timed return. A miss produces 1 to 0. A return near column
53 followed by a miss at the other end produces 0 to 1.

## piton

[Питон и мыши](../software/piton.txt) · 8 KiB ·
[Play in DAC](https://ddanila.github.io/dac/iskra-1256.html?program=piton)

IMG_20250629_153048, 153109, 153136 and 153457 cover 1–182.
IMG_20251119_102254 repeats the middle section. The title ends outside
the frame. The mouse and game-over messages suggest the supplied ending
of the title. Lines 6, 34, 50, 51, 60 and 75 have cropped right edges
in one or more views. We inferred the direction table destination СА03,
matched the output expressions to 142 and 157, and supplied a short
farewell. The repeated line-feed bytes on 21 are counted from the string
offsets. The 4 KiB configuration reports error 20 during allocation.

**Lines 183 onward are new.** The photo ends after the tail arrays shift.
Our continuation reads the head coordinates, uses the surviving nine
direction pairs from 34 and writes the new head. The unseen П01 called
by line 105 is a return-only placeholder. Its original behavior on ПУСК
remains unknown. Use direction keys during play.

Press a key to begin. Steer Ж toward the digit before it counts down.
4 and 6 move left and right, 8 and 2 move up and down. Corners are
diagonal. 5 and 0 keep the direction. At the replay question, Н exits.
Tests exercise eating the first mouse, growth, replacement, a wall
collision and exit.

## bega

[Тараканьи бега](../software/bega.txt) · 4 KiB ·
[Play in DAC](https://ddanila.github.io/dac/iskra-1256.html?program=bega)

IMG_20250629_152554 shows the transition between games. 152635 ends
with the loop on line 72 and a line number 73 without legible code.
The decorative hash runs use stars. Several runner symbols at 14–23
and the folded text at 32 are uncertain. We used distinct symbols
and HEX for characters unavailable as ordinary keys. We normalized
the track to 52 cells, including the finish bracket.

**Lines 73 onward are a modern completion.** The surviving introduction,
lane setup and betting prompts call three missing subroutines. We supply
П200 for a seed and initial totals, П30 for cursor positioning and П15
for ticket accumulation. The new race uses a generator modulo 997,
moves each runner one to eight places per pass and reports the first
lane to finish in scan order. It counts winning tickets without inventing
cash payouts. The printed introduction describes anonymous players.
The completion totals tickets by lane and does not issue player numbers.

Enter a seed, a symbol or lane digit (0 for 10), a ticket count and 1
for another bet or 0 to begin. Seed 1256 gives lane 9, symbol <. Two
tickets on 9 and three on < produce five winning tickets. Seed 234
gives lane 1.

## Games on a 2014 film

[«Морской бой на военном компьютере»](https://www.youtube.com/watch?v=HrmktjO4nE4) (kokovin93, 24 minutes) shows
a working 64 KB machine dated 1986 loading games from its own cassettes.
The presenter also mentions paper documentation that they plan to scan. We
know of no published copy of the tapes. In a
[comment](https://www.youtube.com/watch?v=HrmktjO4nE4&lc=Ugw_FI3loUTtAHLsouB4AaABAg)
from about 2019 the film's author says the cassettes went to Moscow for
copying and were due back within months. The result is unknown. Another
commenter remembers bombing games and Президент, a political and business
simulation that filled one side of a cassette. The film gives rules and
messages but no listing except the first lines of Очко, so a version made
from it would be a new program. Row 202 of the
[open questions](open-questions.md) tracks the tapes.

| Game | From | What the screen shows |
|---|---|---|
| Замок | [8:50](https://www.youtube.com/watch?v=HrmktjO4nE4&t=530s) | Guess a four-digit code. The seed is an odd number of up to eight digits. The tape stops with error 46. |
| Range to target | [11:30](https://www.youtube.com/watch?v=HrmktjO4nE4&t=690s) | Asks for the distance to the target in kilometres. ОШИБКА 13 at `6 ПЕРЕХ П2`, a missing subroutine. |
| Очко | [12:30](https://www.youtube.com/watch?v=HrmktjO4nE4&t=750s) | A complete hand and the opening lines of the listing. |
| Tennis | [14:35](https://www.youtube.com/watch?v=HrmktjO4nE4&t=875s) | A court seen from above and numbered serves. Each serve takes a ball speed in m/s, an elevation and a deviation angle. ОШИБКА 13 at `250 ПЕРЕХ П17`. It is unrelated to [pong](#pong). |
| Морской бой | [16:00](https://www.youtube.com/watch?v=HrmktjO4nE4&t=960s) | Played to the end. Each side hides four single-cell ships on a 5 × 5 field numbered from 0 to 4. A hit earns another shot. |
