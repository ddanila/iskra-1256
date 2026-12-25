/* A repeated П7 reconstruction, not the missing complete system program. */
#include "functional.h"
#include "analog_fixture.h"
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
  uint64_t cycles,baseline,period,started;
  iskra_analog bus;
  iskra_functional cpu;
} snapshot;

static int load(const char *file,void *data,size_t size) {
  FILE *f=fopen(file,"rb");
  if(!f) return 0;
  int ok=fread(data,1,size,f)==size && fgetc(f)==EOF;
  fclose(f);
  return ok;
}
int main(int argc,char **argv) {
  static snapshot s;
  static uint8_t image[16384],valid[16384];
  if(argc!=4 || !load("build/functional/p7.bin",image,sizeof image) ||
      !load("build/functional/valid.bin",valid,sizeof valid)) return 2;
  uint64_t target=strtoull(argv[1],NULL,10)*UINT64_C(10000000);
  iskra_functional *m=&s.cpu;
  if(atoi(argv[2])) {
    if(!load(argv[3],&s,sizeof s) || !s.cycles || s.started>s.bus.now ||
       m->image || m->valid || m->analog || m->reads || m->observe ||
       s.bus.voltage || s.bus.context || m->tape || m->adc || m->daro) return 2;
    if(s.bus.now-s.started>=target) return 0;
    m->image=image; m->valid=valid;
  } else {
    iskra_functional_init(m,image,valid);
    analog_fixture(&s.bus);
  }
  m->analog=&s.bus;
  unsigned keys[4096],n=0;
  while(n<4096 && scanf("%x",&keys[n])==1) n++;
  if(n<2 || n==4096 || keys[n-2]!=0x4c || keys[n-1]!=0x51) return 2;
  unsigned pos=s.cycles ? n-2 : 0;
  uint64_t last=s.bus.now,limit=m->instructions+60000000;
  for(;;) {
    iskra_functional_result result=iskra_functional_run(m,limit-m->instructions);
    if(result==ISKRA_F_DISPLAY) {
      if(pos==n) putchar(m->output);
      continue;
    }
    if(result!=ISKRA_F_WAIT || !m->keys.armed) {
      fprintf(stderr,"unexpected stop %d at %04x\n",result,m->pc);
      return 1;
    }
    if(pos==n) {
      uint64_t ram=0;
      for(unsigned i=0;i<4096;i++) ram=ram*257+m->ram[i];
      if(!s.cycles) s.started=last;
      if(s.cycles>=2 && (ram!=s.baseline || s.bus.now-last!=s.period)) {
        fprintf(stderr,"RAM or elapsed ticks differ at cycle %" PRIu64 "\n",s.cycles+1);
        return 1;
      }
      s.period=s.bus.now-last; s.baseline=ram; s.cycles++;
      last=s.bus.now;
      fprintf(stderr,"cycle %" PRIu64 " ticks %" PRIu64 " steps %" PRIu64 " ram %" PRIx64 "\n",s.cycles,last-s.started,m->instructions,ram);
      fflush(stdout);
      FILE *f=fopen("build/adoption/soak.tmp","wb");
      m->image=m->valid=NULL; m->analog=NULL;
      if(!f || fwrite(&s,1,sizeof s,f)!=sizeof s || fclose(f) ||
          rename("build/adoption/soak.tmp",argv[3])) return 2;
      m->image=image; m->valid=valid; m->analog=&s.bus;
      if(last-s.started>=target) break;
      pos=n-2;
      limit=m->instructions+60000000;
    }
    if(!s.cycles && pos==n-2) last=s.bus.now;
    unsigned k=keys[pos++];
    if(k&128) iskra_contact(&m->keys,ISKRA_SHIFT,true);
    iskra_contact(&m->keys,1+(k&127),true);
    iskra_contact(&m->keys,1+(k&127),false);
    if(k&128) iskra_contact(&m->keys,ISKRA_SHIFT,false);
  }
  return 0;
}
