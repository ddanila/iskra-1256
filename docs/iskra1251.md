# Card search on the Iskra 1251

[Русская версия](iskra1251-ru.md) · [Language comparison](iskra125.md) · [Programs from the 125 manual](iskra125-programs.md)

In 1978 four physicists at ФИАН searched personnel cards on an Iskra 1251,
an Iskra 125 with a cassette unit, card reader and printer. [Preprint 263][fian]
by Ф. Г. Богатов, Э. Г. Морозов, В. И. Пелипенко and В. И. Федоров prints a
program that writes cards to tape and four that search them. Here they are next
to their 1256 translations. The authors counted 260–265 cards per МК-60 cassette in
the first variant and 300–310 in the second (pp. 5, 13).

The cards in our sessions are invented, except the first. Its features 1, 4,
12, 13, 19 and 33 are the example on p. 10. The preprint gives no sample output.

```sh
make functional
ISKRA_TAPE_OUT=build/cards.tap python3 tools/console.py < examples/iskra125/search-1.txt
```

Use a new tape file for each run. In DAC the blank cassette is already in place.

## How the tape is replaced

`F06(А00, 11)` on the 125 writes eleven numbers from А00 to a tape zone whose
number stands before it, and `F07` reads them back. The second parameter is a
count, as in §6.11.4 of the [125 manual][ie125]. П7 differs in two ways.

* It finds records by name or in order, not by zone number. The translation
  writes and reads the cards in order, and `F04(2)` rewinds.
* Writing numbers [reaches a missing part of the ROM](media.md). `F03` with
  format 00 therefore packs them into a string at the digits set by СЕЛЕКТ,
  and `F02` unpacks them. Twelve-digit numbers return unchanged.

## What was wrong in the listings

The typescript has slips that a working program could not have had. The notes in
the tables mark each one. We ran the most telling ones as printed, with
only the slip restored.

| Printed | Result |
|---|---|
| Variant 1, return to М02 after a match | Card 1 has one match instead of three |
| Variant 1, А26 not reset | Cards 2 and 3 have no matches |
| Variant 1, И07+И08 → И08 | Cards are numbered 1, 3, 6 |
| Variant 2, И05 not reset | Matches add up to 4, 5, 7 instead of 4, 1, 2 |
| Variant 2, И03+И06 → И06 | Cards are numbered 23, 46, 69 |
| Variant 3, И08 > И01 | A fourth card is read and the tape ends with error 46 |

The typist used one triangle for both > and the jump sign ▷. The tables tell them
apart by context. In several places one program supplies what another lacks. Page 15 has the line missing on
p. 19, and p. 19 has the > missing on p. 15. The repaired programs agree with a
[separate model](../tests/test_iskra125.py) on random cards.

## Variant 1: one digit per feature

Pp. 9 and 11, [listing](../examples/iskra125/search-1.txt).
Each of 264 features has its own digit, 1 or 0, in 22 registers. The query
4, 12, 19, 253 finds 3, 1 and 3 matches on the three cards. The last input
stands for a second cassette with one card, which becomes card 4.

