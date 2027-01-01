# A dungeon on the UnHarvard card or in the ROM

[Подземелье](../examples/fast/games/dungeon.fast) is a game in compiled [FAST](fast.md) for an
Искра-1256 with the [UnHarvard card](unharvard.md) and 16 KiB of data RAM. It also fits into the
ROM of П7, for a machine without the card. Six random levels lie below each other. You see them from inside, and on the last one a dragon guards the crown.
Nothing moves until you press a key.

```text
#########.                                            .#########
############..                                    ..############
###############.         //           \         .###############
################I###%%%II  (()    (()) II       I###############
################I###%%%II     //\\     II       I###############
################I###%%I%%\\  HHHHHHH  /---------I###############
################I###%%I%%I:\\HHHHHHH//--##-..I##I###############
################I###%%0====== IIII  =====00""I##I###############
################I###///  ((===IIII====)  \\\\I##I###############
################I###III .((===IIII====) .IIII . I###############
################I##"WW. . . . IIII  . . . .WW . I###############
###############". . . . . .00=======00. . . . . "###############
############"". . . . . . .III    IIII. . . . . . ""############
#########". . . . . . . .LLLLI. . IILLL . . . . . . . "#########
ЭТАЖ 5 ЖИЗНЬ 60 СИЛА 4 ЗОЛОТО 21
```

| Key | Action |
|---|---|
| 8, 2 | Half a step ahead or back |
| 7, 9 | Half a step to the left or right |
| 4, 6 | Turn by a sixteenth of a circle, with a picture from halfway |
| +, − | Look up or down by two rows, three times at most |
| ПУСК | Strike at what stands in the middle of the picture |
| 5 | The map of what you have seen |
| 0 | Wait |
| 3 | Put the game off and keep it on a second cassette |

Monsters move after every whole step, and after each strike or wait. They come closer when they
are fewer than eight steps away, and each strikes when it is beside you. Looking up or down takes no time. What you have killed
stays on the floor, and you can walk over it. Walk into a door to open it. Monsters open
doors too, and you hear it. Nobody gets past a pillar or a barrel. A potion gives 20 points of life, and
a sword makes every blow stronger. The number that you type at the start decides the whole
dungeon, so the same number and the same keys give the same game.

## Play it

```sh
make fast-tools
python3 -m tools.fast build examples/fast/games/dungeon.fast --target unharvard --kib 16 -o build/fast/dungeon
```

The cassette is in `build/fast/dungeon.tap`. The [compiler on the Iskra](unharvard.md#compile-fast-on-the-iskra)
makes a cassette of its own from the same source in 90 s, without the time of the tape drive:
`python3 -m tools.fast.dungeon -o build/fast/dungeon-iskra.tap`. Both versions show the same
characters for the same keys, and each goes on with a game that the other one has put off.

| Measured over a whole game | Python compiler | On the Iskra |
|---|---:|---:|
| A step, a blow or a wait, mean | 0.24 s | 0.30 s |
| A turn with its two pictures, mean | 0.41 s | 0.51 s |
| The longest of all, a door that opens | 0.71 s | 0.83 s |
| Building the six levels | 5.0 s | 9.9 s |

### In the place of П7

```sh
python3 -m tools.fast build examples/fast/games/dungeon.fast --target rom --kib 16 -o build/fast/dungeon-rom
```

`build/fast/dungeon-rom.bin` holds 16 KiB for the program ROM. П7 is gone then, and the game
begins when power comes on. It plays as the one on the card does, character for character and
just as fast. Only a game that you put off needs a cassette.

All four parts of the program are in the ROM together. One after another they would be a little
too long for it. They fit because what they have in common is there only once.

## The view

One ray for each of the 64 columns looks for a wall. A ray crosses the plan from one line to the
next, and the program keeps how far it goes between two lines of each kind. These lengths are
ready for all columns and for 8 of the 16 directions. The others only change a sign. So a ray
costs additions and comparisons, and its only products are two with a number below 17.

A wall that runs north and south is `#`, and one that runs east and west is `=`. Farther away they
become `%` and `:` or `+` and `-`, then `.`. `I` marks where another piece of wall begins, and `Ш`
is a door. The height of a wall goes by half a row: `.` is such a half at its top
and `"` one at its foot. The rows of the floor get denser towards the player, and every second
stripe of it is lighter. Each row of the display shows the floor at a fixed distance, so walking
only changes which stripe it shows. The picture also goes up and down by a row with every half a
step, and a blow shakes it.

A turn first shows the view from halfway. That needs no more rays. The left half of this picture
has those of the direction on the left, about ten columns farther right there, and the right half
those of the direction on the right. So walls and monsters move half as far at a time, for the
price of one more picture.

Most rows of characters have only walls and go straight to the display. Only a row with a
monster or a thing is put together in RAM first, which takes longer. Gold, barrels
and stairs lie on the floor and lamps hang from the ceiling, so each of them costs only its half
of the picture.

The ceiling of a hall is twice as high. A ray that crosses the edge of such a ceiling notes how
high the wall above the edge begins and ends. An edge in front hides what is higher behind it.
Only the rows above the horizon need this, and only if the view has a hall.

A door sinks into the floor. That is the new picture, drawn from top to bottom as always, with a
pause after each row.

A look up or down needs no rays either. The program keeps 26 rows in mind and shows 14 of them,
so the horizon moves. What is very near is higher than the display, and only a look down shows
its feet. The same pictures serve for what is dead, upside down and half as high.

The ray leaves the number of the picture in every place that it crosses. That tells the program
which monsters it has to draw, and the map what you have seen. A monster is a picture of 16 by 16
characters that gets wider and higher as it comes closer. Each column remembers how far its wall
is, so a monster can stand half behind a corner.

## Three programs and an end

The program is longer than the 8 KiB of the card, so it consists of four
[segments](fast.md#segments): the title with the pictures, the builder, the game and the end. The
tape only runs forward while you play. All levels are in data RAM from the beginning.

The levels are passages dug at random, with some walls taken out and two high halls
with a pillar. Barrels stand where a passage ends, doors where it goes straight on, and lamps hang
where passages meet. The stairs are as
far from the start of a level as they can be, and the next level begins below them. A game on a
second cassette keeps what you have changed and the number of the dungeon. The builder makes the
walls again from that number. Which doors are open is kept in a row of the map that nobody sees.

## Can every dungeon be finished?

A [test player](../tools/fast/dungeon.py) reads the level from the data RAM and presses keys as
anyone else would. It takes what it finds, lets monsters come near and drinks when its life gets
low. This command plays the first 300 dungeons:

```sh
python3 -m tools.fast.dungeon 0 300
```

It reached the crown in all of them, in 299 at the first attempt. An attempt that fails is
followed by one that drinks and waits at other moments. This says nothing about the numbers that
were not tried. Earlier versions showed why such a player is worth having. A wrong end of the
digging left a wall at the start of some levels, and with stronger monsters the last level could
not be won in some dungeons.

The [tests](../tests/test_fast_dungeon.py) play whole games in both versions and compare the
beginning of one with the circuit model. The game has not run on the Verilog model or on a real
machine.
