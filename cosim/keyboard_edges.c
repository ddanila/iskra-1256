#include "power.h"
#ifdef ISKRA_FORK
#include "branch.h"
#endif
#include "contact_schedule.h"
#include "edge_trace.h"
#include <stdlib.h>
#include "screen.h"
#include "daro.h"
#define ISKRA_P12_CIRCUIT
#include "p12_trial.h"

static iskra_daro printer,*daro;
static iskra_p12 config;
static p12_lines port;
static uint8_t media[8192];
static iskra_tape tape={.data=media,.capacity=sizeof media};

static void peripherals(void) {
  daro=daro_settings(&printer,true);
  tape.p12=p12_settings(&config);
  const char *path=getenv("ISKRA_TAPE_IN");
  if(path) {
    FILE *f=fopen(path,"rb");
    assert(f && tape.p12);
    tape.length=fread(media,1,sizeof media,f);
    assert(tape.length && fgetc(f)==EOF && !ferror(f));
    fclose(f);
  }
}

static void final_state(void) {
  if(daro) fprintf(stderr,"R %u\n",daro->remaining);
  if(tape.p12) {
    fprintf(stderr,"T %zu %zu %u %u %u\n",tape.length,tape.position,tape.status,tape.reading,tape.writing);
    for(size_t i=0;i<tape.length;i++) fprintf(stderr,"B %02x\n",media[i]);
  }
}

// ISK1 compact events use big-endian integers without host struct padding.
// The screen trailer remains text. Unknown power-on cells require text mode.
static bool binary;
#define BE16(v) ((v)>>8), ((v)&255)
static void memory_image(const iskra_ram *ram) {
  if (!binary) { snapshot(ram); return; }
  uint8_t bytes[4096];
  for(unsigned i=0;i<2048;i++) {
    iskra_word w=ram->cells[i/1024][i%1024];
    assert(w.known==65535);
    bytes[2*i]=w.data>>8;
    bytes[2*i+1]=w.data;
  }
  fwrite(bytes,1,sizeof bytes,stdout);
}

static void memory_images(const iskra_state *s) {
  memory_image(s->ram);
  for(unsigned b=1;b<s->experiment.boards;b++) memory_image(s->ram+b);
}

static iskra_screen screen;
static void video(void) {
  uint8_t raster[ISKRA_RASTER_BYTES];
  iskra_screen_render(&screen,1,raster);
  printf("%u %u %u %u\n",screen.width,screen.x,screen.y,screen.bells);
  for(unsigned i=0;i<sizeof screen.cells;i++) printf("%02x\n",((uint8_t*)screen.cells)[i]);
  for(unsigned i=0;i<screen.width*screen.height*12u;i++) printf("%02x\n",raster[i]);
}

// A bounded set of records per instruction for long keyboard sessions.
// Unknown power-on register bits are carried separately for two-state runs.
static void event(iskra_machine *m,unsigned edge,unsigned pc) {
  iskra_state *s=&m->state;
  unsigned sp=s->seq.sp;
  unsigned flags=0,known=0;
  unsigned levels[]={s->regs.w0,s->regs.w1,s->regs.w2};
  for(unsigned i=0;i<3;i++) {
    flags=2*flags+(levels[i]==ISKRA_HIGH);
    known=2*known+(levels[i]!=ISKRA_X);
  }
  if(binary) {
    unsigned ap=iskra_machine_observe(m).address;
    uint8_t record[]={BE16(edge>>16),BE16(edge),s->events>>16,BE16(s->events),
      BE16(pc),BE16(ap),s->seq.rgm,sp,BE16(s->seq.written),BE16(s->seq.stack[sp]),
      flags,known,s->regs.rgcm.value,s->regs.rgcm.known};
    fwrite(record,1,sizeof record,stdout);
  } else printf("%x %x %x %x %x %x %x %x %x %x %x %x\n",edge,s->events,pc,
         iskra_machine_observe(m).address,s->seq.rgm,sp,s->seq.written,s->seq.stack[sp],
         flags,known,s->regs.rgcm.value,s->regs.rgcm.known);
  if(s->events&ISKRA_EV_ANSWER) {
    iskra_memory_request r=s->memory.request;
    iskra_word w=r.write ? r.data : s->memory.response;
    if(binary) {
      unsigned addr=4096*s->board+2*r.address+r.upper;
      uint8_t transfer[]={BE16(addr),r.write,r.field,w.data,w.known};
      fwrite(transfer,1,sizeof transfer,stdout);
    } else printf("%x %x %x %x %x\n",4096*s->board+2*r.address+r.upper,r.write,r.field,w.data&255,w.known&255);
  }
}