| Iskra 1251 | Iskra 1256 | Note |
|---|---|---|
|  | `СЕЛЕКТ(1,154,1)` <br> `СЕЛЕКТ(2,12,45)` | One long string, twelve digits |
|  | `Н=>И15` <br> `М00` <br> `ПЕРЕХ П01` <br> `И15-1=>И15` <br> `И15>0ПЕРЕХ М00` | How many cards to write |
|  | `F04(2)` <br> `ПЕРЕХ П02` <br> `СТОП` | Rewind and search |
|  | `П01` | Writes one card |
| `М00 Н → И00` |  | Zone number, 0 for the next zone. П7 has no zone numbers, so cards go one after another |
|  | `0=>И01` | Missing in print. The second card would start at А21 |
| `М01 И → АИ01` | `М01` <br> `Н=>АИ01` | Printed И, should be Н |
| `И01+1 → И01` | `И01+1=>И01` |  |
| `И01 = 21 ▷ М02 ▷ М01` | `И01=22ПЕРЕХ М03` <br> `ПЕРЕХ М01` | А00–А21 are 22 registers |
| `М02 И00 = 0 ▷ М03 ▷ М04` |  |  |
| `М03 И02+1 → И02 И02 F06(А00, 11)` | `М03` <br> `F03(А00,11,СА00,1,00)` <br> `ВЫВОДА(,СА00,1)` | 11 numbers become one string, then one record |
| `И02+1 → И02 И02 F06(А10, 11)` | `F03(А11,11,СА00,1,00)` <br> `ВЫВОДА(,СА00,1)` | Starts at А11, printed А10 |
| `0 → И00 ▷ М00` |  | The subroutine returns instead |
| `М04 И00 F06(А00, 11) …` |  | Rewriting a chosen zone is left out |
|  | `П02` | The search |
| `Н → А22` | `Н=>А22` | Cards on the cassette |
| `Н → А23` | `Н=>А23` | Features in the query |
| `28 → И00` | `28=>И00` |  |
|  | `0=>И02` <br> `0=>И08` | СПр clears the registers on the 125 |
| `М00 НАИ00` | `М00` <br> `Н=>АИ00` | Feature numbers in ascending order |
| `И00+1 → И00` | `И00+1=>И00` |  |
| `И02+1 → И02` | `И02+1=>И02` |  |
| `И02 = А23 ▷ М07 ▷ М00` | `И02=А23ПЕРЕХ М08` <br> `ПЕРЕХ М00` | Through М08, which rewinds |
| `М01 100 000 000 000 → А24` | `М01` <br> `100000000000=>А24` | Points at the first digit |
| `10 → А25` |  | Never used |
| `М02 А26+1 → А26` | `М02` <br> `А26+1=>А26` | Number of the current feature |
| `А26 = АИ01 ▷ М04` | `А26=АИ01ПЕРЕХ М04` |  |
| `А24 : 10 → ЦА24` | `М09` <br> `(А24/10)INT=>А24` | М09 added, see М05 |
| `А24 = 0 ▷ М03 ▷ М02` | `А24=0ПЕРЕХ М03` <br> `ПЕРЕХ М02` |  |
| `М03 И03+1 → И03` | `М03` <br> `И03+1=>И03` | Next register |
| `И03 = 22 ▷ М06 ▷ М01` | `И03=22ПЕРЕХ М06` <br> `ПЕРЕХ М01` |  |
| `М04 (АИ03 : А24) : 10 → ЦА27` | `М04` <br> `(АИ03/А24/10)INT=>А27` |  |
| `(АИ03 — А27) 10 → ЦА27` | `((АИ03/А24/10-А27)*10)INT=>А27` | One digit. The print drops : А24 : 10 and × |
| `А27 = 0 ▷ М05` | `А27=0ПЕРЕХ М05` |  |
| `И04+1 → И04` | `И04+1=>И04` | Matches |
| `М05 И05+1 → И05` | `М05` <br> `И05+1=>И05` |  |
| `И05 = А23 ▷ М06` | `И05=А23ПЕРЕХ М06` |  |
| `И01+1 → И01 ▷ М02` | `И01+1=>И01` <br> `ПЕРЕХ М09` | М02 would count the next feature without moving to its digit |
| `М06 И06 : 2 → И07` | `М06` <br> `И06/2=>И07` |  |
| `И07+И08 → И08` | `И07+И08=>И09` | The printed sum numbers the cards 1, 3, 6 |
| `И08 F01(3,3) И04 F01(3,3) 1 F01(␣)` | `ПЕЧАТЬ(И09(3.0),"  ",И04(3.0),)` | Card and matches |
| `И07 = А22 ▷ М08` | `И07=А22ПЕРЕХ М10` |  |
| `М07 И06+1 → И06 И06 F07(А00,10)` | `М07` <br> `И06+1=>И06` <br> `ВВОДА(,СА00,1)` <br> `F02(СА00,1,А00,11,00)` | Printed И07 and М06+1. The writer stores 11 numbers, not 10 |
| `И06+1 → И06 И06 F07(А10,10)` | `И06+1=>И06` <br> `ВВОДА(,СА00,1)` <br> `F02(СА00,1,А11,11,00)` |  |
| `28 → И01 0 → И03` | `28=>И01` <br> `0=>И03` |  |
| `0 → И04 0 → И05 ▷ М01` | `0=>И04` <br> `0=>И05` <br> `0=>А26` <br> `ПЕРЕХ М01` | А26 is not reset in print, so later cards find nothing |
| `М08 И08 F01(3,3)` | `М10` <br> `И09=>И08` <br> `ПЕЧАТЬ(И08(3.0),)` | Number of the last card |
| `S Н → А22` | `Н=>А22` | Change the cassette and enter its card count. Н waits by itself |
| `0 → И06 ▷ М07` | `М08` <br> `0=>И06` <br> `F04(2)` <br> `ПЕРЕХ М07` | Back to the first zone. The print drops ▷ |

