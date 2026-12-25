/* Dynamic synthetic instruction stream. Only install a new ROM window
 * at a retirement boundary. Never touch a firmware image. */
#include "power.h"
#include "stop.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static iskra_machine a,b;
static iskra_state baseline;
static uint8_t left[ISKRA_ROM_SIZE],right[ISKRA_ROM_SIZE];
static bool invalid;
static unsigned op,peer,neighbor,side,edges,waits,transactions,completed;
static unsigned pc(iskra_machine *m) { return iskra_machine_observe(m).address; }

static bool same(const iskra_state *x,const iskra_state *y) {
  iskra_state tmp;
  memcpy(&tmp,x,offsetof(iskra_state,ram));
  tmp.experiment=y->experiment;
  tmp.seq.rgm=y->seq.rgm;
  return !memcmp(&tmp,y,offsetof(iskra_state,ram)) &&
         !memcmp(&x->ram,&y->ram,sizeof x->ram) &&
         !memcmp(&x->expansion,&y->expansion,sizeof x->expansion);
}

static void check(bool ok,unsigned step,unsigned edge) {
  if(!ok) {
    fprintf(stderr,"first difference %02x/%02x neighbor=%02x order=%u step=%u edge=%u PC=%04x/%04x events=%x/%x\n",
            op,peer,neighbor,side,step,edge,pc(&a),pc(&b),a.state.events,b.state.events);
    exit(1);
  }
}

static void stall(iskra_result result,unsigned step,unsigned edge) {
  iskra_state before=iskra_machine_save(&a);
  for(unsigned i=0;i<2;i++) {
    check(iskra_machine_tick(&a)==result && iskra_machine_tick(&b)==result &&
          same(&before,&a.state) && same(&a.state,&b.state),step,edge);
    waits++;
  }
}

static void instruction(unsigned code,unsigned other,unsigned step) {
  unsigned start=pc(&a),arg=(start&0x3f00)|((start+1)&255);
  iskra_state *s=&a.state,*t=&b.state;
  unsigned slot=(start&0x3f00)|((start+2+255-s->regs.rgcm.value)&255);
  left[slot]=right[slot]=0x42;
  left[arg]=right[arg]=0x21;
  left[start]=code; right[start]=other;
  bool empty=code!=other && !peer;
  iskra_state before=iskra_machine_save(&a);
  if(s->request) {
    s->ready=t->ready=false;
    stall(ISKRA_ROM_WAIT,step,0);
    s->ready=t->ready=true;
  }
  unsigned count=0;
  char phases[257];
  unsigned offset=(255-s->regs.rgcm.value)&7;
  for(unsigned i=1;i<=256;i++) {
    iskra_result r=iskra_machine_tick(&a),q=iskra_machine_tick(&b);
    edges++;
    check(r==q && same(s,t),step,i);
    if(invalid && step==1 && r==ISKRA_NEED_ALU) {
      assert(s->bcd.a==0x0f && s->bcd.phase==3);
      return;
    }
    if(r!=ISKRA_PROGRESS) {
      fprintf(stderr,"BCD a=%x b=%x src=%x dst=%x ACC=%x\n",s->bcd.a,s->bcd.b,s->bcd.src,s->bcd.dst,255-s->regs.rgcm.value);
      fprintf(stderr,"%s code %02x\n",reason(r),code);
      check(false,step,i);
    }
    if(step==1 && !invalid) {
      phases[i-1]="0123456789abcdef"[4*s->timer.period+s->timer.phase];
      if(side==2) printf("T %u %u %u %04X %02X %u%u %u %u %u %x\n",
          i,s->timer.period,s->timer.phase,pc(&a),255-s->regs.rgcm.value,
          s->regs.w1,s->regs.w2,s->request,s->seq.sp,s->seq.usp,s->events);
      if(s->events&ISKRA_EV_RETIRE) printf("V %u %.*s\n",offset,(int)i,phases);
    }
    if(s->events&ISKRA_EV_CALL) {
      transactions++;
      s->memory_ready=t->memory_ready=false;
      stall(ISKRA_MEMORY_WAIT,step,i);
      s->memory_ready=t->memory_ready=true;
    }
    if(s->io.pending) {
      stall(ISKRA_IO_WAIT,step,i);
      iskra_reply reply={.status=-1};
      check(iskra_machine_reply(&a,reply) && iskra_machine_reply(&b,reply) && same(s,t),step,i);
    }
    if(empty) {
      count+=!!(s->events&ISKRA_EV_COUNT);
      check(!(s->events&~(ISKRA_EV_CAPTURE|ISKRA_EV_COUNT|ISKRA_EV_RETIRE)),step,i);
    }
    if(s->events&ISKRA_EV_RETIRE) {
      check(!invalid || step!=1,step,i);
      check(s->seq.rgm==code && t->seq.rgm==other,step,i);
      if(empty) {
        check(count==1 && pc(&a)==arg && s->seq.usp==before.seq.usp &&
          s->regs.w0==ISKRA_LOW && s->request && s->tgr_n==ISKRA_HIGH && s->rso_enable==ISKRA_LOW &&
          s->seq.sp==before.seq.sp && !memcmp(s->seq.stack,before.seq.stack,sizeof s->seq.stack) &&
          s->regs.w1==before.regs.w1 && s->regs.w2==before.regs.w2 &&
          !memcmp(&s->regs.rgcm,&before.regs.rgcm,sizeof s->regs.rgcm) &&
          !memcmp(&s->p2,&before.p2,sizeof s->p2) &&
          !memcmp(&s->ram,&before.ram,sizeof s->ram),step,i);
      }
      return;
    }
  }
  check(false,step,257);
}

