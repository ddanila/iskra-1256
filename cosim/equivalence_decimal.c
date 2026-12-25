/* One bounded production step, including the alias preflight and observation log. */
#include "functional.h"
#include "decimal_ref.h"

extern uint8_t nondet_byte(void);
extern uint16_t nondet_word(void);
extern _Bool nondet_bit(void);

static bool event(iskra_access e, unsigned kind, unsigned address, unsigned data) {
    return e.kind == kind && e.address == address && e.value == data && e.present && e.mask == 255;
}

int main(void) {
    uint8_t rom[16384];
    iskra_functional m;
    iskra_observation log = {0};
    unsigned op = 53u + SUB + 8u * ALIAS;
    unsigned control = (nondet_byte() & 248) | OFFSET;
    unsigned pc = nondet_word() & 16383, index = nondet_word();
    uint8_t w1 = nondet_bit(), w2 = nondet_bit();
    uint8_t kib = nondet_byte();
    __CPROVER_assume(kib == 4 || kib == 8 || kib == 16 || kib == 32 || kib == 48 || kib == 64);
    rom[pc] = op;
    m.image = rom;
    m.valid = NULL;
    m.reads = NULL;
    m.analog = NULL; /* No caller-owned converter in CPU proofs. */
    m.observe = &log;
    m.tape = NULL;
    m.adc = NULL;
    m.daro = NULL;
    m.instructions = 0;
    m.pc = pc;
    m.bank = pc & 8192;
    m.sp = nondet_byte() & 15;
    m.acc = control;
    m.w1 = w1;
    m.w2 = w2;
    m.ram_size = kib * 1024u;
    unsigned prior = m.ram[index], stack = m.stack[index % 16], written = m.written;
    unsigned page = m.page, sp = m.sp, latch = m.address;
    unsigned device = m.device, in = m.input, out = m.output, fault = m.fault;
    bool printer = m.printer, polled = m.polled;

    unsigned src = ref_source(control), count = ref_length(control);
    unsigned carry = control >> 7, lo = 0, expected = prior;
    uint8_t a[8], b[8], result[8];
    bool valid = true;
    for (unsigned i = 0; i < count; ++i) {
        a[i] = m.ram[i];
        b[i] = m.ram[src+i];
        valid &= ref_valid(a[i]) && ref_valid(b[i]);
        lo = ref_dc((a[i]&15u), (b[i]&15u), carry, SUB);
        result[i] = ref_dd((a[i]&15u), (b[i]&15u), carry, SUB)
                  + 16 * ref_dd((a[i]>>4), (b[i]>>4), lo, SUB);
        carry = ref_dc((a[i]>>4), (b[i]>>4), lo, SUB);
        if (index == i) expected = result[i];
    }
    __CPROVER_assume(valid || op >= 61);
    iskra_functional_result status = iskra_functional_step(&m);
    __CPROVER_assert(m.bank == (pc & 8192) && m.page == page &&
                     m.sp == sp && m.stack[index % 16] == stack && m.written == written &&
                     m.ram_size == kib * 1024u && m.input == in && m.output == out &&
                     m.device == device && m.fault == fault && m.printer == printer &&
                     m.polled == polled, "frame");
    __CPROVER_assert(event(log.access[0], ISKRA_FETCH_OP, pc, op), "fetch");
    if (valid) {
        __CPROVER_assert(status == ISKRA_F_STEP && m.instructions == 1 && !m.acc &&
                         m.pc == ((pc & 0x3f00) | ((pc + 1) & 255)) &&
                         /* П2 D21/D22 stop on source byte seven and the last result. */
                         m.address == ((control & 8) | 7) * 16 + count - 1, "retire");
        __CPROVER_assert(m.w1 == (lo ^ SUB) &&
                         m.w2 == ref_dw(control, lo, carry, SUB), "flags");
        __CPROVER_assert(m.ram[index] == expected, "storage");
        bool ok = log.count == 1 + 3*count;
        for (unsigned i = 0; i < count; ++i) {
            ok &= event(log.access[3*i+1], ISKRA_RAM_READ, src+i, b[i]) &&
                  event(log.access[3*i+2], ISKRA_RAM_READ, i, a[i]) &&
                  event(log.access[3*i+3], ISKRA_RAM_WRITE, i, result[i]);
        }
        __CPROVER_assert(ok, "transactions");
    } else {
        __CPROVER_assert(status == ISKRA_F_ALIAS_DIGIT && !m.instructions &&
                         m.pc == pc && m.acc == control && m.w1 == w1 && m.w2 == w2 &&
                         m.ram[index] == prior && m.address == latch && log.count == 1, "reject");
    }
#ifdef REACH
    __CPROVER_assert(!(valid && op < 61), "canonical");
    __CPROVER_assert(!(valid && op >= 61), "alias");
    __CPROVER_assert(valid, "invalid");
#endif
}
