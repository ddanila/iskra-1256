/* Counterfactuals live only in this executable. Replay each hypothesis
 * from the same uncommitted D5 decision in the AP projection. */
#include "stop.h"
#include <inttypes.h>
#include <stdio.h>

static void explore(const iskra_machine *blocked, int reset, iskra_level assumed) {
  iskra_machine trial = *blocked;
  iskra_registers *r = &trial.state.regs;
  unsigned op = trial.state.seq.rgm;
  if (op == 0x2e) r->w2 = assumed;
  else r->w1 = assumed;
  printf("%d,%d,%" PRIu64 ",%04x,%02x,W%d,%d,%d,%02x,%02x,",
         reset, !trial.profile.x1_30_low, trial.state.edges,
         iskra_machine_observe(&trial).address, op, op==0x2e ? 2 : 1,
         assumed==ISKRA_HIGH, iskra_p4_condition(*r,op)==ISKRA_HIGH,
         r->rgcm.value, r->rgcm.known);
  iskra_result result = ISKRA_BUDGET;
  for (unsigned i=0; i<4096; ++i) {
    iskra_result step = iskra_machine_tick(&trial);
    if (step!=ISKRA_PROGRESS) { result=step; break; }
    if (trial.state.events & ISKRA_EV_CAPTURE)
      printf("%04x:%02x ",iskra_machine_observe(&trial).address,trial.state.seq.rgm);
  }
  printf(",%" PRIu64 ",%s\n",trial.state.edges,reason(result));
}

int main(void) {
  static uint8_t rom[ISKRA_ROM_SIZE];
  if (fread(rom,1,sizeof rom,stdin)!=sizeof rom || fgetc(stdin)!=EOF || ferror(stdin)) return 2;
  puts("reset,x1_30,blocked_edge,operand_address,rgm,flag,hypothesis,taken,acc,known,projected_captures,end_edge,stop");
  for (int i=0; i<4; ++i) {
    iskra_machine m;
    if (!iskra_machine_init(&m,rom,sizeof rom,(iskra_profile){.x1_30_low=i&2})) return 1;
    if (i&1) {
      iskra_machine_reset(&m,true);
      iskra_machine_reset(&m,false);
    }
    if (iskra_machine_run(&m,4096,ISKRA_ROM_SIZE)!=ISKRA_NEED_CONDITION) continue;
    explore(&m,i&1,ISKRA_LOW);
    explore(&m,i&1,ISKRA_HIGH);
  }
  return ferror(stdout) ? 1 : 0;
}
