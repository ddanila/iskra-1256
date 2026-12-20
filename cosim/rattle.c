/* The native core is the oracle for instruction state. The independent
 * pin model sees both Cn levels, even though literal fetch fixes Cn low. */
#include "alu.h"
#include "functional.h"
#include "isa.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void evaluate(iskra_functional *m, uint8_t *rom, const uint8_t *in, uint8_t out[8]) {
    const unsigned op = in[0];
    m->pc = in[2] * 256u + in[3];
    if (m->pc >= 16384) abort();
    rom[m->pc] = op;
    rom[iskra_next(m->pc, 1)] = in[1];
    m->acc = in[4];
    m->w1 = in[5];
    m->w2 = in[6];
    if (iskra_functional_step(m) != ISKRA_F_STEP) abort();
    out[0] = m->pc >> 8;
    out[1] = m->pc;
    out[2] = m->acc;
    out[3] = m->w1;
    out[4] = m->w2;
    out[5] = out[6] = out[7] = 0;
    if (op >= I_XOR && op <= I_OR) {
        static const unsigned select[] = {9, 14, 11};
        iskra_alu_output p = iskra_alu(255-in[4], 255-in[1], select[op-I_XOR], true, in[7]);
        out[5] = 255-p.f;
        out[6] = p.carry4_n;
        out[7] = p.carry8_n;
    } else if (op < I_BNW1 || op > I_JMP) abort();
}

int main(int argc, char **argv) {
    if (argc != 3) return 2;
    FILE *f = fopen(argv[1], "rb");
    if (!f || fseek(f, 0, SEEK_END)) return 2;
    long size = ftell(f);
    if (size <= 0 || size % 8) return 2;
    rewind(f);
    uint8_t *rows = malloc(size);
    if (!rows || fread(rows, 1, size, f) != (size_t)size) return 2;
    fclose(f);
    uint8_t rom[16384] = {0};
    iskra_functional m;
    iskra_functional_init(&m, rom, NULL);
    unsigned rounds = strtoul(argv[2], NULL, 10);
    uint64_t hash = 0;
    for (unsigned r = 0; r < rounds; ++r) {
        for (long i = 0; i < size; i += 8) {
            uint8_t out[8];
            evaluate(&m, rom, rows + i, out);
            if (rounds == 1) {
                if (fwrite(out, 1, 8, stdout) != 8) return 1;
            } else {
                uint64_t word;
                memcpy(&word, out, 8); /* x86-64 little endian */
                hash = hash * 31 + word;
            }
        }
    }
    if (rounds > 1) printf("%llu\n", (unsigned long long)hash);
    free(rows);
    return fflush(stdout) != 0;
}
