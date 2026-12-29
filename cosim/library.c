/* Compile separately. Neither run receives any state from its counterpart. */
#include "adc.h"
#include "analog_fixture.h"
#include "daro.h"
#include "isa.h"
#include "unharvard.h"
#include "cassette.h"
#include "screen.h"
#include "contact_schedule.h"
#include <assert.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#ifdef REFERENCE
#include "trainer.h"
#include "rally.h"
#else
#include "power.h"
#include "stop.h"
#define ISKRA_P12_CIRCUIT
#endif
#include "p12_trial.h"
#include "physical.h"

static uint8_t rom[32768],valid[32768],initial[256];
static iskra_screen screen;
static uint8_t medium[1024*1024];
static iskra_tape tape={.capacity=sizeof medium};
static iskra_adc adc;
static iskra_analog converters;
static bool trainer,rally,analog,stopping;
#include "analog_source.h"
static bool collect, sites[16384];
static bool printer=true;
/* Emit only committed accesses, after any keyboard wait has resolved. */
static unsigned retired;
static bool rom_trace;
static unsigned rom_focus=65536, rom_start;
static void rom_read(char role, unsigned address) {
  if(retired+1<rom_start) return;
  if(rom_focus!=65536 && address!=rom_focus) return;
  printf("M %u %c %04x %02x\n", retired+1, role, address, rom[address]);
}
static iskra_daro settings, *daro;
static bool pulse,low,high,paged;
/* Find instructions that touch one cell without logging every intervening
 * retirement. The normal detailed window remains independent of this filter. */
static unsigned focus_address = 65536;
static bool focused, watch_pc[16384];
static unsigned entry;
static unsigned active,until_stop,limit,detail;
static uint64_t digest=14695981039346656037ULL;
static void mix(uint64_t value) {
  /* Fold high register bits down before combining successive records. */
  value=(value^(value>>30))*UINT64_C(0xbf58476d1ce4e5b9);
  value=(value^(value>>27))*UINT64_C(0x94d049bb133111eb);
  digest=(digest^value^(value>>31))*1099511628211ULL;
}
#ifdef W2_RESEARCH
#include "w2.h"
#endif
static void memory_event(bool write,unsigned address,unsigned value,unsigned mask) {
#ifdef W2_RESEARCH
  if(address<256) cells[address]=(cells[address]&~mask)|(value&mask);
#endif
  mix(address | (uint64_t)(value&mask)<<16 | (uint64_t)mask<<24 | (uint64_t)write<<32);
  if(address==focus_address) focused=true;
  if((detail && retired+1>=detail) || address==focus_address)
    printf("%c %u %04x %02x %02x\n",write?'w':'r',retired+1,address,value&mask,mask);
}
static void emit(unsigned value,bool paper) {
  if(!paper) {
    iskra_screen_write(&screen,value);
    active=retired+1;
    if(until_stop && !--until_stop) stopping=true;
  }
  printf("%c %u %02x\n",paper?'P':'D',retired,value);
}
static void press(iskra_keyboard *k,unsigned key) {
  if(key&128) assert(iskra_contact(k,ISKRA_SHIFT,true));
  assert(iskra_contact(k,1+(key&127),true));
  assert(iskra_contact(k,1+(key&127),false));
  if(key&128) assert(iskra_contact(k,ISKRA_SHIFT,false));
  assert(k->ready);
}
/* A live replay starts at the same idle boundary as the scripted
 * loader. Supply only contact retirements and codes, never CPU state. */
static bool continuous;
static unsigned due, tap;
static void next_tap(void) {
  int fields = scanf("%u%x", &due, &tap);
  if (fields == EOF) due = 0;
  else if (fields != 2 || due <= retired || tap > 255 || (tap & 127) >= ISKRA_RESET-1) exit(2);
}
static void live_input(iskra_keyboard *k) {
  if (continuous && retired == due) {
    assert(k->armed);
    press(k, tap);
    next_tap();
  }
}

