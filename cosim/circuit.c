/* Compile twice. The edge executable has no interpreter or reference input. */
#include "screen.h"
#include "isa.h"
#include <inttypes.h>
#include "power.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#ifdef REFERENCE
#include "functional.h"
#include "trainer.h"
#else
#include "stop.h"
#endif

static uint8_t rom[32768],valid[32768];
static iskra_screen screen;
static unsigned retired,contact,delivered;
static int verbose;
static unsigned limit=50000, trace_from;
static uint64_t digest=14695981039346656037ULL;
static void mix(uint64_t word) {
  digest=(digest^word)*1099511628211ULL;
}
static void flush_hash(void) {
  if(verbose==2) printf("H %u %016" PRIx64 "\n",retired,digest);
}
static bool trace(void) {return verbose==1 && retired>=trace_from;}
static bool flags_valid,page_valid,logical;
static void boundary(unsigned pc,unsigned op,unsigned next,unsigned acc,unsigned w1,
    unsigned w2,unsigned page,unsigned bank,unsigned sp,unsigned live,unsigned top,
    unsigned address,const iskra_keyboard *k,unsigned in,unsigned out) {
  unsigned code=iskra_semantic(op);
  if(code==I_BW2) assert(!logical); /* No boot path may consume a logical carry unnoticed. */
  if((code>=I_XOR && code<=I_ADD_RAM)||code==I_POLL||code==I_IO||
     code==I_BCDADD||code==I_BCDSUB||(code>=I_SUB_B && code<I_STORE_B)) {
    logical=code>=I_XOR && code<=I_OR;
    flags_valid=true;
  }
  if(code==I_PAGE) page_valid=true;
  mix(pc|((uint64_t)op<<16)|((uint64_t)next<<24)|((uint64_t)acc<<40)|
      ((uint64_t)(flags_valid ? w1+4*w2 : 0)<<48)|((uint64_t)(page_valid?page:0)<<56));
  mix(bank|(sp<<1)|(live<<5)|((uint64_t)top<<21)|((uint64_t)address<<37)|
      ((uint64_t)in<<45)|((uint64_t)out<<53));
  mix(k->armed|k->request<<1|k->ready<<2|k->irq_enable<<3|k->code<<4);
  if(!(retired%4096)) flush_hash();
}
#ifdef REFERENCE
static iskra_functional m;
#else
static iskra_machine m;
#endif
static bool trainer,cycles;
static unsigned checkpoint,checkpoint_pc,frames,checkpoint_frames;

/* Brent checkpoints at retirement boundaries. CPU and RAM must repeat in
 * full. Device 5 is output-only, so count its traffic separately. */
static bool cycle(unsigned pc) {
#ifdef REFERENCE
  static iskra_functional saved;
  iskra_functional *state=&m;
  saved.instructions=m.instructions;
#else
  static iskra_state saved;
  iskra_state *state=&m.state;
  saved.edges=m.state.edges;
#endif
  if(checkpoint && pc==checkpoint_pc && !memcmp(&saved,state,sizeof saved)) {
    flush_hash();
    printf("C %x %u %u %u\n",pc,checkpoint,retired-checkpoint,frames-checkpoint_frames);
    printf("S %x 0 %u 0 cycle\n",pc,retired);
    return true;
  }
  if(!(retired&(retired-1))) {
    checkpoint=retired;
    checkpoint_pc=pc;
    checkpoint_frames=frames;
    memcpy(&saved,state,sizeof saved);
  }
  return false;
}
static char accesses[512];
static unsigned pos;
static void access_event(unsigned kind,unsigned addr,unsigned data,unsigned mask,unsigned known) {
  if(verbose==2) {
    mix(kind|((uint64_t)addr<<8)|((uint64_t)(data&mask)<<24)|((uint64_t)mask<<32)|((uint64_t)(known&mask)<<40));
    return;
  }
  if(!trace()) return;
  assert(pos+32<sizeof accesses);
  pos+=snprintf(accesses+pos,sizeof accesses-pos," %x:%x:%x:%x:%x",kind,addr,data&mask,mask,known&mask);
}

