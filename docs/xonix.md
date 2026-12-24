# Xonix on the standard machine

[К С О Н И К С](../software/xonix.txt) is a game for a 4 KiB Искра-1256
with the П7 interpreter, its keyboard and its display. Leave the land,
draw a trail through the sea and return. Everything the enemies cannot
reach becomes land. Xonix (1984) for the IBM PC and Qix (1981) before it
gave the idea.

| Key | Action |
|---|---|
| 8, 2, 4, 6 | Go up, down, left or right until land |
| 5 | Stop |
| ПУСК | Start a new game |
| ОСТАН | Leave the game |

Three quarters of the sea finish a level. Level n has n enemies, at most
four. You lose one of three lives when an enemy touches the trail, when
you walk into an enemy or your own trail, or when the trail passes 54
cells. The player then walks back along the trail, which disappears.

## The field

The field has 26 × 13 cells of two characters each. П7 keeps every row in
one string, `::` for land, two spaces for sea, `++` for the trail and `()`
for an enemy. A character on the screen is the state itself, so a step
compares two characters and prints four.

A larger field does not fit. The trail and the list of sea spans share
three strings of 54 bytes, which sets the longest trail.

П7 stores the absolute value of a negative number in an integer register.
A step above the top edge would become a step down. The program tests the
sum before it stores it.

## Capture

Filling the enclosed side directly would need to know which side that is.
The program does the opposite. It starts at each enemy, records the
horizontal spans of sea it can reach, makes the whole field land and puts
those spans back. A span grows by two cells at a time while it can, because
comparing a long slice costs little more than comparing a short one.

Enemies take turns, one step for each step of the player. The speed of the
game therefore stays the same on every level, and each enemy gets slower
as others join. An enemy is not drawn after a capture until its next step.

## Speed

These are [nominal times](functional.md#continuous-execution) from
`make xonix-bench`. Nobody has measured them on a real machine.

| Work | Time |
|---|---:|
| Step, median and 99% | 0.11 and 0.18 s |
| Capture, lost life or new level | 0.4–3.7 s |

At least 378 bytes remain free during play.

## Verification

`make xonix-test` plays random games on several levels and follows them in
a separate Python model that captures cell by cell. The model takes one
turn for every keyboard poll and compares the whole screen at the end.
`make xonix-verify` repeats a short session on the circuit model.
`make distribution PROGRAM=xonix` builds the
[typing guide and tape files](distribution.md).
