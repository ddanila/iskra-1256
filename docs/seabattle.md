# Sea battle on the standard machine

[Морской бой](../software/seabattle.txt) is the classic paper game on two
10 × 10 fields, for a 4 KiB Искра-1256 with the П7 interpreter, its keyboard
and its display. You play against the machine. The listing is new. A
[2014 film](games.md#games-on-a-2014-film) shows an older game of this name
with a 5 × 5 field, whose program we do not have.

| Key | Placing ships | Battle |
|---|---|---|
| 8, 2, 4, 6 | Move the brackets | Move the brackets |
| 5 | Put the ship down, reaching right | Fire |
| 0 | Put the ship down, reaching down | |
| ПУСК | Let the machine place the rest | New game, once this one is over |
| ОСТАН | Leave the game | Leave the game |

Each side has one ship of four cells, two of three, three of two and four of
one. Ships are straight and never touch, not even at a corner. The machine
ignores a position where a ship does not fit. You shoot first. A hit gives
another shot and a miss passes the turn. The line under each field shows the
last shot at it and the number of ships afloat.

`#` is your ship, `X` a hit, `Ж` a sunk ship and `.` water. The water around
a sunk ship is marked for you, since nothing can be there. If the machine
wins, it shows the ships that you did not find.

## How the machine plays

The machine keeps to what a player could know. It asks only whether it has
already fired at a cell or marked it as water.

It first tries the 25 cells on every fourth diagonal, in random order. A ship
of four cells always covers one of them. Then it adds the diagonals between
them, which catch every ship of three and two, and the other cells come last.
It moves on early when the ships that need a finer search are the only ones
left. Each game mirrors the pattern or not at random, so no cell is safe in
every game.

After a hit it tries the four neighbours in turn from a random side. A second
hit gives the direction, and it then fires at either end.

## One byte for a cell

A field is one string with a border on each side, so neighbours are always
1 or 11 characters away. One byte per cell holds the ship number, water,
water beside a ship, a shot or the border. A first draft kept ships and shots
apart and needed 1152 bytes of strings. The listing fitted in 4 KiB but
stopped with error 20 when it ran. This version needs 544.

Two mistakes from the drafts are easy to repeat in П7.

- `А18+А19/11INT*16` applies INT to 11 alone. Horizontal ships got one life
  too many and never sank. The division needs its own brackets.
- The water around a ship at the edge must not overwrite the border. When it
  did, the machine fired outside the field.

The next random number comes from A → 21A mod 99991. The first value counts
keyboard polls until you press ПУСК.

## Speed

These are [nominal times](functional.md#continuous-execution) from
`make seabattle-bench`. Nobody has measured them on a real machine.

| Work | Median | Longest in the sample |
|---|---:|---:|
| Move the brackets | 0.13 s | 0.14 s |
| A shot, with the reply after a miss | 0.55 s | 1.7 s |
| The machine places its fleet | 4.0 s | 4.8 s |
| The machine places yours | 4.7 s | 5.4 s |

## Verification

`make seabattle-test` plays complete games and checks the display after every
key. A separate Python referee checks both fleets, each result, the turns,
the marked water, the ship counts and the winner. Its players place ships by
hand or leave that to the machine. They fire in rows, at random or with
knowledge of the enemy field, so that both sides win.

The [typing guides](distribution.md) page covers the circuit replay and
tape files.
