/* Local 4 KiB keyboard investigations. Only committed instructions produce
 * records. Snapshots are confined to search batches, never a trace. */
#include "functional.h"
#include "isa.h"
#include "trainer.h"
#include "contact_schedule.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { SIZE=16384, DEPTH=192 };
static uint8_t image[SIZE];
static iskra_observation obs;
typedef struct {
  iskra_functional cpu;
  uint64_t poll;
  unsigned hits, key;
  uint16_t last[3], writer[3];
  uint8_t prior[3];
} machine;
static machine live, path[DEPTH+1];
static unsigned reader, tracing, census, total_limit, seen[256];
static uint8_t writers[3][SIZE+1];
static struct { unsigned step, key, caller, pc, slot, writer, value, initial; } hits[256];

/* Back references are one-based retirement numbers. Keep the two halves
 * of RAM cells independent even when an indirect write aliases a register. */
typedef struct {
  unsigned acc, low, high, ptr, page, call, branch, flags, address, bank;
  uint16_t pc, next, cell, slot, contact, caller;
  uint8_t before, after, input, output, mask, value, prior, result;
} record;
static unsigned ram[4096][2], stack[16], acc, page, flags, branch, address, bank;
static unsigned source, scanning;
static uint8_t observed[SIZE][32];
/* Counterfactual replay only. Read one of the RTL correction tables, then
 * apply it to every canonical decimal instruction, including later ones. */
static unsigned experiment;
static uint8_t rails[2][2][256][256][2];

static void decimal_trial(iskra_functional *m, unsigned pc, unsigned op, unsigned control,
                          const uint8_t *before) {
  unsigned sub=op==I_BCDSUB, carry=control>>7, flags=0;
  unsigned base=control&8 ? 8 : 16, offset=control&7;
  for(unsigned i=0;i<8-offset;i++) {
    const uint8_t *out=rails[sub][carry][before[i]][before[base+offset+i]];
    m->ram[i]=out[0];
    flags=out[1];
    carry=sub^(flags>>1);
  }
  m->w1=flags&1;
  m->w2=sub && base==16 ? m->w1 : flags>>1;
  if(m->instructions>=experiment) {
    fprintf(stderr,"%u %04x %02x ",(unsigned)m->instructions,pc,control);
    for(unsigned i=0;i<24;i++) fprintf(stderr,"%02x",before[i]);
    fputc(' ',stderr);
    for(unsigned i=0;i<8;i++) fprintf(stderr,"%02x",m->ram[i]);
    fprintf(stderr," %d%d\n",m->w1,m->w2);
  }
}

