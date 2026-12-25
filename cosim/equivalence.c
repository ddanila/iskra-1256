/* Compile one opcode per proof. No instruction bodies are substituted. */
#include "functional.h"
#include "alu.h"
#include "reference.h"

extern unsigned char nondet_byte(void);
extern _Bool nondet_bit(void);

#ifdef REACH
#define REACHED() __CPROVER_assert(0, "reachable")
#else
#define REACHED() ((void)0)
#endif

int main(void) {
    uint8_t acc = nondet_byte(), arg = nondet_byte();
    uint8_t page = nondet_byte() & 63, offset = nondet_byte();
    bool z = nondet_bit(), c = nondet_bit(), cn = nondet_bit();
#ifdef TRAINER
    page = 0x3a;
    offset = 0x9b;
    arg = 0x80;
#endif
    expected e = reference(OP, page, offset, acc, arg, z, c, cn);
#ifdef SELECTOR
    iskra_alu_output p = iskra_alu(255 - acc, 255 - arg, SELECTOR, true, cn);
    __CPROVER_assert(255 - p.f == e.f && p.carry4_n == e.c4 && p.carry8_n == e.c8, "pins");
#else
    uint8_t rom[16384];
    __CPROVER_havoc_object(&rom);
    unsigned pc = page * 256u + offset;
    rom[page * 256u + (uint8_t)(offset + 1)] = arg;
    rom[pc] = OP;
#ifdef TRAINER
    rom[0x3a9d] = 0x2e;
    rom[0x3a9e] = 0xae;
#endif
    iskra_functional m;
    // Auxiliary state is unconstrained. Disable optional instrumentation
    // and make the ROM fully readable, without expanding a 64 KiB memset.
    __CPROVER_havoc_object(&m);
    m.image = rom;
    m.valid = NULL;
    m.observe = NULL;
    m.reads = NULL;
    m.analog = NULL; /* No caller-owned converter in CPU proofs. */
    m.instructions = 0;
    m.ram_size = 4096;
    m.adc = NULL;
    m.daro = NULL;
    m.tape = NULL;
    m.pc = pc;
    m.acc = acc;
    m.w1 = z;
    m.w2 = c;
    m.sp = nondet_byte() & 15;
    m.page = nondet_byte();
    m.bank = page & 32 ? 8192 : 0;
    m.address = nondet_byte() * 256u + nondet_byte();
    uint8_t device = m.device, input = m.input, output = m.output;
    bool polled = m.polled, printer = m.printer;
    uint16_t fault = m.fault;
    uint8_t prior_page = m.page, sp = m.sp;
    uint16_t bank = m.bank, address = m.address, written = m.written;
    unsigned index = nondet_byte() * 256u + nondet_byte();
    uint8_t ram = m.ram[index];
    uint16_t stack = m.stack[index % 16];
    iskra_functional_result status = iskra_functional_step(&m);
    __CPROVER_assert(status == ISKRA_F_STEP && m.instructions == 1, "retire");
    __CPROVER_assert(m.pc == e.pg * 256 + e.pc && m.acc == e.val &&
                     m.w1 == e.w1 && m.w2 == e.w2, "state");
#ifdef TRAINER
    expected t = reference(46, e.pg, e.pc, e.val, 174, e.w1, e.w2, 0);
    status = iskra_functional_step(&m);
    __CPROVER_assert(status == ISKRA_F_STEP && m.instructions == 2 &&
                     m.pc == t.pg * 256 + t.pc && m.acc == t.val &&
                     m.w1 == t.w1 && m.w2 == t.w2 &&
                     m.pc == (acc >= 128 ? 0x3aae : 0x3a9f), "trainer");
#endif
    __CPROVER_assert(m.page == prior_page && m.sp == sp &&
                     m.bank == bank && m.address == address &&
                     m.written == written, "registers");
    __CPROVER_assert(m.device == device && m.input == input && m.output == output &&
                     m.polled == polled && m.printer == printer && m.fault == fault, "io");
    __CPROVER_assert(m.ram[index] == ram &&
                     m.stack[index % 16] == stack, "storage");
#endif
    REACHED();
}
