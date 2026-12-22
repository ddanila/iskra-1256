/* Validate the balanced-return invariant independently with functional_step.
 * An exit set contains all possible register states at a matching RET.
 * Circular overwrite may shorten the set of valid pops, never extend it. */
#include "functional.h"
#include "isa.h"
#include "trainer.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { SIZE=16384, N=34 };
static const unsigned cells[N]={24,25,26,27,28,29,30,31,32,33,34,35,36,37,38,39,40,41,42,43,44,45,46,47,0x31,0x34,0x47,0x4d,0x52,0x60,0x5e,0x70,0x80,0x82};
typedef struct { uint8_t acc[4][32], mem[N][4]; } state;
static state entry[2][SIZE], exits[2][SIZE];
static uint8_t image[SIZE], allowed[SIZE], seen[SIZE];
static iskra_functional m;
static iskra_observation obs;
static unsigned pc,bank;

static void check(int ok,const char *reason) {
  if(!ok) { fprintf(stderr,"context %04x bank %u: %s\n",pc,bank,reason); exit(2); }
}

static int has(const state *s,unsigned f,unsigned a) {
  return s->acc[f][a/8]&(1u<<(a%8));
}

static int active(const state *s) {
  for(unsigned f=0;f<4;f++) for(unsigned i=0;i<32;i++)
    if(s->acc[f][i]) return 1;
  return 0;
}

static void contains(const void *cover,const void *part,unsigned n) {
  const uint8_t *a=cover,*b=part;
  for(unsigned j=0;j<n;j++) check(!(b[j]&~a[j]),"lost state");
}

static void field(uint8_t *p,unsigned v) {
  p[0]=p[1]=0;
  p[(v&15)/8]=1u<<(v&7);
}

static void memory(const state *s,const state *dest,unsigned op,unsigned acc) {
  uint8_t bytes[N][4];
  memcpy(bytes,s->mem,sizeof bytes);
  if((op&0xf8)==0x58) {
    memset(bytes,255,sizeof bytes);
  } else if(op>=0xd8 && (op&8)) {
    const uint8_t *p=s->mem[op&7];
    for(unsigned j=0;j<N;j++) {
      unsigned v=cells[j], lo=v&15, hi=v>>4;
      if(!(p[lo/8]&(1u<<(lo&7))) || !(p[2+hi/8]&(1u<<(hi&7)))) continue;
      if((op>>4)!=14) bytes[j][(acc&15)/8]|=1u<<(acc&7);
      unsigned upper=(op>>4)==14 ? acc&15 : acc>>4;
      if((op>>4)!=13) bytes[j][2+upper/8]|=1u<<(upper&7);
    }
  } else if(op==I_STORE_RAM || op>=0xc0) {
    unsigned addr=op==I_STORE_RAM ? image[iskra_next(pc,1)] :
                  op<0xd0 ? 32+(op&15) : 24+(op&7);
    for(unsigned j=0;j<N;j++) if(addr==cells[j]) {
      if((op>>4)!=14) field(bytes[j],acc);
      if((op>>4)!=13) field(bytes[j]+2,(op>>4)==14 ? acc : acc>>4);
    }
  }
  contains(dest->mem,bytes,sizeof bytes);
}

static void load(const state *s,const state *dest,unsigned op,unsigned a) {
  unsigned group=op>>4;
  unsigned addr=op==I_ADD_RAM ? image[iskra_next(pc,1)] :
      group==4 || group==8 ? 32+(op&15) : op&8 ? 256 : 24+(op&7);
  unsigned lo=65535,hi=65535;
  for(unsigned j=0;j<N;j++) if(cells[j]==addr) {
    const uint8_t *p=s->mem[j];
    lo=p[0]+256*p[1]; hi=p[2]+256*p[3];
  }
  if(group==5 || group==9) hi=1;
  if(group==6 || group==10) {lo=hi; hi=1;}
  int sub=op>=0x40 && op<0x80;
  for(unsigned h=0;h<16;h++) if(hi>>h&1)
    for(unsigned l=0;l<16;l++) if(lo>>l&1) {
      unsigned v=h*16+l;
      unsigned f=sub ? ((a&15)>=l)+2*(a>=v) : ((a&15)+l>15)+2*(a+v>255);
      check(has(dest,f,(sub?a-v:a+v)&255),"load result");
    }
}

