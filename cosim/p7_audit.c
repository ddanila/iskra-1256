/* One process per workload. Snapshot immediately before a ROM read.
 * A mutant may rejoin the baseline only at an identical complete state. */
#include "functional.h"
#include "isa.h"
#include "screen.h"
#include "adc.h"
#include "rally.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { SIZE=16384, MEDIA=1048576, MAX_KEYS=200000, MAX_EVENTS=2000000 };
typedef struct {
  iskra_functional cpu;
  iskra_screen screen;
  iskra_adc adc;
  iskra_tape tape;
  unsigned index,active,until,events,polls,step;
  bool stopping;
  uint8_t bytes[MEDIA];
} snapshot;
typedef struct { unsigned event,step,polls; } event;
typedef struct {
  unsigned offset,value,second,replacement,skip,changed,pc,next,acc,expected,expected_acc;
  unsigned visible,guard,timing,budget,finished,old_event,new_event;
  unsigned keys_at_drift,keys_at_stop,delta;
} trial;
static uint8_t rom[SIZE],valid[SIZE],altered[SIZE];
static snapshot live,mutant,twin,last,initial;
static unsigned keys[MAX_KEYS],delays[MAX_KEYS],nkeys,nout,roles[SIZE],first[SIZE];
static event output[MAX_EVENTS];
static bool rally,synthetic,strict,cold;
static trial *by_addr[SIZE][256];
static unsigned counts[SIZE];

static void copy(snapshot *dst,const snapshot *src) {
  memcpy(dst,src,offsetof(iskra_functional,ram)+src->cpu.ram_size);
  memcpy(&dst->cpu.acc,&src->cpu.acc,
         offsetof(snapshot,bytes)+src->tape.length-offsetof(iskra_functional,acc));
  if(src->cpu.adc) dst->cpu.adc=&dst->adc;
  if(src->cpu.tape) {
    dst->cpu.tape=&dst->tape;
    dst->tape.data=dst->bytes;
  }
}

static bool same(const snapshot *a,const snapshot *b) {
  // Ignore pointer identity. Compare all RAM, hidden latches and host state.
  return !memcmp(a->cpu.ram,b->cpu.ram,a->cpu.ram_size) &&
         !memcmp(&a->cpu.acc,&b->cpu.acc,
                 sizeof(iskra_functional)-offsetof(iskra_functional,acc)) &&
         !memcmp(&a->screen,&b->screen,sizeof a->screen) &&
         !memcmp(&a->adc,&b->adc,sizeof a->adc) &&
         !memcmp(&a->tape.capacity,&b->tape.capacity,
                 sizeof(iskra_tape)-offsetof(iskra_tape,capacity)) &&
         !memcmp(&a->index,&b->index,offsetof(snapshot,bytes)-offsetof(snapshot,index)) &&
         !memcmp(a->bytes,b->bytes,a->tape.length);
}

static void press(iskra_keyboard *k,unsigned key) {
  if(key&128) iskra_contact(k,ISKRA_SHIFT,true);
  iskra_contact(k,1+(key&127),true);
  iskra_contact(k,1+(key&127),false);
  if(key&128) iskra_contact(k,ISKRA_SHIFT,false);
}

// Display and paper occupy 000..1ff. Keyboard boundaries 200/201,
// guard stops 300+result, and scheduled-stop failures 400.
static inline int step(snapshot *s) {
  iskra_functional *m=&s->cpu;
  if(s->stopping && m->keys.armed) { press(&m->keys,0x4e); s->stopping=false; }
  bool quiet=rally && !s->stopping && !s->until && interrupt_idle(m,s->active);
  ++s->step;
  if(!quiet && m->pc<SIZE && m->image[m->pc]==I_POLL) ++s->polls;
  int r=quiet ? ISKRA_F_WAIT : iskra_functional_step(m);
  if(r==ISKRA_F_STEP && (synthetic || s->step-s->active>=100000000)) {
    ++s->events;
    return synthetic ? 0x501 : 0x500;
  }
  if(r==ISKRA_F_STEP) return -1;
  ++s->events;
  if(r==ISKRA_F_DISPLAY) {
    iskra_screen_write(&s->screen,m->output);
    s->active=m->instructions;
    if(s->until && !--s->until) s->stopping=true;
    return m->output;
  }
  if(r==ISKRA_F_PRINT) return 256+m->output;
  if(r==ISKRA_F_WAIT && m->keys.armed) {
    if(s->until || s->stopping) return 0x400;
    if(s->index==nkeys) return 0x201;
    press(&m->keys,keys[s->index]);
    s->until=delays[s->index++];
    s->active=m->instructions;
    return 0x200;
  }
  return 0x300+r;
}

