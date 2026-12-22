/* One cold contact replay per process. No devices attached to this arithmetic
 * fixture. The keyboard is embedded and the only shared pointers are immutable. */
#define _POSIX_C_SOURCE 200809L
#include "functional.h"
#include "isa.h"
#include "trainer.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

typedef struct {
  iskra_functional cpu;
  uint64_t poll;
  unsigned key;
} snapshot;
static snapshot entry, selector, exit_state, live;
static uint8_t rom[16384], valid[16384], keys[256];
static unsigned nkeys, hits[16384], exits[16384];
static int fault, trace;
static unsigned limit = 8192, operation, precision;

static void visit(unsigned pc, unsigned next) {
  hits[pc]++;
  if (rom[pc] >= I_BNW1 && rom[pc] <= I_BW2)
    exits[pc] |= next == iskra_next(pc, 2) ? 1 : 2;
}

static double now(void) {
  struct timespec t;
  clock_gettime(CLOCK_MONOTONIC, &t);
  return t.tv_sec + t.tv_nsec * 1e-9;
}

static void restore(const snapshot *s) {
  /* Skip only the uninstalled 60 KiB. No external mutable device or observer
   * can be aliased by this copy. Cold boot zeroes the entire structure. */
  const iskra_functional *m = &s->cpu;
  if (m->ram_size != 4096 || m->adc || m->tape || m->daro || m->reads || m->observe)
    abort();
  memcpy(&live, s, offsetof(iskra_functional, ram) + m->ram_size);
  size_t offset = offsetof(iskra_functional, acc);
  memcpy((char *)&live + offset, (const char *)s + offset, sizeof live - offset);
}

#include "trainer_arithmetic.h"

static void cold(void) {
  memset(&live, 0, sizeof live);
  iskra_functional *m = &live.cpu;
  iskra_functional_init(m, rom, valid);
  unsigned stage = 0;
  for (unsigned i = 0; i < 2000000; ++i) {
    if (!stage && m->pc == (operation ? operation : 0x686)) { entry = live; stage++; }
    if (stage == 1 && m->pc == (operation ? 0x664 : 0x6c8)) { selector = live; stage++; }
    if (stage == 2 && m->pc == (operation ? 0x7f1 : 0x6db)) { exit_state = live; stage++; }
    int result = iskra_functional_step(m);
    if (result == ISKRA_F_STEP || result == ISKRA_F_DISPLAY) continue;
    if (result != ISKRA_F_WAIT || !m->keys.armed) break;
    if (trainer_continue(m, &live.poll)) continue;
    if (live.key == nkeys) {
      if (stage == 3 && !entry.cpu.acc && !entry.cpu.page && !selector.cpu.acc &&
          !selector.cpu.page && (selector.cpu.ram[27] & 15) == (operation ? 4 : 0) &&
          (!operation || entry.cpu.ram[33] == (precision == 6 ? 4 : 1))) return;
      break;
    }
    unsigned k = keys[live.key++];
    if (k & 128) iskra_contact(&m->keys, ISKRA_SHIFT, true);
    iskra_contact(&m->keys, 1 + (k & 127), true);
    iskra_contact(&m->keys, 1 + (k & 127), false);
    if (k & 128) iskra_contact(&m->keys, ISKRA_SHIFT, false);
  }
  fprintf(stderr, "invalid cold replay at %04x\n", m->pc);
  exit(2);
}

static void fidelity(const snapshot *start, const snapshot *end) {
  restore(start);
  while (live.cpu.instructions < end->cpu.instructions)
    if (iskra_functional_step(&live.cpu) != ISKRA_F_STEP) abort();
  if (memcmp(&live, end, sizeof live)) {
    fprintf(stderr, "snapshot diverged at %04x\n", live.cpu.pc);
    exit(2);
  }
}

/* Input: family (0 baseline, 1 operands, 2 selector), 16 packed bytes,
 * B2, B3, A3. Output: three groups, A2, B2, B3, A3 before SUB.L,
 * SUB.L result and flags, branch low PC, status and little-endian steps. */
