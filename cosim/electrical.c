#include "machine.h"
#include <assert.h>
#include <stdio.h>

static uint8_t rom[ISKRA_ROM_SIZE];

int main(void) {
  /* All combinations of strong 0,1,X,Z and weak 0,1,X,Z. */
  for (unsigned i=0;i<16;++i) {
    iskra_word p=iskra_resolve_pins((iskra_word){i&1,!(i&2)},(i&3)!=3,
                                    !!(i&4),!!(i&8));
    printf("%d %d\n",p.data,p.known);
  }
  for (unsigned i=0;i<256;++i) {
    rom[0]=0xf0+(i&7);
    iskra_machine m;
    iskra_profile profile={.strict_data=true,.experiment={
      .select5={(i&120)<<1,240},.released_high=i&128,.local_cpu_byte=true}};
    assert(iskra_machine_init(&m,rom,sizeof rom,profile));
    assert(iskra_machine_run(&m,10,ISKRA_ROM_SIZE)==ISKRA_BUDGET);
    iskra_memory_controls p=iskra_machine_memory_controls(&m.state);
    assert(p.access && p.write==ISKRA_LOW && p.wide_n==ISKRA_HIGH);
    iskra_result result=iskra_machine_tick(&m);
    assert(p.eligible==!!(i&128));
    if (p.eligible) {
      assert(result==ISKRA_PROGRESS && m.state.events==ISKRA_EV_CALL);
      assert(m.state.memory.request.address==((p.resolved_n.data^65535)>>1));
      assert(m.state.memory.request.upper==!!(i&1));
      assert(iskra_machine_run(&m,8,ISKRA_ROM_SIZE)==ISKRA_NEED_READ_PATH);
    } else assert(result==ISKRA_NEED_SHORT_ACCESS);
    printf("%04x %04x %d %d %d\n",p.resolved_n.data,p.resolved_n.known,p.eligible,
           p.write==ISKRA_HIGH,p.wide_n==ISKRA_HIGH);
  }
  /* Load both cells from a ROM, then interrupt an unanswered store. */
  rom[0]=0x21; rom[1]=0; rom[2]=0x23; rom[4]=0x3f; rom[5]=0x25; rom[6]=0x45;
  for (unsigned i=0;i<16;++i) {
    rom[3]=i;
    iskra_machine m;
    assert(iskra_machine_init(&m,rom,sizeof rom,(iskra_profile){
      .strict_data=true,.experiment={.local_cpu_byte=true,.released_high=true}}));
    m.state.memory_ready=false;
    assert(iskra_machine_run(&m,100,ISKRA_ROM_SIZE)==ISKRA_MEMORY_WAIT);
    iskra_machine_reset(&m,true);
    assert(!m.state.memory.pending && !m.state.cpu_call);
    assert(m.state.p2.rno.known==255 && m.state.p2.rso.known==255);
    assert(iskra_machine_tick(&m)==ISKRA_HELD_RESET);
    iskra_machine_reset(&m,false);
    printf("%02x %02x\n",m.state.p2.rno.value,m.state.p2.rso.value);
    iskra_machine_power(&m);
    assert(!m.state.p2.rno.known && !m.state.p2.rso.known);
  }
  return ferror(stdout);
}
