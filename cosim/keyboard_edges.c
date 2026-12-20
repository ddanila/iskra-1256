#include "power.h"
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
  printf("%x %x %x %x %x %x %x %x %x %x %x %x\n",edge,s->events,pc,
         iskra_machine_observe(m).address,s->seq.rgm,sp,s->seq.written,s->seq.stack[sp],
         flags,known,s->regs.rgcm.value,s->regs.rgcm.known);
  if(s->events&ISKRA_EV_ANSWER) {
    iskra_memory_request r=s->memory.request;
    iskra_word w=r.write ? r.data : s->memory.response;
    printf("%x %x %x %x %x\n",4096*s->second_bank+2*r.address+r.upper,r.write,r.field,w.data&255,w.known&255);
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
  bool expanded=profile.experiment.expansion=getenv("ISKRA_EXPANSION")!=NULL;
  assert(iskra_machine_init(&m,rom,sizeof rom,profile));
  m.valid=valid;
  iskra_state *s=&m.state;
  fill(&s->ram,seed);
  if(expanded) {
    unsigned extra=atoi(getenv("ISKRA_EXPANSION"));
    if(extra>=sizeof seeds/sizeof *seeds) return 2;
    fill(&s->expansion,extra);
  }
  unsigned limit=getenv("ISKRA_RETIRE_LIMIT") ? atoi(getenv("ISKRA_RETIRE_LIMIT")) : 0;
  unsigned until_stop=0;
  bool stopping=false;
  if(stage==1) reset(&m);
  unsigned previous=0,repeats=0;
  unsigned pc=0,last_poll=ISKRA_ROM_SIZE,delivered=0,display=0,retired=0;
  for (unsigned edge=0;edge<(scripted ? 1200000000u : 400000u);edge++) {
    if (s->io.pending) answer(&m);
    else {
      iskra_result result=iskra_machine_tick(&m);
      if (scripted && result==ISKRA_NEED_ALU && getenv("ISKRA_GUARD")) {
        unsigned ap=iskra_machine_observe(&m).address;
        fprintf(stderr,"guard %04x %02x after %u\n",ap,rom[ap],retired);
        printf("%x %x %x %x\n",ap,rom[ap],retired,edge);
        snapshot(&s->ram); if(expanded) snapshot(&s->expansion);
        return ferror(stdout);
      }
      if (result!=ISKRA_PROGRESS) {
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
      printf("%02x %02x %02x %02x %x %x %x\n",s->io.device,s->io.command,s->io.output,
             s->io.input,s->io.status,s->io.answered,
             4*s->keyboard.armed+2*s->keyboard.request+s->keyboard.ready);
    }
    if (limit && retired==limit) {
      snapshot(&s->ram);
      if(expanded) snapshot(&s->expansion);
      return ferror(stdout);
    }
    if (!wait) continue;
    if(stopping || until_stop || interrupt_at) return 2;
    fprintf(stderr,"wait %04x after %u retirements and %u steps\n",pc,retired,edge+1);
    if (!scripted) assert(pc==(delivered ? 0x2ba : 0x183a) && display==delivered+1);
    snapshot(&s->ram); if(expanded) snapshot(&s->expansion);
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
