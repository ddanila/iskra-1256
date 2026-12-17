/* No synthetic entry, register patching, AP changes or breakpoint resets.
 * Reset probes are separate diagnostics after a stop or after fresh power. */
#include "stop.h"
#include "power.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static FILE *commits;
static uint8_t valid[ISKRA_ROM_SIZE];

static void run(iskra_machine *m, const char *stage, unsigned seed) {
  iskra_state *s=&m->state;
  unsigned pc=0;
  iskra_result result=ISKRA_BUDGET;
  for (unsigned edge=1;edge<=1000000;++edge) {
    unsigned before=iskra_machine_observe(m).address;
    iskra_registers previous=s->regs;
    iskra_datapath sample=s->sample;
    result=iskra_machine_tick(m);
    unsigned ev=result==ISKRA_PROGRESS ? s->events : 0;
    if (ev & ISKRA_EV_CAPTURE) pc=before;
    if (commits && (ev & (ISKRA_EV_READ_ACC|ISKRA_EV_WRITE))) {
      if (ev & ISKRA_EV_READ_ACC) sample=s->sample;
      fprintf(commits,"%s,%s,%u,%04x,%02x,%u,%u,%u,%u,%u,%u,%u\n",
              seeds[seed],stage,edge,pc,s->seq.rgm,previous.w1,previous.w2,
              sample.c4_n,sample.c8_n,s->regs.w1,s->regs.w2,!!(ev&ISKRA_EV_READ_ACC));
    }
    if (result==ISKRA_PROGRESS && !(ev & (ISKRA_EV_CAPTURE|ISKRA_EV_ANSWER|
         ISKRA_EV_TIMEOUT|ISKRA_EV_OPERAND))) continue;
    printf("%s,%s,%u,%04x,%02x,%02x,%02x,%u,%u,%02x,%02x,",seeds[seed],stage,
           edge-(result!=ISKRA_PROGRESS),pc,s->seq.rgm,s->regs.rgcm.value,
           s->regs.rgcm.known,s->regs.w1,s->regs.w2,s->p2.rso.value,s->p2.rso.known);
    printf("%x,%x,%x,%u,%u,",s->seq.sp,s->seq.written,s->seq.stack[s->seq.sp],
           s->seq.usp,s->seq.usp_valid);
    if (result!=ISKRA_PROGRESS) {
      printf("%s,,,\n",reason(result));
      return;
    }
    if (ev & ISKRA_EV_CAPTURE) {
      puts("capture,,,");
      if (!valid[pc]) return;
    }
    else if (ev & ISKRA_EV_OPERAND) {
      if (!valid[before]) { puts("missing_operand,,,"); return; }
      printf("operand,%04x,%02x,ff\n",before,m->rom[before]);
    }
    else if (ev & ISKRA_EV_ANSWER) {
      iskra_memory_request req=s->memory.request;
      iskra_word data=req.write ? req.data : s->memory.response;
      printf("%s,%04x,%02x,%02x\n",req.write?"write":"read",req.address*2+req.upper,
             data.data&255,data.known&255);
    } else {
      printf("timeout,%04x,,\n",((255-s->p2.rso.value)<<8)|(255-s->address_latch.value));
    }
  }
  printf("%s,%s,1000000,%04x,%02x,,,,,,,,,,,,budget,,,\n",seeds[seed],stage,pc,s->seq.rgm);
}

int main(int argc, char **argv) {
  static uint8_t rom[ISKRA_ROM_SIZE];
  const char *path=getenv("ISKRA_FLAG_TRACE");
  if (path) {
    commits=fopen(path,"w");
    if (!commits) return 2;
    fputs("seed,stage,edge,pc,op,old1,old2,c4,c8,w1,w2,read\n",commits);
  }
  memset(valid,1,sizeof valid);
  if (argc>2 || (argc==2 && strcmp(argv[1],"--matrix")) ||
      fread(rom,1,sizeof rom,stdin)!=sizeof rom ||
      (getenv("ISKRA_GUARDED") && fread(valid,1,sizeof valid,stdin)!=sizeof valid) ||
      fgetc(stdin)!=EOF || ferror(stdin)) return 2;
  puts("seed,stage,edge,pc,op,acc,mask,w1,w2,rso,rso_mask,sp,written,top,bank,bank_known,event,address,data,known");
  for (unsigned seed=0;seed<(argc==2 ? sizeof seeds/sizeof *seeds : 1);++seed) {
    iskra_machine m;
    iskra_profile p={.strict_data=true,.experiment={.writeback=true,.empty_expansion=true,
      .local_cpu_byte=true,.released_high=true,.select4={252,252},.select5={240,240},
      .read=ISKRA_READ_PLUS,.group_k=ISKRA_K_PRESET_PLUS}};
    const char *bias=getenv("ISKRA_BIAS");
    if (bias) {
      p.experiment.explicit_b=true;
      p.experiment.select5.value=0xe0;
      p.experiment.select6.value=0xd0;
      p.experiment.select6.known=0xf0;
      if (!strcmp(bias,"unknown")) {
        p.experiment.select5=(iskra_byte){0}; p.experiment.select6=(iskra_byte){0};
      } else if (strcmp(bias,"manual")) return 2;
    }
    const char *flags=getenv("ISKRA_FLAGS");
    if (flags) {
      p.experiment.arithmetic_c4=strchr(flags,'4')!=NULL;
      p.experiment.read_w=strchr(flags,'8')!=NULL;
    }
    if (!iskra_machine_init(&m,rom,sizeof rom,p)) return 2;
    fill(&m.state.ram,seed);
    run(&m,"power",seed);
    if (argc==2) {
      reset(&m);
      run(&m,"reset_after_stop",seed);
      iskra_machine_power(&m);
      fill(&m.state.ram,seed);
      reset(&m);
      run(&m,"immediate_reset",seed);
    }
  }
  return (commits && fclose(commits)) || ferror(stdout);
}
