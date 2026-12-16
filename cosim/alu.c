#include "alu.h"
#include <stdio.h>

int main(void) {
  /* Cover all low slice inputs, with varying upper operands. */
  for (unsigned i = 0; i < 16384; ++i) {
    uint8_t a = (i & 15) | ((i >> 4) & 240);
    uint8_t b = ((i >> 4) & 15) | ((i * 73) & 240);
    unsigned mode = i >> 8;
    iskra_alu_output y = iskra_alu(a, b, mode & 15, mode & 16, mode & 32);
    printf("%02x %02x %02x %x%02x\n", a, b, mode, 2 * y.carry8_n + y.carry4_n, y.f);
  }
  return ferror(stdout);
}