static void run(void) {
  iskra_profile p=iskra_circuit_boot();
  p.experiment.decimal=true;
  p.experiment.probe_unlisted=true;
  p.experiment.probe_common=!peer;
  assert(iskra_machine_init(&a,left,sizeof left,p));
  /* A listed decimal byte is refused at capture when a digit is invalid.
   * Skip that guard so both copies reach the digit itself. */
  p.experiment.probe_unlisted=!peer || invalid;
  assert(iskra_machine_init(&b,right,sizeof right,p));
  iskra_state *s=&a.state;
  (void)seeds;
  fill(&s->ram,1);
  /* Keep indirect nibble stores outside the packed decimal operands. */
  for(unsigned j=4;j<12;j++) {
    iskra_memory_bus bus={0};
    iskra_memory_request w={.address=j,.wide=true,.write=true,.data={0x4040,65535}};
    assert(iskra_memory_begin(&bus,w) && iskra_memory_answer(&bus,&s->ram));
  }
  s->ao_n=s->address_latch=(iskra_byte){255,255}; s->tgr_n=ISKRA_HIGH; s->rso_enable=ISKRA_LOW;
  s->keyboard.irq_enable=true;
  s->keyboard.request=neighbor&1;
  s->seq.page=neighbor&1 ? 0x31 : 0x11;
  s->seq.ap.low=side ? 255 : 254;
  s->seq.usp=neighbor>>1&1;
  s->seq.sp=neighbor&15;
  s->seq.written=65535;
  for(unsigned i=0;i<16;i++) s->seq.stack[i]=0x12f0+i;
  s->regs.rgcm=(iskra_byte){255-(invalid ? 0x10 : neighbor>=0x58 && neighbor<=0x5f ? 0x45 : neighbor&7),255};
  if(side==2) s->regs.w0=ISKRA_HIGH;
  s->regs.w1=1+(neighbor&1); s->regs.w2=1+((neighbor>>1)&1);
  s->p2.rso=(iskra_byte){255,255};
  memcpy(&b.state,s,sizeof *s);
  b.state.experiment=b.profile.experiment;
  memset(left,0,sizeof left); memset(right,0,sizeof right);
  unsigned control=peer ? peer : op^((op<0x30)?1:8);
  if(side==0) instruction(neighbor,neighbor,0);
  instruction(op,control,1);
  if(invalid) return;
  if(side==2 && !peer) memcpy(&baseline,s,sizeof baseline);
  if(side==1) instruction(neighbor,neighbor,2);
  if(side==2) instruction(op,control,2);
  instruction(0x20,0x20,3);
  completed++;
}

/* Independent settled SR recurrence. Represent unknown by -1, including
 * simultaneous set and clear. Each phase has four free half cycles. */
static int latch(int prev,bool set,bool reset) {
  if(set && reset) return -1;
  return set ? 1 : reset ? 0 : prev;
}

