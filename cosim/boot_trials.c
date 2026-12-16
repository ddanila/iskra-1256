/* Candidate reader image stays read-only. Diagnostic entry is a separate image. */
#include "stop.h"
#include "open_pins.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static uint8_t rom[ISKRA_ROM_SIZE];
static const char *seeds[]={"unknown","00","ff","aa","55","rng1","rng2","rng3","rng4",
                            "rng5","rng6","rng7","rng8"};
static void fill(iskra_ram *ram,unsigned seed) {
  if (!seed) return;
  unsigned fixed[]={0,0,65535,0xaaaa,0x5555};
  uint32_t x=seed-4;
  for (int b=0;b<2;++b) for (int i=0;i<1024;++i) {
    x^=x<<13; x^=x>>17; x^=x<<5;
    ram->cells[b][i]=(iskra_word){seed<5 ? fixed[seed] : x,65535};
  }
}

static void reset(iskra_machine *m) {
  iskra_machine_reset(m,true);
  assert(iskra_machine_tick(m)==ISKRA_HELD_RESET);
  iskra_machine_reset(m,false);
}

static void stage(iskra_machine *m,const char *name,const char *entry,unsigned seed,int value) {
  iskra_state *s=&m->state;
  iskra_experiment e=s->experiment;
  static iskra_state history[128];
  unsigned n=0,slot=0,capture=0,t=0,calls=0,answers=0,drops=0,releases=0;
  bool repeated=false;
  iskra_result r=ISKRA_BUDGET;
  for (;;++t) {
    unsigned before=iskra_machine_observe(m).address;
    if (t==4096 || repeated) r=ISKRA_BUDGET;
    else if (value>=0 && (before==0x2fd || before==0x2d3 || before==0x2db || before==0x2dd))
      r=iskra_machine_run(m,1,before);
    else r=iskra_machine_tick(m);
    if (r==ISKRA_BUDGET && t<4096 && !repeated) r=ISKRA_PROGRESS;
    unsigned ev=r==ISKRA_PROGRESS ? s->events : 0;
    if (ev & ISKRA_EV_CAPTURE) {
      capture=before;
      /* Exact repeat only. Include memory, masks, pending effects and stack. */
      iskra_state snap=iskra_machine_save(m);
      snap.edges=0;
      for (unsigned j=0;j<n;++j)
        if (!memcmp(&history[j],&snap,sizeof snap)) repeated=true;
      history[slot++%128]=snap;
      if (n<128) ++n;
    }
    calls+=!!(ev&ISKRA_EV_CALL);
    answers+=!!(ev&ISKRA_EV_ANSWER);
    drops+=!!(ev&ISKRA_EV_DROP_CALL);
    releases+=!!(ev&ISKRA_EV_RELEASE);
    if (r==ISKRA_PROGRESS && !(ev & (ISKRA_EV_CAPTURE|ISKRA_EV_CALL|ISKRA_EV_ANSWER|
        ISKRA_EV_DROP_CALL|ISKRA_EV_RELEASE|ISKRA_EV_READ_ACC|ISKRA_EV_RSO|ISKRA_EV_WRITE|
        ISKRA_EV_K_BUS|ISKRA_EV_AO))) continue;
    printf("%s,%u,%02x,%u,%u,%s,%s,%d,%u,%04x,%02x,%04x,%x,%02x/%02x,%02x/%02x,%u%u%u,%u,",
           name,!m->profile.x1_30_low,e.select5.value,e.read,e.group_k,seeds[seed],entry,value,
           t+(r==ISKRA_PROGRESS),capture,s->seq.rgm,iskra_machine_observe(m).address,ev,
           s->p2.rso.value,s->p2.rso.known,s->regs.rgcm.value,s->regs.rgcm.known,
           s->regs.w0,s->regs.w1,s->regs.w2,s->seq.sp);
    if (ev & ISKRA_EV_ANSWER) {
      iskra_memory_request req=s->memory.request;
      iskra_word data=req.write ? req.data : s->memory.response;
      assert(!req.wide);
      printf("%c%03x%c,%02x/%02x",req.write?'W':'R',req.address,req.upper?'H':'L',
             data.data&255,data.known&255);
    } else printf(",");
    printf(",%s\n",repeated ? "repeat" : r==ISKRA_PROGRESS ? "" : reason(r));
    if (r!=ISKRA_PROGRESS || repeated) break;
  }
  assert(calls==answers && calls==drops && calls==releases);
}

