# Junkyard on the standard machine

[С В А Л К А](../software/junkyard.txt) is a robot chase for a 4 KiB
Искра-1256 with the П7 interpreter, its keyboard and its display. You have
no weapon. Make the robots run into each other or into scrap. The idea
comes from Robots, a chase game known from Unix. The listing is new.

| Key | Action |
|---|---|
| 1–4, 6–9 | Step in eight directions, as on the number pad |
| 5 | Wait for one turn |
| 0 | Jump to a random free cell |
| ПУСК | Start a new game |
| ОСТАН | Leave the game |

`[]` is you, `()` a robot and `##` a scrap heap. After each of your turns
every robot takes one step straight towards you, diagonals included. Robots
that meet become a heap, and a robot that walks into a heap is lost. You
cannot enter a heap. One robot that reaches you ends the game, and `**`
marks the place.

Level n has 2n + 2 robots, at most 16. You begin with two jumps and gain
one for each new level. A jump never lands on a robot or heap, but it can
land beside a robot. A lost robot scores 10 points, or 20 when you waited.

## Moving at once

All robots should move at the same time, yet the program moves them one by
one. A robot must notice another that has already arrived in a cell, and
ignore one that is about to leave it. The program therefore stores moved
and waiting robots with different codes. The display ignores the top bit
of a character, so both look like `()`. The two codes change places on
every turn.

Printing each robot took half of the time in the first version. Now they
only move in memory, and the program prints the whole field at the end. A
row string ends with the codes that lead to the next row. П7 breaks a line
after 255 characters from one ПЕЧАТЬ, so four statements share the work.

## Scrap on the field

Each level starts with eight heaps. Without them the first levels are the
hardest, because a few robots seldom meet. In a simulation, a player that
looks three turns ahead cleared the first level in 72% of games without
heaps and in 90% with eight.

The next random number comes from A → 21A mod 99991. The first value counts
keyboard polls until you press ПУСК.

## Speed

These are [nominal times](functional.md#continuous-execution) from
`make junkyard-bench`. Nobody has measured them on a real machine.

| Robots | Median turn | Longest in the sample |
|---:|---:|---:|
| 4 | 0.40 s | 0.48 s |
| 8 | 0.54 s | 0.66 s |
| 12 | 0.69 s | 0.89 s |
| 16 | 0.85 s | 1.09 s |

At least 594 bytes remain free during play.

## Verification

`make junkyard-test` plays random and careful games on several levels and
compares every final screen with a separate Python model. The model takes
its random draws from the number of keyboard polls in the trace.
`make junkyard-verify` repeats a short session on the circuit model.
`make distribution PROGRAM=junkyard` builds the
[typing guide and tape files](distribution.md).
