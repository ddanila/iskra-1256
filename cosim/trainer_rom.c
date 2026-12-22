/* Local experiments only. Never feed these artificial reads into the audit. */
#include "functional.h"
#include "isa.h"
#include "trainer.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static uint8_t rom[16384], valid[16384];
static iskra_functional cold, cpu;
static iskra_observation obs;

static void sweep(unsigned pc, int pair) {
  for (unsigned acc=0; acc<256; ++acc) {
    cpu=cold;
    cpu.observe=&obs;
    cpu.pc=pc;
    cpu.bank=pc&0x2000;
    cpu.acc=acc;
    if (pair) {
      cpu.written=2;
      cpu.sp=1;
      cpu.stack[1]=0x1234;
    }
    int status=iskra_functional_step(&cpu);
    assert(obs.count>=2 && obs.access[0].kind==ISKRA_FETCH_OP);
    iskra_access slot=obs.access[obs.count-1];
    assert(slot.kind==ISKRA_LOOKUP && slot.present);
    printf("%u %u %u %u %u %u %u\n",pc,acc,slot.address,slot.value,
           cpu.pc,cpu.acc,status==ISKRA_F_STEP);
    if (pair) {
      assert(iskra_functional_step(&cpu)==ISKRA_F_STEP);
      assert(cpu.pc==0x1234 && !cpu.written && cpu.acc==slot.value);
    } else assert(status==ISKRA_F_STEP || status==ISKRA_F_ALIAS_PAGE);
  }
}

int main(int argc,char **argv) {
  if (fread(rom,1,sizeof rom,stdin)!=sizeof rom) return 2;
  memset(valid,1,sizeof valid);
  iskra_functional_init(&cold,rom,valid);
  if (argc==1) {
    for (unsigned i=0; i<sizeof rom; ++i) {
      int pair=rom[i]==I_TABLE && rom[iskra_next(i,1)]==I_RET;
      if (pair || rom[i]==0x38) sweep(i,pair);
    }
    return 0;
  }
  unsigned pc=strtoul(argv[1],NULL,10), key;
  uint64_t poll=0;
  for (unsigned i=0; i<10000000; ++i) {
    if (cold.pc==pc) {
      sweep(pc,0);
      return 0;
    }
    int status=iskra_functional_step(&cold);
    if (status==ISKRA_F_STEP || status==ISKRA_F_DISPLAY) continue;
    if (status!=ISKRA_F_WAIT || !cold.keys.armed) break;
    if (trainer_continue(&cold,&poll)) continue;
    if (scanf("%x",&key)!=1) break;
    if (key&128) iskra_contact(&cold.keys,ISKRA_SHIFT,true);
    iskra_contact(&cold.keys,1+(key&127),true);
    iskra_contact(&cold.keys,1+(key&127),false);
    if (key&128) iskra_contact(&cold.keys,ISKRA_SHIFT,false);
  }
  fprintf(stderr,"reader %04x not reached at %04x\n",pc,cold.pc);
  return 2;
}
