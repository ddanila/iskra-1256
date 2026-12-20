# Iskra-1256 cassette recordings

Run `make cassette-fetch` from the repository root with Git LFS installed.
It downloads the audio (909 MB) and verifies each file against
[SHA256SUMS](SHA256SUMS). A default clone leaves small Git LFS pointers
at the WAV paths. The tests run without the recordings.

## Source and identification

These are byte-for-byte copies of the downloaded WAVs. To recover each
download name, prepend `Copy of ` (including the trailing space) to the
filename below. All use stereo 16-bit PCM at 44,100 Hz.

| File | Duration (min:sec) |
| --- | ---: |
| `iskra1256.wav` | 23:20.230 |
| `iskra1256_side2.wav` | 31:10.889 |
| `bad_iskra1256_side2.wav` | 31:23.860 |

The filenames supply the only side and quality labels. The first file
has no side label. Whether the two files marked `side2` contain the same
material and what prompted the `bad` label remain open. The recording
date, equipment and channel assignments are undocumented.

Keep the originals unchanged and put derived files under `build/`.
The [synthetic cassette model](../../docs/cassette.md) expects two digital
playback lines. Its channel mapping has yet to be verified on these recordings.
