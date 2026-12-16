#include "timing.h"
#include "sequencer.h"
#include <assert.h>
#include <stdio.h>

static void timing_vectors(void) {
  for (int initial = 0; initial < 4; ++initial) {
    for (int pins = 0; pins < 16; ++pins) {
      iskra_timing t = {0};
      for (int i = 0; i < (initial + 1) * 12; ++i) {
        /* Drive the first periods through I, II, III, IV. */
        int v = i < initial * 12 ? 5 : pins;
        if (i == initial * 12)
          assert(t.period == initial);
        assert(iskra_half_cycle(&t, iskra_period_pins(&t, v, 15)));
        printf("0 %d %d %x %x %x %x %x\n", i == 0, t.clk, v,
               t.q1 * 2 + t.q2, t.phase, t.period, iskra_timing_lines(&t));
      }
    }
  }
}

static uint8_t rom[ISKRA_ROM_SIZE];
static iskra_sequencer s;
static void pulse(iskra_pulse action, int sel, int data, bool t3) {
  iskra_control c = {.pulse = action, .select = sel, .m2 = data, .t3 = t3};
  iskra_bus before = iskra_observe(&s, rom);
  assert(iskra_apply(&s, rom, c));
  iskra_bus b = iskra_observe(&s, rom);
  printf("1 %x %x %x %x %x %x %x %x %x %x\n", action, sel, data, t3,
         before.data, b.address, s.rgm, s.sp, s.usp_valid ? 2 + s.usp : 0, b.strobes);
}

int main(void) {
  timing_vectors();
  for (int i = 0; i < ISKRA_ROM_SIZE; ++i)
    rom[i] = (i >> 7) ^ i;
  for (int entry = 0; entry < 4; ++entry) {
    iskra_start(&s, entry & 1, entry & 2);
    printf("2 %x\n", entry);
    for (int i = 0; i < 64; ++i) {
      pulse(ISKRA_LATCH, 0, 0, 0);
      pulse(ISKRA_LOAD_PAGE, 0, 255 - i, 0);
      pulse(ISKRA_LOAD_AP, 0, (i * 43) & 255, 0);
      pulse(ISKRA_STACK_WRITE, 0, 0, 0);
      pulse(ISKRA_SP_UP, 0, 0, 0);
      pulse(ISKRA_INCREMENT, 0, 0, 0);
      pulse(ISKRA_LOAD_AP, 2, 0, 0);
      pulse(ISKRA_LOAD_PAGE, 3, 0, 0);
      pulse(i & 1 ? ISKRA_USP_SET : ISKRA_USP_CLEAR, 0, 0, 0);
      pulse(ISKRA_LOAD_PAGE, 7, 0, 0);
      if ((i & 15) == 15)
        for (int n = 0; n < 16; ++n) {
          pulse(ISKRA_SP_DOWN, 0, 0, 0);
          pulse(ISKRA_LOAD_AP, 1, 0, 0);
          pulse(ISKRA_LOAD_PAGE, 1, 0, 1);
        }
    }
  }
}