static void save_step(record *r, unsigned op, unsigned sp) {
  iskra_functional *m=&live.cpu;
  unsigned step=m->instructions;
  r->next=m->pc; r->after=m->acc; r->result=m->w1+2*m->w2;
  r->output=m->input; r->branch=branch; r->bank=bank;
  r->call=(op==I_RET || r->caller!=65535) ? stack[sp] : 0;
  if(op<I_XOR) stack[m->sp]=step;
  if(op==I_RET || op==I_BANK || op==I_DISPATCH) bank=step;
  if(op==I_PAGE) { r->acc=acc; page=step; acc=step; }
  if(op==I_IO) { r->acc=acc; if(r->mask) source=step; }
  if(op==I_EXCHANGE) { r->acc=source; source=0; }
  if(op==I_TABLE || op==I_DISPATCH || op==I_ADD_RAM || op==I_STORE_RAM ||
     op>=I_SUB_B || (op>=I_XOR && op<=I_ADDI) || op==I_BCDADD || op==I_BCDSUB)
    r->acc=acc;
  if(op>=I_BNW1 && op<=I_BW2) r->flags=flags;
  if((op>=I_BNW1 && op<=I_JMP) || op==I_DISPATCH || op<I_XOR || op==I_RET)
    branch=step;
  if(op>=I_XOR && op!=I_JMP && op!=I_RET && op!=I_BANK) acc=step;
  if((op>=I_XOR && op<=I_ADD_RAM) || op==I_POLL || op==I_IO ||
     op==I_BCDADD || op==I_BCDSUB || (op>=I_SUB_B && op<I_STORE_B)) flags=step;
  if(iskra_k(op) && op<0x60) r->address=address;
  int indirect=op>=0x40 && (op>>4)%4!=0 && (op&8) && !iskra_k(op);
  if(indirect) r->page=page;
  for(unsigned j=0;j<obs.count;j++) {
    iskra_access e=obs.access[j];
    if(e.kind==ISKRA_LOOKUP) r->slot=e.address;
    if(e.kind<ISKRA_RAM_READ) continue;
    if(op==I_BCDADD || op==I_BCDSUB) {
      if(e.kind==ISKRA_RAM_WRITE) ram[e.address][0]=ram[e.address][1]=step;
      continue;
    }
    if(indirect && j==1) {
      r->ptr=ram[e.address][0];
      r->address=ram[e.address][1];
      continue;
    }
    r->cell=e.address; r->mask=e.mask; r->value=e.value;
    address=step;
    if(!e.present || e.address>=4096) continue;
    if(e.kind==ISKRA_RAM_WRITE) {
      if(e.mask&15) ram[e.address][0]=step;
      if(e.mask&240) ram[e.address][1]=step;
    } else {
      if(e.mask&15) r->low=ram[e.address][0];
      if(e.mask&240) r->high=ram[e.address][1];
    }
  }
  if(fwrite(r,sizeof *r,1,stdout)!=1) exit(2);
}

static void press(unsigned v) {
  iskra_keyboard *k=&live.cpu.keys;
  if(v&128) iskra_contact(k,ISKRA_SHIFT,true);
  iskra_contact(k,1+(v&127),true);
  iskra_contact(k,1+(v&127),false);
  if(v&128) iskra_contact(k,ISKRA_SHIFT,false);
}

