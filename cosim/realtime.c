/* Script the loader up to the first idle read, then run to absolute
 * deadlines. The guest owns the animation, collision checks and input. */
#include "functional.h"
#include "screen.h"
#include <assert.h>
#include <inttypes.h>
#include <stdio.h>

static iskra_functional cpu;
static iskra_screen screen;
static uint8_t rom[16384], valid[16384];
static unsigned writes;
static bool trace;

static void display(void) {
  iskra_screen_write(&screen, cpu.output);
  if (cpu.continuous) {
    ++writes;
    if (trace) printf("D %" PRIu64 " %" PRIu64 " %u %u %u\n",
                      cpu.ticks, cpu.instructions, cpu.output, screen.x, screen.y);
  }
}

static void advance(uint64_t deadline) {
  while (cpu.ticks < deadline) {
    iskra_functional_result r = iskra_run_until(&cpu, deadline);
    if (r == ISKRA_F_DISPLAY) display();
    else if (r != ISKRA_F_LIMIT) {
      fprintf(stderr, "execution stopped at %04x (%u)\n", cpu.pc, r);
      assert(false);
    }
  }
}

int main(void) {
  unsigned kib, keys, slice, end, events;
  assert(fread(rom, 1, sizeof rom, stdin) == sizeof rom);
  assert(fread(valid, 1, sizeof valid, stdin) == sizeof valid);
  assert(scanf("%u%u%u%u%u", &kib, &keys, &slice, &end, &events) == 5);
  assert(kib && kib <= 64 && slice);
  iskra_functional_init(&cpu, rom, valid);
  cpu.ram_size = kib * 1024;
  iskra_screen_init(&screen);
  for (;;) {
    assert(cpu.instructions < 20000000);
    iskra_functional_result r = iskra_functional_run(&cpu, 20000000 - cpu.instructions);
    if (r == ISKRA_F_DISPLAY) display();
    else {
      assert(r == ISKRA_F_WAIT && cpu.keys.armed);
      if (!keys) break;
      unsigned key;
      assert(scanf("%x", &key) == 1 && iskra_tap(&cpu, key));
      --keys;
    }
  }
  printf("L %" PRIu64 " %u\n", cpu.instructions, cpu.pc);
  trace = end <= 5000;
  uint64_t next = slice;
  for (unsigned i = 0; i <= events; i++) {
    unsigned ms = end, code = 0;
    if (i < events) assert(scanf("%u%u", &ms, &code) == 2 && ms <= end);
    uint64_t target = (uint64_t)ms * 10000;
    while (next < target) {
      advance(next);
      next += slice;
    }
    advance(target);
    if (i < events) {
      bool accepted = iskra_tap(&cpu, code);
      printf("K %" PRIu64 " %" PRIu64 " %u %u\n", cpu.ticks, cpu.instructions, code, accepted);
    }
  }
  printf("F %" PRIu64 " %" PRIu64 " %u %u %u %u %u %u\n", cpu.ticks, cpu.instructions,
         writes, cpu.pc, screen.x, screen.y, cpu.keys.armed, cpu.keys.ready);
  for (unsigned i = 0; i < sizeof screen.cells; ++i) printf("%02x", ((uint8_t*)screen.cells)[i]);
  puts("");
}
