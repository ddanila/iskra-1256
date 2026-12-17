# Wind loads on mooring lines — compatibility probe

[РД 31.33.10-87, Appendix 2](https://meganorm.ru/Data2/1/4294817/4294817443.pdf#page=22)
describes the program and six subroutines. The scan used here has the
first statement on PDF page 34 (printed 32), the last on PDF page 47.
Figure 4 is on PDF page 30. The transcription preserves 359 statement
positions and native printer routing. It is provisional and unsuitable
for engineering decisions.

Run `make mooring`. The harness writes four separate sessions and
transcripts under build/mooring. The longer calculation uses a 600 million
instruction limit per contact. The standard survey keeps its normal limit.

* At 4 KiB, ЛИСТ reports 170 free bytes. СЧЕТ produces error 20.
* At 64 KiB the first eleven answers reach statement 36. With device 12
  disconnected, the ROM reports error 43.
* With the text printer connected, the same listing runs to completion.
  See build/mooring/device12.txt for the header and device12.bin for
  raw bytes. DAC exposes this session under **Printer study**.
* The CRT experiment changes only the destination in 35, 44 and 223
  to device 5. It accepts all 65 replies and returns to the prompt.
  It reports excessive elongation for the 21 m line at X=0 and Y=−0.10.
  Figure 4 gives a solution at this position. The result remains partial.

## Reading notes

Two-digit labels, decimal points, straight quotes, the assignment key
and ЗН replace printed typography. Spacing and punctuation of messages
are normalized. Ambiguous signs and indices need an independent reading.
The repeated number around 155 is resolved by successive index assignments.
The wrapped header at 236 is one statement. The following call occupies
237. At 240 the condition uses И01>А30, consistent with the increment
at 254. The last label of П04 and its branch at 258 read М00. Reading
them as М10 duplicates 192 and produces error 16. Statement 251 appears
to repeat АИ09 in the NY column, consistent with several repeated values
in Figure 4. Preserve that reading pending review.

The example supplies ten line geometries and steel parameters. Inputs
follow the program's order, with negative values entered using ЗН.
The width of 32 m and zero windage offset are trial inputs. The text's
number 32 identifies the berth. The ship name uses a hyphen to preserve
15 positions through the keyboard encoder. Check the geometry, angle
conventions, decimal powers in П06, iteration in П03/П04 and missing
ship inputs before drawing any conclusion about numerical accuracy.
