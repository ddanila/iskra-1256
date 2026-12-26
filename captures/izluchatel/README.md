# «Излучатель», a printed program with its test run

Ten photographs of a fan-fold printout, received in December 2026. The
author, the organization, the date and the origin of the paper are unknown.
If you recognize it, please open an issue so that we can credit the author.
The rights to the program and the photographs stay with their authors.

[The transcription](../../software/izluchatel.txt) keeps all 197 lines. The
program calculates a sound emitter built from piezoelectric elements. Its
prompts ask for the elements, the mechanical loss, the front plate radius and
the impedance and L/C value of each part. It prints resistance, reactance,
impedance and output in (Па/В)·м against frequency. Line 99 divides by 1500,
which fits the speed of sound in water in m/s, so we take the emitter to be
hydroacoustic. The printout names the device ИГА-1.

| Photographs | Contents |
|---|---|
| [01](01.jpg) | A separate Robotron 1154 printer test, run three times |
| [02](02.jpg), [03](03.jpg), [04](04.jpg), [05](05.jpg), [06](06.jpg), [07](07.jpg), [08](08.jpg), [09](09.jpg) | The listing, with overlaps |
| [09](09.jpg), [10](10.jpg) | Free memory and a test run |

## Check against the paper

The test sets every input to 1 and steps the frequency from 1 to 10 Hz.
The unchanged listing prints [the same ten rows](results.txt) on the emulator,
to the last digit. ЛИСТ reports 1148 free bytes with 4 KiB RAM, as on the
paper. Zero and eight look alike in the photographs, so the match confirms
those digits rather than reading them independently.

`make compatibility` repeats the calculation and compares it with the table.

## Readings

- A crease and a tear cross lines 31–32. Photographs 02 and 03 together show both.
- Line 56 prints «ШНАЧЕНИЕ». A handwritten З corrects it. We kept the printed text.
- Ink covers the character before С in line 22. We read a dash. It only appears in the prompt.
- Latin and Cyrillic letters of the same shape cannot be told apart inside strings.
- The heading «ТЕСТ ПРОГРАММЫ» does not come from any line of the program.
