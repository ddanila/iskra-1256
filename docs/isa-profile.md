# What does the programming trainer add to the CPU tests?

The [reader map](p6.md) gives two 16 KiB images. The standard image is
П7 with a guarded reconstruction. The trainer image is П10 followed by
П9, with identical repeat reads on each board. FORTRAN IV and ALGOL 60
are workloads on this same second image. Both configurations use the
same instruction decoder. The experiments support a common instruction
set. They leave the physical ROM selection and processor revision open.

## Reproduce the comparison

Follow the [browser build](../README.md#museum-browser-build) instructions,
then run `make isa-profile RESTORED=1` with the same WASI_CC. Without
RESTORED the manifest omits examples whose source files require local
preparation. Check the printed session counts before comparing results.
Per-session counts go to `build/isa-profile/sessions.json`.

Each run starts cold and replays one exported contact stream, including
scheduled stops, RAM selection and the synthetic ADC where requested.
The printer is present as in DAC. The terminal counts the opcode only
when the core advances its instruction counter. The total must equal
the final counter at the keyboard wait. This excludes blocked retries
and operand or table reads. Boot, translation, editing, computation and
I/O are included. A separate empty trainer boot is excluded from totals.

See [the logic-unit manual](logic-unit.md) for the factory encoding table,
its comparison with these traces and the limits of the tests.

## Observations

Browser export from research revision e9aeea3 with core ad470b89.
All 68 standard sessions plus the eight trainer examples are included.
The two language rows below partition the trainer row.

| Workload | Sessions | Instructions | Distinct opcode bytes | Opcode and context pairs |
|---|---:|---:|---:|---:|
| П7 | 68 | 167,957,632 | 203 | 268 |
| П10 + П9 | 8 | 20,554,976 | 192 | 232 |
| FORTRAN IV | 5 | 20,065,139 | 192 | 232 |
| ALGOL 60 | 3 | 489,837 | 175 | 202 |

181 opcode bytes occur in both sets, 22 only on П7 and 11 only on the
trainer. The union is 214. None of the 11 occurs during the empty trainer
boot. The boiler and dryer each reach all 11. These are encodings of
operations whose register or field selection varies.

| Trainer-only bytes (hex) | Functional model interpretation |
|---|---|
| 50, 56, 57 | Subtract low nibble from short RAM addresses 18, 1E, 1F |
| 66, 73 | Subtract high nibble at 1E or byte at 1B |
| 96, D6, E6 | Add low nibble at 1E, store low or high nibble there |
| 9C, AC, AD | Add low or high nibble indirectly via 1C or 1D on RAM page zero |

The two sets share 218 opcode and context pairs. In addition to the 11
encodings, the trainer adds cross-bank calls with 06 and 08 and a
page-zero indirect store with FF. The 06 case already occurs at boot.
Cross-bank means a change of PC bit 13 **within** a selected image.

The [classifier](../tools/isa_profile.py) groups RAM operands by direct,
register, short or indirect addressing, width and zero versus nonzero
indirect page. It also distinguishes latched addresses, immediates,
conditional outcomes, bank transitions, zero versus nonzero table indexes
and decimal source and offset. All 36 trainer categories appear on П7.
Only П7 exercises decimal offsets 4 and 5 for both source bases here.

These are coverage observations for a particular corpus. Reaching an
encoding does not establish its correct behavior for every input or flag
state. Agreement with a worked example is stronger evidence than reaching
STOP. The two firmware images may also share routines. The measurement
does not reconstruct any П7 bytes or establish an ISA coverage percentage.
