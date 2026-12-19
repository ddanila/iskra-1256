/* Reference observations for the settled RTL startup trial. */
#include "power.h"
#include "edge_trace.h"
#include <string.h>
#include <stdio.h>
#include <stdlib.h>

int main(int argc,char **argv) {
  static uint8_t rom[ISKRA_ROM_SIZE];
  if (argc==2 && !strcmp(argv[1],"--seeds")) {
    for (unsigned i=0;i<sizeof seeds/sizeof *seeds;i++) printf("%u\n",i);
    return 0;
  }
  if (argc!=2 || fread(rom,1,sizeof rom,stdin)!=sizeof rom) return 2;
  bool raw=!strcmp(argv[1],"raw");
  unsigned seed=raw ? 0 : atoi(argv[1]);
  if (seed>=sizeof seeds/sizeof *seeds) return 2;
  iskra_machine m;
  iskra_profile profile={.strict_data=true,.experiment={.writeback=true,.empty_expansion=true,
      .local_cpu_byte=true,.released_high=true,.select4={252,252},.select5={240,240},
      .read=ISKRA_READ_PLUS,.group_k=ISKRA_K_PRESET_PLUS}};
  if (!iskra_machine_init(&m,rom,sizeof rom,profile)) return 1;
  static uint8_t present[ISKRA_ROM_SIZE];
  if (raw) {
    for (unsigned i=0;i<sizeof present;i++)
      present[i]=i<0x2000 || i>=0x2400 || !(i&64);
    m.valid=present;
  }
  iskra_state *s=&m.state;
  fill(&s->ram,seed);
  unsigned stores=0,timeouts=0;
  bool cleared=false,capacity=false;
  for (unsigned edge=1;edge<=28000;edge++) {
    unsigned before=iskra_machine_observe(&m).address;
    iskra_result result=iskra_machine_tick(&m);
    if (raw && result==ISKRA_ROM_HOLE) {
      assert(before==0x216a && cleared && capacity);
      return ferror(stdout);
    }
    if (result!=ISKRA_PROGRESS) return 1;
    trace(&m);
    if (s->events & ISKRA_EV_TIMEOUT) {
      assert(s->seq.rgm==(timeouts%2 ? 0xb9 : 0xf9));
      assert(s->p2.rso.value==16*(timeouts/2) && s->address_latch.value==255);
      timeouts++;
    }
    if ((s->events & ISKRA_EV_ANSWER) && s->memory.request.write) {
      iskra_memory_request r=s->memory.request;
      unsigned addr=2*r.address+r.upper;
      assert((r.data.known & 255)==255);
      if (s->seq.rgm==0xf8) {
        assert(addr==255-stores && !(r.data.data & 255));
        stores++;
      }
      if (s->seq.rgm==0x25 && addr==0x50) {
        assert((r.data.data & 255)==0x10);
        capacity=true;
      }
    }
    if (!(s->events & ISKRA_EV_CAPTURE)) continue;
    if (!cleared && before==8) {
      assert(stores==248);
      snapshot(&s->ram);
      cleared=true;
    }
    if (before==0x2e2) {
      assert(cleared && capacity && timeouts==30 && s->seq.sp==1 && s->seq.stack[1]==0x1b);
      snapshot(&s->ram);
      if (!raw) return ferror(stdout);
    }
  }
  return 1;
}
