/* Capture each settled edge, including the first unwritten return after Reset. */
#include "machine.h"
#include <assert.h>
#include <stdio.h>

static void snapshot(iskra_machine *m) {
  iskra_state *s=&m->state;
  printf("%04x %x %x %x %x %x %04x %05x",iskra_machine_observe(m).address,
         s->timer.period,s->timer.phase,s->seq.sp,s->seq.usp,s->seq.page,
         s->seq.written,s->events);
  for (int i=0;i<16;i++) printf(" %04x",s->seq.stack[i]);
  putchar('\n');
}

int main(void) {
  static uint8_t rom[ISKRA_ROM_SIZE];
  const unsigned depths[]={1,2,15,16,17};
  for (unsigned j=0;j<sizeof depths/sizeof *depths;j++) {
    unsigned depth=depths[j];
    assert(fread(rom,1,sizeof rom,stdin)==sizeof rom);
    for (unsigned bank=0;bank<2;bank++) {
      for (unsigned unwind=0;unwind<2;unwind++) {
        iskra_machine m;
        assert(iskra_machine_init(&m,rom,sizeof rom,(iskra_profile){.x1_30_low=bank}));
        unsigned edges=24*depth+(unwind ? 12*(depth>16 ? 16 : depth) : 0);
        snapshot(&m);
        for (unsigned i=0;i<edges;i++) {
          assert(iskra_machine_tick(&m)==ISKRA_PROGRESS);
          snapshot(&m);
        }
        iskra_machine_reset(&m,true);
        iskra_machine_reset(&m,false);
        snapshot(&m);
        for (int i=0;i<5;i++) {
          assert(iskra_machine_tick(&m)==ISKRA_PROGRESS);
          snapshot(&m);
        }
        assert(iskra_machine_tick(&m)==ISKRA_NEED_STACK);
      }
    }
  }
  return ferror(stdout);
}