static bool wait_key(iskra_keyboard *k,unsigned pc) {
  if(continuous) return false;
  if(!k->armed || until_stop || stopping || interrupt_at) {
    printf("S %u %04x unexpected_wait\n",retired,pc);
    return true;
  }
  uint64_t frame=0;
  for(unsigned i=0;i<sizeof screen.cells;i++)
    frame=frame*257+((uint8_t*)screen.cells)[i];
  printf("W %u %04x %016" PRIx64 " %016" PRIx64 " %u %u %u %u %u\n",
         retired,pc,digest,frame,screen.x,screen.y,screen.width,screen.height,screen.bells);
  if(loader_trace) printf("J %" PRIu64 " %" PRIu64 "\n",loader_ticks,unit.time);
  char token[40];
  if(scanf("%39s",token)==EOF) return true;
  if(!trainer && !strcmp(token,"continuous")) {
    continuous=true;
    next_tap();
    return false;
  }
  if(trainer && pc==0x0f10 && !strcmp(token,"reset")) {
    pulse=true;
    active=retired;
    return false;
  }
  unsigned key;
  if(!parse_contact(token,trainer,retired,&key,&until_stop)) exit(2);
  press(k,key);
  active=retired;
  return false;
}
static void record(unsigned pc,unsigned next,unsigned acc,unsigned sp,unsigned bank,
                   unsigned in,unsigned out,const iskra_keyboard *k,
                   unsigned w1,unsigned w2,unsigned page,unsigned live,unsigned top,unsigned addr,unsigned device) {
  if(collect && !sites[pc]) {
    sites[pc]=true;
    printf("C %u\n",pc);
  }
  if(tape.physical) physical_retire(rom[pc]);
#ifndef REFERENCE
  if(converters.installed) {
    static unsigned before;
    iskra_analog_advance(&converters,iskra_duration(iskra_semantic(rom[pc]),before,w1==2));
    before=acc;
  }
#endif
  unsigned op=iskra_semantic(rom[pc]);
  if(loader_trace || wave.levels) loader_retire(pc,op,acc,w1,device,out,in);
  if(op>=0x20 && op<=0x22) low=high=true;
  if(op==0x23 || op==0x24 || op==0x28 || op==0x29 || op==0x35 ||
     op==0x36 || (op>=0x40 && op<0xc0)) low=high=true;
  if(op==0x3f) paged=true;
  /* Power and S108 clear flag knowledge. Only power clears P2. */
  if(!low) w1=0;
  if(!high) w2=0;
  if(!paged) page=0;
  mix(live|((uint64_t)top<<16)|((uint64_t)addr<<32)|((uint64_t)device<<40)|
      ((uint64_t)k->irq_enable<<48)|((uint64_t)k->code<<49));
  if(detail && retired+1>=detail)
    printf("A %u live=%04x top=%04x addr=%02x device=%02x irq=%u code=%02x\n",
           retired+1,live,top,addr,device,k->irq_enable,k->code);
  ++retired;
  mix(pc|((uint64_t)next<<16)|((uint64_t)acc<<32)|((uint64_t)sp<<40)|
      ((uint64_t)bank<<44)|((uint64_t)in<<48)|((uint64_t)out<<56));
  mix(k->armed|k->ready<<1|k->request<<2|w1<<3|w2<<5|page<<8);
  if((detail && retired>=detail) || focused || watch_pc[pc]) {
    printf("R %u %04x %02x -> %04x A=%02x SP=%x B=%x IN=%02x OUT=%02x K=%d%d%d W=%u%u PAGE=%02x\n",
           retired,pc,rom[pc],next,acc,sp,bank,in,out,k->armed,k->ready,k->request,w1,w2,page);
    focused=false;
  }
  if(!(retired%4096)) printf("H %u %016" PRIx64 "\n",retired,digest);
}

