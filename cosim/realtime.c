/* Script the loader up to the first idle read, then run to absolute
 * deadlines. The guest owns the animation, collision checks and input. */
#include "functional.h"
#include "screen.h"
#include <assert.h>
#include <inttypes.h>
#include <stdio.h>
#include <string.h>

static iskra_functional cpu;
static iskra_screen screen;
static uint8_t rom[16384], valid[16384];
static unsigned writes;
static bool trace, profile;
static uint8_t reads[16384];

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
    iskra_functional_result r;
    if (profile) {
      cpu.continuous = true;
      /* П7 v3 F08 selects the keyboard before this command instruction. */
      if (cpu.pc == 0x1f3b && cpu.device == 1 && cpu.acc == 4)
        printf("P %" PRIu64 "\n", cpu.ticks);
      r = iskra_functional_step(&cpu);
      if (r == ISKRA_F_STEP) continue;
    } else r = iskra_run_until(&cpu, deadline);
    if (r == ISKRA_F_DISPLAY) display();
    else if (r != ISKRA_F_LIMIT) {
      fprintf(stderr, "execution stopped at %04x (%u)\n", cpu.pc, r);
      assert(false);
    }
  }
}

static void frame(void) {
  for (unsigned i = 0; i < sizeof screen.cells; ++i)
    printf("%02x", ((uint8_t*)screen.cells)[i]);
  puts("");
}

/* Feed one contact per firmware wait, with no free-running idle polls. */
static void snapshots(unsigned count) {
  for (unsigned i = 0;; ++i) {
    printf("W %" PRIu64 " %04x %u ", cpu.instructions, cpu.pc, screen.bells);
    frame();
    if (i == count) return;
    unsigned key;
    assert(scanf("%u", &key) == 1 && key <= 255 && iskra_tap(&cpu, key));
    uint64_t limit = cpu.instructions + 20000000;
    for (;;) {
      assert(cpu.instructions < limit);
      iskra_functional_result r = iskra_functional_run(&cpu, limit - cpu.instructions);
      if (r == ISKRA_F_DISPLAY) display();
      else {
        assert(r == ISKRA_F_WAIT && cpu.keys.armed);
        break;
      }
    }
  }
}

int main(int argc, char **argv) {
  unsigned kib, keys, slice, end, events;
  assert(fread(rom, 1, sizeof rom, stdin) == sizeof rom);
  assert(fread(valid, 1, sizeof valid, stdin) == sizeof valid);
  assert(scanf("%u%u%u%u%u", &kib, &keys, &slice, &end, &events) == 5);
  assert(kib && kib <= 64 && slice);
  iskra_functional_init(&cpu, rom, valid);
  cpu.ram_size = kib * 1024;
  bool mounted = argc == 3 && !strcmp(argv[1], "--tape");
  if (mounted) {
    static uint8_t medium[1024*1024];
    static iskra_tape tape = {.data=medium, .capacity=sizeof medium};
    FILE *f = fopen(argv[2], "rb");
    if (!f) { perror(argv[2]); return 2; }
    tape.length = fread(medium, 1, sizeof medium, f);
    bool valid_tape = tape.length && !(tape.length % 256) && fgetc(f)==EOF && !ferror(f);
    if (fclose(f) || !valid_tape) return 2;
    cpu.tape = &tape;
  }
  profile = mounted || (argc == 2 && !strcmp(argv[1], "--profile"));
  bool waits = argc == 2 && !strcmp(argv[1], "--wait-frames");
  bool direct = argc == 2 && !strcmp(argv[1], "--rom");
  if (argc != 1 && !profile && !waits && !direct) return 2;
  if (direct && (keys || events || end > 5000)) return 2;
  if (profile) cpu.reads = reads;
  iskra_screen_init(&screen);
  uint64_t limit = 20000000; /* for one key */
  while (!direct) {
    assert(cpu.instructions < limit);
    iskra_functional_result r = iskra_functional_run(&cpu, limit - cpu.instructions);
    if (r == ISKRA_F_DISPLAY) display();
    else {
      assert(r == ISKRA_F_WAIT && cpu.keys.armed);
      if (!keys) break;
      unsigned key;
      assert(scanf("%x", &key) == 1 && iskra_tap(&cpu, key));
      limit = cpu.instructions + 20000000;
      --keys;
    }
  }
  if (waits) { snapshots(events); return 0; }
  printf("L %" PRIu64 " %u\n", cpu.instructions, cpu.pc);
  trace = profile || end <= 5000;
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
  if (profile) {
    printf("R");
    for (unsigned i = 0; i < sizeof reads; ++i)
      if (reads[i] && valid[i] == 2) printf(" %04x", i);
    putchar('\n');
  }
  printf("F %" PRIu64 " %" PRIu64 " %u %u %u %u %u %u\n", cpu.ticks, cpu.instructions,
         writes, cpu.pc, screen.x, screen.y, cpu.keys.armed, cpu.keys.ready);
  frame();
}