static void successor(const state *s,const state *dest,unsigned op,unsigned f,unsigned a) {
  memory(s,dest,op,a);
  if(op==I_IO || op==I_EXCHANGE) {
    for(unsigned j=0;j<4;j++) if(op==I_IO || j==f)
      for(unsigned i=0;i<32;i++) check(dest->acc[j][i]==255,"reply");
  } else if(op==I_POLL) check(has(dest,1,0) && has(dest,3,0),"poll");
  else if(op==I_BCDADD || op==I_BCDSUB) {
    for(unsigned j=0;j<4;j++) check(has(dest,j,0),"decimal flags");
  } else if(op==I_ADD_RAM || (op>=0x40 && op<0xc0 && !iskra_k(op))) load(s,dest,op,a);
  else check(has(dest,m.w1+2*m.w2,m.acc),"registers");
}

static void verify(const state *s,unsigned f,unsigned a) {
  unsigned op=iskra_semantic(image[pc]);
  m.pc=pc; m.bank=bank<<13; m.acc=a;
  m.sp=0; m.written=0; m.w1=f&1; m.w2=f&2; m.polled=false;
  m.device=m.input=m.output=m.page=0; m.address=0;
  memset(m.ram,0,24);
  int status=iskra_functional_step(&m);
  for(unsigned k=0;k<obs.count;k++) {
    iskra_access e=obs.access[k];
    if(e.kind<=ISKRA_LOOKUP) {
      check(e.present && e.address<SIZE,"invalid read");
      seen[e.address]|=1u<<e.kind;
    }
  }
  const state *ret=&exits[bank][pc];
  if(op==I_RET) { contains(ret,s,sizeof *s); return; }
  if(status==ISKRA_F_OPCODE || status==ISKRA_F_ALIAS_PAGE) return;
  check(status==ISKRA_F_STEP || op==I_IO,"unexpected stop");
  if(m.pc>=SIZE) return;
  unsigned b=m.bank>>13;
  check(b<=1,"bank");
  const state *dest=&entry[b][m.pc],*summary=&exits[b][m.pc];
  if(op<I_XOR) {
    check(m.written==2 && m.sp==1,"stack push");
    contains(dest,s,sizeof *s);
    if(iskra_semantic(image[m.pc])==I_RET) summary=s;
    if(active(summary)) {
      unsigned resume=m.stack[1], rb=resume>>13;
      contains(&entry[rb][resume],summary,sizeof *s);
      contains(ret,iskra_semantic(image[resume])==I_RET ? summary : &exits[rb][resume],sizeof *s);
    }
    return;
  }
  successor(s,dest,op,f,a);
  if(iskra_semantic(image[m.pc])==I_RET) successor(s,ret,op,f,a);
  else contains(ret,summary,sizeof *s);
}

int main(void) {
  if(fread(image,1,SIZE,stdin)!=SIZE || fread(allowed,1,SIZE,stdin)!=SIZE ||
     fread(entry,1,sizeof entry,stdin)!=sizeof entry ||
     fread(exits,1,sizeof exits,stdin)!=sizeof exits || getchar()!=EOF) return 2;
  iskra_functional_init(&m,image,NULL);
  m.observe=&obs;
  for(unsigned i=0;i<2;i++) {
    const state *root=&entry[0][m.pc];
    check(has(root,0,0),"entry");
    for(unsigned n=0;n<N;n++) for(unsigned j=0;j<4;j++) check(root->mem[n][j]==255,"reset RAM");
    trainer_reset(&m);
  }
  for(bank=0;bank<2;bank++) for(pc=0;pc<SIZE;pc++) {
    const state *s=&entry[bank][pc];
    if(!active(s)) continue;
    for(unsigned j=0;j<N;j++) for(unsigned k=0;k<4;k+=2)
      check(s->mem[j][k] || s->mem[j][k+1],"empty RAM field");
    for(unsigned f=0;f<4;f++) for(unsigned a=0;a<256;a++)
      if(has(s,f,a)) verify(s,f,a);
  }
  for(pc=0;pc<SIZE;pc++) check(seen[pc]==allowed[pc],"role mismatch");
  return 0;
}
