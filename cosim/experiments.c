/* All original-ROM trials start from power. The separate branch probe
 * uses a synthetic entry and the six original bytes at 02C7. */
#include "stop.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static uint8_t rom[ISKRA_ROM_SIZE];

static void run(const char *name, const uint8_t *image, iskra_experiment e, bool reset) {
  iskra_machine m;
  assert(iskra_machine_init(&m,image,ISKRA_ROM_SIZE,(iskra_profile){.strict_data=true,.experiment=e}));
  bool warm=reset && image!=rom;
  bool fragment=!reset && image!=rom;
  if (warm) {
    assert(iskra_machine_run(&m,80,5)==ISKRA_BREAK);
    assert(m.state.p2.rso.known==255 && m.state.p2.rso.value==255-image[3]);
  }
  if (reset) {
    iskra_machine_reset(&m,true);
    assert(iskra_machine_tick(&m)==ISKRA_HELD_RESET);
    iskra_machine_reset(&m,false);
  }
  iskra_state *s=&m.state;
  unsigned calls=0,answers=0,drops=0,releases=0,consumers=0;
  unsigned capture=0;
  char history[128]="";
  iskra_result result=ISKRA_BUDGET;
  for (unsigned tick=0;tick<4096;++tick) {
    unsigned before=iskra_machine_observe(&m).address;
    unsigned stop=fragment && (before==0x2cd || before==0x2fd) ? before : ISKRA_ROM_SIZE;
    result=iskra_machine_run(&m,1,stop);
    if (result==ISKRA_BUDGET) result=ISKRA_PROGRESS;
    if (result!=ISKRA_PROGRESS) break;
    if (s->events & ISKRA_EV_CAPTURE) capture=before;
    if (s->events & ISKRA_EV_CALL) {
      iskra_memory_request r=s->memory.request;
      assert(!r.wide && iskra_machine_memory_controls(s).eligible);
      if (calls<8)
        snprintf(history+strlen(history),sizeof history-strlen(history),"%s%c%03x%c",
                 calls ? " " : "",r.write ? 'W' : 'R',r.address,r.upper ? 'H' : 'L');
      ++calls;
    }
    answers+=!!(s->events & ISKRA_EV_ANSWER);
    drops+=!!(s->events & ISKRA_EV_DROP_CALL);
    releases+=!!(s->events & ISKRA_EV_RELEASE);
    consumers+=!!(s->events & ISKRA_EV_READ_ACC);
  }
  if (result==ISKRA_PROGRESS) result=ISKRA_BUDGET;
  assert(calls==answers && calls==drops && calls==releases);
  unsigned ap=iskra_machine_observe(&m).address;
  if (fragment) {
    assert(result==ISKRA_BREAK && consumers==1 && calls==2 && s->regs.w1);
    bool taken=e.read==ISKRA_READ_PLUS && (image[4]&1);
    assert(ap==(taken ? 0x2fd : 0x2cd));
  }
  printf("%s,%d,%u,%02x,%02x,%u,%u,%u,%s,%u,%04x,%02x,%04x,%u,%s\n",name,image==rom ? -1 : warm ? image[3] : image[4],
         e.local_cpu_byte,e.select5.value,e.select5.known,e.released_high,e.read,
         calls,history,consumers,capture,s->seq.rgm,ap,s->regs.w1,reason(result));
}

int main(void) {
  if (fread(rom,1,sizeof rom,stdin)!=sizeof rom || fgetc(stdin)!=EOF || ferror(stdin)) return 2;
  puts("scenario,seed,local_byte,pin14,pin14_mask,full_pulls,consumer,calls,transactions,consumed,capture,rgm,ap,w1,stop");
  run("original_power",rom,(iskra_experiment){0},false);
  run("original_reset",rom,(iskra_experiment){0},true);
  iskra_experiment e={.local_cpu_byte=true};
  run("original_reset",rom,e,true);
  run("original_power",rom,e,false);
  for (unsigned i=0;i<16;++i) {
    e.select5=(iskra_byte){i<<4,240};
    e.read=ISKRA_READ_STOP;
    e.released_high=false;
    run("original_power",rom,e,false);
    e.released_high=true;
    for (unsigned mode=0;mode<3;++mode) {
      e.read=mode;
      run("original_power",rom,e,false);
    }
  }
  /* Execute a synthetic power prefix through 3F, then the original
   * Reset page. The input file and strict machine remain untouched. */
  static uint8_t warm[ISKRA_ROM_SIZE];
  memcpy(warm,rom,sizeof warm);
  const uint8_t prefix[]={0x21,0,0x23,0,0x3f};
  memcpy(warm,prefix,sizeof prefix);
  for (unsigned i=0;i<16;++i) {
    warm[3]=i;
    run("synthetic_power_original_reset",warm,(iskra_experiment){.local_cpu_byte=true,.released_high=true},true);
  }
  /* Use PV to reach the original 02C7 fragment with a known RAM byte.
   * If another ROM has different code, skip this specific diagnostic. */
  static const uint8_t probe[]={0x24,0x8a,0x21,1,0x2c,0xfd};
  if (!memcmp(rom+0x2c7,probe,sizeof probe)) {
    static uint8_t image[ISKRA_ROM_SIZE]={0x21,0,0x3f,0x23,0,0x25,0x8a,0x21,0,2,0xc7};
    memcpy(image+0x2c7,rom+0x2c7,sizeof probe);
    for (unsigned i=0;i<256;++i) {
      image[4]=i;
      for (unsigned mode=1;mode<=2;++mode)
        run("synthetic_entry_02c7",image,(iskra_experiment){.local_cpu_byte=true,.released_high=true,.read=mode},false);
    }
  }
  return ferror(stdout);
}
