/* Reference observations only. The HDL independently runs its own ROM,
 * decoder, RAM and service state machine. No trace field drives a pin. */
#include "machine.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static void byte(iskra_byte b) {
  if (!b.known) printf(" xx");
  else {
    assert(b.known==255);
    printf(" %02x",b.value);
  }
}

static void trial(unsigned value, unsigned mode, bool overwrite) {
  static uint8_t rom[ISKRA_ROM_SIZE];
  const uint8_t prefix[]={0x21,0,0x3f,0x23,value,0x25,0x8a};
  const uint8_t other[]={0x23,255-value,0x25,0x8b};
  const uint8_t tail[]={0x21,0,0x24,0x8a,0x21,1,0x2c,0xfd};
  unsigned offset=sizeof prefix;
  memcpy(rom,prefix,offset);
  if (overwrite) {
    memcpy(rom+offset,other,sizeof other);
    offset+=sizeof other;
  }
  memcpy(rom+offset,tail,sizeof tail);
  iskra_machine m;
  iskra_profile profile={.strict_data=true,.experiment={
    .local_cpu_byte=true,.released_high=true,.read=mode}};
  assert(iskra_machine_init(&m,rom,sizeof rom,profile));
  iskra_state *s=&m.state;
  unsigned consumed=0;
  for (;;) {
    assert(s->edges<260);
    iskra_result result=iskra_machine_tick(&m);
    if (result==ISKRA_NEED_READ_PATH) {
      assert(mode==ISKRA_READ_STOP && !consumed && s->read_unrouted);
      assert(s->p2.rio.known==255 && s->p2.rio.value==255-value);
      break;
    }
    assert(result==ISKRA_PROGRESS);
    unsigned ap=iskra_machine_observe(&m).address;
    printf("%04x %05x %x %x",ap,s->events,s->timer.period,s->timer.phase);
    byte(s->p2.rio);
    byte(s->regs.rgcm);
    printf(" %c%c%c","x01"[s->regs.w0],"x01"[s->regs.w1],"x01"[s->regs.w2]);
    if (s->events & ISKRA_EV_READ_ACC) {
      byte(s->route.m1);
      byte(s->sample.m2);
      byte(s->sample.f);
      ++consumed;
    }
    puts("");
    if (s->seq.rgm==0x2c && !s->timer.period && !s->timer.phase &&
        !s->timer.q1 && !s->timer.q2 && s->request) {
      assert(consumed==1);
      assert(ap==((mode==ISKRA_READ_PLUS && (value&1)) ? 0xfd : offset+sizeof tail));
      break;
    }
  }
}

int main(void) {
  for (unsigned overwrite=0;overwrite<2;overwrite++)
    for (unsigned i=0;i<256;i++)
      for (unsigned mode=0;mode<3;mode++) trial(i,mode,overwrite);
  return ferror(stdout);
}
