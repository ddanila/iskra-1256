/* Observations only. Each machine fetches its own instructions. */
#include "machine.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static uint8_t rom[ISKRA_ROM_SIZE];

static void bits(iskra_byte b) {
  putchar(' ');
  for (int bit=128;bit;bit>>=1)
    putchar(!(b.known&bit) ? 'x' : (b.value&bit) ? '1' : '0');
}

static void observe(iskra_machine *m) {
  const iskra_state *s=&m->state;
  const char *level="x01";
  printf("%04x %02x %05x %x %x %c%c%c %d",iskra_machine_observe(m).address,
         s->seq.rgm,s->events,s->timer.period,s->timer.phase,
         level[s->regs.w0],level[s->regs.w1],level[s->regs.w2],s->sampled);
  bits(s->regs.rgcm);
  bits(s->ao_n);
  bits(s->p2.rio);
  bits(s->p2.rso);
  if (s->events & ISKRA_EV_K_BUS) {
    assert(s->sampled && !s->route.p3_select);
    bits(s->route.m4);
    bits(s->route.m1);
    bits(s->sample.m2);
    bits(s->sample.f);
    printf(" %02x %c%c",16*s->sample.logic+s->sample.select,
           level[s->sample.c4_n],level[s->sample.c8_n]);
  }
  if (s->events & ISKRA_EV_CALL) {
    iskra_memory_request r=s->memory.request;
    assert(!r.wide);
    printf(" %03x %d%d",r.address,r.upper,r.write);
    if (r.write) bits((iskra_byte){r.data.data,r.data.known});
  }
  putchar('\n');
}

static void arithmetic(iskra_profile profile,unsigned op,unsigned raw) {
  uint8_t program[]={0x21,0,0x23,255-raw,op};
  memcpy(rom,program,sizeof program);
  iskra_machine m;
  assert(iskra_machine_init(&m,rom,sizeof rom,profile));
  assert(iskra_machine_run(&m,48,ISKRA_ROM_SIZE)==ISKRA_BUDGET);
  assert(m.state.regs.rgcm.known==255 && m.state.regs.rgcm.value==raw);
  observe(&m);
  for (int edge=1;edge<=12;edge++) {
    assert(iskra_machine_tick(&m)==ISKRA_PROGRESS);
    observe(&m);
  }
  assert(iskra_machine_observe(&m).address==5 && m.state.request);
}

int main(int argc,char **argv) {
  assert(argc==4 && strlen(argv[3])==6);
  iskra_profile p={.strict_data=true,.experiment={.group_k=atoi(argv[1]),
                   .arithmetic_c4=atoi(argv[2])}};
  for (unsigned i=0;i<6;i++) {
    unsigned bit=128>>i;
    if (argv[3][i]!='x') p.experiment.select4.known|=bit;
    if (argv[3][i]=='1') p.experiment.select4.value|=bit;
  }
  for (unsigned op=0x58;op<=0x6f;op++) {
    if (op>=0x60 && op<0x68) continue;
    for (unsigned a=0;a<256;a++) {
      if (p.experiment.select4.value!=252 && (a&0x7f)>1 &&
          (a&0x7f)!=15 && (a&0x7f)!=16 && (a&0x7f)<126) continue;
      arithmetic(p,op,a);
    }
  }
  return ferror(stdout);
}
