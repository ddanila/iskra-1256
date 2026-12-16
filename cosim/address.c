#include "p6.h"
#include <stdio.h>

int main(void) {
  for (int level = 0; level < 2; ++level)
    for (unsigned page = 0; page < 64; ++page)
      for (unsigned i = 0; i < 256; ++i) {
        iskra_p6 p = {.low = i};
        printf("%04x\n", iskra_p6_offset(&p, page, !level));
      }
  return 0;
}
