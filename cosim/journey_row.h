#ifndef ISKRA_JOURNEY_ROW_H
#define ISKRA_JOURNEY_ROW_H
#include "functional.h"
#include "isa.h"

// Seven state words, up to three device words and five per observed access.
enum { JOURNEY_WORDS = 10 + 5 * (sizeof(((iskra_observation *)0)->access) / sizeof(iskra_access)) };

static unsigned semantic_state(const iskra_functional *m) {
  return m->acc | (m->w1<<8) | (m->w2<<9) | ((m->bank>>13)<<10) | (m->page<<11);
}

static unsigned journey_row(uint32_t *row, uint8_t *ram, const iskra_functional *m,
                            unsigned pc, unsigned state, unsigned sp) {
  unsigned op=iskra_semantic(m->image[pc]);
  unsigned type=op<I_XOR ? 1 : op==I_RET ? 2 : op==I_DISPATCH ? 3 :
                op==I_TABLE ? 4 : op==I_IO ? 5 : op==I_POLL ? 6 :
                op==I_EXCHANGE ? 7 : 0;
  unsigned n=0;
  row[n++]=pc; row[n++]=m->pc; row[n++]=type;
  row[n++]=state; row[n++]=semantic_state(m);
  row[n++]=sp; row[n++]=m->sp;
  if (type==3 || type==4) {
    unsigned slot=type==3 ? iskra_next(pc,2+(state&255)) : (pc&0x3f00)|(state&255);
    row[n++]=slot; row[n++]=m->image[slot];
  } else if (type>=5) {
    row[n++]=m->device; row[n++]=m->input; row[n++]=m->output;
  }
  for(unsigned i=0;i<m->observe->count;i++) {
    iskra_access a=m->observe->access[i];
    if(a.kind!=ISKRA_RAM_READ && a.kind!=ISKRA_RAM_WRITE) continue;
    unsigned write=a.kind==ISKRA_RAM_WRITE;
    row[n++]=write+2*!a.present; row[n++]=a.address; row[n++]=a.mask;
    row[n++]=a.present ? ram[a.address] : 0; row[n++]=a.value;
    if(write && a.present) ram[a.address]=a.value;
  }
  return n;
}
#endif
