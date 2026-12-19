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

static void replay(iskra_profile profile, unsigned read, bool reset, bool known) {
  profile.experiment.local_cpu_byte=true;
  profile.experiment.released_high=true;
  profile.experiment.select5=(iskra_byte){240,240};
  profile.experiment.read=read;
  iskra_machine m;
  assert(iskra_machine_init(&m,rom,sizeof rom,profile));
  if (reset) {
    iskra_machine_reset(&m,true);
    iskra_machine_reset(&m,false);
  }
  unsigned releases=0, samples=0;
  iskra_state *s=&m.state;
  for (;;) {
    assert(s->edges<240);
    iskra_result result=iskra_machine_tick(&m);
    if (!reset && result==ISKRA_NEED_BUS) {
      assert(s->edges==42 && s->seq.rgm==0xf8 && samples==1);
      break;
    }
    assert(result==ISKRA_PROGRESS);
    observe(&m);
    if (s->events & ISKRA_EV_K_BUS) {
      assert(s->seq.rgm==(reset ? 0x6c : 0x58));
      samples++;
    }
    if (s->events & ISKRA_EV_RSO) {
      assert(!reset && s->edges==35);
      if (read==ISKRA_READ_IDLE)
        assert(s->p2.rso.known==255 &&
               s->p2.rso.value==(profile.experiment.group_k==ISKRA_K_PRESET_PLUS ? 0 : 255));
      else assert(!s->p2.rso.known);
    }
    if (reset && (s->events & ISKRA_EV_RELEASE)) {
      if (++releases==3) {
        assert(samples==1 && s->p2.rio.known==(known ? 255 : 0));
        if (!known) break;
      } else if (releases==4) {
        unsigned value=profile.experiment.group_k==ISKRA_K_PRESET_PLUS ? 0x46 : 0x45;
        assert(s->p2.rio.known==255 && s->p2.rio.value==255-value);
        break;
      }
    }
  }
}

int main(int argc,char **argv) {
  assert((argc==4 || argc==5) && strlen(argv[3])==6);
  iskra_profile p={.strict_data=true,.experiment={.group_k=atoi(argv[1]),
                   .arithmetic_c4=atoi(argv[2])}};
  for (unsigned i=0;i<6;i++) {
    unsigned bit=128>>i;
    if (argv[3][i]!='x') p.experiment.select4.known|=bit;
    if (argv[3][i]=='1') p.experiment.select4.value|=bit;
  }
  if (argc==5) {
    assert(!strcmp(argv[4],"boot") && fread(rom,1,sizeof rom,stdin)==sizeof rom);
    replay(p,ISKRA_READ_IDLE,false,false);
    replay(p,ISKRA_READ_PLUS,false,false);
    replay(p,ISKRA_READ_IDLE,true,false);
    // Private fixture only. Establish raw FF before the same Reset sequence.
    memmove(rom+0x102,rom+0x100,11);
    rom[0x100]=0x21;
    rom[0x101]=0;
    const uint8_t readback[]={0x21,0,0x24,0x7e};
    memcpy(rom+0x10d,readback,sizeof readback);
    replay(p,ISKRA_READ_IDLE,true,true);
    return ferror(stdout);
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
