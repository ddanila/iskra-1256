/* Observe the unmodified functional step. No specification or expected outputs. */
#include "functional.h"
#include "isa.h"
#include <stdio.h>
#include <string.h>

static uint8_t rom[16384];
static iskra_functional cpu;
static iskra_observation logbook;

/* Place the two sparse memory-v1 fixture bytes before calling the CPU. */
static void seed(const uint8_t *r) {
    unsigned op = r[1], index = 24 + (op & 7), address;
    if (op < 64) address = r[2];
    else if (iskra_k(op)) address = r[8];
    else if (!(op & 0x30)) address = 32 + (op & 15);
    else if (op & 8) {
        address = 256*r[7] + r[10];
        cpu.ram[index] = r[10];
    } else address = index;
    cpu.ram[address] = r[11];
}

int main(int argc, char **argv) {
    if (argc != 2) return 2;
    int decimal = !strcmp(argv[1], "decimal");
    size_t width = decimal ? 31 : 13;
    uint8_t r[31];
    iskra_functional_init(&cpu, rom, NULL);
    cpu.observe = &logbook;
    while (fread(r, 1, width, stdin) == width) {
        cpu.pc = r[3] + (decimal ? 256*r[4] : 0);
        cpu.bank = cpu.pc & 8192;
        cpu.acc = decimal ? r[2] : r[4];
        cpu.w1 = r[5];
        cpu.w2 = r[6];
        cpu.instructions = 0;
        cpu.ram_size = decimal ? 4096 : 1024*r[12];
        cpu.page = decimal ? 0 : r[7];
        cpu.address = decimal ? 0 : 256*r[9]+r[8];
        rom[cpu.pc] = r[1];
        rom[iskra_next(cpu.pc, 1)] = r[2];
        if (decimal) memcpy(cpu.ram, r+7, 24);
        else seed(r);
        iskra_functional_result status = iskra_functional_step(&cpu);
        int rejected = status == ISKRA_F_ALIAS_DIGIT;
        if ((!rejected && status != ISKRA_F_STEP) || cpu.instructions != (unsigned)!rejected)
            return 3;
        if (decimal) {
            uint8_t out[14] = {rejected, cpu.pc, cpu.pc >> 8, cpu.acc, cpu.w1, cpu.w2};
            memcpy(out+6, cpu.ram, 8);
            if (rejected && (logbook.count != 1 || memcmp(cpu.ram, r+7, 24))) return 4;
            if (fwrite(out, 1, sizeof out, stdout) != sizeof out) return 5;
        } else {
            iskra_access last = logbook.access[logbook.count-1];
            uint8_t out[] = {cpu.pc, cpu.acc, cpu.w1, cpu.w2, cpu.page,
                             cpu.address, cpu.address >> 8, last.present, last.mask, last.value,
                             last.kind, cpu.ram[cpu.address]};
            if (fwrite(out, 1, sizeof out, stdout) != sizeof out) return 5;
        }
    }
    return ferror(stdin);
}
