/* Two independent edge runs, checked against the interpreter at retirement. */
#include "functional.h"
#include "isa.h"
#include "stop.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static iskra_machine a,b;
static uint8_t left[ISKRA_ROM_SIZE],right[ISKRA_ROM_SIZE],valid[ISKRA_ROM_SIZE];
static unsigned trials,retired,stops,self_reads;
static unsigned random_state=1256;
static unsigned random_byte(void) {
  random_state=random_state*1664525u+1013904223u;
  return random_state>>24;
}

static void put(iskra_ram *ram,unsigned addr,unsigned byte) {
  iskra_memory_bus bus={0};
  iskra_memory_request w={.address=addr/2,.upper=addr&1,.write=true,.data={byte,255}};
  assert(iskra_memory_begin(&bus,w) && iskra_memory_answer(&bus,ram));
}

static void trial(unsigned op,unsigned peer,unsigned pc,unsigned acc,unsigned flags,
                  unsigned sp,iskra_result expected,bool trace,bool missing) {
  iskra_profile p=iskra_circuit_boot();
  p.experiment.decimal=true;
  p.experiment.probe_unlisted=expected!=ISKRA_PROGRESS;
  assert(iskra_machine_init(&a,left,sizeof left,p));
  p.experiment.probe_unlisted=false;
  assert(iskra_machine_init(&b,right,sizeof right,p));
  a.valid=b.valid=valid;
  memset(valid,1,sizeof valid);
  unsigned arg=(pc&0x3f00)|((pc+1)&255), slot=(pc&0x3f00)|((pc+2+acc)&255);
  left[arg]=right[arg]=flags&1 ? 0x21 : 0x12;
  if(slot!=arg) left[slot]=right[slot]=0xa5;
  left[pc]=op; right[pc]=peer;
  if(missing) valid[flags&1 ? slot : arg]=0;
  bool self=op==0x38 && slot==pc;
  iskra_state *s=&a.state;
  s->seq.page=pc>>8; s->seq.ap.low=pc&255;
  s->seq.usp=flags>>2&1;
  s->seq.sp=sp;
  s->seq.written=expected==ISKRA_NEED_STACK ? 0 : 65535;
  for(unsigned i=0;i<16;i++)
    s->seq.stack[i]=((i&1 ? 0x21 : 0x12)<<8) | (flags&1 ? 255 : random_byte());
  s->regs.rgcm=(iskra_byte){255-acc,255};
  s->regs.w1=1+(flags&1); s->regs.w2=1+((flags>>1)&1);
  s->p2.rso=(iskra_byte){random_byte(),255};
  iskra_functional f;
  iskra_functional_init(&f,left,valid);
  f.pc=pc; f.acc=acc; f.page=255-s->p2.rso.value;
  f.w1=flags&1; f.w2=(flags>>1)&1; f.bank=s->seq.usp<<13;
  f.sp=sp; f.written=s->seq.written;
  for(unsigned i=0;i<16;i++) f.stack[i]=iskra_next(s->seq.stack[i],1);
  iskra_observation obs;
  f.observe=&obs;
  for(unsigned i=0;i<24;i++) {
    unsigned v=random_byte();
    put(&s->ram,i,f.ram[i]=((v/10)%10)*16+v%10);
  }
  if(expected==ISKRA_NEED_ALU) put(&s->ram,0,0xfa);
  memcpy(&b.state,s,sizeof *s);
  b.state.experiment=b.profile.experiment;
  if(expected==ISKRA_PROGRESS) {
    assert(iskra_functional_step(&f)==ISKRA_F_STEP);
    assert(obs.access[0].value==op);
  } else {
    /* Check normal pre-capture stops separately from the raw decoder run. */
    right[pc]=op;
    if(expected==ISKRA_NEED_ALU) f.ram[0]=0xfa;
    iskra_result guard=!peer ? ISKRA_UNLISTED :
        expected==ISKRA_NEED_ALU ? ISKRA_ALIAS_DIGIT : expected;
    assert(iskra_machine_tick(&b)==guard && !b.state.edges);
    assert(iskra_functional_step(&f)==(!peer ? ISKRA_F_OPCODE :
        missing ? ISKRA_F_HOLE : op==0x33 ? ISKRA_F_STACK : ISKRA_F_ALIAS_DIGIT));
    assert(!f.instructions && f.pc==pc && f.acc==acc);
    right[pc]=peer;
    /* A listed decimal byte would be refused at capture again. Skip that
     * guard so both copies reach the invalid digit. */
    b.state.experiment.probe_unlisted=expected==ISKRA_NEED_ALU;
  }
  unsigned memory=1;
  ++trials;
  bool slot_read=false;
  for(unsigned edge=1;edge<=256;edge++) {
    unsigned bus=iskra_machine_observe(&a).address;
    iskra_result r=iskra_machine_tick(&a);
    unsigned ev=r==ISKRA_PROGRESS ? s->events : 0;
    if(ev&ISKRA_EV_LOOKUP) slot_read=true;
    if(expected==ISKRA_PROGRESS && (ev&ISKRA_EV_ANSWER)) {
      iskra_memory_request req=s->memory.request;
      assert(memory<obs.count);
      iskra_access e=obs.access[memory++];
      assert(e.kind==(req.write ? ISKRA_RAM_WRITE : ISKRA_RAM_READ));
      assert(e.address==req.address*2+req.upper);
      assert(e.value==(req.write ? req.data.data : s->memory.response.data));
    }
    if(trace) printf("T %u %u %u %04x %04x %06x %02x %u%u %x %u %02x %02x %02x %02x %02x %u %u\n",
       edge,s->timer.period,s->timer.phase,bus,iskra_machine_observe(&a).address,ev,
       255-s->regs.rgcm.value,s->regs.w1,s->regs.w2,s->seq.sp,s->seq.usp,
       255-s->p2.rso.value,s->sample.m2.value,s->sample.f.value,
       s->memory.request.address*2+s->memory.request.upper,
       s->memory.request.write ? s->memory.request.data.data : s->memory.response.data,
       s->memory.request.write,s->bcd.phase);
    assert(!s->io.pending && !(ev&ISKRA_EV_IO_CALL));
    if(peer) {
      iskra_result other=iskra_machine_tick(&b);
      /* The captured opcode and opt-in switch are intentionally different.
       * A dispatch that reads itself as data also changes its target AP. */
      iskra_state normalized;
      memcpy(&normalized,s,offsetof(iskra_state,ram));
      normalized.experiment.probe_unlisted=b.state.experiment.probe_unlisted;
      normalized.seq.rgm=b.state.seq.rgm;
      if(self && slot_read) {
        assert(s->seq.ap.low==op && b.state.seq.ap.low==peer);
        normalized.seq.ap.low=peer;
      }
      if(r!=other || memcmp(&normalized,&b.state,offsetof(iskra_state,ram)) ||
          memcmp(&s->ram,&b.state.ram,sizeof s->ram)) {
        fprintf(stderr,"%02x vs %02x trial %u first divergent edge %u, bus %04x "
          "PC=%04x A=%02x flags=%x SP=%x seed=1256, events %x/%x, next %04x/%04x\n",
          op,peer,trials,edge,bus,pc,acc,flags,sp,ev,b.state.events,
          iskra_machine_observe(&a).address,iskra_machine_observe(&b).address);
        exit(1);
      }
    }
    if(r!=ISKRA_PROGRESS || (ev&ISKRA_EV_RETIRE)) {
      assert(r==expected && s->seq.rgm==op);
      if(r==ISKRA_PROGRESS) {
        assert(f.pc==iskra_machine_observe(&a).address && f.acc==255-s->regs.rgcm.value);
        assert(f.sp==s->seq.sp && f.bank==(s->seq.usp<<13));
        assert(f.w1+1u==s->regs.w1 && f.w2+1u==s->regs.w2);
        assert(f.page==255-s->p2.rso.value);
        if(op==0x3d || op==0x3e) assert(memory==obs.count);
        ++retired;
        if(op==0x38) {
          assert(s->seq.ap.low==left[slot] && s->seq.page==left[arg]);
          self_reads+=self;
        }
        if(op==0x37) assert(s->p2.rso.value==255-acc && s->regs.rgcm.value==255);
        if(op==0x39) assert(s->seq.usp==!(pc&8192));
        if(op==0x33) assert(s->seq.sp==((sp+15)&15) &&
          s->seq.ap.low==((s->seq.stack[sp]+1)&255) && s->seq.page==s->seq.stack[sp]>>8);
      } else {
        if(!peer) assert(s->seq.ap.low==(pc&255) && s->regs.rgcm.value==255-acc);
        ++stops;
        if(peer || trace) printf("S %s\n",reason(r));
      }
      return;
    }
  }
  fprintf(stderr,"edge budget exceeded %02x\n",op);
  exit(1);
}

