# Chess on the Iskra-1256

There are two new chess programs for the П7 interpreter.
[Шахматы](../software/chess.txt) uses a machine expanded to 64 KiB.
[A small version](../software/chess4.txt) fits the standard 4 KiB.
We know of no earlier chess program for this machine.

At the menu, 1 plays White and 2 plays Black. The large program then asks for
a [level](#choose-a-level). After that:

| Key | 64 KiB | 4 KiB |
|---|---|---|
| Arrow keys ← ↑ ↓ → | Move the `[ ]` cursor | |
| ПУСК | Pick up the piece in the cursor, then put it down | New game |
| Letters A–H, digits 1–8 | Type a move: `E2E4` or `5254` | Type a move: `5254` |
| 0 | Cancel a move that you have begun, or take the last one back | Take the last move back |
| 9 | Change sides. The machine moves for the side you leave | The same |
| СБРОС | New game | |
| ОСТАН | Leave the program | Leave the program |

A piece that you have picked up blinks. Pick it again to put it back, or pick
another of your pieces instead. The cursor waits on the square that the
machine has just moved to, and `+` marks the square that it left. The letters
need no shift: А, В, С, Е and Н look like A, B, C, E and H, while D, F and G
share the keys of Д, Ф and Г.

In digits, a move is the file and rank of each square, so `5254` is e2–e4.
Castle by moving the king two squares. ПУСК also chooses the queen when a pawn
reaches the last rank of the large program. Your side is always at the bottom,
and `*` marks a black piece. The letters are П pawn, К knight, С bishop,
Л rook, Ф queen and КР king.

| | 64 KiB | 4 KiB |
|---|---|---|
| Check, mate, stalemate, en passant | Yes | Yes |
| Castling | Yes | No |
| Promotion | Any piece | Queen only |
| Draws by repetition, 50 moves or bare kings | Announced | You must notice them |
| Refused move | НЕЛЬЗЯ and a bell | The question mark returns |
| Openings | 36 lines and a tree of replies | None |

Castling would need about 800 bytes, and the small program leaves about 40.

## Choose a level

The rating and the waits stand beside each level on the screen of the Iskra.

| Key | Level | Rating | Typical wait | Nine in ten under | Longest seen |
|---|---|---:|---:|---:|---:|
| 1 | Quick, БЫСТРО | 1250 | 32 s | 1 min 28 s | 3 min 3 s |
| 2 | Strong, СИЛЬНО | 1350 | 1 min 40 s | 2 min 47 s | 4 min 54 s |
| 3 | Deep, ГЛУБОКО | 1425 | 2 min 11 s | 6 min 28 s | 8 min 49 s |
| | The 4 KiB program | 850 | 54 s | 1 min 55 s | 3 min 35 s |

The rating is an estimate on the scale of chess engines, for games from the
usual start with the opening book. The small program has none. The rating is good to about 65 points either way.
The waits are [nominal](functional.md#continuous-execution) times of the
original machine, from the same games. Nobody has measured them on a real one.
Moves from the book take about 7 seconds and are left out. A viewer that runs
faster than the Iskra shortens every wait.

Quick suits a game in one sitting. Strong needs a minute or two for almost
every move. Deep usually takes little longer, because it often confirms its
first choice at once. But one move in ten holds it for more than six minutes.

## How strong they are

The listings themselves played these games on the emulator, through their
keys and screens. The rival is Stockfish 19 held to its lowest rating, 1320,
with 30 ms for a move. Most games begin after six random half-moves, so that no
two are alike, and each opening is played with both colours. The brackets hold two
standard errors.

| Program | Rival | Games | Won, drawn, lost | Difference |
|---|---|---:|---|---:|
| 64 KiB deep | Stockfish 1320 | 120 | 67, 5, 48 | +55 [−6, +121] |
| 64 KiB deep, normal start with its book | Stockfish 1320 | 120 | 77, 2, 41 | +108 [+45, +178] |
| 64 KiB strong | Stockfish 1320 | 120 | 56, 1, 63 | −20 [−85, +43] |
| 64 KiB strong, normal start with its book | Stockfish 1320 | 120 | 63, 6, 51 | +35 [−27, +99] |
| 64 KiB quick | Stockfish 1320 | 120 | 34, 5, 81 | −144 [−218, −81] |
| 64 KiB quick, normal start with its book | Stockfish 1320 | 120 | 48, 2, 70 | −64 [−131, −2] |
| 64 KiB quick | 64 KiB strong | 60 | 9, 20, 31 | −134 [−217, −63] |
| 4 KiB | Stockfish 1320 | 120 | 8, 1, 111 | −447 [−638, −351] |
| 4 KiB | 64 KiB quick | 80 | 3, 11, 66 | −370 [−507, −286] |

**With its book the deep level is near 1425, the strong level near 1350 and
the quick level near 1250. The 4 KiB program is near 850.** This is the scale
of chess engines. It does not translate into a FIDE rating, and nobody has rated these programs against people. The
figure for the small program is an extrapolation from few wins.

## How the large program thinks

The quick level looks at each of its moves and then at captures alone. The
strong level then adds every reply. Both stop taking up new moves once 100
positions have been expanded. Captures stop after four half-moves. A capture
that loses material on the next move is skipped.

The deep level also begins with the quick look. It then goes straight to the
favourite and tries every reply and every answer to it. If the favourite is
worth at least as much as it seemed, the machine plays it. Only otherwise does it look at the
other moves as deeply. After 295 positions it stops and plays the best move
found so far.

A copy of the search written in C tried other plans against the same rival.
Doing the strong level's step in between, or looking deeply at a short list of
moves, was no stronger for its time. Thinking during your turn would help
little, because the program foresees only a quarter of the moves. Values that
follow the position, for passed pawns or open files, gained about ten points
on the two faster levels. That is within the error, so they were left out.

Each square has a value for each piece at three stages of the game. The
values come from [PeSTO](https://www.chessprogramming.org/PeSTO%27s_Evaluation_Function)
by Ronald Friederich, scaled so that a piece on a square fits in one byte.
A move then changes the total by one lookup for each square it touches.

Three things made it fast enough for an interpreter that takes 2 ms to add.

- **Two boards in one array.** Black's view is stored beside White's, turned by
  180°. A square s in one is 289 − s in the other. One set of routines plays
  both sides, and one cell tells an own piece, an enemy, a gap and the edge.
- **A threshold.** A move is stored only if its gain could still matter. Most
  captures late in the search never reach the list.
- **A routine for each direction.** Unrolling the rays of the bishop, rook and
  queen costs memory that this machine has, and saves a call at each step.

Trying the reply that refuted the last move first is a common trick. Here it
made the search 4 to 8% slower, since the best capture is already first.

A bare king is hunted with other tables. They reward driving it to a corner
and bringing the own king close, and the search always looks two moves ahead.

## The opening book

Two books take most of the memory. The first holds 36 well-known lines of ten
half-moves, and the machine picks one at random. Real opponents soon leave
them. The second book is a tree that starts wherever those lines end. It holds
one reply to each of the likeliest moves. [The builder](../tools/chess_book.py)
takes the replies from Stockfish and expands the likeliest positions first.

An entry is five bytes: three from a hash of the digits typed so far and two for the
squares. Another hash picks one of 26 routines. That routine writes its entries
into strings that the search will need later, so the book is held only once.
A reply from the book takes about 7 seconds.

In a copy of the search written in C, 300 games from the normal start for each
row gave these differences from Stockfish at 1320. The brackets hold two
standard errors.

| Openings, strong level | Difference |
|---|---:|
| No book | −100 [−143, −60] |
| 36 lines | −20 [−60, +20] |
| 36 lines and a tree of 3311 replies | +5 [−35, +44] |
| A perfect move for the first six turns | +81 [+42, +123] |

The short lines clearly help. The step from them to the tree is within the
error. The last row shows what a much larger book could reach.

## How the small program thinks

It tries every legal move and subtracts the best capture that the enemy then
has. If the captured piece was defended, the capturer is counted as lost. The
best candidates are also checked for mate and stalemate. One routine finds
the moves for all of this and calls a different visitor each time. The board
is a string of 120 characters with a border two rows deep, because a knight
can jump over one.

## Mistakes worth knowing

- The keyboard drops a key pressed while the program draws. At four presses a
  second the cursor lost a quarter of them. The program now asks for the next
  key as soon as it has read one, and the keyboard holds it during the drawing.
- The editor accepts П0, but СЧЕТ then stops with error 17. Routines are
  numbered from 1.
- `(А05-(А05/А03)INT*А03)` with four-byte numbers fails for 2859 and 22. The
  quotient 129.95 is kept to four digits as 130. The opening book then waited
  for line 0 and never moved. The count is now kept below 97.
- The program once remembered positions for only 53 half-moves after a capture
  or a pawn move. In a long ending it then missed a threefold repetition. It
  now keeps all 100 that the 50-move rule needs.
- When every move loses to mate, the deep search rejects them all. The program
  must then keep the favourite from the quick look. An early version played
  the last move that it had tried, and that move was illegal.
- П7 names the numbers А00 to А31 only. The editor refuses a line with А34, so
  the first deep level ran without its limit.
- The square a1 has index 21 in the small program, and a knight there looks at
  index 0. That is error 34 and not a border.
- After a pawn's double step the right to take en passant belongs to one side.
  Looking ahead, the small program briefly gave it to both.
- П7 drops a line with a label above М15 and continues. Compare the free count
  or list the program after typing it.

## Moves in machine code

The [move generator in FAST](../examples/fast/chess/moves.fast) is the first
part of a chess program for a replacement ROM. It knows every rule of
movement, including castling, en passant and all four promotions. It cannot
choose a move yet.

```sh
python3 -m tools.chess_fast
```

The command counts every line of play to a fixed depth from positions known
to expose faults, and compares each total with python-chess. It then checks
the move count in 200 positions from random games. On the nominal clock the
program makes, checks and takes back 760 to 1160 moves a second, depending on
the position. At about 35 moves a position, that is some 28 positions a second
with all their moves. The deep level above expands 295 in a little over two
minutes, or about two a second, and judges them as well. A search in machine
code should therefore gain something over ten times in speed, less the cost
of judging a position.

The code takes about 2 KB of the 16 KiB ROM. It uses six of the sixteen
256-byte pages of a 4 KiB machine, besides the variables in the first. Three
choices suit this processor:

- The board has a border, so a step off the edge reads as a blocked square
  and needs no separate test.
- The processor can test a bit against a constant but not against a
  variable. Adding a number that depends on the side to play moves the color
  of the enemy into one fixed bit.
- A page gives the direction between any two squares. After a quiet move only
  a line from the king through the square just left can have opened, so most
  moves need one lookup to prove that the king is safe.

Add `--fen`, `--depth` and `--profile` to see which source lines take the time
in one position.

### What the search could reach

The search itself exists only as a [copy in C](../cosim/chess_search.c). It
keeps the board as the FAST program does and charges each operation the time
that the Iskra needs. The charges for making moves are fitted to the FAST
program and match its time within about 6%. Those for judging, sorting and
remembering positions are estimates from similar FAST statements.

```sh
python3 -m tools.chess_search check
python3 -m tools.chess_search match 500 10 tempo=0 vs tempo=3
python3 -m tools.chess_search rate 100 30
```

The first command checks the rules and shows the fit, the second plays two
versions against each other and the third plays Stockfish 19 at 1320, or at
the rating given with `--level`. The conditions are those of the
[table above](#how-strong-they-are), without a book.

| Time for a move | Stockfish | Won, drawn, lost | Difference |
|---|---:|---|---:|
| 10 s | 1320 | 166, 5, 29 | +291 [+232, +368] |
| 10 s | 1600 | 54, 39, 107 | −94 [−142, −50] |
| 30 s | 1320 | 184, 3, 13 | +443 [+367, +567] |
| 30 s | 1750 | 61, 35, 104 | −76 [−123, −31] |
| 30 s, every estimate doubled | 1320 | 175, 8, 17 | +372 [+307, +466] |
| 120 s | 1320 | 111, 4, 5 | +483 [+386, +686] |

The two opponents disagree by about a hundred points, and the closer match is
the better guide. It puts the copy near 1500 at ten seconds and 1670 at thirty.
The deep П7 level scores +55 against 1320 and usually takes over two minutes.
These figures are forecasts until the FAST program plays the games itself.

The best search is also a simple one. It deepens one half-move at a time,
follows captures to the end, looks one half-move further after a check,
remembers 128 positions and tries two earlier refutations first. At ten or
thirty seconds a move it sees three to four half-moves ahead. In 540 games at
thirty seconds, leaving out the further look after a check cost 59 points and
leaving out the refutations cost 30.

The common ways to skip unpromising moves gained nothing certain. Looking less
deeply at late moves lost 30 points at thirty seconds. Passing a turn changed
nothing measurable at 10, 30 or 120 seconds.

Every value of a man must fit a byte. With a scale that let a queen on a good
square wrap to zero, the same search scored only +44 at ten seconds, and it
still played sensible chess. The copy now stops if a value does not fit.

## Verification

`make chess-test` plays complete games with
[python-chess](https://python-chess.readthedocs.io/) as the referee. It
presses the keys and reads the screen, so it checks the whole board after
every move, each move of the machine and the result announced. It enters moves
with digits, letters and the cursor in turn. A list of
special positions covers castling, en passant, promotion, pins, mate and
stalemate, each with moves that must be refused. Other games stay in the
opening book for as long as it has a reply, and compare each one. Positions
where every move loses and draws late in the 50-move count have their own
checks.

`make chess-rate RATE="strong sf1320 60"` repeats one row of the rating. It
needs Stockfish. `make chess-verify` replays a short game of the 4 KiB
program on the [circuit model](circuit-boot.md). The circuit has no 64 KiB
memory board, so the large program has run only on the fast model.

The [typing guides](distribution.md) page covers the tape files.
