# Iskra-1256 cassette recordings

Run `make cassette-fetch` from the repository root with Git LFS installed.
It downloads the audio (909 MB) and verifies each file against
[SHA256SUMS](SHA256SUMS). A default clone leaves small Git LFS pointers
at the WAV paths. The default tests run without the recordings.

## Source and identification

These are byte-for-byte copies of the downloaded WAVs. To recover each
download name, prepend `Copy of ` (including the trailing space) to the
filename below. All use stereo 16-bit PCM at 44,100 Hz.

| File | Duration (min:sec) |
| --- | ---: |
| `iskra1256.wav` | 23:20.230 |
| `iskra1256_side2.wav` | 31:10.889 |
| `bad_iskra1256_side2.wav` | 31:23.860 |

The recording date, equipment and reason for the `bad` label are unknown.
Both Side 2 files supply the complementary track when read backwards.
See the [recovered tape catalogue and replay instructions](recovered/).

Keep the originals unchanged. Generate working files under `build/` and
archive verified images and documented reconstructions separately.
