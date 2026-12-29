#ifndef ISKRA_POWER_H
#define ISKRA_POWER_H
#include "machine.h"
#include <assert.h>

static const char *seeds[]={"unknown","00","ff","aa","55","rng1","rng2","rng3","rng4",
                            "rng5","rng6","rng7","rng8"};
static void fill(iskra_ram *ram,unsigned seed) {
  if (!seed) return;
  unsigned fixed[]={0,0,65535,0xaaaa,0x5555};
  uint32_t x=seed-4;
  for (int b=0;b<2;++b) for (int i=0;i<1024;++i) {
    x^=x<<13; x^=x>>17; x^=x<<5;
    ram->cells[b][i]=(iskra_word){seed<5 ? fixed[seed] : x,65535};
  }
}

/* The boards behind the stock one. Random patterns differ from board to board. */
static inline void fill_more(iskra_state *s,unsigned seed) {
  for(unsigned b=1;b<s->experiment.boards;b++) fill(s->ram+b,seed<5 ? seed : seed+b-1);
}

static inline void reset(iskra_machine *m) {
  iskra_machine_reset(m,true);
  assert(iskra_machine_tick(m)==ISKRA_HELD_RESET);
  iskra_machine_reset(m,false);
}

#endif