## Variant 2: three digits per feature

P. 15, writer p. 11, [listing](../examples/iskra125/search-2.txt).
A card holds only the features it has, as sorted three-digit numbers, up to 72 in
18 registers. Card and query are both sorted, so one pass compares them.
The query 4, 12, 19, 33, 170 finds 4, 1 and 2 matches.

| Iskra 1251 | Iskra 1256 | Note |
|---|---|---|
|  | `СЕЛЕКТ(1,126,1)` <br> `СЕЛЕКТ(2,12,33)` | One long string, twelve digits |
|  | `Н=>И15` <br> `М00` <br> `ПЕРЕХ П01` <br> `И15-1=>И15` <br> `И15>0ПЕРЕХ М00` | How many cards to write |
|  | `F04(2)` <br> `ПЕРЕХ П02` <br> `СТОП` | Rewind and search |
|  | `П01` | Writes one card |
| `М00 Н → И00` |  | Zone number, 0 for the next zone. П7 has no zone numbers, so cards go one after another |
|  | `0=>И01` | Missing in print |
| `М01 И → АИ01` | `М01` <br> `Н=>АИ01` | Printed И, should be Н |
| `И01+1 → И01` | `И01+1=>И01` |  |
| `И01 = 21 ▷ М02 ▷ М01` | `И01=18ПЕРЕХ М03` <br> `ПЕРЕХ М01` | 18 registers in this variant |
| `М02 И00 = 0 ▷ М03 ▷ М04` |  |  |
| `М03 И02+1 → И02 И02 F06(А00, 11)` | `М03` <br> `F03(А00,9,СА00,1,00)` <br> `ВЫВОДА(,СА00,1)` | 9 numbers become one string, then one record |
| `И02+1 → И02 И02 F06(А10, 11)` | `F03(А09,9,СА00,1,00)` <br> `ВЫВОДА(,СА00,1)` | Starts at А09 |
| `0 → И00 ▷ М00` |  | The subroutine returns instead |
| `М04 И00 F06(А00, 11) …` |  | Rewriting a chosen zone is left out |
|  | `П02` | The search |
| `Н → И00` | `Н=>И00` | Features in the query |
| `Н → И01` | `Н=>И01` | Cards on the cassette |
| `Н → И06` | `Н=>И06` | Cards on earlier cassettes |
|  | `0=>И07` | СПр clears the registers on the 125 |
| `23 → И02 23 → И03` | `23=>И02` <br> `23=>И03` |  |
| `И00+23 → И00` | `И00+23=>И00` |  |
| `М00 НАИ02` | `М00` <br> `Н=>АИ02` | Feature numbers in ascending order |
| `И02+1 → И02` | `И02+1=>И02` |  |
| `И02 = И00 ▷ М08 ▷ М00` | `И02=И00ПЕРЕХ М08` <br> `ПЕРЕХ М00` |  |
| `М01 1 000 000 000 → А18 1 000 → А19` | `М01` <br> `1000000000=>А18` <br> `1000=>А19` | Points at the first three digits |
| `М02 (АИ04 : А18) : А19 → А20` | `М02` <br> `АИ04/А18/А19=>А20` | Printed А119 and А28 |
| `А20 → ЦА21` | `А20INT=>А21` |  |
| `(А20 — А21) × А19 → ЦА22` | `((А20-А21)*А19)INT=>А22` | One feature number |
| `М03 А22 = АИ03 ▷ М04` | `М03` <br> `А22=АИ03ПЕРЕХ М04` |  |
| `АИ03 А22 ▷ М05` | `АИ03>А22ПЕРЕХ М05` | The > is missing in print, present on p. 19 |
| `И03+1 → И03` | `И03+1=>И03` |  |
| `И03 = И00 ▷ М06 ▷ М03` | `И03=И00ПЕРЕХ М06` <br> `ПЕРЕХ М03` |  |
| `М05 А18 : А19 → А18` | `М05` <br> `А18/А19=>А18` | Next three digits |
| `А18 = 0,001 ▷ М07 ▷ М02` | `А18=0.001ПЕРЕХ М07` <br> `ПЕРЕХ М02` |  |
| `М07 И04+1 → И04` | `М07` <br> `И04+1=>И04` | Next register |
| `И04 = 18 ▷ М06 ▷ М01` | `И04=18ПЕРЕХ М06` <br> `ПЕРЕХ М01` |  |
| `М04 И05+1 → И05 ▷ М05` | `М04` <br> `И05+1=>И05` <br> `ПЕРЕХ М05` | Matches |
| `М06 23 → И03` | `М06` <br> `23=>И03` |  |
| `И07 : 2 → И08` | `И07/2=>И08` |  |
| `И03+И06 → И06` | `И08+И06=>И09` | As printed the cards are 23, 46, 69 |
| `И05 = 0 ▷ М08` | `И05=0ПЕРЕХ М08` | Cards without a match are not printed |
| `И06 F01(3,3) И05 F01(3,3) 1 F01(␣)` | `ПЕЧАТЬ(И09(3.0),"  ",И05(3.0),)` | Card and matches |
| `М08 И07 = 2 × И01 ▷ М09` | `М08` <br> `И07=2*И01ПЕРЕХ М09` |  |
| `И07+1 → И07 И07 F07(А00, 09)` | `И07+1=>И07` <br> `ВВОДА(,СА00,1)` <br> `F02(СА00,1,А00,9,00)` |  |
|  | `И07+1=>И07` <br> `ВВОДА(,СА00,1)` <br> `F02(СА00,1,А09,9,00)` | The second zone is missing in print |
| `0 → И04 ▷ М01` | `0=>И04` <br> `0=>И05` <br> `ПЕРЕХ М01` | И05 is not reset in print, so matches add up from card to card |
| `М09 0 → И07 S` | `М09` <br> `0=>И07` <br> `F04(2)` <br> `И09=>И06` | Change the cassette, keep the numbering |
| `Н → И01 ▷ М08` | `Н=>И01` <br> `ПЕРЕХ М08` |  |

