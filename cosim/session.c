/* Drive a program one key at a time. After every key the machine runs on to
 * its next idle keyboard poll. The reply is the time taken, a stop code and
 * the screen. A referee can then choose the next key from what it sees. */
#include "functional.h"
#include "screen.h"
#include <assert.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>

enum { MS = 10000 };
static iskra_functional cpu;
static iskra_screen screen;
static uint8_t rom[16384], valid[16384];
static enum { RUNNING, STOPPED, TOO_LONG } state;

static void load(const char *path, uint8_t *data, size_t size) {
  FILE *f = fopen(path, "rb");
  assert(f && fread(data, 1, size, f) == size);
  fclose(f);
}

static void settle(uint64_t limit_ms) {
  uint64_t end = cpu.ticks + limit_ms * MS;
  while (cpu.ticks < end) {
    /* F08 waits at 1F3B. The key it asked for is still to come. */
    if (cpu.pc == 0x1f3b && cpu.device == 1 && cpu.acc == 4 && cpu.keys.armed) return;
    iskra_functional_result r = iskra_functional_step(&cpu);
    if (r == ISKRA_F_DISPLAY) {
      iskra_screen_write(&screen, cpu.output);
    } else if (r != ISKRA_F_STEP) {
      state = STOPPED;
      return;
    }
  }
  state = TOO_LONG;
}

static void report(uint64_t start) {
  const uint8_t *cells = (const uint8_t *)screen.cells;
  printf("T %" PRIu64 " %d\n", (cpu.ticks - start) / MS, state);
  for (size_t i = 0; i < sizeof screen.cells; ++i) printf("%02x", cells[i]);
  puts("");
  fflush(stdout);
}

int main(int argc, char **argv) {
  assert(argc == 5);
  load(argv[1], rom, sizeof rom);
  load(argv[2], valid, sizeof valid);
  iskra_functional_init(&cpu, rom, valid);
  cpu.ram_size = (uint32_t)atoi(argv[3]) * 1024;
  iskra_screen_init(&screen);
  FILE *f = fopen(argv[4], "r");
  assert(f);
  unsigned key;
  while (fscanf(f, "%x", &key) == 1) {
    iskra_functional_result r;
    while ((r = iskra_functional_run(&cpu, 20000000)) == ISKRA_F_DISPLAY)
      iskra_screen_write(&screen, cpu.output);
    assert(r == ISKRA_F_WAIT && iskra_tap(&cpu, key));
  }
  fclose(f);
  cpu.continuous = true;
  uint64_t start = cpu.ticks;
  settle(600000);
  report(start);
  while (state == RUNNING && scanf("%u", &key) == 1) {
    start = cpu.ticks;
    assert(iskra_tap(&cpu, key));
    settle(1200000);
    report(start);
  }
}