static void drift(trial *v,unsigned pc,const snapshot *a,const snapshot *b) {
  if(v->changed) return;
  v->keys_at_drift=a->index;
  const iskra_functional *x=&a->cpu,*y=&b->cpu;
  v->delta=(x->pc!=y->pc) | ((x->acc!=y->acc)<<1) |
      ((x->w1!=y->w1 || x->w2!=y->w2)<<2) |
      ((x->sp!=y->sp || memcmp(x->stack,y->stack,sizeof x->stack))<<3) |
      ((x->bank!=y->bank || x->page!=y->page || x->address!=y->address)<<4) |
      ((memcmp(x->ram,y->ram,x->ram_size)!=0)<<5);
  v->changed=a->step; v->pc=pc;
  v->next=a->cpu.pc; v->acc=a->cpu.acc;
  v->expected=b->cpu.pc; v->expected_acc=b->cpu.acc;
}

static void test(trial *v) {
  if(v->finished || live.step<v->skip) return;
  copy(&mutant,cold ? &initial : &live);
  copy(&twin,&live);
  mutant.cpu.image=altered;
  altered[v->offset]=v->value;
  if(v->second) altered[v->second]=v->replacement;
  unsigned i=cold ? 0 : live.events;
  for(unsigned n=1;;n++) {
    unsigned pc=mutant.cpu.pc;
    int e=step(&mutant);
    if(!cold && n<=128) {
      int ref=step(&twin);
      // Exact comparison at the first access, then periodically. The
      // baseline may advance past intervening accesses only after rejoin.
      if(n==1 || n==4 || n==16 || n==128) {
        if(e==ref && e<0 && same(&mutant,&twin)) {
          v->skip=mutant.step;
          break;
        }
        if(e!=ref || !same(&mutant,&twin)) drift(v,pc,&mutant,&twin);
      }
    }
    if(!cold && strict && v->changed) { v->finished=mutant.step; break; }
    event want=output[i];
    if(e>=0) {
      if(((unsigned)e==want.event || (e<512 && (unsigned)e/256==want.event/256)) &&
         (mutant.step!=want.step || mutant.polls!=want.polls)) v->timing=1;
      if((unsigned)e!=want.event) {
        v->old_event=want.event; v->new_event=e;
        if(e>=0x300 && e<0x400) v->guard=e-0x300;
        else v->visible=1;
        v->finished=mutant.step;
        break;
      }
      if(e>=0x201) {
        if(e>=0x300 && e<0x400 && (mutant.cpu.pc!=last.cpu.pc || mutant.cpu.fault!=last.cpu.fault))
          v->guard=e-0x300;
        if(mutant.tape.length!=last.tape.length ||
            memcmp(mutant.bytes,last.bytes,last.tape.length)) v->visible=1;
        if(!cold && !same(&mutant,&last) && !v->changed) drift(v,pc,&mutant,&last);
        v->finished=mutant.step;
        break;
      }
      ++i;
    } else if(mutant.step>want.step+200000) {
      v->budget=1; v->finished=mutant.step;
      break;
    }
  }
  v->keys_at_stop=mutant.index;
  altered[v->offset]=rom[v->offset];
  if(v->second) altered[v->second]=rom[v->second];
}

static void access_at(unsigned addr,int role,bool baseline) {
  if(addr>=SIZE || valid[addr]!=2) return;
  if(baseline) {
    if(!roles[addr]) first[addr]=live.step;
    roles[addr]|=role;
  } else {
    for(unsigned i=0;i<counts[addr];i++) test(by_addr[addr][i]);
  }
}