static void frame(unsigned pc,unsigned code) {
  ++frames;
  if(verbose==2) {
    mix(pc|(code<<16)|((uint64_t)screen.x<<24)|((uint64_t)screen.y<<32));
    mix(screen.width|screen.height<<8|((uint64_t)screen.bells<<16));
    for(unsigned i=0;i<sizeof screen.cells;i++) mix(((uint8_t*)screen.cells)[i]);
    return;
  }
  if((cycles && !verbose) || retired<trace_from) return;
  printf("D %x %x %x %x %x %x %x ",pc,code,screen.width,screen.height,screen.x,screen.y,screen.bells);
  for(unsigned i=0;i<sizeof screen.cells;i++) printf("%02x",((uint8_t*)screen.cells)[i]);
  putchar('\n');
}

static bool idle(iskra_keyboard *k,unsigned pc,bool key) {
  flush_hash();
  printf("I %x %u %u %u %u\n",pc,retired,k->armed,k->request,k->ready);
  if (!key || delivered) return true;
  if (!k->armed || k->request || k->ready) return true;
  assert(iskra_contact(k,contact+1,true));
  assert(iskra_contact(k,contact+1,false));
  delivered++;
  printf("K %x %u %u %u\n",k->code,k->armed,k->request,k->ready);
  return false;
}

#ifdef REFERENCE
static void setup(unsigned seed) {
  iskra_ram raw={0};
  fill(&raw,seed);
  iskra_functional_init(&m,rom,valid);
  for(unsigned j=0;j<4096;++j) {
    unsigned a=j/2, xy=(a&0x35f)|((a&128)>>2)|((a&32)<<2);
    unsigned byte=raw.cells[j>>11][xy].data>>((j&1)*8);
    for(unsigned k=0;k<8;++k) m.ram[j]|=((byte>>k)&1)<<(7-k);
  }
}
static void restart(void) {
  /* Entry resets control, not the keyboard, P2 page latch or RAM. */
  m.pc=0x100;
  m.address=0xff; /* Unknown on reset, use the pull-up completion until written. */
  m.sp=m.written=m.acc=m.bank=m.device=m.input=m.output=m.w1=m.w2=m.polled=0;
  m.instructions=0;
}
static void run(bool key) {
  checkpoint=delivered=retired=0;
  logical=flags_valid=false;
  iskra_observation o;
  m.observe=&o;
  uint64_t last=0;
  while(retired<limit) {
    unsigned pc=m.pc,op=rom[pc],a=m.acc;
    iskra_functional_result result=iskra_functional_step(&m);
    if(result==ISKRA_F_WAIT && m.keys.armed) {
      if(trainer && trainer_continue(&m,&last)) continue;
      if(idle(&m.keys,pc,key)) return;
      continue;
    }
    if(result!=ISKRA_F_STEP && result!=ISKRA_F_DISPLAY) {
      printf("S %x 0 %u 0 functional_%d\n",pc,retired,result);
      return;
    }
    pos=0; accesses[0]=0;
    for(unsigned i=1;i<o.count;i++) {
      iskra_access e=o.access[i];
      access_event(e.kind+(e.present ? 0 : 4),e.address,e.value,e.mask,255);
    }
    if(op==0x29 && verbose==2)
      mix(m.device|(a<<8)|(m.output<<16)|((uint64_t)m.acc<<24)|((uint64_t)m.input<<32));
    else if(op==0x29 && retired>=trace_from) printf("B %x %x %x %x %x\n",m.device,a,m.output,m.acc,m.input);
    if(result==ISKRA_F_DISPLAY) {
      iskra_screen_write(&screen,m.output);
      frame(pc,m.output);
    }
    ++retired;
    if(verbose==2) boundary(pc,op,m.pc,m.acc,1+m.w1,1+m.w2,m.page,m.bank>>13,m.sp,
       m.written,m.written>>m.sp&1 ? m.stack[m.sp] : 0,m.address&255,&m.keys,m.input,m.output);
    if(cycles && cycle(m.pc)) return;
    if(trace()) printf("R %x %x %x %x ff %x %x %x ff %x %x %x %x %x %x %x %x %x %x 0%s\n",
           pc,op,m.pc,m.acc,1+m.w1,1+m.w2,m.page,m.bank>>13,m.sp,m.written,
           (m.written>>m.sp)&1 ? m.stack[m.sp] : 0,m.address&255,m.keys.armed,
           m.keys.request,m.keys.ready,m.input,m.output,accesses);
  }
  printf("S %x 0 %u 0 budget\n",m.pc,retired);
}
#else
static unsigned delay,snapshot;
static bool absent;
static void answer(unsigned pc) {
  iskra_state *s=&m.state;
  iskra_io_port *p=&s->io;
  for(unsigned i=0;i<delay;i++) assert(iskra_machine_tick(&m)==ISKRA_IO_WAIT);
  iskra_reply reply={.status=-1};
  if(!absent) {
    if(p->device==1 && p->command==13 && s->keyboard.ready)
      reply.status=1; /* reselecting a pending interrupt preserves its code */
    else reply=iskra_keyboard_command(&s->keyboard,p->command,p->output);
    if(p->device==5) reply.status=2;
  }
  assert(iskra_machine_reply(&m,reply));
  if(verbose==2)
    mix(p->device|(p->command<<8)|(p->output<<16)|((uint64_t)p->status<<24)|((uint64_t)p->input<<32));
  else if(retired>=trace_from) printf("B %x %x %x %x %x\n",p->device,p->command,p->output,p->status,p->input);
  if(p->device==5 && p->command==9 && p->answered) {
    iskra_screen_write(&screen,p->output);
    frame(pc,p->output);
  }
}

