#include "machine.h"
#include <assert.h>
#include <stdio.h>

static uint8_t rom[ISKRA_ROM_SIZE] = {0,0,0x25,0,0x21,0,0x25,0,0x24,0};

int main(void) {
  for (unsigned i=0; i<1024; ++i) {
    iskra_machine m;
    rom[0]=i&1 ? 0x22 : 0x21;
    rom[1]=i*73;
    /* Overwrite RNO at a different address before reading back. */
    rom[7]=i^128;
    rom[3]=rom[9]=i;
    assert(iskra_machine_init(&m,rom,sizeof rom,(iskra_profile){.strict_data=true}));
    iskra_state *s=&m.state;
    bool direct=i>=512;
    if (direct)
      s->p2.rso=(iskra_byte){255-((i>>5)&15),255};
    else {
      s->amp_high_n=(iskra_byte){255-((i>>8)*4+(i&3)),255};
      s->upper_n=i&4 ? ISKRA_LOW : ISKRA_HIGH;
    }
    s->wide_n=ISKRA_HIGH;
    printf("%02x %02x %02x %02x %d\n",rom[0],rom[1],rom[3],direct ? s->p2.rso.value : s->amp_high_n.value,i&4 ? 1 : 0);
    for (int pass=0; pass<3; ++pass) {
      s->memory_ready=false;
      assert(iskra_machine_run(&m,64,ISKRA_ROM_SIZE)==ISKRA_MEMORY_WAIT);
      assert(s->events==ISKRA_EV_CALL && s->cpu_call && !s->memory.answered);
      printf("%llu %03x %d %d %02x %02x ",(unsigned long long)s->edges,
             s->memory.request.address,s->memory.request.write,s->memory.request.upper,
             s->p2.rno.value,s->p2.rno.known);
      s->memory_ready=true;
      assert(iskra_machine_tick(&m)==ISKRA_PROGRESS && s->events==ISKRA_EV_ANSWER);
      assert(iskra_machine_tick(&m)==ISKRA_PROGRESS && s->events==ISKRA_EV_RELEASE);
      printf("%02x %02x\n",s->p2.rno.value,s->p2.rno.known);
    }
    assert(iskra_machine_tick(&m)==ISKRA_NEED_READ_PATH);
  }
  return ferror(stdout);
}