static void run(const uint8_t in[20], uint8_t out[36]) {
  restore(in[0] == 2 ? &selector : &entry);
  iskra_functional *m = &live.cpu;
  static iskra_observation bus;
  if (trace == 3) m->observe = &bus;
  if (in[0] == 1) {
    memcpy(m->ram, in + 1, 16);
    memcpy(m->ram + 34, in + 17, 2);
  } else if (in[0] == 2) m->ram[27] = in[19];
  else if (in[0]) abort();
  unsigned steps = 0, stage = 0;
  memset(out, 0, 36);
  out[31] = 1; /* budget */
  while (steps < limit) {
    unsigned pc = m->pc;
    if (pc == 0x6c8) {
      if (stage || m->acc) { out[31] = 2; break; }
      memcpy(out, m->ram, 24);
      out[24] = m->ram[26]; out[25] = m->ram[34];
      out[26] = m->ram[35]; out[27] = m->ram[27];
      stage = 1;
    }
    if (trace) fprintf(stderr, "%04x acc=%02x w=%d%d sp=%x\n", pc,m->acc,m->w1,m->w2,m->sp);
    int status = iskra_functional_step(m);
    if (status != ISKRA_F_STEP) { out[31] = 10 + status; break; }
    if (trace == 3)
      for (unsigned j = 0; j < bus.count; ++j)
        if (bus.access[j].kind <= ISKRA_LOOKUP && bus.access[j].present)
          fprintf(stderr, "rom %u %u\n", bus.access[j].address, bus.access[j].kind);
    steps++;
    visit(pc, m->pc);
    if (pc == 0x6c8) {
      if (fault == 1) m->w2 = !m->w2;
      out[28] = m->acc;
      out[29] = m->w1 | (m->w2 << 1);
    }
    if (pc == 0x6c9) {
      if (fault == 2) m->pc = 0x6db;
      out[30] = m->pc & 255;
      if (stage != 1 || (m->pc != 0x6db && m->pc != 0x6cb)) { out[31] = 3; break; }
      if (m->pc == 0x6db) { out[31] = 0; break; }
      stage = 2;
    }
    if (stage == 2 && pc == 0x678) {
      if (fault == 3) m->ram[0] ^= 1;
      out[31] = memcmp(m->ram, out + 16, 8) || m->ram[34] != out[24] ? 4 : 0;
      break;
    }
  }
  for (unsigned i = 0; i < 4; i++) out[32+i] = steps >> (8*i);
}

int main(int argc, char **argv) {
  if ((argc != 5 && argc != 7) || fread(rom, 1, sizeof rom, stdin) != sizeof rom ||
      fread(valid, 1, sizeof valid, stdin) != sizeof valid) return 2;
  fault = atoi(argv[1]); trace = atoi(argv[2]); limit = atoi(argv[3]);
  if (argc == 7) {
    operation = atoi(argv[5]); precision = atoi(argv[6]);
    if ((operation != 0x302 && operation != 0x334) ||
        (precision != 6 && precision != 12)) return 2;
  }
  unsigned bench = atoi(argv[4]);
  int count = getchar();
  if (count < 1 || fread(keys, 1, count, stdin) != (size_t)count) return 2;
  nkeys = count;
  double start = now();
  for (unsigned i = 0; i < (bench ? 20u : 1u); i++) cold();
  double boot = (now() - start) / (bench ? 20 : 1);
  fprintf(stderr, "cold %.12g %llu\n", boot, (unsigned long long)live.cpu.instructions);
  fidelity(&entry, &selector);
  fidelity(&entry, &exit_state);
  fidelity(&selector, &exit_state);
  if (bench) {
    start = now();
    for (unsigned i = 0; i < 100000; ++i) restore(i & 1 ? &entry : &selector);
    fprintf(stderr, "restore %.12g\n", (now() - start) / 100000);
  }
  uint8_t input[20], output[36];
  start = now();
  for (;;) {
    size_t n = fread(input, 1, sizeof input, stdin);
    if (!n) break;
    if (n != sizeof input) return 2;
    if (operation) arithmetic_run(input, output); else run(input, output);
    if (fwrite(output, 1, sizeof output, stdout) != sizeof output) return 2;
  }
  fprintf(stderr, "elapsed %.12g\n", now() - start);
  for (unsigned pc = 0; pc < sizeof rom; ++pc)
    if (hits[pc]) fprintf(stderr, "pc %04X %u %u\n", pc, hits[pc], exits[pc]);
  return ferror(stdin) || fflush(stdout) ? 2 : 0;
}