// Same device semantics as the native circuit harness. The RTL fixture
// implements these independently, with no reference data on its pins.
static void answer(iskra_machine *m) {
  iskra_state *s=&m->state;
  iskra_io_port *p=&s->io;
  iskra_reply reply;
  if (p->device==1 && p->command==13 && s->keyboard.ready)
    reply=(iskra_reply){.status=1};
  else reply=iskra_keyboard_command(&s->keyboard,p->command,p->output);
  if (p->device==5) reply.status=2;
  if(daro && p->device==12 && daro_cycle(daro,p->command,&reply))
    fprintf(stderr,"P %02x\n",p->output);
  if(tape.p12 && (p->device&127)==8)
    reply=p12_reply(&port,&tape,p->command,p->output);
  assert(iskra_machine_reply(m,reply));
}

int main(int argc,char **argv) {
  static uint8_t rom[ISKRA_ROM_SIZE],valid[ISKRA_ROM_SIZE];
  if ((argc!=3 && argc!=6) || fread(rom,1,16384,stdin)!=16384 ||
      fread(valid,1,16384,stdin)!=16384 || fgetc(stdin)!=EOF) return 2;
  unsigned seed=atoi(argv[1]),contacts=atoi(argv[2]);
  bool scripted=argc==6,compact=scripted && atoi(argv[4]);
  bool trainer=scripted && !getenv("ISKRA_P7_SESSION");
  unsigned stage=scripted ? atoi(argv[5]) : 0;
  FILE *keys=scripted ? fopen(argv[3],"r") : NULL;
  if (seed>=sizeof seeds/sizeof *seeds || (scripted ? !keys : contacts>1)) return 2;
  if(scripted) peripherals();
  iskra_screen_init(&screen);
  iskra_machine m;
  iskra_profile profile=iskra_circuit_boot();
  /* The seed of the added boards, and how many boards there are in all. */
  const char *extra=getenv("ISKRA_EXPANSION"),*boards=getenv("ISKRA_BOARDS");
  profile.experiment.boards=!extra ? 1 : boards ? atoi(boards) : 2;
  assert(iskra_machine_init(&m,rom,sizeof rom,profile));
  m.valid=valid;
  iskra_state *s=&m.state;
  fill(s->ram,seed);
  if(extra) {
    if((unsigned)atoi(extra)>=sizeof seeds/sizeof *seeds) return 2;
    fill_more(s,atoi(extra));
  }
  binary=compact && getenv("ISKRA_BINARY");
  if(binary) {
    if(!seed || (extra && !atoi(extra)) || getenv("ISKRA_GUARD")) return 2;
    fputs("ISK1",stdout);
  }
  unsigned limit=getenv("ISKRA_RETIRE_LIMIT") ? atoi(getenv("ISKRA_RETIRE_LIMIT")) : 0;
  unsigned until_stop=0;
  bool stopping=false;
#ifndef ISKRA_FORK
  if(stage==1) reset(&m);
#endif
#ifdef ISKRA_FORK
  int mode=0,wrap=0;
  if(!scripted) return 2;
  unsigned checkpoint=atoi(argv[5]);
  stage=0;
  unsigned first=0;
  bool scan=getenv("ISKRA_SCAN")!=NULL,reads=getenv("ISKRA_READS")!=NULL;
  unsigned budget=scan ? 10000000 : 250000;
#endif
  unsigned previous=0,repeats=0;
  unsigned pc=0,last_poll=ISKRA_ROM_SIZE,delivered=0,display=0,retired=0;
  for (unsigned edge=0;edge<(scripted ? 1200000000u : 400000u);edge++) {
    if (s->io.pending) answer(&m);
    else {
      iskra_result result;
#ifdef ISKRA_FORK
      if(mode && (s->bcd.phase==3 || s->bcd.phase==4)) {
        trial_digit(s,mode,&wrap);
        result=ISKRA_PROGRESS;
      } else result=iskra_machine_tick(&m);
      if(result==ISKRA_NEED_ALU && !checkpoint) {
        iskra_bus bus=iskra_machine_observe(&m);
        if(scan && mode && bus.data!=0x35 && bus.data!=0x36) {
          fprintf(stderr,"unsupported %u %04x %d\n",retired-first,bus.address,result);
          return 0;
        }
        assert(bus.data==0x35 || bus.data==0x36);
        if(!mode) {
          first=retired;
          mode=branch_machine(&m,&keys,argv[3],false);
          if(mode) {
            const char *end=getenv(mode==1 ? "ISKRA_SUFFIX1" : "ISKRA_SUFFIX2");
            if(end) budget=atoi(end);
            contacts=delivered;
            limit=first+budget;
          }
        }
        if(mode) {
          fprintf(stderr,"trial %u %04x %02x %02x\n",retired,bus.address,bus.data,255-s->regs.rgcm.value);
          // Retry this capture only. The strict engine has already
          // checked the opcode and rejected the packed digits.
          s->experiment.probe_unlisted=true;
          result=iskra_machine_tick(&m);
          s->experiment.probe_unlisted=false;
        }
      }
#else
      result=iskra_machine_tick(&m);
#endif
      if (scripted && result==ISKRA_NEED_ALU && getenv("ISKRA_GUARD")) {
        unsigned ap=iskra_machine_observe(&m).address;
        fprintf(stderr,"guard %04x %02x after %u\n",ap,rom[ap],retired);
        printf("%x %x %x %x\n",ap,rom[ap],retired,edge);
        memory_images(s);
        return ferror(stdout);
      }
      if (result!=ISKRA_PROGRESS) {
#ifdef ISKRA_FORK
        if(scan && mode) {
          fprintf(stderr,"unsupported %u %04x %d\n",retired-first,pc,result);
          return 0;
        }
#endif
        fprintf(stderr,"stop %d PC %04x edge %u\n",result,pc,edge);
        return 1;
      }
    }
    unsigned ev=s->events;
    if (ev&ISKRA_EV_CAPTURE) pc=iskra_machine_observe(&m).address;
    if (ev&ISKRA_EV_RETIRE) retired++;
    if(ev&ISKRA_EV_CAPTURE) {
      check_interrupt(retired,&stopping);
      if(stopping && s->keyboard.armed) {
        assert(iskra_contact(&s->keyboard,79,true) && iskra_contact(&s->keyboard,79,false));
        fprintf(stderr,"STOP %u\n",retired);
        stopping=false;
      }
    }
    bool wait=false;
    if ((ev&ISKRA_EV_CAPTURE) && s->seq.rgm==0x28 && s->keyboard.armed && !s->keyboard.request) {
      if (last_poll==pc && (!trainer || retired-previous==5)) repeats++;
      else repeats=0;
      previous=retired;
      wait=repeats>=(trainer ? 2u : 1u);
      last_poll=pc;
    }
    if (ev&ISKRA_EV_IO_CALL) {
      if (s->io.command==13) { last_poll=ISKRA_ROM_SIZE; repeats=0; }
      wait=s->io.device==1 && s->io.command==4 && s->keyboard.armed;
    }
    if ((ev&ISKRA_EV_IO_REPLY) && s->io.device==5 && s->io.command==9) {
      if (!scripted) assert(s->io.output==(display ? 0x31 : 0x3a));
      else {
        fprintf(stderr,"D %02x\n",s->io.output);
        iskra_screen_write(&screen,s->io.output);
      }
      display++;
      if(until_stop && !--until_stop) stopping=true;
    }
    if(!compact) trace(&m);
    else if(ev&(ISKRA_EV_RETIRE|ISKRA_EV_ANSWER|ISKRA_EV_IO_CALL|ISKRA_EV_IO_REPLY))
      event(&m,edge+1,pc);
    if (ev&(ISKRA_EV_IO_CALL|ISKRA_EV_IO_REPLY)) {
      if(binary) {
        uint8_t io[]={s->io.device,s->io.command,s->io.output,s->io.input,s->io.status,
          s->io.answered,4*s->keyboard.armed+2*s->keyboard.request+s->keyboard.ready};
        fwrite(io,1,sizeof io,stdout);
      } else printf("%02x %02x %02x %02x %x %x %x\n",s->io.device,s->io.command,s->io.output,
             s->io.input,s->io.status,s->io.answered,
             4*s->keyboard.armed+2*s->keyboard.request+s->keyboard.ready);
    }
#ifdef ISKRA_FORK
    if(mode && scan && (ev&ISKRA_EV_RETIRE)) {
      unsigned step=retired-first;
      if(step==250000 || step==1000000 || step==4000000 || step==budget)
        fprintf(stderr,"progress %u %04x\n",step,pc);
      if(!stopping && !until_stop && !interrupt_at &&
         cycle_length(s,step,pc,last_poll,retired-previous,repeats,display)) return 0;
    }
    if(mode && reads && (ev&ISKRA_EV_ANSWER) && !s->memory.request.write)
      fprintf(stderr,"L %04x %02x\n",2*s->memory.request.address+s->memory.request.upper,
              s->memory.response.data&255);
    if(mode && !scan && (ev&ISKRA_EV_RETIRE))
      fprintf(stderr,"R %04x %04x %02x %u %u\n",pc,iskra_machine_observe(&m).address,
              255-s->regs.rgcm.value,s->regs.w1,s->regs.w2);
    if(mode && !scan && (ev&ISKRA_EV_ANSWER) && s->memory.request.write)
      fprintf(stderr,"W %04x %02x\n",2*s->memory.request.address+s->memory.request.upper,
              s->memory.request.data.data&255);
#endif
    if (limit && retired==limit) {
      memory_images(s);
      return ferror(stdout);
    }
    if (!wait) continue;
    if(stopping || until_stop || interrupt_at) return 2;
    fprintf(stderr,"wait %04x after %u retirements and %u steps\n",pc,retired,edge+1);
    if (!scripted) assert(pc==(delivered ? 0x2ba : 0x183a) && display==delivered+1);
    memory_images(s);
#ifdef ISKRA_FORK
    if(checkpoint && delivered+1==checkpoint) {
      fprintf(stderr,"checkpoint %u %ld\n",retired,ftell(stdout));
      int child=branch_machine(&m,&keys,argv[3],true);
      if(getenv("ISKRA_BATCH")) {
        if(!child) return ferror(stdout);
        if(fscanf(keys,"%u",&contacts)!=1 || contacts<=delivered) return 2;
      } else if(child==2 && getenv("ISKRA_ALT_COUNT"))
        contacts=atoi(getenv("ISKRA_ALT_COUNT"));
    }
#endif
    repeats=0;
    last_poll=ISKRA_ROM_SIZE;
    if(stage==2) { reset(&m); stage=1; continue; }
    if (delivered==contacts) {
      if(scripted) {video(); final_state();}
      return ferror(stdout);
    }
    unsigned code=1;
    char token[40];
    if(scripted && (fscanf(keys,"%39s",token)!=1 || !parse_contact(token,trainer,retired,&code,&until_stop) || code>255 || (code&127)>=107)) return 2;
    if(code&128) assert(iskra_contact(&s->keyboard,ISKRA_SHIFT,true));
    unsigned sw=(code&127)+1;
    assert(iskra_contact(&s->keyboard,sw,true) && iskra_contact(&s->keyboard,sw,false));
    if(code&128) assert(iskra_contact(&s->keyboard,ISKRA_SHIFT,false));
    assert(s->keyboard.code==code);
    delivered++;
  }
  return 1;
}