static void run(bool baseline) {
  for(;;) {
    unsigned pc=live.cpu.pc;
    if(pc<SIZE && valid[pc] && !(rally && !live.stopping && !live.until &&
       interrupt_idle(&live.cpu,live.active))) {
      unsigned op=iskra_semantic(rom[pc]);
      access_at(pc,1,baseline);
      if(iskra_operand(op)||op==I_DISPATCH) access_at(iskra_next(pc,1),2,baseline);
      if(op==I_TABLE) access_at((pc&0x3f00)|live.cpu.acc,4,baseline);
      if(op==I_DISPATCH) access_at(iskra_next(pc,2+live.cpu.acc),4,baseline);
    }
    int e=step(&live);
    assert(live.step<600000000);
    if(e<0) continue;
    if(baseline) {
      assert(nout<MAX_EVENTS);
      output[nout++]=(event){e,live.step,live.polls};
    } else {
      event want=output[live.events-1];
      assert(want.event==(unsigned)e && want.step==live.step && want.polls==live.polls);
    }
    if(e>=0x201) return;
  }
}

int main(void) {
  cold=getenv("P7_COLD")!=NULL;
  unsigned kib,quiet,print,adc,tape,entry,length,trials;
  assert(scanf("%u%u%u%u%u%u%u%u%u",&kib,&quiet,&print,&adc,&tape,&entry,
               &length,&nkeys,&trials)==9);
  assert(length<=MEDIA && nkeys<MAX_KEYS && trials<=512*255);
  strict=getenv("P7_EXACT")!=NULL;
  rally=quiet; synthetic=entry==0x21f8;
  for(unsigned i=0;i<nkeys;i++) assert(scanf("%u%u",&keys[i],&delays[i])==2);
  trial *list=calloc(trials+1,sizeof *list);
  for(unsigned i=0;i<trials;i++) {
    trial *v=list+i;
    assert(scanf("%u%u%u%u",&v->offset,&v->value,&v->second,&v->replacement)==4);
    if(v->second) {
      assert(v->second<SIZE && v->replacement<256 && counts[v->second]<256);
      by_addr[v->second][counts[v->second]++]=v;
    }
    assert(v->offset<SIZE && v->value<256 && counts[v->offset]<256);
    by_addr[v->offset][counts[v->offset]++]=v;
  }
  assert(getchar()=='\n');
  assert(fread(rom,1,SIZE,stdin)==SIZE && fread(valid,1,SIZE,stdin)==SIZE);
  memcpy(altered,rom,SIZE);
  iskra_functional_init(&live.cpu,rom,valid);
  live.cpu.pc=entry;
  if(entry==0x100) live.cpu.address=0xff; /* Reset, before the first addressed instruction. */
  live.cpu.ram_size=kib*1024;
  live.cpu.printer=print;
  if(adc) {
    live.cpu.adc=&live.adc;
    if(adc==1) demo_adc(&live.adc);
    else assert(fread(live.adc.bytes,1,1024,stdin)==1024);
  }
  if(tape) {
    live.cpu.tape=&live.tape;
    live.tape=(iskra_tape){.data=live.bytes,.capacity=MEDIA,.length=length};
    assert(fread(live.bytes,1,length,stdin)==length);
  }
  iskra_screen_init(&live.screen);
  copy(&initial,&live);
  run(true);
  printf("B %u %u %u %u %u %u\n",live.step,live.cpu.pc,output[nout-1].event,nout,(unsigned)live.tape.length,live.cpu.fault);
  for(unsigned i=0;i<SIZE;i++) if(roles[i]) printf("R %u %u %u\n",i,roles[i],first[i]);
  if(!trials) {
    puts("E");
    for(unsigned i=0;i<nout;i++) {
      putchar(output[i].event&255); putchar(output[i].event>>8);
    }
    fwrite(live.bytes,1,live.tape.length,stdout);
  } else {
    copy(&last,&live);
    if(cold) {
      for(unsigned i=0;i<trials;i++) test(list+i);
    } else {
      copy(&live,&initial);
      run(false);
      assert(same(&live,&last));
    }
    for(unsigned i=0;i<trials;i++) {
      trial v=list[i];
      assert(roles[v.offset] || roles[v.second]);
      printf("T %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u\n",
       v.offset,v.value,v.visible,v.guard,v.timing,v.budget,v.changed,v.pc,v.next,v.acc,
       v.expected,v.expected_acc,v.finished,v.old_event,v.new_event,v.keys_at_drift,v.keys_at_stop,v.delta);
    }
  }
  free(list);
  return ferror(stdout);
}
