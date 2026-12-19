/* Trainer-only native batch probe. One cold boot per line. Record ordered
 * renderer reads separately from editor width probes and caller inputs. */
#include "functional.h"
#include "daro.h"
#include "p12_trial.h"
#include "trainer.h"
#include "contact_schedule.h"
#include <inttypes.h>
#include <string.h>

typedef struct {
  unsigned previous, caller, token, next, remaining, phase;
} render;

static void observe(render *r, unsigned pc, unsigned a, const uint8_t *rom) {
  if (pc==0xcae || pc==0xd89 || pc==0xd82 || pc==0xd7b) {
    r->caller=r->previous;
    if (pc!=0xcae || a>=0xd0) printf(" C%x:%x",r->caller,a);
  }
  if (pc==0xce7) {
    r->token=a;
    r->phase=1;
    printf(" S%x:%x",r->caller,a);
  } else if (pc==0xb71) {
    unsigned token=(a-0xb5)&255;
    printf(" L%x",token);
    if (r->phase==1 && token==r->token) {
      r->remaining=rom[0xb00+a];
      r->phase=2;
    } else r->phase=0;
  } else if (pc==0xbbb) {
    printf(" O%x",a+1);
    if (r->phase==2 && a+1==r->token) {
      r->next=rom[0xb00+a]+(r->token<=0xee ? 0xa00 : 0xb00);
      r->phase=3;
    } else r->phase=0;
  } else if (pc==0xa07 || pc==0xb01) {
    if (r->phase==3 && r->next++==(pc&0xff00)+a && r->remaining) {
      if (!--r->remaining) {
        printf(" R%x:%x",r->caller,r->token);
        r->phase=0;
      }
    } else r->phase=0;
  }
  r->previous=pc;
}

static void press(iskra_keyboard *keys, unsigned key) {
  unsigned contact=1+(key&127);
  if (key&128) iskra_contact(keys,ISKRA_SHIFT,true);
  iskra_contact(keys,contact,true);
  iskra_contact(keys,contact,false);
  if (key&128) iskra_contact(keys,ISKRA_SHIFT,false);
}

static int session(char *line, const uint8_t *rom, const uint8_t *valid) {
  unsigned kib, mounted, printer, limit, delay=0;
  int pos;
  if (sscanf(line,"%u %u %u %u%n",&kib,&mounted,&printer,&limit,&pos)!=4 ||
      !kib || kib>64 || printer>1 || mounted>1) return 2;
  iskra_functional m;
  iskra_functional_init(&m,rom,valid);
  m.ram_size=kib*1024;
  m.printer=printer!=0;
  uint8_t media[4096]={0};
  iskra_tape tape={.data=media,.capacity=512};
  if (mounted) m.tape=&tape;
  uint64_t poll=0;
  bool stopping=false;
  interrupt_at=0;
  render r={0};
  char *key=strtok(line+pos," \n");
  iskra_daro daro={0};
  if (key && !strncmp(key, "daro=", 5)) {
    m.daro=parse_daro(&daro, m.printer, key+5);
    key=strtok(NULL," \n");
  }
  iskra_p12 p12={0};
  if (key && !strncmp(key,"p12=",4)) {
    if (mounted) return 2;
    tape.p12=parse_p12(&p12,key+4);
    tape.capacity=sizeof media;
    m.tape=&tape;
    key=strtok(NULL," \n");
    if (!key || strncmp(key,"block=",6)) return 2;
    const char *hex=key+6;
    size_t n=strspn(hex,"0123456789abcdef");
    if (hex[n] || n%2 || n/2>sizeof media) return 2;
    tape.length=n/2;
    for (size_t i=0;i<tape.length;i++)
      if (sscanf(hex+2*i,"%2hhx",media+i)!=1) return 2;
    key=strtok(NULL," \n");
  }
  const char *status="limit";
  while (m.instructions<limit) {
    check_interrupt(m.instructions,&stopping);
    if (stopping && m.keys.armed) {
      press(&m.keys,0x4e);
      stopping=false;
    }
    unsigned pc=m.pc, a=m.acc;
    uint64_t before=m.instructions;
    iskra_functional_result result=iskra_functional_step(&m);
    if (before!=m.instructions) observe(&r,pc,a,rom);
    if (result==ISKRA_F_STEP || result==ISKRA_F_PRINT) continue;
    if (result==ISKRA_F_DISPLAY) {
      if (delay && !--delay) stopping=true;
      continue;
    }
    if (result!=ISKRA_F_WAIT || !m.keys.armed) { status="fault"; break; }
    if (trainer_continue(&m,&poll)) continue;
    if (stopping || delay || interrupt_at) { status="missed"; break; }
    if (!key) { status="idle"; break; }
    if (m.pc==0x0f10 && !strcmp(key,"reset")) {
      trainer_reset(&m);
      r=(render){0};
      poll=0;
      key=strtok(NULL," \n");
      continue;
    }
    unsigned code;
    if (!parse_contact(key,true,m.instructions,&code,&delay) || (code&127)>=ISKRA_RESET-1) return 2;
    press(&m.keys,code);
    key=strtok(NULL," \n");
  }
  printf(" %s %" PRIu64 "\n",status,m.instructions);
  return 0;
}

int main(void) {
  uint8_t rom[16384], valid[16384];
  char line[65536];
  if (fread(rom,1,sizeof rom,stdin)!=sizeof rom ||
      fread(valid,1,sizeof valid,stdin)!=sizeof valid) return 2;
  while (fgets(line,sizeof line,stdin))
    if (!strchr(line,'\n') || session(line,rom,valid)) return 2;
  return ferror(stdin) || ferror(stdout);
}
