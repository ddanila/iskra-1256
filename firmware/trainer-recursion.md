# Can a trainer procedure call itself?

The tested keyboard programs fail during translation. On the same ROM,
an edited recording can enter the same function again and return to the
right caller. A caller that needs its formal parameter after the return
can read the wrong storage.

## Why the translator prints 2251

Enter `BEGIN`, then `PROCEDURE P;P;`. The second semicolon triggers
`!2251 ERROR  P`. For a one-letter comparison, start both trials with
`BEGIN` and `PROCEDURE Q;BEGIN END;PROCEDURE P;`. Continue with `P;`
or `Q;`. Only the latter passes the check.

* The translator keeps separate tags. The inner entry for P gets bit
  four at $2C44–$2C46. Writes at $223F take it from $11 to $31.
  Lookup of the completed Q finds $21. The factorial body finds $F1
  after $306D–$306F marks the reference to F with $C0.
* $2133 reads the selected tag. $2BDC puts it in BE and $2BF3–$2BF5
  save BE AND $10 in $3E. This snapshot survives later changes to the tag.
* The [grammar](trainer/1a_shared_tables.asm) supplies $06 at $1AA9.
  $2EEA reads the high digit at $38 + 6. The expected digit is zero.
  $2EEE branches to $2E7C for Q. For P and F the digit is one, $35 is
  zero and $2EF5 calls $213C. Octal 2251 is $1AA9 minus $1600, a grammar
  position. The factorial fails at the opening parenthesis of the
  recursive call, before entry of its argument.

The same diagnostic appears with name and value parameters, an enclosing
procedure, FORTRAN self-calls and separate definitions across languages.
The attempted mutual calls fail earlier on forward names. Passing P to
itself and nesting F(F(2)) encounter 2301. These examples leave open
whether another legal spelling works. No explicit language manual rule
was verified.

## Cold playback

The normal controls distinguish sequential calls to one tag, nested calls
to distinct tags and two procedures both spelled P. The inspector pairs
each saved cursor at $3623 with the reverse reads at $3A08. Lookahead
can reach the same delimiter while the caller is still active.

The **experimental** runs start with a translated F calling a terminating
G. Only the low byte of that call's tag and the block checksum change.
The keyboard source in the report belongs to the original recording.
The modified block uses the unaltered ROM and 4 KiB RAM.

* For inputs zero through four, multiplication and summation with N
  evaluated **before** the call give the expected results. Each active
  invocation has a separate argument copy. They share F's result slot.
* For `F(N-1)+N` starting at three, the output is `0.120300E-62`
  instead of six. The outer argument starts at $0150. On return its
  formal link still selects $0174, the deepest copy. The following
  numeric reads use $0174–$0177. Saving the return cursor alone does
  not restore the binding.
* With base zero and `F(N-1)+1`, input 177 returns 177. At 178 the
  machine prints `0013 TOO BIG` and restarts RUN. Argument addresses
  advance by 12 bytes while saved cursor addresses descend by nine.
  The last observed pair is $099D and $09B9 in both runs. This boundary
  depends on the program, precision and available RAM.

For the failing instruction and ordinary program controls, see the
[procedure storage and collision tests](trainer-runtime.md).

## Reproduce

Run `make trainer-recursion` for keyboard translation, the search and
ordinary playback. Append `-translation`, `-search` or `-runtime` to
isolate a phase. Use `make trainer-recursion-experimental` for the
edited blocks. `make trainer-recursion-verify` includes both suites and
replays their contacts and media on the circuit model. The step slices
and frame annotations come from the fast core.

Inspect `build/trainer-recursion/` for the source, contacts, first errors,
tag writes, original and edited blocks, byte differences and playback
traces. The largest trials retain cursor and argument addresses in
`growth` instead of expanding every arithmetic operation.
