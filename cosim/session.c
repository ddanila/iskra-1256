/* Drive a program one key at a time. After every key the machine runs on to
 * its next idle keyboard poll. The reply is the time taken, a stop code and
 * the screen. A referee can then choose the next key from what it sees.
 *
 *   session ROM VALID KIB KEYS    П7, after typing the contacts in a file
 *   session ROM VALID KIB -       another ROM, from power-on with random RAM
 *
 * A line of input holds a contact, two contacts and the milliseconds between
 * them, for a key that comes while the program is busy, or "= ADDRESS VALUE" to set a RAM cell. */
#include "functional.h"
#include "isa.h"
#include "screen.h"
#include <assert.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { MS = 10000 };
static iskra_functional cpu;
static iskra_screen screen;
static uint8_t rom[16384], valid[16384];
static bool own; /* not П7 */
static enum { RUNNING, STOPPED, TOO_LONG } state;

static void load(const char *path, uint8_t *data, size_t size) {
  FILE *f = fopen(path, "rb");
  assert(f && fread(data, 1, size, f) == size);
  fclose(f);
}

static void settle(uint64_t limit_ms, uint64_t wait_ms, unsigned second) {
  uint64_t end = cpu.ticks + limit_ms * MS, press = cpu.ticks + wait_ms * MS;
  while (cpu.ticks < end) {
    if (wait_ms && cpu.ticks >= press) {
      wait_ms = 0;
      assert(iskra_tap(&cpu, second));
    }
    /* П7 waits in F08, at 1F3B. Any other ROM may wait anywhere. The key
     * that it asked for is still to come. */
    if ((own ? rom[cpu.pc] == I_IO : cpu.pc == 0x1f3b) && cpu.device == 1 && cpu.acc == 4 && cpu.keys.armed) return;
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
  unsigned key, address, value;
  own = !strcmp(argv[4], "-");
  if (own) {
    srand(1256);
    for (size_t i = 0; i < cpu.ram_size; ++i) cpu.ram[i] = (uint8_t)(rand() >> 8);
  } else {
    FILE *f = fopen(argv[4], "r");
    assert(f);
    while (fscanf(f, "%x", &key) == 1) {
      iskra_functional_result r;
      while ((r = iskra_functional_run(&cpu, 20000000)) == ISKRA_F_DISPLAY)
        iskra_screen_write(&screen, cpu.output);
      assert(r == ISKRA_F_WAIT && iskra_tap(&cpu, key));
    }
    fclose(f);
  }
  cpu.continuous = true;
  uint64_t start = cpu.ticks;
  settle(600000, 0, 0);
  report(start);
  char line[32];
  while (state == RUNNING && fgets(line, sizeof line, stdin)) {
    if (sscanf(line, "= %u %u", &address, &value) == 2) {
      assert(address < cpu.ram_size && value < 256);
      cpu.ram[address] = (uint8_t)value;
      continue;
    }
    unsigned second = 0, wait = 0;
    assert(sscanf(line, "%u %u %u", &key, &second, &wait) >= 1);
    start = cpu.ticks;
    assert(iskra_tap(&cpu, key));
    settle(1200000, wait, second);
    report(start);
  }
}
