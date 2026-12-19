#include "power.h"
#include "edge_trace.h"
#include <stdlib.h>

// Same device semantics as the native circuit harness. The RTL fixture
// implements these independently, with no reference data on its pins.
static void answer(iskra_machine *m) {
  iskra_state *s=&m->state;
  iskra_io_port *p=&s->io;
  iskra_reply reply;
  if (p->device==1 && p->command==13 && s->keyboard.ready)
    reply=(iskra_reply){.status=1};
  else reply=iskra_keyboard_command(&s->keyboard,p->command,p->output);
  if (p->device==5) reply.status=2;
  assert(iskra_machine_reply(m,reply));
}

int main(int argc,char **argv) {
  static uint8_t rom[ISKRA_ROM_SIZE],valid[ISKRA_ROM_SIZE];
  if (argc!=3 || fread(rom,1,16384,stdin)!=16384 ||
      fread(valid,1,16384,stdin)!=16384 || fgetc(stdin)!=EOF) return 2;
  unsigned seed=atoi(argv[1]),contacts=atoi(argv[2]);
  if (seed>=sizeof seeds/sizeof *seeds || contacts>1) return 2;
  iskra_machine m;
  assert(iskra_machine_init(&m,rom,sizeof rom,iskra_circuit_boot()));
  m.valid=valid;
  iskra_state *s=&m.state;
  fill(&s->ram,seed);
  unsigned pc=0,last_poll=ISKRA_ROM_SIZE,delivered=0,display=0,retired=0;
  for (unsigned edge=0;edge<400000;edge++) {
    if (s->io.pending) answer(&m);
    else {
      iskra_result result=iskra_machine_tick(&m);
      if (result!=ISKRA_PROGRESS) {
        fprintf(stderr,"stop %d PC %04x edge %u\n",result,pc,edge);
        return 1;
      }
    }
    unsigned ev=s->events;
    if (ev&ISKRA_EV_CAPTURE) pc=iskra_machine_observe(&m).address;
    if (ev&ISKRA_EV_RETIRE) retired++;
    bool wait=false;
    if ((ev&ISKRA_EV_CAPTURE) && s->seq.rgm==0x28 && s->keyboard.armed && !s->keyboard.request) {
      wait=pc==last_poll;
      last_poll=pc;
    }
    if (ev&ISKRA_EV_IO_CALL) {
      if (s->io.command==13) last_poll=ISKRA_ROM_SIZE;
      wait=s->io.device==1 && s->io.command==4 && s->keyboard.armed;
    }
    if ((ev&ISKRA_EV_IO_REPLY) && s->io.device==5 && s->io.command==9) {
      assert(s->io.output==(display ? 0x31 : 0x3a));
      display++;
    }
    trace(&m);
    if (ev&(ISKRA_EV_IO_CALL|ISKRA_EV_IO_REPLY)) {
      printf("%02x %02x %02x %02x %x %x %x\n",s->io.device,s->io.command,s->io.output,
             s->io.input,s->io.status,s->io.answered,
             4*s->keyboard.armed+2*s->keyboard.request+s->keyboard.ready);
    }
    if (!wait) continue;
    fprintf(stderr,"wait %04x after %u retirements and %u steps\n",pc,retired,edge+1);
    assert(pc==(delivered ? 0x2ba : 0x183a) && display==delivered+1);
    snapshot(&s->ram);
    if (delivered==contacts) return ferror(stdout);
    assert(iskra_contact(&s->keyboard,2,true) && iskra_contact(&s->keyboard,2,false));
    assert(s->keyboard.code==1);
    delivered++;
    last_poll=ISKRA_ROM_SIZE;
  }
  return 1;
}
