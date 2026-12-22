/* Check an inductive cover with the actual step function. The producer
 * supplies a set of ACC values and a set of flag pairs per (PC,bank).
 * RAM, device replies, register digits and return values are unconstrained.
 * An arbitrary RET can resume only a continuation installed by a CALL.
 * Check every such continuation at its creator, even for stack overflow. */
#include "functional.h"
#include "isa.h"
#include "trainer.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { SIZE=16384 };
typedef struct { uint8_t acc[32], flags; } cover;
static cover states[2][SIZE];
static uint8_t rom[SIZE], allowed[SIZE], visited[SIZE];
static iskra_functional m;
static iskra_observation obs;
static unsigned from;

static void check(int ok,const char *why) {
  if(!ok) {
    fprintf(stderr,"certificate failure at %04x: %s\n",from,why);
    exit(2);
  }
}

static int has(const cover *s,unsigned a) {
  return s->acc[a/8] & (1u<<(a%8));
}

static void successor(unsigned pc,unsigned bank,int a,int flags) {
  if(pc>=SIZE) return; /* No ROM present on the following fetch. */
  check(bank==0 || bank==8192,"bank");
  const cover *s=&states[bank>>13][pc];
  check((s->flags&flags)==flags,"flags");
  if(a<0) {
    for(unsigned i=0;i<32;i++) check(s->acc[i]==255,"unconstrained result");
  } else check(has(s,a),"ACC");
}

static void step(unsigned bank,unsigned a,unsigned flags) {
  unsigned op=iskra_semantic(rom[from]);
  m.pc=from; m.bank=bank; m.acc=a;
  m.w1=flags&1; m.w2=flags&2;
  m.sp=0; m.written=0; m.polled=false;
  m.page=0; m.address=0;
  m.device=m.input=m.output=0;
  memset(m.ram,0,24); /* A valid alias BCD input always permits the step. */
  int status=iskra_functional_step(&m);
  for(unsigned k=0;k<obs.count;k++) {
    iskra_access e=obs.access[k];
    if(e.kind<=ISKRA_LOOKUP) {
      check(e.present && e.address<SIZE,"missing ROM");
      visited[e.address]|=1u<<e.kind;
    }
  }
  if(op==I_RET) return;
  if(status==ISKRA_F_OPCODE || status==ISKRA_F_ALIAS_PAGE) return;
  if(op==I_IO) {
    successor(iskra_next(from,1),bank,-1,15);
    return;
  }
  check(status==ISKRA_F_STEP,"unexpected stop");
  if(op<I_XOR) {
    check(m.written==2 && m.sp==1,"CALL stack");
    successor(m.stack[1],m.stack[1]&8192,-1,15);
  }
  int result=m.acc, out=1<<(m.w1+2*m.w2);
  if(op==I_EXCHANGE) result=-1;
  if(op==I_POLL) out=10;
  if(op==I_BCDADD || op==I_BCDSUB) out=15;
  if(op==I_ADD_RAM || (op>=I_SUB_B && op<I_STORE_B && !iskra_k(op))) {
    unsigned group=op>>4;
    if(group==5 || group==6 || group==9 || group==10) {
      for(unsigned d=0;d<16;d++)
        successor(m.pc,m.bank,(a+(op<I_ADD_B ? -d : d))&255,15);
      return;
    }
    out=15; result=-1;
  }
  successor(m.pc,m.bank,result,out);
}

int main(void) {
  if(fread(rom,1,SIZE,stdin)!=SIZE || fread(allowed,1,SIZE,stdin)!=SIZE ||
     fread(states,1,sizeof states,stdin)!=sizeof states || getchar()!=EOF) return 2;
  iskra_functional_init(&m,rom,NULL);
  m.observe=&obs;
  successor(m.pc,m.bank,m.acc,1<<(m.w1+2*m.w2));
  trainer_reset(&m);
  successor(m.pc,m.bank,m.acc,1<<(m.w1+2*m.w2));
  for(unsigned b=0;b<2;b++) for(from=0;from<SIZE;from++) {
    cover *s=&states[b][from];
    if(!s->flags) continue;
    for(unsigned a=0;a<256;a++) if(has(s,a))
      for(unsigned f=0;f<4;f++) if(s->flags&(1u<<f)) step(b<<13,a,f);
  }
  for(from=0;from<SIZE;from++) check(visited[from]==allowed[from],"ROM roles");
  return 0;
}
