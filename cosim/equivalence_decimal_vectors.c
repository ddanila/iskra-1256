/* Native decimal-v1 replay. Keep the unmodified signed division here. */
#include "functional.h"
#include "decimal_ref.h"
#include <stdio.h>
#include <string.h>

int main(void) {
    static uint8_t rom[16384];
    static iskra_functional m;
    uint8_t r[31];
    m.image = rom;
    m.ram_size = 4096;
    while (fread(r, 1, sizeof r, stdin) == sizeof r) {
        unsigned op = r[1], ctrl = r[2], pc = r[3] + 256u*r[4];
        if (r[0] != 1 || pc >= sizeof rom || ((op & ~8u) != 53 && (op & ~8u) != 54)) return 1;
        unsigned src = ref_source(ctrl), n = ref_length(ctrl), sub = !(op & 1);
        memcpy(m.ram, r+7, 24);
        m.pc = pc;
        m.bank = pc & 8192;
        m.w1 = r[5];
        m.w2 = r[6];
        m.acc = ctrl;
        m.instructions = 0;
        rom[pc] = op;
        bool valid = true;
        for (unsigned i = 0; i < n; i++)
            valid &= ref_valid(m.ram[i]) && ref_valid(m.ram[src+i]);
        unsigned status = valid ? 0 : (op >= 61 ? 1 : 2);
        uint8_t reply[22] = {status, r[3], r[4], ctrl, r[5], r[6]};
        memcpy(reply+6, r+7, 8);
        if (valid) {
            unsigned carry = ctrl >> 7;
            for (unsigned i = 0; i < n; i++) {
                unsigned a = m.ram[i], b = m.ram[src+i];
                unsigned mid = ref_dc(a%16, b%16, carry, sub);
                reply[6+i] = ref_dd(a%16, b%16, carry, sub) + 16*ref_dd(a/16, b/16, mid, sub);
                carry = ref_dc(a/16, b/16, mid, sub);
                reply[14+i] = mid + 2*carry;
                reply[4] = mid ^ sub;
                reply[5] = ref_dw(ctrl, mid, carry, sub);
            }
            reply[1]++;
            reply[3] = 0;
        }
        // Invalid canonical data belongs to the separate characterization.
        if (status != 2 &&
            (iskra_functional_step(&m) != (valid ? ISKRA_F_STEP : ISKRA_F_ALIAS_DIGIT) ||
             m.instructions != valid || m.pc != reply[1] + 256*reply[2] ||
             m.acc != reply[3] || m.w1 != reply[4] || m.w2 != reply[5] ||
             memcmp(m.ram, reply+6, 8) || memcmp(m.ram+8, r+15, 16))) {
            fprintf(stderr, "decimal mismatch at %04x op=%02x control=%02x\n", pc, op, ctrl);
            return 1;
        }
        if (fwrite(reply, 1, sizeof reply, stdout) != sizeof reply) return 1;
    }
    return ferror(stdin);
}
