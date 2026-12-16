#include "ram.h"
#include <stdio.h>

int main(void) {
  iskra_ram ram = {0};
  for (unsigned pass = 0; pass < 4; ++pass) {
    for (unsigned i = 0; i < 2048; ++i) {
      unsigned xy = i & 1023, cs = 2 - (i >> 10);
      unsigned wr = pass == 0 ? 0 : pass == 2 ? i & 15 : 15;
      iskra_word in = {(uint16_t)(i * 197 + pass * 131), pass == 2 ? 0x7bde : 0xffff}, out;
      if (!iskra_ram_cycle(&ram, xy, cs, wr, in, &out)) return 1;
      printf("%x %x %x %x %x %x %x\n", xy, cs, wr, in.data, in.known, out.data, out.known);
    }
  }
  return ferror(stdout);
}
