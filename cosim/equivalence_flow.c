#include "equivalence_machine.h"

/* CARD runs the program from an attached card at $2000-3FFF. The image keeps
 * arbitrary bytes there, so a read that misses the card fails the proof. */
#ifdef CARD
#define PROGRAM(a) card.bytes[(a) - ISKRA_CARD_BASE]
#define PRESENT(a) card.valid[(a) - ISKRA_CARD_BASE]
#else
#define PROGRAM(a) image[a]
#define PRESENT(a) valid[a]
#endif

#ifdef OP
extern uint8_t nondet_byte(void);
extern uint16_t nondet_word(void);
extern _Bool nondet_bit(void);

static bool read_ok(iskra_access a, unsigned kind, unsigned addr, bool ok, unsigned value) {
    return a.address == addr && !!a.present == !!ok && a.kind == kind &&
           a.mask == 255 && a.value == (ok ? value : 0);
}

int main(void) {
    iskra_functional m;
    iskra_observation log;
    uint8_t image[16384], valid[16384];
    unsigned op = OP == 0 ? (nondet_byte() & 31) : OP;
    unsigned pc = nondet_word() & 16383;
#ifdef CARD
    iskra_unharvard card;
    pc |= ISKRA_CARD_BASE;
#endif
    unsigned page = pc & 0x3f00;
    unsigned arg = page + (uint8_t)(pc + 1), operand = nondet_byte();
    bool fetch = nondet_bit() ? 1 : 0, second = nondet_bit() ? 1 : 0;
    PROGRAM(pc) = op;
    PROGRAM(arg) = operand;
    PRESENT(pc) = fetch;
    PRESENT(arg) = second;
    disconnect(&m);
    m.image = image;
    m.valid = valid;
    m.observe = &log;
#ifdef CARD
    card.stock = false;
    m.card = &card;
#endif
    m.pc = pc;
    m.bank = nondet_word() & 8192;
    m.sp = nondet_byte() & 15;
    m.written = nondet_word();
    m.instructions = 0;
    m.w1 = nondet_bit() ? 1 : 0;
    m.w2 = nondet_bit() ? 1 : 0;
    m.polled = nondet_bit() ? 1 : 0;
    m.printer = nondet_bit() ? 1 : 0;
    m.acc = nondet_byte();
    bool table = op == 0x26, dispatch = op == 0x30 || op == 0x38;
    unsigned lookup = page + (table ? m.acc : (uint8_t)(pc + 2 + m.acc));
    bool third = nondet_bit() ? 1 : 0;
    unsigned data = nondet_byte();
    // A repeated address denotes the same physical cell, including validity.
    if (table || dispatch) {
        if (lookup == pc) { data = op; third = fetch; }
        else if (lookup == arg) { data = operand; third = second; }
        else { PROGRAM(lookup) = data; PRESENT(lookup) = third; }
    }
    unsigned sp = m.sp, push = (sp + 1) % 16;
    m.stack[sp] = nondet_word() & 16383;
    unsigned slot = nondet_byte() & 15, index = nondet_word();
    unsigned saved = m.stack[slot], ram = m.ram[index];
    unsigned acc = m.acc, latch = m.address, p = m.page, device = m.device;
    unsigned input = m.input, output = m.output;
    bool w1 = m.w1, w2 = m.w2, poll = m.polled, printer = m.printer;
    unsigned next = pc, bank = m.bank, live = m.written, fault = m.fault;
    unsigned status = ISKRA_F_STEP, count = 1;
    bool call = op < 32, ret = op == 0x33 || op == 0x3b;
    if (!fetch) {
        status = ISKRA_F_HOLE;
        fault = pc;
    } else if (call) {
        count = 2;
        if (!second) {
            status = ISKRA_F_HOLE;
            fault = arg;
        } else {
            next = bank + 256 * op + operand;
            sp = push;
            live |= 1u << push;
            if (slot == push) saved = page + (uint8_t)(pc + 2);
        }
    } else if (table || dispatch) {
        count = dispatch ? 3 : 2;
        if (dispatch && !second) {
            count = 2;
            status = ISKRA_F_HOLE;
            fault = arg;
        } else if (!third) {
            status = ISKRA_F_HOLE;
            fault = lookup;
        } else if (op == 0x38 && operand >= 64) {
            status = ISKRA_F_ALIAS_PAGE;
        } else if (table) {
            next = arg;
            acc = data;
        } else {
            next = 256 * operand + data;
            bank = (operand / 32 % 2) * 8192;
            acc = 0;
        }
    } else if (ret) {
        if ((live >> sp) & 1) {
            next = m.stack[sp];
            bank = next & 8192;
            live ^= 1u << sp;
            sp = (sp + 15) % 16;
        } else status = ISKRA_F_STACK;
    } else {
        next = arg;
        bank = pc < 8192 ? 8192 : 0;
    }
#ifdef CARD
    unsigned cell = nondet_word() & (ISKRA_CARD_SIZE - 1);
    unsigned held = card.bytes[cell], live_cell = card.valid[cell];
#endif
    unsigned actual = iskra_functional_step(&m);
#ifdef CARD
    __CPROVER_assert(m.card == &card && !card.stock && card.bytes[cell] == held &&
                     card.valid[cell] == live_cell, "card");
#endif
    __CPROVER_assert(actual == status && m.instructions == (status == 0) && m.fault == fault, "retirement");
    __CPROVER_assert(m.pc == next && m.bank == bank && m.sp == sp, "control");
    __CPROVER_assert(m.stack[slot] == saved && m.written == live, "slots");
    __CPROVER_assert(m.acc == acc && m.address == latch && m.page == p && m.w1 == w1 &&
                     m.w2 == w2 && m.ram[index] == ram && m.input == input && m.output == output &&
                     m.device == device && m.polled == poll && m.printer == printer, "frame");
    __CPROVER_assert(log.count == count && read_ok(log.access[0], ISKRA_FETCH_OP, pc, fetch, op) &&
                    (count < 2 || (table ? read_ok(log.access[1], ISKRA_LOOKUP, lookup, third, data) :
                     read_ok(log.access[1], ISKRA_FETCH_ARG, arg, second, operand))) &&
                    (count < 3 || read_ok(log.access[2], ISKRA_LOOKUP, lookup, third, data)), "reads");
#ifdef WITNESS
    __CPROVER_cover(actual == ISKRA_F_STEP && (pc & 255) == 255);
    __CPROVER_cover(!fetch && actual == ISKRA_F_HOLE);
#if OP < 32
#define CALL_WITNESS(n) __CPROVER_cover(actual == ISKRA_F_STEP && op == n)
    CALL_WITNESS(0); CALL_WITNESS(1); CALL_WITNESS(2); CALL_WITNESS(3);
    CALL_WITNESS(4); CALL_WITNESS(5); CALL_WITNESS(6); CALL_WITNESS(7);
    CALL_WITNESS(8); CALL_WITNESS(9); CALL_WITNESS(10); CALL_WITNESS(11);
    CALL_WITNESS(12); CALL_WITNESS(13); CALL_WITNESS(14); CALL_WITNESS(15);
    CALL_WITNESS(16); CALL_WITNESS(17); CALL_WITNESS(18); CALL_WITNESS(19);
    CALL_WITNESS(20); CALL_WITNESS(21); CALL_WITNESS(22); CALL_WITNESS(23);
    CALL_WITNESS(24); CALL_WITNESS(25); CALL_WITNESS(26); CALL_WITNESS(27);
    CALL_WITNESS(28); CALL_WITNESS(29); CALL_WITNESS(30); CALL_WITNESS(31);
    __CPROVER_cover(fetch && !second && actual == ISKRA_F_HOLE);
#elif OP == 0x26 || OP == 0x30 || OP == 0x38
    __CPROVER_cover(fetch && !third && actual == ISKRA_F_HOLE && m.fault == lookup);
    __CPROVER_cover(actual == ISKRA_F_STEP && lookup == pc);
    __CPROVER_cover(actual == ISKRA_F_STEP && lookup == arg);
#if OP != 0x26
    __CPROVER_cover(fetch && !second && actual == ISKRA_F_HOLE);
#if OP == 0x38
    __CPROVER_cover(actual == ISKRA_F_ALIAS_PAGE);
#else
    __CPROVER_cover(actual == ISKRA_F_STEP && m.pc >= 16384);
#endif
#endif
#elif OP == 0x33 || OP == 0x3b
    __CPROVER_cover(actual == ISKRA_F_STACK);
#endif
#endif
}
#else
#include <stdio.h>
static unsigned get(const uint8_t *p) { return p[0] + 256u * p[1]; }
static void put(uint8_t *p, unsigned v) { p[0] = v; p[1] = v >> 8; }

