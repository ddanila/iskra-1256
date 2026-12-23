/* Local investigation only. Input is a ROM, a set of known feature keys,
 * then batches of contact streams sharing a machine configuration. */
#include "functional.h"
#include "isa.h"
#include "trainer.h"
#include "contact_schedule.h"
#include "daro.h"
#include "p12_trial.h"
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { SIZE=16384, DEPTH=192, N=1<<20, CAP=1<<20 };
typedef struct {
  iskra_functional cpu;
  uint64_t poll;
  unsigned mark;
} snapshot;
static snapshot path[DEPTH+1], live;
static uint8_t image[SIZE], medium[CAP];
static iskra_observation obs;
static uint64_t table[N], steps[N], stop, patch_at;
static unsigned undo[N], used, limit, patch_arg, patch_value;
static char patch;
static int aggregate, patched;

/* Linear probing compares the entire tuple. Removing insertions in reverse
 * order restores the exact set present at a cached keyboard wait. */
static inline void add(uint64_t key) {
  unsigned i=(key*UINT64_C(11400714819323198485))>>44;
  while(table[i] && table[i]!=key) i=(i+1)&(N-1);
  if(table[i]) return;
  if(used>=N*3/4) { fputs("feature capacity exceeded\n",stderr); exit(2); }
  table[i]=key;
  steps[used]=live.cpu.instructions;
  undo[used++]=i;
}

static inline void event(char type,unsigned pc,unsigned x,unsigned y) {
  add(((uint64_t)type<<48)|((uint64_t)pc<<32)|((uint64_t)x<<16)|y);
}

static void visit(unsigned pc,unsigned a,unsigned flags,unsigned bank,unsigned caller) {
  iskra_functional *m=&live.cpu;
  unsigned op=iskra_semantic(image[pc]);
  event('E',pc,m->pc,0);
  event('X',pc,caller,bank);
  if(op<I_XOR) event('C',pc,m->pc,0);
  if(op==I_RET) event('R',pc,m->pc,0);
  if(op>=I_BNW1 && op<=I_BW2) {
    unsigned taken=op==I_BNW1 ? !(flags&1) : op==I_BW1 ? flags&1 : flags>>1;
    event('B',pc,taken,m->pc);
  }
  if(op==I_BCDADD || op==I_BCDSUB || op==I_ADDI || op==I_ADD_RAM ||
     (op>=I_SUB_B && op<I_STORE_B))
    event('F',pc,a==0 ? 0 : a<10 ? 1 : a<16 ? 2 : a<128 ? 3 : a<255 ? 4 : 5,
          m->w1+2*m->w2);
  for(unsigned j=0;j<obs.count;j++) {
    iskra_access e=obs.access[j];
    if(e.kind>ISKRA_LOOKUP || !e.present) continue;
    event("OAL"[e.kind],e.address,0,0);
    if(e.kind==ISKRA_LOOKUP) event('T',pc,a,e.address);
  }
}

static void press(iskra_keyboard *k,unsigned v) {
  if(v&128) iskra_contact(k,ISKRA_SHIFT,true);
  iskra_contact(k,1+(v&127),true);
  iskra_contact(k,1+(v&127),false);
  if(v&128) iskra_contact(k,ISKRA_SHIFT,false);
}

static void inject(iskra_functional *m) {
  if(patch=='a') m->acc=patch_value;
  else if(patch=='m' && patch_arg<m->ram_size) m->ram[patch_arg]=patch_value;
  else if(patch=='f') { m->w1=patch_value&1; m->w2=patch_value&2; }
  else if(patch=='b') m->bank=(patch_value&1)<<13;
  else if(patch=='s' && patch_value<SIZE) {
    m->stack[m->sp]=patch_value;
    m->written|=1u<<m->sp;
  } else exit(2);
  patched=1;
}

static unsigned age(void) {
  uint64_t a=live.cpu.instructions-live.poll;
  return live.poll && a<=5 ? (unsigned)a : 6;
}

