#include "decode.h"
#include "p6.h"
#include <stdlib.h>
#include <stdio.h>

static iskra_p6 p;

static void emit(iskra_p6_inputs in) {
  if (!iskra_p6_step(&p, in)) {
    fputs("unresolved P6 control\n", stderr);
    exit(1);
  }
  iskra_decode d = iskra_decode_byte(in.m2);
  printf("%u %u %u %u %02x %02x %02x %02x %x %04x%04x%04x%04x%04x %d\n", in.clear, in.load_n,
         in.increment, in.select, in.m2, in.stack, in.rom_n, p.low, iskra_p6_strobes(in.m2),
         d.p4_d1, d.p4_d3, d.p5_d1, d.p5_d2, d.p5_d3, iskra_cycle_pin(in.m2));
}

int main(void) {
  emit((iskra_p6_inputs){.clear = true, .load_n = true});
  for (unsigned i = 0; i < 256; ++i) {
    for (unsigned s = 0; s < 4; ++s) {
      emit((iskra_p6_inputs){.select = s, .m2 = i, .stack = i ^ 0x55,
                             .rom_n = i ^ 0xaa});
      emit((iskra_p6_inputs){.load_n = true});
      emit((iskra_p6_inputs){.load_n = true, .increment = true});
    }
  }
  emit((iskra_p6_inputs){.clear = true, .load_n = true});
  for (unsigned i = 0; i < 256; ++i)
    emit((iskra_p6_inputs){.load_n = true, .increment = true});
  return 0;
}