int main(void) {
    uint8_t r[54], image[16384], valid[16384];
    while (fread(r, 1, 46, stdin) == 46) {
        iskra_functional m;
        iskra_observation log;
        iskra_functional_init(&m, image, valid);
        m.observe = &log;
        m.pc = get(r+5);
        if (m.pc >= 16384 || r[11] >= 16) return 1;
        unsigned arg = (m.pc & 0x3f00) + (uint8_t)(m.pc + 1);
        image[m.pc] = r[1];
        image[arg] = r[2];
        valid[m.pc] = r[4] & 1;
        valid[arg] = (r[4] >> 1) & 1;
        if (r[1] == 0x26 || r[1] == 0x30 || r[1] == 0x38) {
            unsigned off = r[1] == 0x26 ? r[8] : (uint8_t)(m.pc + 2 + r[8]);
            unsigned lookup = (m.pc & 0x3f00) + off;
            if (lookup != m.pc && lookup != arg) {
                image[lookup] = r[3];
                valid[lookup] = (r[4] >> 2) & 1;
            }
        }
        m.bank = r[7] * 8192;
        m.acc = r[8];
        m.w1 = r[9];
        m.w2 = r[10];
        m.sp = r[11];
        m.written = get(r+12);
        for (int i=0; i<16; i++) m.stack[i] = get(r+14+2*i);
        r[46] = iskra_functional_step(&m);
        put(r+5, m.pc);
        r[7] = m.bank >> 13;
        r[8] = m.acc;
        r[9] = m.w1;
        r[10] = m.w2;
        r[11] = m.sp;
        put(r+12, m.written);
        for (int i=0; i<16; i++) put(r+14+2*i, m.stack[i]);
        r[47] = log.count;
        if (log.count > 3) return 1;
        for (unsigned i=0; i<3; i++)
            put(r+48+2*i, i < log.count ? log.access[i].address : 0);
        if (fwrite(r, 1, sizeof r, stdout) != sizeof r) return 1;
    }
    return ferror(stdin);
}
#endif
