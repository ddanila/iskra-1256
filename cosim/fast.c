/* One functional CPU for FAST ROMs and keyboard-entered П7 controls.
 * stdin contains ROM, validity mask, installed RAM and optional contacts. */
#include "isa.h"
#include "functional.h"
#include "attached.h"
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { MEDIA=1024*1024 };

int main(int argc, char **argv) {
  if (argc < 6) return 2;
  int next_key=6;
  unsigned domain = 65535;
  if (argc > 6 && sscanf(argv[6], "sqrt=%u", &domain) == 1) ++next_key;
  unsigned bounds=65535;
  if (argc>next_key && sscanf(argv[next_key],"bounds=%u",&bounds)==1) ++next_key;
  unsigned size = atoi(argv[1]), start = atoi(argv[2]), stop = atoi(argv[3]);
  unsigned trap = atoi(argv[4]), p7 = atoi(argv[5]);
  unsigned char rom[16384], valid[16384];
  iskra_functional m;
  if (size > sizeof m.ram || !size || fread(rom,1,sizeof rom,stdin)!=sizeof rom ||
      fread(valid,1,sizeof valid,stdin)!=sizeof valid) return 2;
  iskra_functional_init(&m,rom,valid);
  m.ram_size = size;
  if (fread(m.ram,1,size,stdin)!=size) return 2;
  if (!attach(&m)) return 2;
  unsigned length=0, rejected=65535;
  static uint8_t zones[MEDIA];
  iskra_tape tape={.data=zones,.capacity=sizeof zones};
  iskra_unharvard card={0};
  if (argc>next_key && sscanf(argv[next_key],"card=%u,%u",&length,&rejected)==2) {
    ++next_key;
    if (length>sizeof zones || fread(zones,1,length,stdin)!=length) return 2;
    m.card=&card;
    if (length) {
      tape.length=length;
      m.tape=&tape;
    } else {
      memcpy(card.bytes,rom+8192,sizeof card.bytes);
      memcpy(card.valid,valid+8192,sizeof card.valid);
      m.pc=m.bank=8192;
    }
  }
  /* The first segment starts the measurement. The other limits are in the last one. */
  unsigned last=1, begun=0, previous=0;
  if (argc>next_key && sscanf(argv[next_key],"segments=%u",&last)==1) ++next_key;
  iskra_observation bus;
  if (argc>next_key && !strcmp(argv[next_key],"bus")) {
    ++next_key;
    m.observe=&bus;
  }
  /* Time spent at each address, written as text for the source profiler. */
  static uint64_t spent[16384];
  char profile[4096]="";
  if (argc>next_key && sscanf(argv[next_key],"profile=%4095[^\n]",profile)==1) ++next_key;
  uint64_t base = 0, steps = 0, ticks = 0;
  unsigned depth = 0, peak = 0, phase = 0;
  uint64_t last_ticks = 0, last_steps = 0;
  for (unsigned i=0; i<200000000; ++i) {
    if (!p7 && m.keys.armed && next_key<argc) {
      if (!iskra_tap(&m,(unsigned)atoi(argv[next_key++]))) {
        fprintf(stderr,"invalid keyboard contact\n");
        return 2;
      }
    }
    unsigned pc=m.pc;
    if (pc==rejected) { fprintf(stderr,"cassette rejected\n"); return 1; }
    if (m.card && pc==8192 && previous<8192 && ++begun>last) {
      fprintf(stderr,"the program has started another one\n");
      return 1;
    }
    previous=pc;
    const bool ending=!m.card || begun==last;
    if (ending && pc==bounds) { fprintf(stderr,"range error\n"); return 1; }
    if (ending && pc==domain) { fprintf(stderr,"negative square root\n"); return 1; }
    if (ending && pc==trap) { fprintf(stderr,"division by zero\n"); return 1; }
    /* The two PRINTs bracket the kernel. Snapshot before decoding
     * each statement and keep the last boundary before the second PRINT. */
    if (p7 && pc==0x20ed && !phase) phase=3;
    if (p7 && phase==1 && pc==start) {
      last_ticks=m.ticks; last_steps=m.instructions-base;
    }
    if (phase==(p7 ? 3u : 0u) && pc==start) {
      phase=1; m.continuous=true; base=m.instructions;
    } else if (phase==1 && ending && pc==stop) {
      ticks=p7 ? last_ticks : m.ticks;
      steps=p7 ? last_steps : m.instructions-base;
      phase=2; m.continuous=false;
      if (!p7) break;
    }
    unsigned sp=m.sp;
    uint64_t before=m.ticks;
    iskra_functional_result r=iskra_functional_step(&m);
    if (m.observe) {
      for (unsigned j=0;j<bus.count;j++) {
        iskra_access a=bus.access[j];
        printf("%u %u %u\n",(unsigned)a.kind,a.address,a.value);
      }
    }
    if (phase==1) spent[pc]+=m.ticks-before;
    if (phase==1 && r==ISKRA_F_STEP && m.pc==pc) {
      fprintf(stderr,"the program jumps to itself at %04x\n",pc);
      return 1;
    }
    if (!p7 && phase==1 && m.sp!=sp) {
      if (m.sp==((sp+1)&15)) ++depth;
      else if (depth) --depth;
      if (depth>peak) peak=depth;
    }
    if (r==ISKRA_F_DISPLAY || r==ISKRA_F_PRINT) { if (!m.observe) putchar(m.output); }
    else if (r==ISKRA_F_WAIT && p7) {
      unsigned key;
      if (scanf("%x",&key)!=1) break;
      if (!iskra_tap(&m,key)) return 2;
    } else if (r!=ISKRA_F_STEP) {
      fprintf(stderr,"CPU stopped at %04x, status %d\n",pc,r); return 1;
    }
  }
  if (phase==1 && !p7 && m.keys.armed && next_key==argc) {
    fprintf(stderr,"waiting for a key, supply more with --key\n");
    return 1;
  }
  if (phase!=2) { fprintf(stderr,"missing timing boundary at %04x\n",m.pc); return 1; }
  if (next_key!=argc) { fprintf(stderr,"unused keyboard contact\n"); return 1; }
  if (*profile) {
    FILE *f=fopen(profile,"w");
    if (!f) { fprintf(stderr,"cannot write %s\n",profile); return 1; }
    for (unsigned i=0;i<16384;i++) if (spent[i]) fprintf(f,"%u %" PRIu64 "\n",i,spent[i]);
    if (fclose(f)) return 1;
  }
  fprintf(stderr,"FAST %" PRIu64 " %" PRIu64 " %u\n",ticks,steps,peak);
  return fwrite(m.ram,1,size,stdout)!=size;
}
