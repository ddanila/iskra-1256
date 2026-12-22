/* Search only. A candidate is evidence only after independent cold replay.
 * Cache the previous contact path at real keyboard waits. No external
 * device pointers or dynamically allocated CPU state can enter the cache. */
#include "functional.h"
#include "isa.h"
#include "trainer.h"
#include "contact_schedule.h"
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { SIZE=16384, DEPTH=192 };
typedef struct {
  iskra_functional cpu;
  uint64_t poll;
  uint8_t roles[SIZE];
  unsigned alerts;
} snapshot;
static snapshot path[DEPTH+1], live;
static uint8_t image[SIZE], valid[SIZE], baseline[SIZE], novelty[1<<21];
static iskra_observation obs;
static unsigned score, distance[SIZE], limit;

static void press(iskra_keyboard *k, unsigned v) {
  if(v&128) iskra_contact(k,ISKRA_SHIFT,true);
  iskra_contact(k,1+(v&127),true);
  iskra_contact(k,1+(v&127),false);
  if(v&128) iskra_contact(k,ISKRA_SHIFT,false);
}

/* Hash collisions affect seed priority only. Byte masks below are exact. */
static void feature(unsigned pc, unsigned value, unsigned context) {
  unsigned key=(pc*2654435761u ^ value*40503u ^ context*16777619u)>>11;
  if(!novelty[key]) { novelty[key]=1; ++score; }
}

static void visit(iskra_functional *m, unsigned pc, unsigned acc, unsigned caller) {
  for(unsigned j=0;j<obs.count;j++) {
    iskra_access a=obs.access[j];
    if(a.kind>ISKRA_LOOKUP || !a.present) continue;
    unsigned bit=1u<<a.kind;
    if(!(live.roles[a.address]&bit) && !(baseline[a.address]&bit)) score+=8;
    live.roles[a.address]|=bit;
    if(a.kind==ISKRA_LOOKUP) {
      feature(pc,acc,caller);
      unsigned d=distance[a.address];
      if(d<8) feature(pc,d,65536);
    }
  }
  if(m->pc!=iskra_next(pc,1)) feature(pc,m->pc,caller);
  if(pc==0x82f || pc==0x836 || pc==0x6c9 || pc==0x7d8)
    feature(pc,(m->ram[27]&15)*16+(m->ram[29]&15),caller);
}

/* Brent cycle detection at instruction boundaries. Normalize only
 * monotonically increasing host time. A stale poll cannot become recent. */
static unsigned age(void) {
  uint64_t a=live.cpu.instructions-live.poll;
  return live.poll && a<=5 ? (unsigned)a : 6;
}

static const char *advance(void) {
  iskra_functional *m=&live.cpu;
  static iskra_functional anchor;
  unsigned elapsed=0, period=1, mark=0, since=0;
  bool stopping=false;
  while(elapsed<limit) {
    check_interrupt(m->instructions,&stopping);
    if(stopping && m->keys.armed) { press(&m->keys,0x4e); stopping=false; }
    if(!interrupt_at && !stopping) {
      if(since && m->pc==anchor.pc && m->instructions!=anchor.instructions && mark==age() &&
         !memcmp(&anchor,m,offsetof(iskra_functional,instructions))) return "cycle";
      if(!since || since==period) {
        anchor=*m; mark=age(); period*=2; since=0;
      }
      ++since;
    }
    unsigned pc=m->pc, acc=m->acc, caller=m->stack[m->sp];
    unsigned mode=m->ram[27]&15, op=m->ram[29]&15;
    int status=iskra_functional_step(m);
    if(status==ISKRA_F_WAIT && m->keys.armed) {
      if(trainer_continue(m,&live.poll)) continue;
      return stopping || interrupt_at ? "missed" : "wait";
    }
    if(status!=ISKRA_F_STEP && status!=ISKRA_F_DISPLAY && status!=ISKRA_F_PRINT)
      return "guard";
    if((pc==0x82f || pc==0x836) && mode!=0 && mode!=4 && mode!=12 &&
       mode!=14 && !(mode==2 && op==1)) live.alerts|=1;
    if((pc==0x686 || pc==0x6c9) && (mode || op!=6)) live.alerts|=2;
    if(pc>=0x5f && pc<=0x85e && (iskra_k(image[pc]) ||
       (image[pc]>=0xd8 && (image[pc]&8))) && pc!=0x4c6)
      for(unsigned j=0;j<obs.count;j++) {
        iskra_access e=obs.access[j];
        if(e.kind==ISKRA_RAM_WRITE && (e.address==27 || e.address==29) &&
           (e.mask&15)) live.alerts|=4;
      }
    visit(m,pc,acc,caller);
    ++elapsed;
  }
  return "budget";
}

int main(int argc,char **argv) {
  if(argc!=3 || fread(image,1,SIZE,stdin)!=SIZE || fread(baseline,1,SIZE,stdin)!=SIZE) return 2;
  limit=strtoul(argv[1],NULL,10);
  unsigned kib=atoi(argv[2]);
  if(!limit || !(kib==4 || kib==8 || kib==16 || kib==32 || kib==48 || kib==64)) return 2;
  memset(valid,1,SIZE);
  for(unsigned i=0;i<SIZE;i++) {
    distance[i]=256;
    for(unsigned d=0;d<256;d++)
      if(!baseline[iskra_next(i,d)] || !baseline[iskra_next(i,256-d)]) {
        distance[i]=d; break;
      }
  }
  iskra_functional_init(&live.cpu,image,valid);
  live.cpu.ram_size=kib*1024;
  live.cpu.printer=true;
  live.cpu.observe=&obs;
  if(strcmp(advance(),"wait")) return 2;
  path[0]=live;
  char previous[DEPTH][40], key[40];
  unsigned n, cached=0;
  while(scanf("%u",&n)==1) {
    unsigned used=0, common=0;
    const char *status="wait";
    live=path[0]; score=0; interrupt_at=0;
    for(unsigned j=0;j<n;j++) {
      if(scanf("%39s",key)!=1) return 2;
      if(strcmp(status,"wait")) continue;
      if(j<cached && !strcmp(previous[j],key)) {
        common=used=j+1; if(j+1==n) live=path[j+1]; continue;
      }
      if(cached && j<=cached) live=path[j];
      cached=0;
      if(!strcmp(key,"reset")) {
        if(live.cpu.pc!=0xf10) { status="missed"; continue; }
        trainer_reset(&live.cpu); live.poll=0;
      } else {
        unsigned v,display=0;
        if(!parse_contact(key,true,live.cpu.instructions,&v,&display) ||
           display || (v&127)>=107) return 2;
        press(&live.cpu.keys,v);
      }
      status=advance();
      if(j<DEPTH && !strcmp(status,"wait")) {
        strcpy(previous[j],key);
        path[j+1]=live; used=j+1;
      }
    }
    cached=used;
    printf("%s %" PRIu64 " %u %u %04x %u",status,live.cpu.instructions,common,score,live.cpu.pc,live.alerts);
    for(unsigned i=0;i<SIZE;i++)
      if(live.roles[i] && !baseline[i]) printf(" %04x:%u",i,live.roles[i]);
    putchar('\n');
  }
  return ferror(stdin) || fflush(stdout);
}
