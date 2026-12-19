/* Directed tests of actual П7 and П10 subroutines. Entry registers are seeded here.
 * Nothing in this executable contributes to cold-start coverage. */
#include "functional.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static uint8_t rom[0x4000];

static void convert(unsigned call, unsigned entry, unsigned reg, unsigned input,
                    unsigned output, unsigned flags) {
    iskra_functional m;
    iskra_functional_init(&m, rom, NULL);
    m.pc = call;
    m.w1 = flags & 1;
    m.w2 = flags & 2;
    uint8_t expected[sizeof m.ram];
    memset(m.ram, 0xa5, sizeof m.ram);
    m.ram[reg] = input;
    memcpy(expected, m.ram, sizeof m.ram);
    expected[reg] = output;

    assert(iskra_functional_step(&m) == ISKRA_F_STEP && m.pc == entry);
    unsigned extra_six = 0;
    while (m.sp) {
        assert(m.instructions < 50);
        if (m.pc == 0x00bf || m.pc == 0x1331) ++extra_six;
        assert(iskra_functional_step(&m) == ISKRA_F_STEP);
    }
    assert(m.pc == call + 2 && !m.acc && !m.bank && !m.page && !m.written);
    assert(!memcmp(expected, m.ram, sizeof m.ram));
    assert(extra_six == ((entry == 0x00af || entry == 0x1321) && input >= 96));
}

static void verify(const char *path, unsigned pack, unsigned unpack,
                   unsigned pack_call, unsigned unpack_call) {
    FILE *f = fopen(path, "rb");
    assert(f && fread(rom, 1, sizeof rom, f) == sizeof rom && fgetc(f) == EOF);
    fclose(f);
    for (unsigned x = 0; x < 100; ++x) {
        unsigned bcd = 16 * (x / 10) + x % 10;
        for (unsigned flags = 0; flags < 4; ++flags) {
            convert(pack_call, pack, 0x1a, x, bcd, flags);
            convert(unpack_call, unpack, 0x19, bcd, x, flags);
        }
    }
}

int main(int argc, char **argv) {
    assert(argc == 3);
    verify(argv[1], 0x00af, 0x07aa, 0x04d6, 0x0489);
    verify(argv[2], 0x1321, 0x1709, 0x1c73, 0x1d0f);
    puts("PASS directed digit conversions, 2 images × 100 inputs × 2 directions × 4 flag states");
}
