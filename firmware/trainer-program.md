# Which copy of a trainer program runs?

Change the final digit of `9+3` in a [trainer recording](trainer-block.md).
The result depends on **where** you change it. The lower copy is the
translated program. The upper copy holds input tokens left by translation.
Both survive RECORD and a cold TAPE load in these short 4 KiB examples.

| Program | Translated digit, tape → RAM | Input digit, tape → RAM |
|---|---|---|
| ALGOL 60 | 00BA → 00C2 | 04AB → 04B3 |
| FORTRAN IV | 00B0 → 00B8 | 04A6 → 04AE |

Addresses and byte values are hexadecimal. RECORD skips RAM 0018–001F.
Offset 0FF8 is the low byte of the sum of the preceding bytes and has
no corresponding RAM address. The transfer samples RAM as it runs.

## Follow the digit

1. On the final 3 key, [2640](trainer/23_workspace.asm) calls the shared
   writer at 223B. The store at 223F writes 33 through pointer two into
   the input area. In ALGOL this is 04B3. The scanner at 259F reads it
   back through [2133](trainer/20_pointers.asm).
2. The translator calls the append routine at 2674. The path through
   21EE reaches the same store at 223F, now writing 33 at 00C2 through
   pointer nine. The return stack distinguishes these two writes.
3. On a fresh machine, TAPE writes both bytes at 15A5. DISPLAY reaches
   [1108](trainer/10_translation.asm) and reads 00C2 through 2133.
   The trace shows no DISPLAY read of 04B3. The same calls use the
   FORTRAN addresses in the table.

| Lower digit | Upper digit | DISPLAY and LIST + DISPLAY | EDIT + DISPLAY |
|---|---|---|---|
| 4 | 3 | 13 | 9+4 |
| 3 | 4 | 12 | 9+3 |

LIST enables printer output. [EDIT rebuilds text](trainer-editor.md)
from the translated stream. RECORD alone and DISPLAY then RECORD preserve
the discrepancy at these two positions. After EDIT, TRAN, DISPLAY and
RECORD, both positions contain the digit from the lower copy.

With an incorrect checksum the loader writes both bytes on each of three
attempts **before** comparing the sum at 15AF. Cleanup reports 0145.
DISPLAY still reads the last loaded digit. This extends the
[checksum-only control](trainer-block.md#why-display-works-after-0145)
to a changed payload. Arbitrary corruption can damage pointers or tags.

## Reading the translated bytes

In the small recordings, pointer 14 at 0082 gives the exclusive end
of the translated text at 00A8. The inspector checks the opening bytes
and END followed by two dollar signs. The upper input starts at 04A8
for these programs. Long inputs can [move elsewhere](capacity.md).

| Observed bytes | Meaning in these programs |
|---|---|
| `8B hh ll A2` | Block header. [2C08](trainer/28_execution.asm) emits 8B, followed by a link back to its own high byte on entry. |
| `41 82 10 hh ll` | Name A, tag at 82, control byte 10 and a link. The binding is addressed by the position of 82. |
| `00 B1 DD 8D 39 2B 8D 33` | ALGOL reference to A at 00B1, assignment, 9, plus, 3. |
| `3D 8D 39 2B 8D 33` | FORTRAN assignment following the name record. The right-hand side matches ALGOL. |
| `B0`, `B1`, `B2` | Compact constants 0, 1, 2 in operand position. A longer literal such as 13 uses `8D 31 33`. |
| `8A ll hh` | Forward address. 2C34 and 2C3A patch the low byte first. |

ALGOL initially links A to 00A9. During DISPLAY the link changes to
00D0. FORTRAN already links A to 00DD. The result 12 occupies
`12 00 00 01` at each respective destination. Those locations depend
on the program layout.

GO TO uses a high-byte-first label address. In `a-goto` the cursor reads
00C5 then 00CC, skipping the assignment of one. In `f-goto` the pair
is 00BC then 00C5. Both reach the addition and print two. The loop
examples revisit the addition three times. Cursor reads can include
lookahead. An operator read alone cannot establish that a store completed.

[Follow FOR, DO and IF](trainer-control-flow.md) to compare operator
reads with completed numeric stores, body entries and skipped branches.
See [array addressing](trainer-arrays.md) for indexed reads and writes.
Follow [procedure calls and arithmetic](trainer-computation.md) through the decimal workspace.

## Reproduce

Run from the Iskra root with the pinned submodules initialized.

```sh
make trainer-program-inspect
make trainer-program-provenance
make trainer-program-verify
python3 -m tools.trainer_program inspect build/trainer-program/f-loop.block \
    --execution build/trainer-program/execution.json --json
```

`make trainer-program-diff` records each keyboard input twice, checks
repeatability and runs the result cold. Under `build/trainer-program/`,
`differences.json` compares each program with its language's baseline,
`provenance.json` follows the controlled edits, and each program's JSON
includes the translation stores and execution observations.
`circuit.json` records native circuit comparisons of the same contacts
and media. The detailed PC and stack annotations come from the fast
core. The circuit comparison checks bus transcripts, output, final
RAM and media.

The inspector reads a single 4 KiB trainer RECORD block. It can decode
assignments without the input text or a trace. Use `--execution` for
cursor order and final links. It requires a matching block digest.
Region ends are exclusive in JSON. Unknown fields retain their bytes.
The decoder covers the observed scalar subset. It does not reconstruct
arbitrary grammar actions or recover lost source formatting.

## Locating a cold recording

Run `make trainer-relocation-verify`. On the 4 KiB trainer enter EDIT,
`BEGIN`, a newline, `COMMENT `, the specified run of A characters and
`;END$$`, then TRAN and RECORD. Compare a fresh TAPE followed by RECORD
with a fresh TAPE followed by DISPLAY and RECORD. Inspect the blocks and
`build/research/relocation/report.json`. The edge comparisons are in
`build/trainer-program/relocation-circuit.json`.

To find the copy independently of the pointers, restore the omitted RAM
addresses $18 through $1F before searching for `E1 21 EC 20`, the run of
$41 bytes and `3B D4 24 24`. The first address beyond this sequence is
pointer 14 at $82–$83, high byte first. Compare the
[relocation limit](capacity.md) with the length of the token sequence,
which here includes eight bytes besides the letters.

| Letters | First token | End exclusive | Pointers 2 and 15 after DISPLAY |
|---|---|---|---|
| 2383 | $04A8 | $0DFF | $0822 |
| 2384 | $04A8 | $0E00 | $0822 |
| 2385 | $04A7 | $0E00 | $0821 |
| 2400 | $0498 | $0E00 | $0812 |

Immediately after TRAN and again after cold TAPE, both $6A–$6B and
$84–$85 identify the first token. After DISPLAY the tokens remain in
place but both pointers have advanced by $037A. Use the saved start
before DISPLAY for these inputs. The comparison does not establish
a fixed offset for other listings.