static void run(bool key) {
  iskra_state *s=&m.state;
  unsigned pc=0,live=0,poll=0,repeat=0,previous=0;
  checkpoint=delivered=retired=0;
  logical=flags_valid=false;
  for(uint64_t edge=0;edge<512ULL*limit && retired<limit;edge++) {
    unsigned bus=iskra_machine_observe(&m).address;
    iskra_result result=iskra_machine_tick(&m);
    if(result!=ISKRA_PROGRESS) {
      printf("S %x %x %u %u %s\n",pc,bus,retired,(unsigned)edge,reason(result));
      return;
    }
    unsigned ev=s->events,op=s->seq.rgm;
    if(ev&ISKRA_EV_CAPTURE) {
      pc=bus; pos=0; accesses[0]=0;
      if(op==0x28 && s->keyboard.armed && !s->keyboard.request) {
        unsigned gap=retired-previous;
        if(poll==pc && previous && (!trainer || gap==5)) repeat++; else repeat=0;
        previous=retired; poll=pc;
        if(repeat>=(trainer ? 2u : 1u)) {
          if(idle(&s->keyboard,pc,key)) return;
          previous=repeat=0;
        }
      }
    }
    if(ev&(ISKRA_EV_OPERAND|ISKRA_EV_LOOKUP))
      access_event(ev&ISKRA_EV_OPERAND ? 1 : 2,bus,rom[bus],255,255);
    if(ev&ISKRA_EV_ANSWER) {
      iskra_memory_request r=s->memory.request;
      iskra_word data=r.write ? r.data : s->memory.response;
      access_event(r.write?4:3,r.address*2+r.upper,data.data,
                   r.field==1 ? 15 : r.field==2 ? 240 : 255,data.known);
    }
    if(ev&ISKRA_EV_TIMEOUT) {
      unsigned addr=((255-s->p2.rso.value)<<8)|(255-s->address_latch.value);
      /* ACCESS_SET was withdrawn by the timeout. The command latch survives. */
      bool store=!(s->commands_n&ISKRA_RGCM_N);
      access_event(store?8:7,addr,store ? 255-s->p2.rio.value : 0,255,255);
    }
    if(ev&ISKRA_EV_IO_CALL) {
      if(s->io.command==13) previous=repeat=0;
      if(s->io.device==1 && s->io.command==4 && s->keyboard.armed &&
         idle(&s->keyboard,pc,key)) return;
      answer(pc);
    }
    if(ev&ISKRA_EV_STACK) live|=1u<<s->seq.sp;
    if(ev&ISKRA_EV_DOWN) live&=~(1u<<((s->seq.sp+1)&15));
    if(ev&ISKRA_EV_RETIRE) {
      ++retired;

      if (snapshot==retired) {
        FILE *file=fopen(getenv("CIRCUIT_SNAPSHOT"),"wb");
        assert(file && fwrite(s,sizeof *s,1,file)==1 && fclose(file)==0);
      }
      unsigned top=s->seq.stack[s->seq.sp];
      if(verbose==2) {
        boundary(pc,op,iskra_machine_observe(&m).address,255-s->regs.rgcm.value,s->regs.w1,s->regs.w2,
           255-s->p2.rso.value,s->seq.usp,s->seq.sp,live,
           live>>s->seq.sp&1 ? (top&0x3f00)|((top+1)&255) : 0,255-s->address_latch.value,
           &s->keyboard,s->io.input,s->io.output);
        assert(s->regs.rgcm.known==255 && (!flags_valid || (s->regs.w1 && s->regs.w2)) &&
               (!page_valid || s->p2.rso.known==255));
      }
      if(cycles && cycle(iskra_machine_observe(&m).address)) return;
      if(trace()) printf("R %x %x %x %x %x %x %x %x %x %x %x %x %x %x %x %x %x %x %x %llx%s\n",
          pc,op,iskra_machine_observe(&m).address,255-s->regs.rgcm.value,s->regs.rgcm.known,
          s->regs.w1,s->regs.w2,255-s->p2.rso.value,s->p2.rso.known,s->seq.usp,s->seq.sp,live,
          live>>s->seq.sp&1 ? (top&0x3f00)|((top+1)&255) : 0,255-s->address_latch.value,
          s->keyboard.armed,s->keyboard.request,s->keyboard.ready,s->io.input,s->io.output,
          (unsigned long long)s->edges,accesses);
    }
  }
  printf("S %x 0 %u 0 budget\n",iskra_machine_observe(&m).address,retired);
}
#endif

