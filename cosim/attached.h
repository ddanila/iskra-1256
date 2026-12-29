/* The devices of a FAST or П7 program under test, from the environment. */
#ifndef ATTACHED_H
#define ATTACHED_H
#include "analog_fixture.h"
#include "daro.h"
#include "functional.h"
#include <stdlib.h>
#include <string.h>

/* ISKRA_PRINTER attaches device 12, with ISKRA_DARO for its busy
   replies. ISKRA_ANALOG attaches the converters and names what they are wired to:
   "loop" for output 1 to every input, "drive" for a motor whose position input 1
   shows and output 1 moves, 1 mV in 100 ms for each mV, or the voltages of the
   first inputs in mV. ISKRA_CONTROLLER holds the bytes that commands 12 and 14 read
   from device 32 instead of a converter. */
static iskra_analog converters;
static iskra_daro daro;
static iskra_adc controller;
static double position;
static uint64_t moved;
static int motor(void *context, unsigned channel, uint64_t tick) {
  iskra_analog *b=context;
  if(tick>moved) {
    position+=(double)(tick-moved)*b->out[0].mv/1e6;
    moved=tick;
  }
  return channel ? 0 : (int)position;
}
static bool attach(iskra_functional *m) {
  m->printer=getenv("ISKRA_PRINTER")!=NULL;
  m->daro=daro_settings(&daro,m->printer);
  const char *lever=getenv("ISKRA_CONTROLLER");
  if(lever) {
    if(strlen(lever)>sizeof controller.bytes[0]) return false;
    memcpy(controller.bytes[0],lever,strlen(lever));
    controller.active=true;
    m->adc=&controller;
    m->analog=&converters;
    converters.installed=30;
  }
  const char *name=getenv("ISKRA_ANALOG");
  if(!name) return true;
  m->analog=&converters;
  converters.context=&converters;
  if(!strcmp(name,"loop")) analog_fixture(&converters);
  else {
    converters.installed=31;
    if(!strcmp(name,"drive")) converters.voltage=motor;
    else for(int i=0;*name && i<32;i++) {
      char *end;
      converters.mv[i]=(int)strtol(name,&end,10);
      if(end==name || (*end && *end!=',')) return false;
      name=*end ? end+1 : end;
    }
  }
  return true;
}
#endif
