# Open questions

One row per unknown that stops strict execution or a projection. Each row
doubles as a request to someone with the physical boards. Update the row
when a drawing, measurement or experiment changes it. The stops and
addresses come from `make boot-progress` at the revisions named in the
[progress snapshot](progress.md). Details live in the linked notes.

## Circuit unknowns

| # | Question | Drawing and pins | Candidates | Blocks | How to resolve |
|---|---|---|---|---|---|
| 1 | Source of the upper mux inputs for select 5 | П6 3.055.150 (1, 2), D5–D8 pin 14 | Open (reads high on К155), or a source missing from the modeled subset | Word address of the `F0` access at power, 16 completions | Continuity from each pin 14. Compare variant (2) |
| 2 | Level of released address lines during a short access | П2 3.055.147, AMP8, AMP13, AMP14 | [9E00 mask](datapath.md#electrical-resolution-and-local-byte-experiment) leaves these pins unresolved. FF00 assumes pull-ups | Same access as 1 | Resistor bank fit and values on the board |
| 3 | Direction and width of the `F0`–`F7` transfer | П3 D5 write trigger, X6:20 to X4:28, D15 inhibit | Local byte trial reads under idle competing inputs. Direction and width still need measurement | First memory transaction | Trace D5 inputs. Scope the write and width pins on `F0` |
| 4 | Read consumer | П5 D34 read strobe into П3 | [Integrated trial](datapath.md#read-consumer-experiment) distinguishes idle from plus by branch outcome | `NEED_READ_PATH`, hence W1 at `02CB` | Trace the D34 terms to the accumulator write |
| 5 | RSO contents after Reset | П2 D9–D12, П5 D33 via X10:27 and X10:17 | Written on the power path, retained across Reset, written by Reset | First indirect transfer after Reset, direct 25 has RSO disabled | Find every `37`/`3F` before the store. Check for Reset write pulses |
| 6 | Initial accumulator and carry at Reset | П3 РгСМ, П4 D33.2, D24 presets | Cleared, preset, retained | Data of both Reset stores | Trace asynchronous sets and clears on Reset |
| 7 | Upper mux inputs for select 4 | П6 3.055.150 (1, 2), D3–D8 pin 15 | Open, or untraced source | Group K (`58`, `6C`) data, M4 bits 2–7 | Continuity from each pin 15 |
| 8 | Destination and flag strobes for group K | П5 D3 into D18 and D14, X10:20 to П4 X8:19, D26/D29 | [Integrated trial](boot-trials.md#integrated-group-k) clocks both after f0. Physical strobes remain unverified | `0001 58`, `0108 6C` | Scope the release relative to f0 |
| 9 | M2 source for the first I.t2 address load | П4 D27, D34 (+8) | Unknown | `4003 30`, `4100 30` with X1:30 low | Trace the TAB and PK terms |
| 10 | Installed ROM selection | X1:30, П7 J1 | High (entries `0000`, `0100`), low (`4000`, `4100`) | Which half boots | Read the jumper on the specimen. See [board evidence](p6.md) |
| 11 | Net 234 | П3 | [Feedback trial](undocumented.md#cycle-latch) under assumed carry (see 79) | Timing decisions that depend on it | Trace on 3.093.356 |
| 12 | Service timing | П3 D15 delays, call to answer | Uncalibrated | Edge counts, the one-minute window | Scope call, answer and clock together |
| 13 | W0 preset polarity for group K | П4 D20, D6.4, D24, D33.2 | Plus or minus | RSO value at power 3F | Capture W0 across 58 and 6C. With the known-accumulator fixture, check 7E for 46 or 45 |
| 14 | Indirect transfer at F8 | П5 D2 Q15, П6 mux, П2 address | [Clocked trial](startup.md#independent-verilog-checks) transfers RIO to AO at II.t1 and stores at II.t3 | Physical sequence at 0003 | Capture address, access and data through B0 |
| 15 | Source of logical 8A | П1 word 045 lower lane under page zero, П2 read port | F8 at 0003 in writeback trial, unknown at immediate Reset | Three Reset tests | Trace every writer before 02C7 |
| 16 | Other effects of page operation 31 | П4 D3 pin 10, П6 D16 | USP alone or additional data effects | Trial at 1E90 | Verify bus and destination strobes |
| 17 | Conflicting instruction boundaries | Projected 0100 walk at 112A, 112B, 178C | Inferred lengths, speculative paths or overlapping code | Bank comparison | Check predecessor arcs against fetches |
| 18 | Power entry C0 | П6 group B and source commands | Unverified data controls | X1:30 low at 4000 | Observe bus during first I.t2 |
| 19 | A6 mirror in 2000–23FF | П7 v3 X1:22, D2 pins 3/4, D6 pin 20 | Reported hardware fault, [512 bytes absent](p7.md) | Original power 216A and Reset 23E3 | Obtain independent D6 contents and compare surviving bytes |
| 20 | Idle accumulator load | П4 D26/D29 nets 144, 07 and П3 shift registers | Trial clocks logic C at entry, conditional transfer and after stores and RSO loads | Known data in RAM clear loop | Observe parallel load and ALU function at each edge |
| 21 | K1 writeback | П5 D20.2, D32, П4 D14/D34 | Trial retains AO and writes the result at I.t3 without changing W2 | Loop count at 0006 | Observe second write to 0008 and W2 |
| 22 | Missing memory response | П3 D15, П2 MP and answer pins | Trial times out with released high data. Delay and bias unknown | FF00 down to 1F00 | Measure call and reply when expansion is absent |
| 23 | B addressing | П6 D1–D8 pin 13, П5 group B | Select 6 trial assumes high upper inputs | 8D and CD at memory sizing | Confirm omitted inputs and direction |
| 24 | E4 and 41 effects | П5 D2 and group B | Unknown data controls, possibly wrong path | 2A20 and 174C after suspect fetches | Recheck reachability with independent П7 read |
| 25 | Surviving D6 half | П7 v3 D6 pin 20 | Reader A6 low favored by branch distances, physical level unconfirmed | Placement of all eight gaps | Check an independent read against both placements |
| 26 | Front НУ and keyboard RESET | 007-30 S108 and processor initial setup | Separate controls, routing into the CPU unresolved | [Retention and readiness](museum.md) | Trace both lines and compare memory after each |
| 27 | Museum memory revision | 015-93-П 3.061.014 Э3 and processor photo 228 | Relationship to П7 v3 unknown | Applicability of PROM timings and labels | Identify connector, selection and chip organization before mapping |
| 28 | ЛИСТ and SQR timing | 007-30 execution 1, appendix 1 | [Functional results](functional.md) match, electrical timing unverified | П7 0512 and 0324 | Compare key and display bus captures |
| 29 | D6 setup side effects | П7 v3, 216A and 23E3 | Provisional tail copy and program start restore | Reset retention, allocation | Read independent D6 or compare RAM before and after each call |
| 30 | D6 line number and transfer cleanup | П7 v3, 2049 and 204A | Provisional returns | Longer programs and other devices | Check large statement numbers and transfer state against a healthy machine |
| 31 | Interpreter boundaries and output | П7 v3, 207E, 20ED, 21xx and 23xx | [Reconstructed fragments](functional.md) | Untested language paths | Compare an independent read and trace branches on the factory tests |
| 32 | Register windows and return stack | П6 and П1/П2 | B at 18h, R at 20h, 16 circular slots | Functional and edge model agreement | Trace physical address lines and nested calls |
| 33 | Decimal digit carries | П3, operations 35 and 36 | Borrow sampled by alignment | Decimal precision outside examples | Compare digit loops and flag transitions with the ALU |
| 34 | Device re-selection | П11 and 007-30 | Ready key survives repeated read, device 5 responds immediately | Interrupt and display timing | Capture command D, poll and command 9 transactions |
| 35 | КЛАВ input compilation | Д15 scan 12, П7 v3 | КЛАВ passes both registers | Omitted count can redisplay as zero | Compare compiled flags and listing with hardware |
| 36 | Negative index | П7 v3, 20A3 to 20FB | Decrement И00 below zero in ЦИКЛ | Error 7 on underflow, Д15 test 6 needs negative steps | Reconcile Table 16 with a real machine |
| 37 | Editor and compiler side effects | П7 v3, 216A, 22xx, 23F9 | Д15 test 4 passes, 23F9 skips square folding for longer exponents | Other lengths, storage limits and diagnostics | Compare program pointers and stack before and after each edit |
| 38 | Display controls and time | Д15 tests 3, 6 | Counts, patterns and bell codes observed | Wrap, cursor, sound and elapsed time uncertain | Capture both modes and measure the 20 counts |
| 39 | Community string input | 99 Bottles line 19 | Empty quoted assignment gives error 32 | Table 16 and §5.13.12 explain the rejection and zero step | Compare single statements on hardware |
| 40 | Legendre input variable | Д14 §2.11 | А00 assigned, И00 read | Printed example hides discrepancy | Compare independent printing or errata |
| 41 | Recursive calls | Appendix 681 Table 16 | Recursive П09 gives error 33 then recovers. With П01 the error repeats on input | 1867 calls 05C5 and dispatches П01 | Compare interrupt handling after recursion on hardware |
| 42 | Full program memory | 21D8, 2153 | Error 2 then clear restores 2912 free bytes | Relocated check is experimental | Compare surviving program tail before clear |
| 43 | F03 binary output | Appendix 681 pp. 89–91, 110 | F02 reads 40 and 50, F03 reaches the 22FF guard | Numeric packing and range checks missing | Trace the 22A2 and 22BA paths against known byte pairs |
| 44 | Decimal fields | 2319, 2340 and §5.13.6 | Fixed and scientific examples round trip | Malformed input, truncated fields and unusual precisions | Compare raw strings and status on hardware |
| 45 | Fractional loop limits | 20C0, p. 86 | Positive and negative steps stop at the expected values | Rounding close to equality | Compare sub-unit differences at each selected precision |
| 46 | 1993 workbook Appendix I | §§1.1–1.5, OCR | Corrected statistics and fit sessions run. The OCR data imply a slope of 0.5144463, while the example states 0.508 | Four titration sessions run with inferred operators and illustrative constants | Compare figures, operators and constants with page images |
| 47 | 005-33 media | §8.6 and §2.4.3 | П7 zones round trip. [П10](../firmware/trainer-block.md) transfers 4,088 bytes and a sum | Track encoding and physical record boundaries | Compare 3.060.048 ТО with the separator counter in 3.055.146 Э3 |
| 48 | Numeric cassette output | ВЫВОД А(,А01,1) | Count wrap reaches 22F1 | Exit and flush sequence unknown | Compare against a known numeric cassette |
| 49 | Port engineering | РД 31.33.10-87 Appendix 2 | CRT run differs from Figure 4 | Ship parameters and expression transcription | Compare with another copy and reference output |
| 50 | CRT 19 hex | Гангнус line 218 | Pirate marker | Shape and timing unverified | Capture an original БОСГИ screen |
| 51 | Mine surveying | Appendix 7, tables 20–22 | First-series inputs appear reversed and both endings are damaged | Common printer tail and inferred observations | Find complete paper copies and the raw readings |
| 52 | EDTA | Appendix I §1.3.1 line 72 | OCR leaves an excess volume in the logarithm | Units and signs after equivalence uncertain | Compare with a clear image and the derivation in chapter 7 |
| 53 | Жизнь | № 12 (1989), pp. 40–41 | 4 KiB gives error 20, 8 KiB runs | Author’s RAM configuration unknown | Check an original machine with expansion |
| 54 | Искра 015-11 | Appendix 681 §12.4, 1988 figure 2 | Two blocks replay through device 32 | Bus timing, signed samples and external recorder unknown | Compare with 3.048.115 ТО and a capture |
| 55 | Chemistry handbook | ISBN 5-7245-0013-2, pp. 368–371 | [Both reduced reports run](trainer.md) | Full Russian output and pagination unverified | Restore FORMAT blocks and test DISPLAY pauses |
| 56 | Trainer configuration | 007-30 §2.2 and П6 X1:30 | П10 then П9 runs with execution 3 keys | Physical selection and processor revision unclear | Trace X1:30 on a trainer and identify the installed boards |
| 57 | Trainer arithmetic | [Calibration checks](trainer.md#cross-checks) | F differs from the residual calculation | Firmware precision or emulation | Compare intermediate sums and F against a physical machine |
| 58 | Boiler sample | Pavlov et al. pp. 237–243 | 48.5 m² vs graphical 50 | Approximate steam properties | Locate the original input deck |
| 59 | Dryer sample | Pavlov et al. pp. 458–460 | Temperature matches, humidity and gas ratios differ | V(2) uses B before assignment and Y totals exceed one | Check another edition and the original machine listing |
| 60 | [ЛУ table 12](logic-unit.md) | 3.030.002 ТО pp. 37, 44 | 45 claimed, 44 visible rows | 39 shares D3 pin 10 and the bank pulse | Seek another printing or a hardware test |
| 61 | Latched arithmetic store | 3.030.002 ТО §1.5 | Page zero specified | Page zero directed test passes | Verify the page select signal on the circuit |
| 62 | Decimal rounding | 3.030.002 ТО §1.10 | MSB selects rounding | Length and rounding vectors pass | Compare paired 35 and 36 vectors against the arithmetic circuit |
| 63 | Character masks | 3.093.354 D16, D18–D20 | Ю and spaces documented | 4 photo estimates, 89 other approximations | Obtain chip reads or printed dot matrices |
| 64 | Scan and cursor | 2.050.007 D2 and D3.2, 3.093.353 | Logical serialization tested | Pitch and cursor timing approximate | Measure Д15 test 6 on an operating CRT |
| 65 | Display variant | 5.104.144 Э3 | Second interconnect listed on -01 | Installed variant and commands unknown | Seek 5.282.360 and 5.104.144 ТО |
| 66 | ДАРО character generator | Museum item 359 and SD1154 U401 | Printed tests on scan 37 of 9.pdf | Cyrillic mask unknown | Identify and read the 1154-0454 character ROM |
| 67 | Upper P6 address levels | D3–8 pin 15 and D5–8 pins 14/13 | FC/E0/D0 uniquely fit K/A/B | Electrical drive and pulls unknown | Trace board levels at F0 and C0 |
| 68 | Flag strobes | П3 D6/D11, П5 D34 | [Clocking W at 1804 aligns seven resets](flags.md) | Exact read clock phase unknown | Scope 232 and D14.1 |
| 69 | Decimal W2 | 3.030.002 ТО pp. 41–42 | РгО2 copies W1 by §1.10 and all 73 loops agree | Physical correction timing | Trace IV.t2 into D10 |
| 70 | Command return | 21F6 and 016B | JMP 21F8 has no observed fetch | Return or nonlocal dispatch | Trace command exits from 0183 |
| 71 | Reset nibble store | П7 0168 D4 | Seven reads now lead through 18F7 | Lane mask works in the boot profile | Trace П2 write enables and retained high half |
| 72 | Indexed ROM | Trainer 0003, П6 AP and П3 | [30 and 26 reach both idle loops](circuit-boot.md) | Preset strobes and AP save path hypothetical | Probe M2, AP, page and УСП during dispatch |
| 73 | Device service | П7 1854 and keyboard reselect | W1 tracks Ответ ВВ, four absent selections | Reply delay and key retention | Capture ВВ and request through reissued read |
| 74 | Immediate Reset | Both 4 KiB images | 22 waits, two repeated states and two unknown branches in [26 runs](circuit-boot.md) | Required initial RAM and peripheral state | Compare hardware Reset before and after cold initialization |
| 75 | Decimal correction | §1.10 and П3 digit slice | [All exported sessions agree](circuit-boot.md#whole-library-regression) | Correction timing and invalid digits remain open | Probe correction inputs and IV.t2 on 35 and 36 |
| 76 | Expansion select | Life and Piton in 8 KiB | Separate second P1 bank matches both sessions | Select and response delay modeled logically | Verify physical expansion decode and wait behavior |
| 77 | Unlisted decoder outputs | П4 D1 and D3, П5 D1, both drawings | [The decoder study](undocumented.md) finds no visible output load. [Keyboard inputs](undocumented.md#firmware-witnesses) reach $2A, $2B, $32 and $34 as the next fetch | Common pulses may still change state. None of those candidates has retired | Compare AP, РгСМ, W, RAM and ВВ paths for the recorded states with the control equations. Check $3A and $3C separately |
| 78 | Decimal aliases | П4 D3 pins 5 and 6 | 3D and 3E match valid-digit transactions | Net 234 feedback and subtraction selection provisional | Capture IV.t2 during 35/3D and 36/3E |
| 79 | ТгЦ feedback | П5 D23.3 and D26.2 | Trial with III.t3 set and IV.t2 carry reset terminates for all offsets | 225 polarity, clear priority and RAM stalls | Capture X10:34 and 225 across III and IV with offsets 0 and 7 |
| 80 | Control bypass | П2, П4 and П11 | Common clocks clear W0 and release drivers in the trial | Unmodeled contention and IRQ latency | Monitor W, AP and ВВ request during a pending keyboard request |
| 81 | Speculative entry points | П7 and trainer | No stack-matched path to the 15 loose candidates | Unknown dispatch indexes, holes and stack wrap | Capture page, УСП and stack at the candidate callers |
| 82 | A6 acquisition history | First read intermittent, second disconnected | [Both captures mirror D6](p7.md#evidence) | Location of cut, pin bias and integrity outside D6 | Obtain board photographs and independent repeated reads with verified address transitions |
| 83 | Dispatch high bits | Mutations at 2140, 226C and 23F9 | [Out-of-image pages differ](p7-audit.md) | High bits and guard behavior | Trace П6 page inputs on a page operand above 3F |
| 84 | Invalid decimal state | Mutations at 214D, 22C7 and 22F9 | Edge engine guards invalid inputs | Undefined digits in functional path | Capture correction and carry for invalid packed digits |
| 85 | Command return | 21F8–21F9 | Only synthetic branch coverage | Required caller flags and natural reachability | Find a real return path through 016B |
| 86 | П12 word format | 3.055.146 Э3 and 3.060.048 ТО §3.21 | Nine slots follow Р | Bit order, ninth bit, block checks and trailer remain inferred | Capture РГ2, СЧ БИТ and both write lines with known bytes |
| 87 | Transport ready | 005-33 §3.21 and П7 | Table 10 of [3.030.002 ТО](logic-unit.md#cassette-interface) specifies busy and fault replies. The trainer polls after a ready test | Controller latency and rewind speed | Drive the П7 F04 path with the documented replies and vary the busy interval |
| 88 | Overlapping entries | П7 3009 → 23CD | Trainer 0949 → 0808 [confirmed](../firmware/alternate-paths.md). All seven П7 tests at 3004 return at 3006 | Whether the separator scan returns to 3009 | Vary the low two output flags through program commands, then check the call bank |
| 89 | Transfer count branches | П7 2286 → 22F1 and 230C → 23C5 | Both destinations lie in A6 gaps | Conversion overflow paths | Exercise carry with boundary lengths and compare the two branches |
| 90 | Trainer arithmetic branch | 0902 → 0950 | Resolved. [integer-real](../firmware/alternate-paths.md#integer-assignment) executes ORI $57, search-1256-600 reads $22 as a jump operand | Both roles verified | Keep both decodings in the audit |
| 91 | П7 $0379–037B | Keyboard pool and $0378 RET | No table reader or entry found. $6C $23 $7F would add $80 if executed | Earlier code, data or unused space | Find another revision or an incoming edge before classifying |
| 92 | Trainer function descriptors | $2B37–45 | Low nibbles match the lengths of 15 spellings. Bit four distinguishes the first 13 | Flag meaning | Compare SIGN and ENTIER against ABS at $2B90 |
| 93 | Trainer token directory tail | $0BB2–B4 and $0BFC–FF | Cold EDIT calls the banked pointer read at $0BFC. [An empty spelling](firmware-audit.md#how-the-trainer-prints-pr) reads $0BB2–B4 and $0BFC–FE as lengths and offsets | Resolved the additional table use. $0BFF is the return | Check $FD, $FE and $FF at both table readers. The largest token minus one is $FE |
| 94 | Shared arithmetic bytes | П7 $3D00 and trainer $0500 | 146 identical bytes copied through A0 | Constant boundaries and mathematical interpretation | Compare A1 strides and destination bytes for further functions |
| 95 | Packed arithmetic selectors | П7 $3900 and trainer $0103 | cold-record executes $0115–25 between the two matching spans | Whether these bytes also serve as selectors | Watch TABLE at $01F5 while varying functions and precision |
| 96 | Grammar fields | П7 $2E07 and trainer $1700–1FFF | Paired programs narrow down specific spelling and selector ranges | Complete record boundaries and transition meanings | Change one token while holding the surrounding program fixed |
| 97 | Function error 28 | П7 $13D5 | Negative square root reaches $3AF7 with ACC zero on the call | Conditions for the other call at $1AC8 | Capture that incoming edge with a stock calculation |
| 98 | Arithmetic columns | П7 $3D00 and trainer $0500 | 29 short and 11 long columns. The final three match ln(10), π and π/2 | Scale and signs of other columns, including the final D in column $41 | Vary arguments across quadrants and trace the normalization after each copy |
| 99 | Trainer negative powers | $3A9D | Both engines take $3AAE for FORTRAN 0**(-1) | W2 after logic | [Settled carry predicts zero](w2.md). Verify D10 timing and overrides on literal XOR |
| 100 | Trainer coverage | П10 + П9 | 1,740 bytes unseen and eight candidate entries unvisited | Unreached code, tables, overlap or padding | Vary the witnesses in gaps.md and inspect remaining table readers |
| 101 | Power diagnostics | П10 + П9 | 0114 for computed zero, 0115 for literal zero and for overflow, 0116 for a real negative exponent | Official meanings of the [three indices](w2.md) | Compare with an original trainer error list |
| 102 | Trainer RECORD exchange | $1F51 and $0115 | Reply bit zero gates two exchanges through $1F5E before diagnostic 0143 | Physical meanings of $08 and $0F | Compare the I/O sequence with an instrumented drive |
| 103 | Signal equations in 3.030.002 ТО | Tables 2–4 on printed pp. 14–17 and section 6 prose on pp. 13–28 | Tesseract text, unchecked. A seven-reading local vote exists for nine prose pages. It fails on the sideways formula tables | Citing a control-signal condition or a designation from the manual text instead of the scan | Check the flagged designations of pp. 20–21 by eye first, then transcribe tables 2–4 from single-row strips |
| 104 | Negative ENTIER | П10 0949 → 0808 | [entier-tail](../firmware/alternate-paths.md) reproduces all 255 products and rounds +12.76 to 13 | Historical reason for divergence from ALGOL 60 §3.2.5 and effects of writes at $00F8–FF | Compare computed inputs and follow subsequent reads of the overwritten group |
| 105 | Short string record | П7 3652 → 328A via the read retry | [fields-short](../firmware/alternate-paths.md#when-the-cassette-runs-out-of-fields) reports I/O failure 46 and leaves OLD. Manual §5.12.6 describes space fill | Which record or controller condition permits successful padding | The [controls](../firmware/alternate-paths.md#separate-the-name-length-and-arithmetic-effects) copy the following name when present. Compare the offset at 366A with the expected record boundary |
| 106 | Cassette grammar fields | П7 2687–88, 2723–31, 275A–5F, 2768–6D, 295A–61 | Four cassette cases identify the table readers | Descriptor boundaries and individual field meanings | Vary one token at a time and follow each byte into the decoder |
| 107 | Integer assignment | П9 $3FA3 and $3FA7 → П10 $0878 and $0879 | [Indexed readback](../firmware/trainer-fields.md) preserves −1.5 in ALGOL and gives −1 in FORTRAN. [VALUE T](../firmware/trainer-arguments.md) bypasses $3F9B. An INTEGER function result retains 2.5 after $0950 | Why mode two biases the count by $57 | Follow the mode and count across nested function results |
| 108 | Assignment after diagnostic | П10 $08EC, П9 $3E83 and $33DA | [Readback after 0104](../firmware/trainer-calls.md#after-error-0104) shows that the store survives the diagnostic. [Two converted results](../firmware/trainer-links.md#what-survives-a-conversion-error) clear the real bit. A real operand on either side keeps or restores it | Resolved for the additions and differences tested | Compare **add-before**, **add-restore** and **add-bridge** at $21C5, $33DD and $33E3 before the store to I |
| 109 | Short numeric formats | П10 $097C, $13B8, $14B1 | [Narrow and wide fields](../firmware/trainer-fields.md) show −0.E+01, six overflow marks for I8 and a width cap for F20.14 | Which limits follow the intended FORMAT specification | Sweep width and decimal places independently, checking output length and the saved exponent at both precisions |
| 110 | Decimal input after parameter binding | П10 $0738, $03CE and $03EA | [The last writes](../firmware/trainer-arguments.md#where-the-invalid-digits-come-from) trace $FF from $3303 through the operand exchange or the saved group at $A1. The shift splits it into $F0 and $0F. The array cases copy through $3E9A | How does П3 correct a nibble above nine? | Derive the carry and adjusted digit from the adder and correction gates. Test the circuit model over each input nibble before admitting a longer run |
| 111 | Single-unit COMMON storage | П9 $2F1C, $2E57 and $2E59 | In the [four readback controls](../firmware/trainer-storage.md), B and X(2,1) use the same address unless a second unit saves the running end. $2E57 restores pointer eight from nine in both cases | Which trainer declarations or deck conventions guarantee this save, and whether a single-unit overlap is documented | Compare additional statement orders and unit terminators while tracking every write of pointers eight and nine. Check trainer-specific examples against the $2F14 path |
| 112 | EDIT records | П9 $27B2, $2832, $28BD and $2981 | [Repeated initialization, READ loops and a pending formal](../firmware/trainer-editor.md#how-many-bytes-make-one-character) witness $C2, $CF and $8F. [A skipped block save](../firmware/trainer-transfers.md#how-a-jump-changes-the-next-listing) explains $27B5 | Resolved the high-digit six and seven cases | [keys-edit and keys-restore](../firmware/trainer-debug.md#two-tables-for-the-same-byte) read $27BA and $27BB for ЙУ in a comment and a name |
| 113 | Trainer computed GO TO | П9 $366F, $2000 and $3202 | [Leading spaces](../firmware/trainer-cursors.md#moving-the-computed-go-to) place the execution cursor on $40, $50 or a pointer. A second $86 reaches the last label for either selector. The saved dollar key instead stops immediately | Which translation can make the selector expression determine the destination? | Compare actions that write $38 and the links of a computed list. Check the first read of the selector against the copy at $3771 |
| 114 | Return after workspace exhaustion | П9 $20FC, $2294 and $2296 | The [workspace failures](../firmware/capacity.md#why-the-editor-says-recall) enter П10 $0F10. [DISPLAY after 0104](../firmware/trainer-calls.md#after-error-0104) in state two jumps to $290A via $15FD. State three selects a RET at $15F9 | Can $2296 resume a normal call? | Identify the state and most recent saved PC at each poll. Check explicit state writes and the effects of wrapping the hardware stack |
| 115 | П7 translation page boundary | $2A02 and $2A04 | [A lost closing quote](../firmware/capacity.md#п7-allows-a-write-at-equality) accepts equal offsets and reaches $2A0F after 180 writes. The lower-page call remains unvisited | Can the two pointers pass on different pages? | Vary the size of earlier statements to place BB:A2 on a page boundary. Track the first comparison after a page borrow or carry |
| 116 | COMMON initializer stride | П9 $3FC5, $3C81 and $3A6F | [A separate unit](../firmware/trainer-links.md#a-separate-unit-moves-the-bounds) moves the bounds. D-RUN aligns both strides at seven. RUN writes every four bytes and can expose a residual name tag at X(2). With one unit even a seven-byte step reaches the first bound | The intended single-unit convention remains open in question 111 | Compare **common-long**, **common-pad** and **common-align** through the read of the second header. Keep the [invalid-digit limit](../firmware/trainer-declarations.md#a-header-lands-on-a-bound) separate |
| 117 | A bare function name passed by value | П9 $3BCB, $3BE3 and $3A63 | [The block link](../firmware/trainer-links.md#where-00a9-comes-from) supplies $00A9 at the outer level. It moves to $00B8 in **formal-inner**. P can run before the link is replaced. Grouping F runs F first | Did this dialect intentionally exclude the ALGOL 60 exception for a parameterless function? | Compare a trainer language description with §4.7.5.4 and the saved control and address in both runs |
| 118 | COMMENT end before its body | П9 $36CE–D9 | [DEBUG](../firmware/trainer-debug.md#three-ways-to-handle-a-comment) leaves pointer two at the first body byte. Equal pointers and a later end page both reach $3651 | Can a translated or relocated record place the end before the body? | Trace where the low-first end word is written. Follow EDIT and a statement replacement before DEBUG, checking both pointer values |
| 119 | Unmarked expression with a Boolean class | П9 $24D6 | [Reversing two destinations](../firmware/trainer-debug.md#why-a-mixed-assignment-fails-at-the-second-sign) separates $24C2 from $24D6. $2DEA sets the marker for a Boolean name | Can a nonzero class with a clear marker reach $24B2 with a marked predecessor? | Compare paths from $1979 and $19C0 after class restoration, a conditional expression and a procedure result |
| 120 | Class one at execution | П9 $291C and $2942 | [The delayed bind with X](../firmware/trainer-cursors.md#reaching-the-class-one-entry) and a shifted GO TO read $291C for $10 and $1D. Both enter a zero-link scan on the 4 KiB model | Does the listing reader use $2942? | Track the saved high digit at $52 across $29BE and the return to DEBUG. Keep bounded windows distinct from finished runs |
| 121 | Repeated entry after 0102 | П9 $39AB, $2A92 and $3A63 | [The last variable displayed](../firmware/trainer-cursors.md#why-printing-w-changes-a-call) supplies the search origin. Reversing Z and W puts pointer four at $00C2 instead of $00CA | Resolved the role of the last name in these runs | Follow the high and low address bytes separately. In revisit-two the low byte $8F reaches the last offset at $361E |
| 122 | Address-zero scan in ALGOL | П9 $2A92, $39A4 and $3A00 | [The actual return words](../firmware/trainer-cursors.md#where-the-extra-returns-come-from) account for two extra returns in P(F,4). The saved grammar position $0584 supplies a declaration tag in P(F,F) | Resolved for the retained controls | Run `python3 -m tools.argument_scans` to check the writes to the stack and the reads that lead to address zero |
| 123 | Printer status after initialization | 015-30 table 3, П10 $1FD4 and $1FE0 | [A busy response and an immediate completion](../firmware/printer.md#how-the-trainer-chooses-between-commands-nine-and-ten) select different states. The CRT and paper bytes are checked independently | Which path follows from a specific device timing? | Compare the documented mechanical intervals with modelled IO timing. Keep the chosen busy counts separate from elapsed time |
| 124 | Printer reply range | П7 $312C and $314D | [The command table](../firmware/printer.md#what-device-12-promises) defines responses zero through two. Consecutive offset-like bytes follow both tables | Do other output devices return larger statuses? | Check the device-specific interface tables and buffer callers before extending either table or classifying the intervening bytes |
| 125 | Is RESET also coded? | 007-30 manual appendix 1 and 3.040.261 Э3 | [The matrix](../firmware/keyboard.md#what-the-switch-numbers-mean) ends at S107. The appendix prints $6B for Reset, and both trainer rows have $12 at the next position. The drawing reverses the appendix's S108 and S111 labels | Which variant, if any, sends that code? | Compare revisions of 3.040.259 ТО and the RS wiring. Keep the separate Reset path distinct from an injected $6B |
| 126 | Reading a CALL operand as PAGE | П9 $3504, $3515 and $3501 | [The letter O and scan-page](../firmware/trainer-tags.md#reaching-the-operand) select $01 from an XORI operand. PAGE, ADD and DISPATCH restore the same state and perform no writes | Resolved for the selected inputs with no external intervention. Which other shifted tags reach a wait? | Check the next read after each bounded dispatch and keep its stop condition separate from audit coverage |
| 127 | Decimal subtraction after a shifted selector | П10 $07A1 and П9 $352E | [buffer-count](../firmware/trainer-tags.md#how-to-verify-the-boundary) moves $FB from $009B through $0E into $06. $07 holds $0F | What does П3 do with those invalid pairs? | Check the digit correction equations against the guard before using the next instruction as evidence |
| 128 | Return into an ADD operand | П9 $38B3…$38B6 and $2924 | [The shared CALL](../firmware/trainer-position.md#the-instruction-between-two-instructions) leaves $38B6 on the stack and ends before $292A | Is there another entry that consumes this continuation? | Check recorded return words and bank transitions for $38B6, keeping the guard at $292A |
| 129 | Unassigned fields used as text | П9 $3B35, $3E55, $223F and $3202 | [The matched layouts](../firmware/trainer-position.md#when-the-same-address-gives-different-results) distinguish a copied $FF, an interior pair and the saved header. A later allocation supplies $0301 after $83 | Which other bounds and initializers can steer a tag or control byte into a still unseen decision? | Compare the last write at the selected address, the next pair and $44 before the bit tests. Check later allocations after the jump |
| 130 | Quoted field crossing into the program | П9 $3572 and $3584 | [The quote](../firmware/trainer-position.md#what-keeps-printing) closes on the program at $00D9 and reopens at $006D | Can the cursor leave this cycle when the next statement moves? | Shift the closing byte or following operator while holding the low byte $27. Compare display commands and the stack after four passes |
| 131 | Trainer write pipeline | 3.030.002 ТО pp. 30–31, 35, П10 $154B and $154E | [A forward block](../firmware/trainer-block.md) verifies with nonzero data. The manual acknowledges the previous write during command nine | When does the last checksum reach the write head relative to the stop command? | Compare the counter and Рг1 → Рг2 transfer against the $14DE delay in CPU cycles |
| 132 | RECORD failure on the final byte | П10 $1538 and $154B | The payload loop tests W1. The checksum path goes straight to the delay | Does a lost reply on the sum produce a second diagnostic during readback? | Move the loss one frame at a time from the final payload byte through the separator |

## One capture that would settle several rows

A logic analyser on АП, РгМ, the clock and the memory call, answer and
write pins for the first few hundred cycles after power and after Reset
would answer rows 1–6 and 10 together. Record the board revisions
and the X1:30 jumper with the capture.

See the [capture request and comparison format](boot-trials.md#measurement-request-for-a-board-owner).

## Method questions

- **Completeness of the transcription.** The [pin table](pins.csv)
  distinguishes missing drawn sources from untraced inputs for the mux
  slice. Extend it to the remaining controls.
- **Uninitialised RAM.** Keep unknown cells for strict execution. Repeat
  the 13-seed comparison through the first RAM test once reachable.
- **Instruction table.** [3.030.002 ТО, appendix 1](logic-unit.md)
  supplies the encodings. See rows 60–62 for remaining discrepancies.
- **Colon on the screen.** The functional model reaches 1A00, loads
  3A at 1A02 and calls 125C. Trace the П11 signals at device 5 and
  check the cursor position on a real display.

## Expression records and numerical probes

* What consumes the trailing fields $AC through $A9 in the П7 infix
  records? Trace their use beyond $25FD before generalizing the layout
  to adjacent grammar entries. See the [operator comparison](../firmware/reading-guide.md#trace-an-expression-from-the-keyboard).
* `make trainer-search TRAINER_SEED=1987 TRAINER_COUNT=512` retained no
  additional coverage cases. Inspect the five numerical deviations in
  `build/trainer-coverage/search.json` (17, 19, 231, 278 and 359).
  For instance, case 17 prints −0.877775 for SIN(6×7−COS(9)) against
  a host reference near −0.87776016. Compare intermediate precision and
  range reduction before changing either the emulator or the tolerance.

| Interpreter question | Next discriminating observation |
|---|---|
| П7 $A2 after the print delimiter | Compare the final writer and subsequent reader with another line appended and with different print arguments. |
| Trainer workspace option at $2597 | Vary the grammar page and track the masked result through the next workspace consumer. |
| П7 exponent −64 and negative zero | Obtain valid stored bytes through native operations. The trainer's signed zero cannot be assumed on П7. |
| Shared math selector sequences | Separate normalization and argument reduction from approximation steps before assigning coefficient or convergence roles. |
| 9 cubed | Trace how the trainer bypasses the packed selectors that П7 reads 152 times. |
| Trainer CHAR timing | The [PAUSE replay](firmware-audit.md#trainer-reports-a-key-during-char) queues S79 one paced slice after S83. On hardware, measure how long CHAR keeps the keyboard armed before the next poll and compare key acceptance. |
| П7 dispatch over the operand at $37C9 | Replay p7-318 with nearby selectors and compare the cassette state. Establish whether the overlapping slot is intentional. |
| Trainer Reset | All eight candidates from the 604-session comparison have witnesses, including [S108 after STOP](firmware-audit.md#keyboard-reset-after-a-run). Check the first key and retained data when entering Reset from other documented idle modes. |
| Trainer cassette | Compare [the valid and damaged blocks](../firmware/trainer-block.md) with [the empty adapter](firmware-audit.md#end-of-file). What can trigger a real end marker independently of a successful comparison? |
| Trainer RECORD | Trace a nonzero read through commands $0D, $0F and $04. Which register retains data until $158F? Identify physical boundaries in the [4,089-byte write](firmware-audit.md#record-and-automatic-verification). |
| Trainer PR | [Both slots](firmware-audit.md#how-the-trainer-prints-pr) are read in **token-tail-pr** after a full address wrap. An intended command or ordinary diagnostic use remains unconfirmed. Compare $DF from encoded output with an input of $22 to $0D89. |
| П7 transfer at $3630 | Static analysis selects $223F. Record the bank latch, ACC, BD and A4 before the call in a media transfer that reaches $3630. Does the same index convention hold as at $230E? |
| Trainer grammar depth | At $2564, bit five routes action-family descriptors to a depth check. Compare two paths with equal depth and distinct low nibbles. Trace reads of the saved descriptor after $2597 before assigning a role to that payload. |
| П7 format index | $34CB has two observed writer and value combinations. Vary field width and index near a page boundary. Can $0438 borrow or $076B carry on a path returning here? |
| П7 cassette variable count | [Two fields](../firmware/alternate-paths.md#when-the-cassette-runs-out-of-fields) repeat from $3671 to $364B. An early $17 reaches $3652. Compare the retry for a missing final field with a short first field. |
| П7 rewind status | F04(2) returns 2 at $1F7C. Compare a busy and an absent device, checking W1 after the store and the low reply nibble at $1F83 and $1F88. |
| Trainer workspace mode | The original catalog has only 0 and 1 at $2465. Does any natural path reach $2463 with a different value in $35? Compare the low nibble and the stores to $8C and $8D. |
| Trainer workspace selector | No audit session reads selector 4 at $2401. Trace writes to A0 on the incoming path from $23FB and compare the action codes for nested and empty expressions. |
| Trainer program layout | [Short recordings](../firmware/trainer-program.md) preserve input tokens at $04A8. Across the relocation clamp, which saved pointer reliably identifies their start after a cold TAPE load? |
| Trainer mixed FOR list | [Explicit items and STEP ranges](../firmware/trainer-control-flow.md) use different cursor saves. Which pair survives when a range is followed by a single value in the same list? |
