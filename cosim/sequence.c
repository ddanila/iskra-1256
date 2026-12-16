#include "stop.h"
#include <inttypes.h>
#include <stdio.h>

static int stage(iskra_machine *m, const char *name, const char *inputs) {
  uint64_t start=m->state.edges;
  unsigned calls=0, answers=0, drops=0, releases=0;
  char first[16]="-",second[16]="-";
  iskra_result result=ISKRA_BUDGET;
  while (m->state.edges-start<10000000) {
    result=iskra_machine_tick(m);
    if (result!=ISKRA_PROGRESS) break;
    if (m->state.events & ISKRA_EV_CALL) {
      iskra_memory_request r=m->state.memory.request;
      if (calls<2)
        snprintf(calls ? second : first,sizeof first,"%c%03x%c",r.write ? 'W' : 'R',
                 r.address,r.wide ? 'W' : r.upper ? 'H' : 'L');
      ++calls;
    }
    answers+=!!(m->state.events & ISKRA_EV_ANSWER);
    drops+=!!(m->state.events & ISKRA_EV_DROP_CALL);
    releases+=!!(m->state.events & ISKRA_EV_RELEASE);
  }
  if (result==ISKRA_PROGRESS) result=ISKRA_BUDGET;
  printf("%d,%s,%s,%" PRIu64 ",%" PRIu64 ",%04x,%02x,%u,%u,%u,%u,%s,%s,%s\n",
         !m->profile.x1_30_low,inputs,name,start,m->state.edges-start,
         iskra_machine_observe(m).address,m->state.seq.rgm,calls,answers,drops,releases,first,second,reason(result));
  return result==ISKRA_MEMORY_WAIT || answers>calls || drops>answers || releases>drops;
}

int main(void) {
  static uint8_t rom[ISKRA_ROM_SIZE];
  if (fread(rom,1,sizeof rom,stdin)!=sizeof rom || fgetc(stdin)!=EOF || ferror(stdin)) return 2;
  puts("x1_30,inputs,stage,start,edges,ap,rgm,calls,answers,drops,releases,first,second,stop");
  for (int i=0;i<4;i++) {
    iskra_machine m;
    const char *inputs=i==3 ? "fixture_rso_ff_byte" : i==2 ? "fixture_page0_lower_byte" : "unresolved";
    if (!iskra_machine_init(&m,rom,sizeof rom,(iskra_profile){.strict_data=true,.x1_30_low=i==1}))
      return 1;
    if (i==2) {
      m.state.amp_high_n=(iskra_byte){255,255};
      m.state.upper_n=m.state.wide_n=ISKRA_HIGH;
    }
    if (stage(&m,"power",inputs)) return 1;
    /* Exercise Reset at the first blocker, without pretending power finished. */
    iskra_machine_reset(&m,true);
    if (iskra_machine_tick(&m)!=ISKRA_HELD_RESET) return 1;
    iskra_machine_reset(&m,false);
    if (i==3) {
      /* Separate experiment. Entry does not initialize RSO to FF. */
      m.state.p2.rso=(iskra_byte){255,255};
      m.state.wide_n=ISKRA_HIGH;
    }
    if (stage(&m,"reset_after_stop",inputs)) return 1;
  }
  return ferror(stdout);
}