#ifdef REFERENCE
static iskra_functional m;
static void run(unsigned kib) {
  iskra_functional_init(&m,rom,valid);
  m.ram_size=kib*1024;
  memcpy(m.ram,initial,sizeof initial);
  iskra_unharvard card={0};
  if(getenv("ISKRA_CARD")) m.card=&card;
  const bool shadow=getenv("ISKRA_ADAPTER_SHADOW")!=NULL;
  iskra_observation obs;
  m.observe=&obs;
  m.printer=printer;
  m.daro=daro;
  if(tape.data) m.tape=&tape;
  m.pc=entry;
  if(entry==0x100 || shadow || m.card) m.address=0xff; /* Same unknown latch completion as circuit.c. */
  if(analog) m.adc=&adc;
  if(converters.installed) m.analog=&converters;
  uint64_t last=0;
  while(retired<limit) {
    unsigned pc=m.pc;
    if(m.card && pc>=ISKRA_CARD_BASE) rom[pc]=card.bytes[pc-8192];
    if(shadow && pc>=8192 && pc<8448) memcpy(rom+8192,m.ram+512,256);
#ifdef W2_RESEARCH
    if(rule==5 && writer!=0xffff && rom[pc]==I_BW2) {
      printf("L %04x %04x unknown\n",writer,pc);
      exit(3);
    }
#endif
    m.continuous=continuous;
    live_input(&m.keys);
    check_interrupt(retired,&stopping);
    if(stopping && m.keys.armed) {press(&m.keys,0x4e); stopping=false;}
    bool quiet=rally && !stopping && !until_stop && interrupt_idle(&m,active);
    iskra_functional_result result=quiet ? ISKRA_F_WAIT : iskra_functional_step(&m);
    if(result==ISKRA_F_WAIT && m.keys.armed) {
      if(trainer && trainer_continue(&m,&last)) continue;
      if(wait_key(&m.keys,pc)) return;
      if(pulse) {
        trainer_reset(&m);
        last=0;
        pulse=low=high=false;
      }
      continue;
    }
    if (rom_trace && (result==ISKRA_F_STEP || result==ISKRA_F_DISPLAY || result==ISKRA_F_PRINT))
      for (unsigned j=0; j<obs.count; ++j)
        if (obs.access[j].kind <= ISKRA_LOOKUP && obs.access[j].present)
          rom_read("OAL"[obs.access[j].kind], obs.access[j].address);
    for(unsigned i=1;i<obs.count;i++) {
      iskra_access e=obs.access[i];
      if(e.present && (e.kind==ISKRA_RAM_WRITE || e.kind==ISKRA_RAM_READ))
        memory_event(e.kind==ISKRA_RAM_WRITE,e.address,e.value,e.mask);
    }
    if(result==ISKRA_F_DISPLAY || result==ISKRA_F_PRINT) emit(m.output,result==ISKRA_F_PRINT);
    else if(result!=ISKRA_F_STEP) {
      const char *why=result==ISKRA_F_HOLE ? "ROM_hole" :
                      result==ISKRA_F_ALIAS_PAGE ? "invalid_dispatch_page" :
                      result==ISKRA_F_ALIAS_DIGIT ? "invalid_bcd_digit" :
                      result==ISKRA_F_OPCODE ? "unlisted" :
                      result==ISKRA_F_STACK ? "P6_D18_D21_unwritten" : "unexpected";
      printf("S %u %04x %02x %s\n",retired,pc,pc<16384 ? rom[pc] : 0,why);
      return;
    }
#ifdef W2_RESEARCH
    m.w2=watch(pc,m.pc,m.acc,1+m.w1,1+m.w2)==2;
#endif
    record(pc,m.pc,m.acc,m.sp,m.bank>>13,m.input,m.output,&m.keys,1+m.w1,1+m.w2,m.page,
           m.written,m.written>>m.sp&1 ? m.stack[m.sp] : 0,m.address&255,m.device);
  }
}
#else
static iskra_machine m;
static p12_lines port;
static void reply(void) {
  iskra_state *s=&m.state;
  iskra_io_port p=s->io;
  unsigned cmd=p.command;
  iskra_reply r={.status=-1};
  if(p.device==1 && cmd==13 && s->keyboard.ready) r.status=1;
  else r=iskra_keyboard_command(&s->keyboard,cmd,p.output);
  if(p.device==5) {
    r.status=2;
    if(cmd==9) emit(p.output,false);
  } else if(daro && p.device==12) {
    if(daro_cycle(daro,cmd,&r)) emit(p.output,true);
  } else if(printer && p.device==12) {
    bool print=cmd>=8 && cmd<=10;
    r.status=(!cmd || cmd==4 || print) ? 2 : 0;
    if(print) emit(p.output,true);
  } else if(tape.p12 && (p.device&127)==8) {
    r=p12_reply(&port,&tape,cmd,p.output);
  } else if(tape.data && (p.device&127)==8) {
    r.data=0;
    r.valid_mask=255;
    r.status=iskra_tape_command(&tape,cmd,p.output,&r.data);
  } else if(iskra_connected(&converters,p.device)) {
    r=iskra_analog_io(&converters,p.device,cmd,p.output);
  } else if(analog && p.device==32) {
    r.status=0; r.valid_mask=255;
    if(!cmd) r.status=2;
    if(cmd==11) {
      adc.active=p.output==32 || p.output==33;
      adc.channel=p.output&1;
      adc.offset=0;
      if(adc.active) r.status=2;
    }
    if((cmd==12 || cmd==14) && adc.active && adc.offset<512) {
      r.data=adc.bytes[adc.channel][adc.offset++];
      r.status=2;
    }
  }
  assert(iskra_machine_reply(&m,r));
}
static void run(unsigned kib) {
  iskra_unharvard card={0};
  const bool attached=getenv("ISKRA_CARD")!=NULL;
  iskra_profile profile=iskra_circuit_boot();
  profile.experiment.decimal=true;
  profile.experiment.expansion=kib>=8;
  assert(kib==4 || kib==8);
  assert(iskra_machine_init(&m,rom,sizeof rom,profile));
  m.valid=valid;
  if(entry==256) reset(&m);
  else if(entry) {
    m.state.seq.page=entry>>8;
    m.state.seq.ap.low=entry&255;
  }
  iskra_state *s=&m.state;
  iskra_keyboard *k=&s->keyboard;
  (void)seeds; /* This replay uses only the zero-filled power state. */
  fill(&s->ram,1); fill(&s->expansion,1);
  for(unsigned i=0;i<sizeof initial;i++) if(initial[i]) {
    iskra_memory_bus bus={0};
    iskra_memory_request w={.address=i/2,.upper=i&1,.write=true,.data={initial[i],255}};
    assert(iskra_memory_begin(&bus,w) && iskra_memory_answer(&bus,&s->ram));
  }
  unsigned pc=entry,last=0,live=0;
  int operand=-1, lookup=-1;
  bool polled=false;
  uint64_t ticks=0;
  while(retired<limit) {
    if(++ticks>512ULL*(retired+1)) {
      printf("S %u %04x tick_budget\n",retired,pc);
      return;
    }
    unsigned bus = rom_trace ? iskra_machine_observe(&m).address : 0;
    iskra_result result=iskra_machine_tick(&m);
    if(result!=ISKRA_PROGRESS) {
      printf("S %u %04x %02x %s\n",retired,pc,rom[pc],reason(result));
      return;
    }
    unsigned ev=s->events;
    if (rom_trace) {
      if (ev & ISKRA_EV_CAPTURE) operand=lookup=-1;
      if (ev & ISKRA_EV_OPERAND) { assert(operand == -1); operand=(int)bus; }
      if (ev & ISKRA_EV_LOOKUP) { assert(lookup == -1); lookup=(int)bus; }
    }
    if(ev&ISKRA_EV_CAPTURE) {
      pc=iskra_machine_observe(&m).address;
      /* Supply the connector response before the TABLE lookup phase.
       * The RTL test independently derives both calls from the pins. */
      if(attached) {
        assert(iskra_unharvard_call(&card,pc));
        if(pc==0x700) {
          unsigned address=0x700+(255-s->regs.rgcm.value);
          valid[address]=iskra_unharvard_call(&card,address);
          rom[address]=card.response;
          unsigned prev=(card.cursor-1)&(ISKRA_CARD_SIZE-1);
          rom[8192+prev]=card.bytes[prev];
          valid[8192+prev]=card.valid[prev];
        }
      }
      live_input(k);
      check_interrupt(retired,&stopping);
      if(stopping && k->armed) {press(k,0x4e); stopping=false;}
      if(rally && !stopping && !until_stop && k->armed && k->irq_enable && retired-active>=150000)
        if(wait_key(k,pc)) return;
      if(s->seq.rgm==0x28) {
        if(polled && !k->request) {
          bool idle=true;
          if(trainer && pc==0xf10) {
            idle=last && retired-last==5;
            last=retired;
          }
          if(idle && wait_key(k,pc)) return;
          if(pulse) {
            /* The captured POLL never retires. Drive the switch after
             * the same completed idle loop as on the native runner. */
            assert(iskra_machine_contact(&m,ISKRA_RESET,true));
            assert(iskra_machine_tick(&m)==ISKRA_HELD_RESET);
            assert(iskra_machine_contact(&m,ISKRA_RESET,false));
            last=live=0;
            pulse=polled=low=high=false;
            continue;
          }
        }
        polled=!k->request;
      }
    }
#ifdef W2_RESEARCH
    if(rom[pc]>=I_XOR && rom[pc]<=I_OR) {
      if(s->sampled) {
        sampled=s->sample.c8_n;
        sample_tick=ticks;
      }
      if(ev&ISKRA_EV_WRITE) {
        latched=s->regs.w2;
        latch_tick=ticks;
      }
    }
#endif
    if(ev&ISKRA_EV_ANSWER) {
      iskra_memory_request r=s->memory.request;
      iskra_word data=r.write ? r.data : s->memory.response;
      unsigned mask=r.field==1 ? 15 : r.field==2 ? 240 : 255;
      if((data.known&mask)!=mask) {printf("S %u %04x unknown_ram\n",retired,pc); return;}
      memory_event(r.write,4096*s->second_bank+r.address*2+r.upper,data.data,mask);
    }
    if(ev&ISKRA_EV_IO_CALL) {
      if(s->io.command==13) polled=false;
      if(s->io.device==1 && s->io.command==4 && k->armed && wait_key(k,pc)) return;
      reply();
    }
    if(ev&ISKRA_EV_STACK) live|=1u<<s->seq.sp;
    if(ev&ISKRA_EV_DOWN) live&=~(1u<<((s->seq.sp+1)&15));
    if(ev&ISKRA_EV_RETIRE) {
      if (rom_trace) {
        rom_read('O',pc);
        if (operand>=0) rom_read('A',operand);
        if (lookup>=0) rom_read('L',lookup);
      }
      if(s->regs.rgcm.known!=255) {printf("S %u %04x unknown_acc\n",retired,pc); return;}
#ifdef W2_RESEARCH
      s->regs.w2=(iskra_level)watch(pc,iskra_machine_observe(&m).address,
          255-s->regs.rgcm.value,s->regs.w1,s->regs.w2);
#endif
      unsigned top=s->seq.stack[s->seq.sp];
      record(pc,iskra_machine_observe(&m).address,255-s->regs.rgcm.value,s->seq.sp,
             s->seq.usp,s->io.input,s->io.output,k,s->regs.w1,s->regs.w2,255-s->p2.rso.value,
             live, live>>s->seq.sp&1 ? (top&0x3f00)|((top+1)&255) : 0,
             255-s->ao_n.value,s->io.device);
      /* A guard can stop the next fetch before EV_CAPTURE. */
      pc=iskra_machine_observe(&m).address;
    }
  }
}
#endif