static const char *advance(void) {
  iskra_functional *m=&live.cpu;
  static iskra_functional anchor;
  unsigned period=1, mark=0, since=0;
  bool stopping=false;
  for(unsigned n=0;n<limit;n++) {
    if(stop && m->instructions==stop) return "bounded";
    check_interrupt(m->instructions,&stopping);
    if(stopping && m->keys.armed) { press(&m->keys,0x4e); stopping=false; }
    if(!interrupt_at && !stopping && !m->tape && !m->daro && !stop && !patch_at) {
      if(since && m->pc==anchor.pc && m->instructions!=anchor.instructions && mark==age() &&
         !memcmp(&anchor,m,offsetof(iskra_functional,instructions))) return "cycle";
      if(!since || since==period) {
        anchor=*m; mark=age(); period*=2; since=0;
      }
      ++since;
    }
    if(patch_at && !patched && m->instructions+1==patch_at) inject(m);
    unsigned pc=m->pc, a=m->acc, bank=m->bank, flags=m->w1+2*m->w2;
    unsigned caller=m->written&(1u<<m->sp) ? m->stack[m->sp] : 65535;
    int status=iskra_functional_step(m);
    if(status==ISKRA_F_WAIT && m->keys.armed) {
      if(trainer_continue(m,&live.poll)) continue;
      return stopping || interrupt_at ? "missed" : "wait";
    }
    if(status!=ISKRA_F_STEP && status!=ISKRA_F_DISPLAY && status!=ISKRA_F_PRINT) {
      event('G',pc,status,(a<<2)|flags);
      return "guard";
    }
    visit(pc,a,flags,bank,caller);
  }
  return "budget";
}

int main(int argc,char **argv) {
  if(argc!=4 || fread(image,1,SIZE,stdin)!=SIZE) return 2;
  limit=strtoul(argv[1],NULL,10);
  aggregate=atoi(argv[2]);
  unsigned known=atoi(argv[3]);
  if(!limit || known>=N) return 2;
  for(unsigned i=0;i<known;i++) {
    uint64_t k;
    if(fread(&k,sizeof k,1,stdin)!=1 || !k) return 2;
    add(k);
  }
  unsigned base=used;
  char previous[DEPTH][40], key[40], printer[96], drive[96];
  unsigned n, cached=0, kib, attached, length;
  int reuse=0;
  while(scanf("%u",&n)==1) {
    if(scanf("%u %u %95s %95s %u %" SCNu64 " %" SCNu64 " %c %u %u",
             &kib,&attached,printer,drive,&length,&stop,&patch_at,&patch,&patch_arg,&patch_value)!=10 ||
       kib<4 || kib>64 || length>CAP || getchar()!=' ' ||
       fread(medium,1,length,stdin)!=length) return 2;
    int stock=kib==4 && attached && *printer=='-' && *drive=='-' && !stop && !patch_at;
    iskra_daro d={0};
    iskra_p12 p={0};
    iskra_tape t={.capacity=CAP,.length=length,.data=medium};
    const char *status="wait";
    unsigned start=aggregate ? used : base, common=0;
    interrupt_at=patched=0;
    if(!reuse || !stock) {
      cached=0;
      if(!aggregate) while(used>base) table[undo[--used]]=0;
      iskra_functional_init(&live.cpu,image,NULL);
      live.cpu.ram_size=kib*1024;
      live.cpu.printer=attached;
      live.cpu.observe=&obs;
      if(*printer!='-') live.cpu.daro=parse_daro(&d,attached,printer);
      if(*drive!='-') {
        if(*drive!='e') t.p12=parse_p12(&p,drive);
        live.cpu.tape=&t;
      }
      live.poll=0;
      status=advance();
      live.mark=used;
      path[0]=live;
    }
    reuse=stock && !aggregate;
    int restored=0;
    for(unsigned j=0;j<=n;j++) {
      if(j<n && scanf("%39s",key)!=1) return 2;
      if(strcmp(status,"wait")) continue;
      if(j<n && j<cached && !strcmp(previous[j],key)) { ++common; continue; }
      if(!restored) {
        live=path[common];
        while(used>live.mark) table[undo[--used]]=0;
        cached=common;
        restored=1;
      }
      if(j==n) break;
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
      if(reuse && j<DEPTH && !strcmp(status,"wait")) {
        strcpy(previous[j],key);
        live.mark=used;
        path[j+1]=live;
        cached=j+1;
      }
    }
    printf("%s %" PRIu64 " %04x %u %d",status,live.cpu.instructions,live.cpu.pc,common,patched);
    for(unsigned i=start;i<used;i++)
      printf(" %" PRIx64 ":%" PRIu64,table[undo[i]],steps[i]);
    putchar('\n');
  }
  return ferror(stdin) || fflush(stdout);
}
