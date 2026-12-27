/* Export the functional clock as [opcode][ACC low bits][answered]. */
#include "isa.h"
#include <stdio.h>
int main(void) {
  for (unsigned op=0; op<256; op++)
    for (unsigned acc=0; acc<8; acc++)
      for (unsigned reply=0; reply<2; reply++)
        printf("%u\n",iskra_duration(iskra_semantic(op),acc,reply));
}