static void sequence(const char *name,iskra_profile profile,unsigned seed) {
  iskra_machine m;
  assert(iskra_machine_init(&m,rom,sizeof rom,profile));
  fill(&m.state.ram,seed);
  stage(&m,name,"power",seed,-1);
  reset(&m);
  stage(&m,name,"reset_after_stop",seed,-1);
  reset(&m);
  stage(&m,name,"reset_again",seed,-1);
  iskra_machine_power(&m);
  fill(&m.state.ram,seed);
  reset(&m);
  stage(&m,name,"immediate_reset",seed,-1);
}

/* Isolate each short opcode, independently of whether it is reachable. */
static void short_addresses(void) {
  static uint8_t fixture[ISKRA_ROM_SIZE];
  FILE *f=fopen("build/candidate/short.csv","w");
  assert(f);
  fprintf(f,"pin14,op,word,lane,write\n");
  for (int i=0;i<16;++i) for (int op=0xf0;op<=0xf7;++op) {
    fixture[0]=op;
    iskra_machine m;
    iskra_profile p={.strict_data=true,.experiment={.local_cpu_byte=true,
                     .released_high=true,.select5={i<<4,240}}};
    assert(iskra_machine_init(&m,fixture,sizeof fixture,p));
    assert(iskra_machine_run(&m,11,ISKRA_ROM_SIZE)==ISKRA_BUDGET);
    iskra_memory_request req=m.state.memory.request;
    assert(m.state.events==ISKRA_EV_CALL && !req.wide && !req.write);
    assert(req.address==((15-i)*8+4+(op&7)/2) && req.upper==(op&1));
    fprintf(f,"%02x,%02x,%03x,%c,%d\n",i<<4,op,req.address,req.upper?'H':'L',req.write);
  }
  assert(!fclose(f));
}

int main(void) {
  short_addresses();
  if (fread(rom,1,sizeof rom,stdin)!=sizeof rom || fgetc(stdin)!=EOF || ferror(stdin)) return 2;
  puts("profile,x1_30,pin14,read,k,seed,entry,fixture,edge,capture,op,ap,event,rso,rgcm,w012,sp,access,data,stop");
  for (int low=0;low<2;++low) {
    iskra_profile p={.x1_30_low=low,.strict_data=true};
    sequence("strict",p,0);
    p.experiment.select4=(iskra_byte){OPEN_15,OPEN_15};
    p.experiment.select5=(iskra_byte){OPEN_14,OPEN_14};
    sequence("ttl-open-high",p,0);
    for (int i=0;i<16;++i) for (int read=1;read<=2;++read) for (int k=1;k<=2;++k) {
      p.experiment=(iskra_experiment){.select4={252,252},.select5={i<<4,240},.read=read,
                                     .group_k=k,.released_high=true,.local_cpu_byte=true};
      for (unsigned seed=0;seed<sizeof seeds/sizeof *seeds;++seed) sequence("trial",p,seed);
    }
  }
  /* Known byte via store, PV into unmodified code. Stop before either call,
   * the return, or the branch out of the three tests. */
  static uint8_t fixture[ISKRA_ROM_SIZE]={0x21,0,0x3f,0x23,0,0x25,0x8a,0x21,0,2,0xc7};
  memcpy(fixture+0x2c7,rom+0x2c7,0x17);
  for (int i=0;i<256;++i) for (int mode=1;mode<=2;++mode) {
    fixture[4]=i;
    iskra_machine m;
    iskra_profile p={.strict_data=true,.experiment={.local_cpu_byte=true,.read=mode}};
    assert(iskra_machine_init(&m,fixture,sizeof fixture,p));
    stage(&m,"synthetic","probe",0,i);
  }
  return ferror(stdout);
}
