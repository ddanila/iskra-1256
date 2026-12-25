#include "functional.h"
#include "equivalence_memory.h"

#ifdef OP
extern uint8_t nondet_byte(void);
extern uint16_t nondet_word(void);
extern _Bool nondet_bit(void);

static bool access_ok(iskra_access entry, unsigned kind, unsigned addr,
                      unsigned value, unsigned mask, bool present) {
    return entry.kind == kind && entry.address == addr && entry.value == value &&
           entry.mask == mask && entry.present == present;
}

int main(void) {
    uint8_t op = OP | (nondet_byte() & (COUNT - 1));
    uint8_t arg = nondet_byte(), offset = nondet_byte(), page = nondet_byte();
    uint8_t acc = nondet_byte(), bank_page = nondet_byte() & 63;
    bool z = nondet_bit(), c = nondet_bit();
    uint16_t latch = nondet_word(), index = nondet_word();
    uint8_t kib = nondet_byte();
    __CPROVER_assume(kib == 4 || kib == 8 || kib == 16 || kib == 32 || kib == 48 || kib == 64);
    unsigned size = kib * 1024u, pc = bank_page * 256u + offset;
    unsigned next = bank_page * 256u + (uint8_t)(offset + 1);
    uint8_t rom[16384];
    __CPROVER_havoc_object(&rom);
    rom[next] = arg;
    rom[pc] = op;
    iskra_functional m;
    iskra_observation log;
    // CBMC models uninitialized local storage with fresh symbolic values.
    m.image = rom;
    m.observe = &log;
    m.valid = NULL;
    m.reads = NULL;
    m.analog = NULL; /* No caller-owned converter in CPU proofs. */
    m.adc = NULL;
    m.tape = NULL;
    m.daro = NULL;
    m.ram_size = size;
    m.pc = pc;
    m.acc = acc;
    m.page = page;
    m.address = latch;
    m.w1 = z;
    m.w2 = c;
    m.instructions = 0;
    m.bank = pc & 8192;
    m.sp = nondet_byte() & 15;
    uint8_t sp = m.sp, input = m.input, output = m.output, device = m.device;
    uint16_t stack = m.stack[index % 16], written = m.written, fault = m.fault;
    bool printer = m.printer, polled = m.polled;

    unsigned mode = ref_mode(op), idx = ref_idx(mode, op, arg, latch);
    uint8_t ptr = m.ram[idx];
    unsigned addr = ref_target(mode, idx, page, ptr);
    uint8_t cell = m.ram[addr], prior = m.ram[index];
    memory_result e = transition(op, arg, offset, acc, z, c, page, latch, ptr, cell, size);
    bool write = e.action == 2 || mode == 5;
    unsigned count = op < 63 ? 2 : 1;
    iskra_functional_result status = iskra_functional_step(&m);
    __CPROVER_assert(status == ISKRA_F_STEP && m.instructions == 1, "retire");
    __CPROVER_assert(m.pc == bank_page * 256u + e.pc && m.acc == e.acc &&
                     m.w1 == e.w1 && m.w2 == e.w2, "state");
    __CPROVER_assert(m.address == addr && m.page == e.page && m.ram_size == size &&
                     m.bank == (pc & 8192) && m.sp == sp && m.written == written, "registers");
    __CPROVER_assert(m.input == input && m.output == output && m.device == device &&
                     m.printer == printer && m.polled == polled && m.fault == fault, "io");
    __CPROVER_assert(m.ram[index] == (write && e.present && index == addr ? e.data : prior)
                     && m.stack[index % 16] == stack, "storage");
    bool ok = access_ok(log.access[0], ISKRA_FETCH_OP, pc, op, 255, true);
    if (count == 2) ok &= access_ok(log.access[1], ISKRA_FETCH_ARG, next, arg, 255, true);
    if (mode == 4) ok &= access_ok(log.access[count++], ISKRA_RAM_READ, idx, ptr, 255, true);
    if (mode != 0)
        ok &= access_ok(log.access[count++], write ? ISKRA_RAM_WRITE : ISKRA_RAM_READ,
                        addr, write ? e.data : (e.present ? cell : 0), e.mask, e.present);
    __CPROVER_assert(ok && count == log.count, "transactions");
#ifdef REACH
    __CPROVER_assert(0, "reachable");
#endif
}
#else
#include <stdio.h>
int main(void) {
    static iskra_functional m;
    static uint8_t rom[16384];
    m.image = rom;
    uint8_t r[13];
    while (fread(r, 1, sizeof r, stdin) == sizeof r) {
        if (r[0] != 1) return 1;
        memory_result e = transition(r[1], r[2], r[3], r[4], r[5], r[6], r[7],
                                     r[8] + 256*r[9], r[10], r[11], 1024*r[12]);
        m.ram_size = 1024*r[12];
        m.pc = 0x3f00 + r[3];
        rom[m.pc] = r[1];
        rom[0x3f00 + (uint8_t)(r[3] + 1)] = r[2];
        m.acc = r[4];
        m.w1 = r[5];
        m.w2 = r[6];
        m.page = r[7];
        m.address = r[8] + 256*r[9];
        unsigned idx = ref_idx(e.mode, r[1], r[2], m.address);
        m.ram[idx] = r[10];
        m.ram[e.address] = e.mode == 4 && idx == e.address ? r[10] : r[11];
        if (e.mode == 4 && idx == e.address)
            e = transition(r[1], r[2], r[3], r[4], r[5], r[6], r[7], m.address, r[10], r[10], m.ram_size);
        unsigned initial = m.ram[e.address];
        unsigned after = e.present && (e.action == 2 || e.mode == 5) ? e.data : initial;
        if (iskra_functional_step(&m) != ISKRA_F_STEP || m.pc != 0x3f00 + e.pc ||
            m.acc != e.acc || m.w1 != e.w1 || m.w2 != e.w2 || m.page != e.page ||
            m.address != e.address || m.ram[e.address] != after) {
            fprintf(stderr, "native memory mismatch %02x at %04x\n", r[1], e.address);
            return 1;
        }
        uint8_t out[] = {e.pc, e.acc, e.w1, e.w2, e.page, e.address, e.address >> 8,
                         e.mode, e.action, e.present, e.mask, e.data};
        if (fwrite(out, 1, sizeof out, stdout) != sizeof out) return 1;
    }
    return ferror(stdin);
}
#endif