int main(int argc,char **argv) {
  if(argc!=5 || fread(rom,1,16384,stdin)!=16384 || fread(valid,1,16384,stdin)!=16384) return 2;
  trainer=!strcmp(argv[1],"trainer");
  contact=trainer ? 0x63 : 1;
  verbose=atoi(argv[4]);
  iskra_screen_init(&screen);
  unsigned seed=atoi(argv[2]),stage=atoi(argv[3]);
  if(seed>=sizeof seeds/sizeof *seeds || stage>2) return 2;
  if(getenv("CIRCUIT_FROM")) trace_from=atoi(getenv("CIRCUIT_FROM"));
  cycles=getenv("CIRCUIT_CYCLES")!=NULL;
  if(getenv("CIRCUIT_LIMIT")) limit=atoi(getenv("CIRCUIT_LIMIT"));
  if(!limit || limit>120000000) return 2;
#ifdef REFERENCE
  setup(seed);
  if(stage==2) {run(false); puts("RESET");}
  if(stage) restart();
  run(stage==0);
#else
  if(getenv("CIRCUIT_SNAPSHOT") && getenv("CIRCUIT_AT")) snapshot=atoi(getenv("CIRCUIT_AT"));
  delay=getenv("CIRCUIT_DELAY") ? atoi(getenv("CIRCUIT_DELAY")) : 0;
  absent=getenv("CIRCUIT_ABSENT")!=NULL;
  iskra_profile profile=iskra_circuit_boot();
  assert(iskra_machine_init(&m,rom,sizeof rom,profile));
  m.valid=valid;
  fill(&m.state.ram,seed);
  if(stage==2) {run(false); puts("RESET");}
  if(stage) reset(&m);
  run(stage==0);
#endif
  return ferror(stdout);
}
