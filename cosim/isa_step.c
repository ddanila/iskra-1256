/* isa-batch peer. Only fixture translation and observation, no decoder. */
#include "functional.h"
#include <stdio.h>
#include <string.h>

static void word(uint8_t *p, unsigned x) { p[0] = x; p[1] = x >> 8; }

int main(void) {
    uint8_t r[48], rom[16384], valid[16384];
    iskra_functional m;
    iskra_observation log;
    while (fread(r, 1, sizeof r, stdin) == sizeof r) {
        iskra_functional_init(&m, rom, valid);
        m.observe = &log;
        m.pc = r[3] + 256*r[4];
        if (m.pc >= sizeof rom || r[11] > 15 || r[45]) return 2;
        unsigned arg = (m.pc & 0x3f00) | ((m.pc+1) & 255);
        memset(rom, r[17], sizeof rom);
        memset(valid, !!(r[18]&4), sizeof valid);
        rom[m.pc] = r[0];
        rom[arg] = r[1];
        valid[m.pc] = r[18]&1;
        valid[arg] = !!(r[18]&2);
        m.acc = r[2];
        m.w1 = r[5];
        m.w2 = r[6];
        m.bank = r[7]*8192;
        m.page = r[8];
        m.address = r[9] + 256*r[10];
        m.sp = r[11];
        m.written = r[12] + 256*r[13];
        for (int i=0; i<16; i++) m.stack[i] = 0x1234;
        m.input = r[14];
        m.output = r[15];
        m.keys.request = r[16];
        m.polled = r[19];
        memset(m.ram, r[20], sizeof m.ram);
        memcpy(m.ram, r+21, 24);
        m.ram_size = r[46]*1024;
        unsigned result = iskra_functional_step(&m);
        static const uint8_t status[] = {0,1,255,2,3,4,255,255,5,6};
        if (result >= sizeof status || status[result] == 255) return 3;
        uint8_t out[35] = {status[result], m.pc, m.pc>>8, m.acc, m.w1, m.w2,
            m.bank>>13, m.page, m.address, m.address>>8, m.sp, m.written,
            m.written>>8, 0, 0, m.input, m.output, m.device, m.polled, m.ram[m.address]};
        word(out+13, m.stack[m.sp]);
        memcpy(out+20, m.ram, 8);
        for (unsigned j=0; j<log.count; j++) {
            if (log.access[j].kind > ISKRA_LOOKUP) continue;
            if (out[28] >= 3) return 4;
            word(out+29+2*out[28]++, log.access[j].address);
        }
        if (fwrite(out, 1, sizeof out, stdout) != sizeof out) return 5;
    }
    return ferror(stdin);
}
