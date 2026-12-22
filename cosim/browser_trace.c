/* One cold keyboard session per WebAssembly instance. Emit the native
 * journey rows in bounded batches, stopping at real keyboard waits. */
#include <string.h>
#include "journey_row.h"
#include "trainer.h"
#include "image.h"

#define EXPORT(name) __attribute__((export_name(#name)))
static iskra_functional cpu;
static iskra_observation observation;
static uint8_t shadow[65536];
static bool trainer, waiting;
static uint64_t last_poll;
static uint32_t words[65536];

EXPORT(start) uint32_t *start(int use_trainer, unsigned kib) {
  if(kib!=4 && kib!=8) return NULL;
  trainer=use_trainer;
  iskra_functional_init(&cpu,trainer ? upper : image,trainer ? NULL : valid);
  cpu.ram_size=kib*1024;
  cpu.observe=&observation;
  cpu.printer=true;
  memcpy(shadow,cpu.ram,cpu.ram_size);
  return words;
}

EXPORT(contact) int contact(unsigned code) {
  if(!waiting || code>255 || (code&127)>=ISKRA_RESET-1) return -1;
  waiting=false;
  unsigned key=(code&127)+1;
  if(code&128) iskra_contact(&cpu.keys,ISKRA_SHIFT,true);
  iskra_contact(&cpu.keys,key,true);
  iskra_contact(&cpu.keys,key,false);
  if(code&128) iskra_contact(&cpu.keys,ISKRA_SHIFT,false);
  return 0;
}

// Return the number of words. Zero means the host must supply a contact.
EXPORT(batch) int batch(void) {
  unsigned n=0;
  while(!waiting && n+JOURNEY_WORDS+1<=sizeof words/sizeof *words) {
    unsigned pc=cpu.pc, state=semantic_state(&cpu), sp=cpu.sp;
    uint64_t before=cpu.instructions;
    iskra_functional_result result=iskra_functional_step(&cpu);
    if(cpu.instructions!=before) {
      words[n]=journey_row(words+n+1,shadow,&cpu,pc,state,sp);
      n+=words[n]+1;
    }
    if(result==ISKRA_F_WAIT && cpu.keys.armed) {
      if(trainer && trainer_continue(&cpu,&last_poll)) continue;
      waiting=true;
    } else if(result!=ISKRA_F_STEP && result!=ISKRA_F_DISPLAY && result!=ISKRA_F_PRINT)
      return -1;
  }
  return (int)n;
}
