#include "machine.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static void trial(unsigned i, unsigned mode) {
  static uint8_t rom[ISKRA_ROM_SIZE];
  unsigned op=0xf0+(i&7), upper=(i&120)<<1;
  bool full=i&128;
  unsigned low=(upper^240)|8|(i&6);
  const uint8_t program[]={0x21,0,0x3f,0x23,0x35,0x25,low,
                           0x21,0,0x23,0xca,0x25,low+1,0x21,0,op};
  memcpy(rom,program,sizeof program);
  if (!full) rom[0]=op;
  iskra_machine m;
  iskra_profile profile={.strict_data=true,.experiment={
      .select5={upper,240},.released_high=full,.local_cpu_byte=true,.read=mode}};
  assert(iskra_machine_init(&m,rom,sizeof rom,profile));
  iskra_state *s=&m.state;
  for (;;) {
    assert(s->edges<260 && iskra_machine_tick(&m)==ISKRA_PROGRESS);
    if (s->seq.rgm==op && (s->events & ISKRA_EV_ACCESS_SET)) break;
  }
  iskra_memory_controls p=iskra_machine_memory_controls(s);
  assert(p.access && p.eligible==full && p.write==ISKRA_LOW && p.wide_n==ISKRA_HIGH);
  printf("%04x %04x %d\n",p.resolved_n.data,p.resolved_n.known,p.eligible);
  if (!full) {
    assert(iskra_machine_tick(&m)==ISKRA_NEED_SHORT_ACCESS);
    return;
  }
  for (;;) {
    iskra_result r=iskra_machine_tick(&m);
    if (r==ISKRA_NEED_READ_PATH) { assert(!mode); break; }
    assert(r==ISKRA_PROGRESS && s->edges<270);
    if (s->events==ISKRA_EV_CALL)
      assert(s->memory.request.address==(low>>1) && s->memory.request.upper==(i&1));
    assert(s->p2.rio.known==255 && s->regs.rgcm.known==255);
    printf("%05x %04x %x %x %02x %02x\n",s->events,iskra_machine_observe(&m).address,
           s->timer.period,s->timer.phase,s->p2.rio.value,s->regs.rgcm.value);
    if (s->events==ISKRA_EV_READ_ACC) { assert(mode); break; }
  }
  assert(s->p2.rio.value==((i&1) ? 0x35 : 0xca));
}

int main(void) {
  for (unsigned i=0;i<256;i++)
    for (unsigned mode=0;mode<(i<128 ? 1u : 3u);mode++) trial(i,mode);
  return ferror(stdout);
}
