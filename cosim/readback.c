/* Branch sensitivity experiment. Inject a candidate control pulse only in a
 * disposable copy after the unmodified core has stopped at the read port. */
#include "machine.h"
#include <assert.h>
#include <stdio.h>

static uint8_t rom[ISKRA_ROM_SIZE] = {
  0x21,0, 0x23,0, 0x25,0x8a, 0x21,0, 0x24,0x8a, 0x21,1, 0x2c,0xfd
};

static void trial(iskra_machine m, unsigned value, bool add) {
  iskra_state *s=&m.state;
  iskra_route route=iskra_route_bus(0x1ff ^ ISKRA_RNO_N,(iskra_sources){.rno=s->p2.rno});
  unsigned pins=add ? 0x3d : 0x3f;
  iskra_datapath bus=iskra_p3(s->regs,pins,route.p3_select,route.m1,(iskra_byte){0});
  assert(bus.m2.known==255 && bus.f.known==255);
  iskra_p3_write(&s->regs,bus,true,false,false);
  s->read_unrouted=false;
  unsigned elapsed=0;
  while (elapsed++<64) {
    assert(iskra_machine_tick(&m)==ISKRA_PROGRESS);
    if ((s->events & ISKRA_EV_CAPTURE) && s->seq.rgm==0x2c) break;
  }
  assert(s->seq.rgm==0x2c && s->regs.w1!=ISKRA_X);
  assert(iskra_machine_run(&m,23,ISKRA_ROM_SIZE)==ISKRA_BUDGET);
  unsigned ap=iskra_machine_observe(&m).address;
  assert(ap==((add && (value&1)) ? 0xfd : 14));
  printf("%02x %u %02x %02x %02x %02x %u %02x\n",value,add,route.m1.value,
         bus.m2.value,bus.f.value,s->regs.rgcm.value,s->regs.w1==ISKRA_HIGH,ap);
}

int main(void) {
  for (unsigned i=0;i<256;++i) {
    iskra_machine m;
    rom[3]=i;
    assert(iskra_machine_init(&m,rom,sizeof rom,(iskra_profile){.strict_data=true}));
    m.state.p2.rso=(iskra_byte){255,255};
    m.state.wide_n=ISKRA_HIGH;
    assert(iskra_machine_run(&m,160,ISKRA_ROM_SIZE)==ISKRA_NEED_READ_PATH);
    assert(m.state.p2.rno.known==255 && m.state.p2.rno.value==255-i);
    assert(m.state.regs.rgcm.known==255 && m.state.regs.rgcm.value==255);
    assert(m.state.regs.w0==ISKRA_LOW);
    trial(m,i,false);
    trial(m,i,true);
    assert(iskra_machine_tick(&m)==ISKRA_NEED_READ_PATH);
  }
  return ferror(stdout);
}
