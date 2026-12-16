#include "decode.h"
/* Sequential read experiment. No implicit branches or instruction lengths. */
#include "p6.h"
#include <stdio.h>
#include <stdlib.h>

int main(int argc, char **argv) {
  uint8_t rom[32768];
  if (argc != 2) return 2;
  FILE *f = fopen(argv[1], "rb");
  if (!f || fread(rom, 1, sizeof rom, f) != sizeof rom ||
      fgetc(f) != EOF || ferror(f)) {
    fputs("expected exactly 32768 bytes\n", stderr);
    return 1;
  }
  fclose(f);
  puts("reader_offset,page,low,x1_30_level,byte,asserted_strobe_mask,p4_d1,p4_d3_pins,p5_d1,p5_d2,p5_d3,cycle_n");
  for (int bank = 0; bank < 2; ++bank) {
    for (unsigned page = 0; page < 64; ++page) {
      iskra_p6 p = {0};
      for (unsigned i = 0; i < 256; ++i) {
        unsigned offset = iskra_p6_offset(&p, page, bank);
        iskra_decode d = iskra_decode_byte(rom[offset]);
        printf("%04x,%02x,%02x,%d,%02x,%x,%04x,%04x,%04x,%04x,%04x,%d\n", offset, page, p.low, !bank,
               rom[offset], iskra_p6_strobes(rom[offset]), d.p4_d1, d.p4_d3,
               d.p5_d1, d.p5_d2, d.p5_d3, iskra_cycle_pin(rom[offset]));
        if (!iskra_p6_step(&p, (iskra_p6_inputs){.load_n = true, .increment = true}))
          return 1;
      }
    }
  }
  return 0;
}
