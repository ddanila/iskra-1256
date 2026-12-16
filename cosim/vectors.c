#include "p6.h"
#include <stdlib.h>
#include <stdio.h>

static iskra_p6 p;

static void emit(iskra_p6_inputs in) {
  if (!iskra_p6_step(&p, in)) {
    fputs("unresolved P6 control\n", stderr);
    exit(1);
  }
  printf("%u %u %u %u %02x %02x %02x %02x %x\n", in.clear, in.load_n,
         in.increment, in.select, in.m2, in.stack, in.rom_n, p.low, iskra_p6_strobes(in.m2));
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