int main(int argc,char **argv) {
  iskra_p12 p12={0};
  tape.p12=p12_settings(&p12);
  if(tape.p12 && (argc!=10 || !atoi(argv[1]))) return 2;
  if((argc!=7 && argc!=9 && argc!=10) || fread(rom,1,16384,stdin)!=16384 || fread(valid,1,16384,stdin)!=16384) return 2;
  if(getenv("ISKRA_FAST_INITIAL") && fread(initial,1,sizeof initial,stdin)!=sizeof initial) return 2;
  if(argc>=9) {
    printer=atoi(argv[7]);
    entry=atoi(argv[8]);
    if(entry!=0 && entry!=256 && entry!=0x21f8) return 2;
  }
  if(argc==10) {
    tape.length=strtoul(argv[9],NULL,10);
    if(tape.length>sizeof medium || (!tape.p12 && tape.length%256) ||
       fread(medium,1,tape.length,stdin)!=tape.length) return 2;
    tape.data=medium;
  }
#ifdef W2_RESEARCH
  if(getenv("W2_RULE")) rule=atoi(getenv("W2_RULE"));
  if(rule < -1 || rule>5) return 2;
  verbose_power=getenv("W2_POWER")!=NULL;
#endif
  daro=daro_settings(&settings,printer);
  rom_trace=getenv("ISKRA_ROM_TRACE")!=NULL;
  if(rom_trace && getenv("ISKRA_ROM_START")) {
    const char *value=getenv("ISKRA_ROM_START");
    char *end;
    unsigned long start=strtoul(value,&end,10);
    if(end==value || *end || !start || start>UINT32_MAX) return 2;
    rom_start=(unsigned)start;
  }
  if(rom_trace && getenv("ISKRA_ROM_FOCUS")) {
    char *end;
    unsigned long addr=strtoul(getenv("ISKRA_ROM_FOCUS"),&end,16);
    if(*end || addr>=16384) return 2;
    rom_focus=(unsigned)addr;
  }
  collect=getenv("ISKRA_SITES")!=NULL;
  const char *pcs=getenv("ISKRA_WATCH_PC");
  while(pcs) {
    char *end;
    unsigned long pc=strtoul(pcs,&end,16);
    if(end==pcs || pc>=16384 || (*end && *end!=',')) return 2;
    watch_pc[pc]=true;
    pcs=*end ? end+1 : NULL;
  }
  const char *focus=getenv("ISKRA_WATCH_ADDRESS");
  if(focus) {
    char *end;
    unsigned long value=strtoul(focus,&end,16);
    if(end==focus || *end || value>65535) return 2;
    focus_address=(unsigned)value;
  }
  trainer=atoi(argv[1]); rally=atoi(argv[2]); analog=atoi(argv[3]);
  limit=atoi(argv[5]); detail=atoi(argv[6]);
  if(getenv("ISKRA_ANALOG_LOOP")) {
    if(analog) return 2;
    analog_fixture(&converters);
  }
  if(analog) demo_adc(&adc);
  loader_open();
  iskra_screen_init(&screen);
  unsigned kib=atoi(argv[4]);
  const char *model=getenv("ISKRA_TAPE_MODEL");
  if(model && !strcmp(model,"physical")) {
    if(argc==10) return 2;
    physical_open(&tape,getenv("ISKRA_TAPE_IN"));
    tape.data=medium;
  }
  run(kib);
  free(wave.levels);
  if(tape.physical) physical_close(getenv("ISKRA_TAPE_OUT"));
  if(argc>=9) printf("A %u %016" PRIx64 "\n",retired,digest);
  for(unsigned i=0;i<kib*1024;i++) {
    if(!(i%64)) printf("M %u %04x ",retired,i);
#ifdef REFERENCE
    printf("%02x",m.ram[i]);
#else
    iskra_memory_bus bus={0};
    assert(iskra_memory_begin(&bus,(iskra_memory_request){.address=(i%4096)/2,.upper=i&1}));
    assert(iskra_memory_answer(&bus,i>=4096 ? &m.state.expansion : &m.state.ram));
    if(bus.response.known==255) printf("%02x",bus.response.data);
    else printf("??");
#endif
    if(i%64==63) putchar('\n');
  }
  if(tape.data) {
    printf("T %zu %zu %u %u %u %u ",tape.length,tape.position,tape.offset,tape.status,tape.reading,tape.writing);
    for(size_t i=0;i<tape.length;i++) printf("%02x",medium[i]);
    if(tape.writing) for(unsigned i=0;i<tape.offset;i++) printf("%02x",tape.buffer[i]);
    puts("");
  }
  if(retired==limit) printf("S %u budget\n",retired);
  return ferror(stdout);
}
