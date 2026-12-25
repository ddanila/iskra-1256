#ifndef ANALOG_FIXTURE_H
#define ANALOG_FIXTURE_H
#include "analog.h"
/* Explicit test harness: one output fanned out to all inputs. */
static inline void analog_fixture(iskra_analog *b) {
  b->installed=31;
  for(unsigned i=0;i<32;i++) b->loop[i]=1;
}
#endif