static const char *advance(void) {
  iskra_functional *m=&live.cpu;
  bool stopping=false;
  while(m->instructions<total_limit) {
    check_interrupt(m->instructions,&stopping);
    if(stopping && m->keys.armed) { press(0x4e); stopping=false; }
    unsigned pc=m->pc, sp=m->sp, a=m->acc;
    unsigned caller=m->written&(1u<<sp) ? m->stack[sp] : 65535;
    record r={.pc=pc,.before=a,.prior=m->w1+2*m->w2,.caller=caller,
              .input=m->input,.cell=65535,.slot=65535,.contact=live.key};
    if(tracing && image[pc]==I_IO && m->device==1 && m->keys.selected) {
      if(a==4 && m->keys.ready && !m->keys.armed) r.mask=255;
      if(a==15) r.mask=128;
    }
    uint8_t before[24];
    bool trial=experiment && (image[pc]==I_BCDADD || image[pc]==I_BCDSUB);
    if(trial) memcpy(before,m->ram,sizeof before);
    int status=iskra_functional_step(m);
    if(trial && status==ISKRA_F_STEP) decimal_trial(m,pc,image[pc],a,before);
    if(status==ISKRA_F_WAIT && m->keys.armed) {
      if(trainer_continue(m,&live.poll)) continue;
      return stopping || interrupt_at ? "missed":"wait";
    }
    if(status!=ISKRA_F_STEP && status!=ISKRA_F_DISPLAY && status!=ISKRA_F_PRINT)
      return "guard";
    unsigned op=iskra_semantic(image[pc]);
    if(obs.count && obs.access[obs.count-1].kind==ISKRA_RAM_WRITE) {
      unsigned cell=obs.access[obs.count-1].address;
      if(cell==0x25 || cell==0x35 || cell==0x1b)
        live.writer[cell==0x25 ? 0 : cell==0x35 ? 1 : 2]=pc+1;
    }
    if(tracing) save_step(&r,op,sp);
    /* One representative per (dispatch, selector) per batch. A restored
     * prefix was already observed on its first run in this process. */
    if(scanning && op==I_DISPATCH && !(observed[pc][a/8]&(1u<<(a%8)))) {
      observed[pc][a/8]|=1u<<(a%8);
      printf(" +%x:%u:%u:%x:%x:0:%x:%x",(pc<<8)|a,(unsigned)m->instructions,
             live.key,caller,live.last[2],a,live.prior[2]);
    }
    if(!scanning && pc==reader && (op==I_TABLE || op==I_DISPATCH)) {
      unsigned slot=op==I_TABLE ? (pc&0x3f00)|a : iskra_next(pc,a+2);
      unsigned route=reader==0x1f5 ? 0 : live.last[0]==0x53 ? 1 : 2;
      if(census && op==I_TABLE && !writers[route][live.writer[route]]) {
        writers[route][live.writer[route]]=1;
        printf(" @%u:%x",route,live.writer[route]);
      }
      if(!seen[slot&255]) {
        unsigned n=live.hits++;
        seen[slot&255]=1;
        hits[n].step=m->instructions; hits[n].key=live.key;
        hits[n].writer=live.writer[route];
        hits[n].initial=live.prior[route ? 0 : 1];
        hits[n].value=m->ram[route==0 ? 0x25 : route==1 ? 0x35 : 0x1b];
        hits[n].caller=caller; hits[n].pc=live.last[0]; hits[n].slot=slot;
        if(op==I_DISPATCH) {
          hits[n].pc=live.last[2]; hits[n].writer=0;
          hits[n].value=a; hits[n].initial=live.prior[2];
        }
      }
    }
    live.prior[0]=live.prior[1]; live.prior[1]=live.prior[2]; live.prior[2]=a;
    live.last[0]=live.last[1]; live.last[1]=live.last[2]; live.last[2]=pc;
  }
  return "budget";
}

/* Independent exhaustive controls for fragments entered with all ACC and
 * source bytes. No such artificial state is ever a coverage witness. */
static int vectors(void) {
  unsigned entry[]={0x1f3,0x53,0x4e}, cells[]={0x25,0x35,0x1b};
  iskra_functional *m=&live.cpu;
  for(unsigned j=0;j<3;j++) for(unsigned a=0;a<256;a++) for(unsigned b=0;b<256;b++) {
    m->pc=entry[j]; m->acc=a; m->ram[cells[j]]=b;
    unsigned end=j ? 0x59 : 0x1f5;
    for(unsigned n=0;m->pc!=end && n<4;n++)
      if(iskra_functional_step(m)!=ISKRA_F_STEP) return 2;
    if(m->pc!=end || iskra_functional_step(m)!=ISKRA_F_STEP ||
       obs.count!=2 || obs.access[1].kind!=ISKRA_LOOKUP) return 2;
    putchar(obs.access[1].address&255);
    putchar(m->acc); putchar(m->w1+2*m->w2);
  }
  return ferror(stdout);
}

/* Neither type of predecessor depends on RAM, pages or devices. Check
 * both banks and all flags/ACC values, including nonstandard entries. */
static int clear_edges(void) {
  iskra_functional *m=&live.cpu;
  unsigned from,to;
  while(scanf("%x %x",&from,&to)==2) {
    if(from>=SIZE || to>=SIZE || iskra_semantic(image[to])!=I_DISPATCH) return 2;
    unsigned op=iskra_semantic(image[from]), count=0;
    if(op!=I_DISPATCH && (op<I_BNW1 || op>I_BW2)) return 2;
    for(unsigned b=0;b<2;b++) for(unsigned f=0;f<4;f++) for(unsigned a=0;a<256;a++) {
      m->pc=from; m->acc=a; m->w1=f&1; m->w2=f&2; m->bank=b<<13;
      int status=iskra_functional_step(m);
      if(status==ISKRA_F_ALIAS_PAGE) continue;
      if(status!=ISKRA_F_STEP) return 2;
      if(m->pc!=to) continue;
      if(m->acc || iskra_functional_step(m)!=ISKRA_F_STEP ||
         obs.count!=3 || obs.access[2].kind!=ISKRA_LOOKUP ||
         obs.access[2].address!=iskra_next(to,2)) return 2;
      count++;
    }
    if(!count) return 2;
    printf("%x %x %u\n",from,to,count);
  }
  return ferror(stdin);
}

