#include "machine.h"
#include <assert.h>
#include <stdio.h>

static uint8_t rom[ISKRA_ROM_SIZE] = {0x21,0,0x23,0,0x3f,0,0,0x25,0,0x21,0,0x25,0,0x24,0};

int main(void) {
  static uint8_t image[ISKRA_ROM_SIZE];
  for (unsigned i=0; i<1024; ++i) {
    iskra_machine m;
    bool direct=i>=512;
    uint8_t *program=rom+5;
    rom[3]=(i>>5)&15;
    rom[4]=i&1 ? 0x37 : 0x3f;
    program[0]=i&1 ? 0x22 : 0x21;
    program[1]=i*73;
    /* Overwrite RNO at a different address before reading back. */
    program[7]=i^128;
    program[3]=program[9]=i;
    for (unsigned j=0; j<(direct ? 15u : 10u); ++j)
      image[j]=direct ? rom[j] : program[j];
    assert(iskra_machine_init(&m,image,sizeof image,(iskra_profile){.strict_data=true,.experiment={.local_cpu_byte=direct,.released_high=direct}}));
    iskra_state *s=&m.state;
    if (!direct) {
      s->amp_high_n=(iskra_byte){255-((i>>8)*4+(i&3)),255};
      s->upper_n=i&4 ? ISKRA_LOW : ISKRA_HIGH;
      s->wide_n=ISKRA_HIGH;
    }
    printf("%02x %02x %02x %02x %d\n",program[0],program[1],program[3],direct ? 255-rom[3] : s->amp_high_n.value,i&4 ? 1 : 0);
    for (int pass=0; pass<3; ++pass) {
      s->memory_ready=false;
      assert(iskra_machine_run(&m,128,ISKRA_ROM_SIZE)==ISKRA_MEMORY_WAIT);
      if (direct) assert(s->p2.rso.known==255 && s->p2.rso.value==255-rom[3]);
      assert(s->events==ISKRA_EV_CALL && s->cpu_call && !s->memory.answered);
      printf("%llu %03x %d %d %02x %02x ",(unsigned long long)s->edges,
             s->memory.request.address,s->memory.request.write,s->memory.request.upper,
             s->p2.rno.value,s->p2.rno.known);
      s->memory_ready=true;
      assert(iskra_machine_tick(&m)==ISKRA_PROGRESS && s->events==ISKRA_EV_ANSWER);
      assert(iskra_machine_tick(&m)==ISKRA_PROGRESS && s->events==ISKRA_EV_DROP_CALL);
      assert(s->call_withdrawn && s->memory.answered && s->read_unrouted==(pass==2));
      assert(iskra_machine_tick(&m)==ISKRA_PROGRESS && s->events==ISKRA_EV_RELEASE);
      printf("%02x %02x\n",s->p2.rno.value,s->p2.rno.known);
    }
    assert(iskra_machine_tick(&m)==ISKRA_NEED_READ_PATH);
  }
  return ferror(stdout);
}
