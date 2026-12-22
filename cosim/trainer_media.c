/* Branch only at real TAPE boundaries. Copies own all mutable bus state. */
#include "functional.h"
#include "trainer.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { SIZE=16384, BLOCK=4089 };
typedef struct {
  iskra_functional cpu;
  iskra_tape tape;
  iskra_p12 drive;
  uint64_t poll;
  uint8_t bytes[BLOCK];
} snapshot;
static snapshot live,boot,loaded;
static uint8_t image[SIZE],wanted[SIZE],original[BLOCK],seen[SIZE];
static iskra_observation obs;
static unsigned trial,key;

static void bind(void) {
  live.cpu.tape=&live.tape;
  live.tape.p12=&live.drive;
  live.tape.data=live.bytes;
  live.cpu.observe=&obs;
}

static void press(unsigned k) {
  iskra_keyboard *keys=&live.cpu.keys;
  if(k&128) iskra_contact(keys,ISKRA_SHIFT,true);
  iskra_contact(keys,1+(k&127),true);
  iskra_contact(keys,1+(k&127),false);
  if(k&128) iskra_contact(keys,ISKRA_SHIFT,false);
}

static int advance(unsigned limit) {
  iskra_functional *m=&live.cpu;
  for(unsigned n=0;n<limit;n++) {
    unsigned pc=m->pc;
    int status=iskra_functional_step(m);
    if(status==ISKRA_F_WAIT && m->keys.armed) {
      if(trainer_continue(m,&live.poll)) continue;
      return 1;
    }
    if(status!=ISKRA_F_STEP && status!=ISKRA_F_DISPLAY && status!=ISKRA_F_PRINT) return 0;
    for(unsigned j=0;j<obs.count;j++) {
      iskra_access e=obs.access[j];
      if(e.kind>ISKRA_LOOKUP || !e.present || !wanted[e.address] || seen[e.address]) continue;
      printf("H %u %u %u %u %c %llu\n",trial,key,pc,e.address,"OAL"[e.kind],
             (unsigned long long)m->instructions);
      seen[e.address]=1;
    }
  }
  return 0;
}

int main(void) {
  if(fread(image,1,SIZE,stdin)!=SIZE || fread(wanted,1,SIZE,stdin)!=SIZE ||
     fread(original,1,BLOCK,stdin)!=BLOCK) return 2;
  iskra_functional_init(&live.cpu,image,NULL);
  live.cpu.printer=true;
  live.tape.capacity=live.tape.length=BLOCK;
  live.drive.at_beginning=true;
  memcpy(live.bytes,original,BLOCK);
  bind();
  if(!advance(100000)) return 2;
  boot=live;
  unsigned a,x,b,y,fix,keys[32],count;
  if(scanf("%u",&count)!=1 || count>32) return 2;
  for(unsigned j=0;j<count;j++)
    if(scanf("%u",&keys[j])!=1 || (keys[j]&127)>=107 || keys[j]>255) return 2;
  while(scanf("%u%u%u%u%u",&a,&x,&b,&y,&fix)==5) {
    if(a>=BLOCK-1 || b>=BLOCK-1 || x>255 || y>255 || fix>2) return 2;
    live=boot; bind();
    live.bytes[a]^=x;
    live.bytes[b]^=y;
    if(fix==1) {
      unsigned sum=0;
      for(unsigned j=0;j<BLOCK-1;j++) sum+=live.bytes[j];
      live.bytes[BLOCK-1]=sum;
    } else if(fix==2) ++live.bytes[BLOCK-1];
    memset(seen,0,SIZE);
    key=256;
    press(0x27);
    unsigned waits=0;
    if(advance(fix==1 ? 1700000 : 4400000)) {
      loaded=live;
      waits=1;
      for(unsigned j=0;j<count;j++) {
        live=loaded; bind();
        key=keys[j];
        press(key);
        waits+=advance(120000);
      }
    }
    printf("T %u %u\n",trial++,waits);
  }
  return ferror(stdin)||fflush(stdout);
}