static unsigned duration(unsigned offset) {
  int q=-1,period=0;
  unsigned elapsed=0;
  do {
    for(unsigned phase=0;phase<3;phase++) {
      bool end=period==3 && phase==1 && ++offset==8;
      q=latch(q,period==2 && phase==2,(!period && !phase) || end);
      assert(q>=0);
      elapsed+=4;
    }
    period=period==3 ? q : period+1;
    assert(elapsed<=300);
  } while(period);
  return elapsed;
}

/* Start from the common-clock result at 31FF. Perturb one consequence
 * at a time, then execute a real consumer in each copy. No alternate
 * decoder is installed. */
static void distinguish(void) {
  const char *names[]={"extra count","ACC clear","W1 flip","W2 flip","I/O pulse","RAM write","IRQ drop"};
  const unsigned consumer[]={0x20,0x23,0x2d,0x2e,0,0x24,0};
  for(unsigned k=0;k<7;k++) {
    // Reuse the identical, just-retired initial probe state.
    iskra_state *x=&a.state,*y=&b.state;
    memcpy(x,&baseline,sizeof *x);
    memcpy(y,&baseline,sizeof *y);
    y->seq.rgm=op^((op<0x30)?1:8);
    unsigned start=pc(&a);
    unsigned arg=(start&0x3f00)|((start+1)&255);
    left[start]=right[start]=consumer[k];
    left[arg]=right[arg]=0x21;
    switch(k) {
      case 0:
        ++y->seq.ap.low;
        left[arg]=right[arg]=left[arg+1]=right[arg+1]=consumer[k];
        break;
      case 1: y->regs.rgcm.value=255; break;
      case 2: y->regs.w1=ISKRA_LOW; break;
      case 3: y->regs.w2=ISKRA_LOW; break;
      case 4: y->events|=ISKRA_EV_IO_CALL; break;
      case 5: {
        iskra_memory_bus bus={0};
        iskra_memory_request w={.address=0x10,.upper=true,.write=true,.data={1,255}};
        assert(iskra_memory_begin(&bus,w) && iskra_memory_answer(&bus,&y->ram));
        break;
      }
      case 6: y->keyboard.request=false; break;
    }
    assert(!same(x,y));
    if(consumer[k]) {
      for(unsigned i=0;i<64;i++) {
        assert(iskra_machine_tick(&a)==ISKRA_PROGRESS && iskra_machine_tick(&b)==ISKRA_PROGRESS);
        if((x->events & ISKRA_EV_RETIRE) && (y->events & ISKRA_EV_RETIRE)) break;
      }
      assert((x->events&y->events&ISKRA_EV_RETIRE) &&
             (pc(&a)!=pc(&b) || x->regs.rgcm.value!=y->regs.rgcm.value));
      printf("H %s → %02X · PC %04X/%04X · ACC %02X/%02X\n",names[k],consumer[k],
             pc(&a),pc(&b),255-x->regs.rgcm.value,255-y->regs.rgcm.value);
    } else printf("H %s → detected at boundary\n",names[k]);
  }
}

int main(int argc,char **argv) {
  if(argc!=4) return 2;
  op=strtoul(argv[1],0,16); peer=strtoul(argv[2],0,16);
  if(op>255 || peer>255 || strlen(argv[3])!=256) return 2;
  for(side=0;side<2;side++) for(neighbor=0;neighbor<256;neighbor++)
    if(argv[3][neighbor]=='1') run();
  side=2; neighbor=7; run();
  // Negative controls for transient and persistent differences.
  iskra_state *x=&a.state,*y=&b.state;
#define MUTATE(field) do { x->field ^= 1; assert(!same(x,y)); x->field ^= 1; } while(0)
  MUTATE(events); MUTATE(commands_n); MUTATE(regs.w1); MUTATE(seq.ap.low);
  MUTATE(regs.rgcm.known); MUTATE(memory.request.write); MUTATE(request);
  if(!peer) distinguish();
  printf("%u %u %u %u",completed,edges,waits,transactions);
  if(op==0x3d || op==0x3e) {
    side=0; neighbor=0x58; invalid=true; run();
    for(unsigned i=0;i<8;i++) printf(" %u",duration(i));
  }
  puts("");
}