## Variant 3: numbers and words

Pp. 19–20, writer p. 11, [listing](../examples/iskra125/search-3.txt).
Each card takes two zones of features and two of words. A letter is its
two-digit place in the alphabet, from А = 01 to Я = 33, and a word takes two
registers of six letters. ИВАНОВ is 100301151603 and 0.

The 1251 had no room for both programs, so the operator loaded one after the
other. On the 1256 both fit into 4 KB. The features 4, 12, 19 give 3, 1 and 1 matches. The words
ИВАНОВ and КУРСК give 1 on card 1 (ИВАНОВ, МОСКВА) and 2 on card 3 (ИВАНОВ,
КУРСК). Card 2 (ИВАНОВА, КУРСК) is missing.

That shows how the word search works. It takes the query words in order and
leaves the card at the first one that is absent, so КУРСК on card 2 is never checked.
It also compares the sum of the two registers. A query for ИВАНОГ
finds ИВАНОВА, because В + А = 3 + 1 = Г.

| Iskra 1251 | Iskra 1256 | Note |
|---|---|---|
|  | `СЕЛЕКТ(1,126,1)` <br> `СЕЛЕКТ(2,12,33)` | One long string, twelve digits |
|  | `Н=>И15` <br> `М00` <br> `ПЕРЕХ П01` <br> `ПЕРЕХ П01` <br> `И15-1=>И15` <br> `И15>0ПЕРЕХ М00` | How many cards to write, each as numbers and then words |
|  | `F04(2)` <br> `ПЕРЕХ П02` <br> `ПЕРЕХ П03` <br> `СТОП` | Rewind and search |
|  | `П01` | Writes one card |
| `М00 Н → И00` |  | Zone number, 0 for the next zone. П7 has no zone numbers, so cards go one after another |
|  | `0=>И01` | Missing in print |
| `М01 И → АИ01` | `М01` <br> `Н=>АИ01` | Printed И, should be Н |
| `И01+1 → И01` | `И01+1=>И01` |  |
| `И01 = 21 ▷ М02 ▷ М01` | `И01=18ПЕРЕХ М03` <br> `ПЕРЕХ М01` | 18 registers in this variant |
| `М02 И00 = 0 ▷ М03 ▷ М04` |  |  |
| `М03 И02+1 → И02 И02 F06(А00, 11)` | `М03` <br> `F03(А00,9,СА00,1,00)` <br> `ВЫВОДА(,СА00,1)` | 9 numbers become one string, then one record |
| `И02+1 → И02 И02 F06(А10, 11)` | `F03(А09,9,СА00,1,00)` <br> `ВЫВОДА(,СА00,1)` | Starts at А09 |
| `0 → И00 ▷ М00` |  | The subroutine returns instead |
| `М04 И00 F06(А00, 11) …` |  | Rewriting a chosen zone is left out |
|  | `П02` | The search |
| `Н → И00` | `Н=>И00` | Features in the query |
| `Н → И01` | `Н=>И01` | Cards on the cassette |
| `Н → И06` | `Н=>И06` | Cards on earlier cassettes |
|  | `0=>И07` <br> `0=>И08` | СПр clears the registers on the 125 |
| `23 → И02 23 → И03` | `23=>И02` <br> `23=>И03` |  |
| `И00+23 → И00` | `И00+23=>И00` |  |
| `М00 НАИ02` | `М00` <br> `Н=>АИ02` | Feature numbers in ascending order |
| `И02+1 → И02` | `И02+1=>И02` |  |
| `И02 = И00 ▷ М08 ▷ М00` | `И02=И00ПЕРЕХ М08` <br> `ПЕРЕХ М00` |  |
| `М01 1 000 000 000 → А18 1 000 → А19` | `М01` <br> `1000000000=>А18` <br> `1000=>А19` | Points at the first three digits |
| `М02 (АИ04 : А18) : А19 → А20` | `М02` <br> `АИ04/А18/А19=>А20` |  |
|  | `А20INT=>А21` | Missing in print, present on p. 15 |
| `(А20 — А21) × А19 → ЦА22` | `((А20-А21)*А19)INT=>А22` | One feature number |
| `М03 А22 = АИ03 ▷ М04` | `М03` <br> `А22=АИ03ПЕРЕХ М04` |  |
| `АИ03 > А22 ▷ М05` | `АИ03>А22ПЕРЕХ М05` |  |
| `И03+1 → И03` | `И03+1=>И03` |  |
| `И03 = И00 ▷ М06 ▷ М03` | `И03=И00ПЕРЕХ М06` <br> `ПЕРЕХ М03` |  |
| `М05 А18 : А19 → А18` | `М05` <br> `А18/А19=>А18` | Next three digits |
| `А18 = 0,001 ▷ М07 ▷ М02` | `А18=0.001ПЕРЕХ М07` <br> `ПЕРЕХ М02` |  |
| `М07 И04+1 → И04` | `М07` <br> `И04+1=>И04` | Next register |
| `И04 = 18 ▷ М06 ▷ М01` | `И04=18ПЕРЕХ М06` <br> `ПЕРЕХ М01` |  |
| `М04 И05+1 → И05 ▷ М05` | `М04` <br> `И05+1=>И05` <br> `ПЕРЕХ М05` | Matches |
| `М06 23 → И03` | `М06` <br> `23=>И03` |  |
| `И08+1 → И08` | `И08+1=>И08` |  |
| `И08+И06 → И06` | `И08+И06=>И09` | The printed sum numbers the cards 1, 3, 6 |
| `И05 = 0 ▷ М08` | `И05=0ПЕРЕХ М08` |  |
| `И06 F01(3,3) И05 F01(3,3) 1 F01(␣)` | `ПЕЧАТЬ(И09(3.0),"  ",И05(3.0),)` | Card and matches |
| `М08 И08 > И01 ▷ М09` | `М08` <br> `И08=И01ПЕРЕХ М09` | With > the program reads one card more than entered |
| `И07+1 → И07 И07 F07(А00, 09)` | `И07+1=>И07` <br> `ВВОДА(,СА00,1)` <br> `F02(СА00,1,А00,9,00)` |  |
|  | `И07+1=>И07` <br> `ВВОДА(,СА00,1)` <br> `F02(СА00,1,А09,9,00)` | The second zone is missing in print |
| `И07+2 → И07` | `И07+2=>И07` <br> `ВВОДА(,СА00,1)` <br> `ВВОДА(,СА00,1)` | Skip the two zones with words |
| `0 → И04 ▷ М01` | `0=>И04` <br> `0=>И05` <br> `ПЕРЕХ М01` | И05 is not reset in print |
| `М09 И06 ◇` | `М09` <br> `ПЕЧАТЬ(И09(3.0),)` | Number of the last card |
| `0 → И07 S` | `0=>И07` <br> `F04(2)` | The operator then loaded the word program |
|  | `П03` | The word search, p. 20 |
| `Н → И11` | `Н=>И11` | Cards on earlier cassettes |
| `Н → И00` | `Н=>И00` | Registers in the query, two per word |
| `Н → И01` | `Н=>И01` | Cards on the cassette |
|  | `0=>И06` <br> `0=>И08` | СПр clears the registers on the 125 |
| `23 → И02 23 → И03` | `23=>И02` | И03 is not used here |
| `И00 → И10` |  |  |
| `И00+23 → И00` | `И00+23=>И00` <br> `И00=>И10` | As printed И10 lacks the 23 and only the first word is checked |
| `М00 НА02` | `М00` <br> `Н=>АИ02` | Printed А02 |
| `И02+1 → И02` | `И02+1=>И02` |  |
| `И02 = И00 ▷ М07 ▷ М00` | `И02=И00ПЕРЕХ М07` <br> `ПЕРЕХ М00` |  |
| `М01 0 → И00 1 → И04` | `М01` <br> `0=>И00` <br> `1=>И04` | First word of the card |
| `23 → И02 24 → И05` | `23=>И02` <br> `24=>И05` | First word of the query |
| `М02 АИ00+АИ04 = АИ02+АИ05 ▷ М04` | `М02` <br> `АИ00+АИ04=АИ02+АИ05ПЕРЕХ М04` | Compares sums, not words |
| `И00+2 → И00 И04+2 → И04` | `И00+2=>И00` <br> `И04+2=>И04` |  |
| `И04 = 19 ▷ М05 ▷ М02` | `И04=19ПЕРЕХ М05` <br> `ПЕРЕХ М02` | A word that is absent ends the check of the card |
| `М04 И06+1 → И06` | `М04` <br> `И06+1=>И06` | Words found |
| `И02+2 → И02 И05+2 → И05` | `И02+2=>И02` <br> `И05+2=>И05` |  |
| `И05 И10 ▷ М05` | `И05>И10ПЕРЕХ М05` | The > is missing in print |
| `0 → И00 1 → И04 ▷ М02` | `0=>И00` <br> `1=>И04` <br> `ПЕРЕХ М02` |  |
| `М05 И06 = 0 ▷ М06` | `М05` <br> `И06=0ПЕРЕХ М06` |  |
| `И11+И08+1 → И11 ◇ И11 И06 ◇` | `И11+И08+1=>И12` <br> `ПЕЧАТЬ(И12(3.0),"  ",И06(3.0),)` | Card and words found. The printed sum grows with every hit |
| `▷ М07` |  | Left out. After a hit it skips the card count at М06 |
| `М06 И08+1 → И08` | `М06` <br> `И08+1=>И08` |  |
| `И08 > И01 ◇ М08` | `И08=И01ПЕРЕХ М08` | Same > as above. ◇ stands for ▷ |
| `М07 0 → И06` | `М07` <br> `0=>И06` |  |
| `И07+3 → И07 И07 F07(А00, 09)` | `И07+3=>И07` <br> `ВВОДА(,СА00,1)` <br> `ВВОДА(,СА00,1)` <br> `ВВОДА(,СА00,1)` <br> `F02(СА00,1,А00,9,00)` | Skip the two zones with numbers |
| `(И07+1) → И07 И07 F07(А09, 09) ▷ М01` | `И07+1=>И07` <br> `ВВОДА(,СА00,1)` <br> `F02(СА00,1,А09,9,00)` <br> `ПЕРЕХ М01` |  |
| `М08 И11 ◇ S` | `М08` <br> `И11+И08=>И11` <br> `ПЕЧАТЬ(И11(3.0),)` | Number of the last card |

