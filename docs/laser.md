# Laser and mirrors on the standard machine

[Лазер](../software/laser.txt) is a puzzle with mirrors for a 4 KiB
Искра-1256 with the П7 interpreter, its keyboard and its display. Turn
the mirrors until the beam lights every target at once. Deflektor (1987)
and similar games gave the idea. The levels and rules here are its own.

| Key | Action |
|---|---|
| 6, 4 | Next or previous mirror in reading order |
| 2, 8 | The same, starting a row below or above |
| 5 | Turn the mirror |
| ПУСК | Build a new layout, or the next level after `ГОТОВО!` |
| ОСТАН | Leave the game |

The beam enters at `>` and stays on. Walls `###` and the edge stop it.
`( )` is a target and `(*)` a lit one. `НОРМА` is a number of turns that
always suffices. Another way can be shorter.

## The board

A cell is one byte that holds both its thing and its light. Each thing has
four values, with the beam absent, across, down or both. Adding 3 or 6
lights a cell and subtracting puts it out. The value is also the place of
its three characters in a table. The display has no vertical bar, so a
beam going down is `!`.

A beam from the edge never enters a loop, because every step can be
followed backwards. It can hit a mirror on both sides. The program keeps
the direction of the first hit for each mirror. A turn takes the light off
from there, turns the mirror and draws the new way.

## Levels

The program sends a beam across an empty board, puts mirrors and targets
in its way, then turns mirrors at random. The original positions are
therefore a solution. It ends with a target, so the whole path matters.
Walls and spare mirrors go to cells which that path does not use. A layout
that the random turns leave solved is replaced.

The next number comes from A → 21A mod 99991. The first value counts
keyboard polls until you press ПУСК. Level n has n + 2 mirrors on the
path, at most twelve. It gets fewer when the beam leaves the board early.

## Speed

These are [nominal times](functional.md#continuous-execution) from
`make laser-bench`. Nobody has measured them on a real machine.

| Work | Time |
|---|---:|
| Building a level | 4–8 s |
| Turning a mirror without light | 0.15 s |
| Turning a mirror in the beam, longest in the sample | 2.0 s |
| Choosing a mirror, median and longest | 0.4 and 1.4 s |

Long beams on high levels can take over 3.6 s. The machine keeps one key
pressed meanwhile. At least 296 bytes remain free during play.

## Verification

`make laser-test` repeats the generator's draws in a separate Python
model, traces the beam from the edge after every key and compares the
whole screen. It plays solutions, random keys and chosen cases such as a
target that loses one of two beams. `make laser-verify` repeats a short
session on the circuit model. `make distribution PROGRAM=laser` builds the
[typing guide and tape files](distribution.md).