/* Two genuine calls through the ring boundary, followed by two raw
 * returns. Verify the low-byte wrap and the saved caller bank. */
static void nested(void) {
  iskra_profile p=iskra_circuit_boot();

  memset(left,0,sizeof left);
  left[0xfe]=0x01; left[0xff]=0x40;
  left[0x140]=0x02; left[0x141]=0x80;
  left[0x280]=left[0x142]=0x33;
  assert(iskra_machine_init(&a,left,sizeof left,p));
  a.state.seq.ap.low=0xfe;
  a.state.seq.sp=15;
  unsigned path[]={0x140,0x280,0x142,0};
  unsigned depth[]={0,1,0,15};
  for(unsigned i=0;i<4;i++) {
    assert(iskra_machine_run(&a,100,path[i])==ISKRA_BREAK);
    assert(a.state.seq.sp==depth[i] && !a.state.seq.usp);
  }
}

/* The last digit can be malformed after seven valid pairs. No earlier
 * destination byte may change on that failure. */
static void reject(unsigned op) {
  memset(left,0,sizeof left);
  left[0]=op;
  left[1]=0x40;
  iskra_functional f;
  iskra_functional_init(&f,left,NULL);
  assert(iskra_machine_init(&a,left,sizeof left,iskra_circuit_boot()));
  a.state.regs.rgcm=(iskra_byte){255,255};
  for(unsigned i=0;i<24;i++) put(&a.state.ram,i,f.ram[i]=i==23 ? 0xf0 : 1);
  iskra_state before=a.state;
  assert(iskra_machine_tick(&a)==(op==0x38 ? ISKRA_ALIAS_PAGE : ISKRA_ALIAS_DIGIT));
  assert(!memcmp(&before,&a.state,sizeof before));
  assert(iskra_functional_step(&f)==(op==0x38 ? ISKRA_F_ALIAS_PAGE : ISKRA_F_ALIAS_DIGIT));
  assert(!f.instructions && !f.pc && !f.acc);
  for(unsigned i=0;i<8;i++) assert(f.ram[i]==1);
}

int main(int argc,char **argv) {
  if(argc!=3) return 2;
  unsigned op=strtoul(argv[1],0,16),peer=strtoul(argv[2],0,16);
  if(op>255 || peer>255) return 2;
  for(unsigned i=0;i<512;i++) {
    unsigned pc=((i&256)?0x3200:0x1200) | (i&1 ? 255 : 0);
    trial(op,peer,pc,i&255,i>>3,i&15,peer ? ISKRA_PROGRESS : ISKRA_NEED_BUS,i==1,false);
  }
  if(op==0x38 || op==0x3d || op==0x3e) reject(op);
  if(op==0x33) nested();
  if(op==0x33) trial(op,peer,0,0,0,0,ISKRA_NEED_STACK,false,false);
  if(op==0x38) for(unsigned i=0;i<2;i++)
    trial(op,peer,255,1,i,0,ISKRA_ROM_HOLE,false,true);
  if(op==0x3d || op==0x3e) trial(op,peer,0,0,0,0,ISKRA_NEED_ALU,false,false);
  printf("C %u %u %u %u\n",trials,retired,stops,self_reads);
}