[fian]: https://preprints.lebedev.ru/?p=764
[ie125]: https://retro-computer.ru/_layouts/15/spellabs_shared/retro-computer/download/Models/ISKRA-1250/%D0%9C%D0%B0%D1%88%D0%B8%D0%BD%D0%B0%20%D0%B2%D1%8B%D1%87%D0%B8%D1%81%D0%BB%D0%B8%D1%82%D0%B5%D0%BB%D1%8C%D0%BD%D0%B0%D1%8F%20%D1%8D%D0%BB%D0%B5%D0%BA%D1%82%D1%80%D0%BE%D0%BD%D0%BD%D0%B0%D1%8F%20%D0%BA%D0%BB%D0%B0%D0%B2%D0%B8%D1%88%D0%BD%D0%B0%D1%8F%20%D0%BF%D1%80%D0%BE%D0%B3%D1%80%D0%B0%D0%BC%D0%BC%D0%BE%D1%83%D0%BF%D1%80%D0%B0%D0%B2%D0%BB%D1%8F%D0%B5%D0%BC%D0%B0%D1%8F%20%D0%98%D1%81%D0%BA%D1%80%D0%B0%20125%20-%20%D0%98%D0%AD%20%28%D0%BA%D0%BE%D0%BC%D0%BF%D0%B0%D0%BA%D1%82%D0%BD%D0%BE%29.pdf
