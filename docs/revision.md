# What album 932 establishes about the processor

Run `make cpu-revision-report` to check the [connector transcription](revision-932.csv)
and reproduce the [flag trials](flags.md) and directed ISA checks. The
[report generator](../tools/revision.py) writes build/revision/report.json.
The [original inventory](supplement.md) identifies the PDF. Scan numbers
include the cover.

## ROM contacts

Scans 12–13 identify 3.030.003 Э3 and an alternative .003-01 with
a different ROM population. Use scans 17–20 for 5.282.171 Э3 and
scan 23 for П6. A board net such as 124 means connector N1 contact
24 on that board. It does not identify a wire on another board.
The CSV records the near board, the far socket and the return entry
on the far sheet. Near and far describe position, not direction.

For example, the seventh inverted address line leaves П6 on 124.
X11:24 reaches X13:23, with the reciprocal entry on scan 19.
Command goes from 116 to X13:15. Data runs in the other direction.
X13:33–40 reach X11 contacts 30, 29, 38, 37, 39, 36, 35 and 47 in
that order. The order matters even when every contact is present.
The drawing supports the same low 14 reader bits as the
[pinned drawing](p6.md), despite different numbers on П6.

### The remaining bit

The [high contacts](revision-high.csv) retain each printed reference,
including references present in only one direction. On scan 19 X13:30
names X13:31, which also names X13:32. X15 carries these lines to X17.
X17:30 names X24:35, and scan 20 continues 14рАП to X26:35 on the
functional interface. These links explain how the signal can reach
a ROM socket. They do not identify a source or a high or low level.

Both X17:9 (ком 8/16) and X17:31 (15рАП) appear to reference R1:1.
Scan 17 lists R1 as 1 kΩ. The checker records both entries and excludes
the disputed resistor connection from the continuity graph. Scan 16
shows 14рАП through contact 35 on X1–X4 of 5.282.170. Those sockets live
in a separate assembly. Mating and installed straps require independent
evidence. No connection here is applied to 5.282.351, the reader's
X1:30, or the П7 v3 board.

## RAM and flags

Scan 7 shows 3.055.003. Scans 17 and 20 take the low/high byte command
from X4:17 to X23:15 and АМП1–15 to X23:17–31. The
[settled comparison](../formal/rtl/revision.sv) assumes the direct
port order and polarity of the [3.055.147 model](datapath.md).
It compares all addresses, including the lane bit, through the alternate
connector permutation. It cannot settle the enable, pull or reply timing.

Scans 17–18 and 21, 24–25 agree with the baseline W1, W2 and write
contacts. X8:34 reaches X6:32, net 232 at D10. Low and high carry
originate at 03 and 04. X6:1/25 and 33/26 are the active-low set/clear
pairs. The SAT check compares the actual П3 gate inputs to the candidate
equation outside IV.t2 with overrides inactive, varying qualification,
reply, previous flags and pointer fetch. It tests a proposed write rule.
The post-reply phase remains a hypothesis. The clocked bench separately
checks the cells. Negative controls invert AP7, the lane and ROM6,
remove the reply requirement or allow a pointer capture. Each must
produce a counterexample under build/revision/.

The startup rows in the report are replays on the pinned model. The
trainer stops before reaching the disputed flag path. Matching П7 with
both trial switches enabled cannot establish which circuit was installed.
Neither the ISA nor the default processor settings change.
