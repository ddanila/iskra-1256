# Электроника-60 exchange programs by А. П. Ростов

А. П. Ростов wrote both programs and drew the schematic. They are the
author of the [1988 paper](../../docs/literature.md#rostov) on the complex
that joined an Искра-1256 to an Электроника-60, and found these files in
their own archive in December 2026. Credit А. П. Ростов when reusing them.
The rights stay with the author.

| File | Contents | SHA-256 |
|---|---|---|
| [IS.Q](IS.Q) | Quasic source, file date 10 March 1987 | `834cbfef31e48215de5720bcde6ef747c6f3f07dce75f53d8e2e7c924e4d47bd` |
| [ISKRA.Q](ISKRA.Q) | Later version, file date 14 July 1987 | `bd0b7196d03d854aa270319860e6bfd655d5b9e6a6208a4be629ad22c074fcd9` |
| [is-is-fragment.jpg](is-is-fragment.jpg) | Screen photograph of an unfinished adapter schematic | `9da46a92cc4418f020859f78c7c9119a57aa339e995b1fb8ae0e34f6cecd1ee6` |

The sources keep their original line endings and zero padding. Both run on
the Электроника-60. The program at the Искра end is not among them.

## Byte exchange

`KARS` is the status byte at octal 164374 and `KADAT` the data byte at
164376. The host waits while the status is zero, then reads or writes one
data byte. It uses the same test in both directions.

| Step | Lines | Behavior |
|---|---|---|
| Start receiving | 28–29 | Write zero to the data register, then wait without a limit |
| Receive | 30–70 | Poll before each byte. Stop after more than 20,000 empty polls or when the loop ends |
| Send | 90 | Poll without a limit before each byte |

The program adds no header, length or checksum. A pause is the only end
marker. The code does not say which status bit is set, why line 28 writes
zero or how the controller chooses a direction. Since every byte is polled
separately, the controller must clear the status after each access.

After a pause, the number printed as received is the index of the last
byte, one less than the count. ISKRA.Q sends indices 0 to N, so typing the
printed number as N returns every byte. IS.Q sends 1 to N and omits byte 0.
ISKRA.Q also raises the receive loop's upper index from 1023 to 12000.

## RK disk format

The built-in «DOS RK (V.01)» drives an RX01-style controller at octal
177170 and 177172. Sector numbers start at 1. Each track holds 26 sectors
of 128 bytes, filled in order from track 0, sector 1.

Sectors 1–32 hold 256 directory entries of 16 bytes. Files start at
sector 33 by convention. The program does not enforce it.

| Entry bytes | Meaning |
|---|---|
| 0–1 | First sector, high byte first |
| 2–3 | Last sector |
| 4–5 | N as typed by the operator |
| 6–15 | Name, padded with full stops |

When N is a multiple of 128, line 8210 allocates one sector too few for
byte N, so the disk loses that byte. A 256-byte block has N = 255 and is safe.

`python3 -m tools.rk_disk IMAGE OUTPUT` lists a raw disk image and extracts
its files. The [reader](../../tools/rk_disk.py) needs all 77 tracks in
physical order, without the reordering used for RT-11 images. It has been
checked against images built from these rules, not against an original disk.

## Schematic

The drawing shows an address decoder, an inverting 8287 data buffer and
gated IOR, IOW and A00 lines. The fragment ends at connector contacts
01, 09–16, 24 and 25.

The decoder responds when lines A2–A7 and A10–A19 are high and A8 and A9
are low. If the bus carries inverted addresses, that is 300–303 hex, the
range IBM PC adapters commonly use for prototypes. The inverting data
buffer fits this reading. The host computer and the other end of the cable
are not named, so this is not evidence for the Электроника-60 controller.
