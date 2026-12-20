/* Directed tests of actual П7 and П10 subroutines. Entry registers are seeded here.
 * Nothing in this executable contributes to cold-start coverage. */
#include "functional.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static uint8_t rom[0x4000];

/* Enter the actual selector with index two. Non-digits test the limit of
 * the argument about W2 at $2560. They are not examples of legal input. */
static void check_prefix(void) {
    iskra_functional m;
    iskra_functional_init(&m, rom, NULL);
    iskra_observation bus;
    m.observe = &bus;
    unsigned carries = 0;
    for (unsigned x = 0; x < 256; ++x)
        for (unsigned ch = 0; ch < 256; ++ch)
            for (unsigned flags = 0; flags < 4; ++flags) {
                m.pc = 0x2521;
                m.acc = 2;
                m.w1 = flags & 1;
                m.w2 = flags & 2;
                m.ram[0x2f] = ch;
                m.ram[0x43] = x;
                unsigned d = (ch - 0x30) & 255, sum = 10 * x + d;
                unsigned prefix_writes = 0;
                assert(iskra_functional_step(&m) == ISKRA_F_STEP && m.pc == 0x2549);
                for (unsigned step = 0; m.pc != 0x250f && m.pc != 0x25df; ++step) {
                    assert(step < 24);
                    if (m.pc == 0x2560) {
                        assert(x < 22 && m.w2 == (sum >= 256));
                        if (d < 10) assert(!m.w2);
                        carries += m.w2;
                    }
                    assert(iskra_functional_step(&m) == ISKRA_F_STEP);
                    for (unsigned i = 0; i < bus.count; ++i) {
                        const iskra_access *a = &bus.access[i];
                        if (a->kind != ISKRA_RAM_WRITE) continue;
                        assert(a->address == 0x18 || a->address == 0x20 || a->address == 0x43);
                        prefix_writes += a->address == 0x43;
                    }
                }
                assert(!m.acc && m.bank == 0x2000 && !m.sp && !m.page);
                assert(prefix_writes == (x < 22));
                assert(m.ram[0x18] == (x < 22 ? x * 2 : x) && m.ram[0x20] == d);
                assert(m.ram[0x43] == (x < 22 ? sum & 255 : x));
                assert(m.pc == (x < 22 && sum < 256 ? 0x250f : 0x25df));
            }
    /* For each prefix below 22 exactly 10x byte values cause overflow. */
    assert(carries == 4 * 10 * 21 * 22 / 2);
    puts("PASS directed trainer decimal prefix, 256 prefixes × 256 BF values × 4 flag states");
}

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
    assert(extra_six == ((entry == 0x00af || entry == 0x1321) && (input & 127) >= 96));
}

static void verify(const char *path, unsigned pack, unsigned unpack,
                   unsigned pack_call, unsigned unpack_call) {
    FILE *f = fopen(path, "rb");
    assert(f && fread(rom, 1, sizeof rom, f) == sizeof rom && fgetc(f) == EOF);
    fclose(f);
    for (unsigned x = 0; x < 256; ++x) {
        /* Doubling a multiple of eight discards the original sign bit.
         * Counts above 99 have a nondecimal high nibble, visible as
         * punctuation when the trainer adds $30 in wide F fields. */
        unsigned value = x & 127;
        unsigned pair = 16 * (value / 10) + value % 10;
        for (unsigned flags = 0; flags < 4; ++flags) {
            convert(pack_call, pack, 0x1a, x, pair, flags);
            convert(unpack_call, unpack, 0x19, x, 10 * (x >> 4) + (x & 15), flags);
        }
    }
}

int main(int argc, char **argv) {
    assert(argc == 3);
    verify(argv[1], 0x00af, 0x07aa, 0x04d6, 0x0489);
    check_prefix();
    verify(argv[2], 0x1321, 0x1709, 0x1c73, 0x1d0f);
    puts("PASS directed digit conversions, 2 images × 256 inputs × 2 directions × 4 flag states");
}