int main(int argc,char **argv) {
  if(argc!=3 || fread(image,1,SIZE,stdin)!=SIZE) return 2;
  iskra_functional_init(&live.cpu,image,NULL);
  live.cpu.printer=true; live.cpu.observe=&obs;
  if(!strcmp(argv[1],"clear")) return clear_edges();
  if(!strcmp(argv[1],"vectors")) return vectors();
  if(!strcmp(argv[1],"experiment")) {
    if(fread(rails,1,sizeof rails,stdin)!=sizeof rails ||
       scanf("%u",&experiment)!=1 || !experiment) return 2;
  }
  scanning=!strcmp(argv[1],"scan");
  census=!strcmp(argv[1],"census");
  tracing=!strcmp(argv[1],"trace");
  reader=strtoul(argv[2],NULL,16);
  if(reader>=SIZE || (!tracing && !scanning && !census && !experiment && strcmp(argv[1],"search"))) return 2;
  char previous[DEPTH][40],keys[8192][40];
  unsigned cached=0,n,prior=0;
  while(scanf("%u %u",&total_limit,&n)==2) {
    if((experiment && prior) || !total_limit || n>8192) return 2;
    for(unsigned j=0;j<n;j++) if(scanf("%39s",keys[j])!=1) return 2;
    unsigned common=0;
    while(common<n && common<cached && !strcmp(previous[common],keys[common])) common++;
    while(common && path[common].cpu.instructions>=total_limit) common--;
    interrupt_at=0;
    const char *status="wait";
    if(!prior || tracing || path[common].cpu.instructions>=total_limit) {
      if(prior) {
        if(tracing) return 2;
        memset(&live,0,sizeof live);
        iskra_functional_init(&live.cpu,image,NULL);
        live.cpu.printer=true; live.cpu.observe=&obs;
        memset(seen,0,sizeof seen);
      }
      status=advance();
      path[0]=live;
    } else {
      live=path[common];
      memset(seen,0,sizeof seen);
      for(unsigned j=0;j<live.hits;j++) seen[hits[j].slot&255]=1;
    }
    cached=common;
    for(unsigned j=common;j<n && !strcmp(status,"wait");j++) {
      live.key=j+1;
      if(!strcmp(keys[j],"reset")) {
        if(live.cpu.pc!=0xf10) { status="missed"; break; }
        trainer_reset(&live.cpu); live.poll=0;
        acc=source=flags=branch=bank=address=0;
        memset(stack,0,sizeof stack);
      } else {
        unsigned v,display=0;
        if(!parse_contact(keys[j],true,live.cpu.instructions,&v,&display) ||
           display || (v&127)>=107) return 2;
        press(v);
      }
      status=advance();
      if(!tracing && j<DEPTH && !strcmp(status,"wait")) {
        strcpy(previous[j],keys[j]); path[j+1]=live; cached=j+1;
      }
    }
    if(!tracing) {
      printf(" %s %llu %u",status,(unsigned long long)live.cpu.instructions,common);
      for(unsigned j=0;j<live.hits;j++)
        printf(" %x:%u:%u:%x:%x:%x:%x:%x",hits[j].slot,hits[j].step,hits[j].key,hits[j].caller,hits[j].pc,hits[j].writer,hits[j].value,hits[j].initial);
      putchar('\n');
    }
    prior=1;
  }
  return ferror(stdin)||fflush(stdout);
}
