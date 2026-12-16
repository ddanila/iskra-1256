#include "memory.h"
#include <stdio.h>

int main(void) {
  iskra_ram ram = {0};
  iskra_memory_bus bus = {0};
  for (unsigned pass=0; pass<6; ++pass) {
    for (unsigned i=0; i<2048; ++i) {
      iskra_memory_request r = {
        .address=i, .write=pass==1 || pass==3, .wide=pass==1 || pass==4,
        .upper=(i & 1) ^ (pass==5),
        .data={(uint16_t)(i*1951+pass*79),pass==3 ? 0x7d : 0xffff}
      };
      if (!iskra_memory_begin(&bus,r) || !iskra_memory_answer(&bus,&ram)) return 1;
      printf("%x %x %x %x %x %x %x %x\n",i,r.write,r.wide,r.upper,
             r.data.data,r.data.known,bus.response.data,bus.response.known);
      if (!iskra_memory_release(&bus)) return 1;
    }
  }
  return ferror(stdout);
}
