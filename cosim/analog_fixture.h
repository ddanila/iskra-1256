#ifndef ANALOG_FIXTURE_H
#define ANALOG_FIXTURE_H
#include "analog.h"
#ifndef __wasm__
#include <stdlib.h>
#include <string.h>
static inline void analog_model(iskra_analog *b) {
  const char *name=getenv("ISKRA_ANALOG_MODEL");
  if(!name || !strcmp(name,"ideal")) b->model=ISKRA_ADC_IDEAL;
  else if(!strcmp(name,"sar")) b->model=ISKRA_ADC_SAR;
  else if(!strcmp(name,"sar-tolerance")) b->model=ISKRA_ADC_SAR_TOLERANCE;
  else exit(2);
}
#endif
/* Explicit test harness: one output fanned out to all inputs. */
static inline void analog_fixture(iskra_analog *b) {
  b->installed=31;
  for(unsigned i=0;i<32;i++) b->loop[i]=1;
}
#endif
