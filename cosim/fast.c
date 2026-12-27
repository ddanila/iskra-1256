/* One functional CPU for FAST ROMs and keyboard-entered П7 controls.
 * stdin contains ROM, validity mask, installed RAM and optional contacts. */
#include "isa.h"
#include "functional.h"
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* Functional oracle for explicit monitor calls. The RTL independently
 * recognizes connector reads, including speculative traffic. */
typedef struct {
  enum {LOCKED, KEY, OPEN, HALF, ADDR1, ADDR2} state;
  unsigned cursor, low;
} slot_state;

static int token(slot_state *s, unsigned t, unsigned char *image, unsigned char *valid) {
  unsigned old=s->state;
  s->state=LOCKED;
  if (t==0xf1) s->state=KEY;
  else if (t==0xf2 && old==KEY) { s->cursor=0; s->state=OPEN; }
  else if (old==OPEN && t>=0x80 && t<0x90) { s->low=t&15; s->state=HALF; }
  else if (old==HALF && t>=0x90 && t<0xa0) {
    image[8192+s->cursor]=(t<<4)|s->low;
    valid[8192+s->cursor]=1;
    s->cursor=(s->cursor+1)&4095;
    s->state=OPEN;
  } else if (old==OPEN && t>>4==10) { s->cursor=t&15; s->state=ADDR1; }
  else if (old==ADDR1 && t>>4==11) { s->cursor|=(t&15)<<4; s->state=ADDR2; }
  else if (old==ADDR2 && t>>4==12) { s->cursor|=(t&15)<<8; s->state=OPEN; }
  else if (old==OPEN && (t==0xf4 || t==0xf5)) {
    unsigned addr=8192+((s->cursor-(t==0xf5))&4095);
    s->state=OPEN;
    return valid[addr] ? image[addr] : -1;
  }
  return 0;
}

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
  unsigned length=0, rejected=65535;
  uint8_t zones[8448];
  iskra_tape tape={.data=zones,.capacity=sizeof zones};
  slot_state port={0};
  bool slot=argc>next_key && sscanf(argv[next_key],"slot=%u,%u",&length,&rejected)==2;
  if (slot || (argc>next_key && sscanf(argv[next_key],"exec=%u,%u",&length,&rejected)==2)) {
    ++next_key;
    if ((slot ? size!=4096 || length>4352 : !iskra_functional_ram_exec(&m,true)) || length>sizeof zones ||
        fread(zones,1,length,stdin)!=length) return 2;
    tape.length=length;
    m.tape=&tape;
    if (!length && rejected!=65535) { fprintf(stderr,"empty cassette\n"); return 1; }
  }
  iskra_observation bus;
  if (argc>next_key && !strcmp(argv[next_key],"bus")) {
    ++next_key;
    m.observe=&bus;
  }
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
    if (slot && pc==0x700 && m.acc>=128) {
      int response=token(&port,m.acc,rom,valid);
      if (response<0) { fprintf(stderr,"unwritten adapter byte\n"); return 1; }
      rom[0x700+m.acc]=(uint8_t)response;
    }
    if (pc==rejected) { fprintf(stderr,"cassette rejected\n"); return 1; }
    if (pc==bounds) { fprintf(stderr,"range error\n"); return 1; }
    if (pc==domain) { fprintf(stderr,"negative square root\n"); return 1; }
    if (pc==trap) { fprintf(stderr,"division by zero\n"); return 1; }
    /* The two PRINTs bracket the kernel. Snapshot before decoding
     * each statement and keep the last boundary before the second PRINT. */
    if (p7 && pc==0x20ed && !phase) phase=3;
    if (p7 && phase==1 && pc==start) {
      last_ticks=m.ticks; last_steps=m.instructions-base;
    }
    if (phase==(p7 ? 3u : 0u) && pc==start) {
      phase=1; m.continuous=true; base=m.instructions;
    } else if (phase==1 && pc==stop) {
      ticks=p7 ? last_ticks : m.ticks;
      steps=p7 ? last_steps : m.instructions-base;
      phase=2; m.continuous=false;
      if (!p7) break;
    }
    unsigned sp=m.sp;
    iskra_functional_result r=iskra_functional_step(&m);
    if (m.observe) {
      for (unsigned j=0;j<bus.count;j++) {
        iskra_access a=bus.access[j];
        printf("%u %u %u\n",(unsigned)a.kind,a.address,a.value);
      }
    }
    if (!p7 && phase==1 && m.sp!=sp) {
      if (m.sp==((sp+1)&15)) ++depth;
      else if (depth) --depth;
      if (depth>peak) peak=depth;
    }
    if (r==ISKRA_F_DISPLAY) { if (!m.observe) putchar(m.output); }
    else if (r==ISKRA_F_WAIT && p7) {
      unsigned key;
      if (scanf("%x",&key)!=1) break;
      if (!iskra_tap(&m,key)) return 2;
    } else if (r!=ISKRA_F_STEP) {
      fprintf(stderr,"CPU stopped at %04x, status %d\n",pc,r); return 1;
    }
  }
  if (phase!=2) { fprintf(stderr,"missing timing boundary at %04x\n",m.pc); return 1; }
  if (next_key!=argc) { fprintf(stderr,"unused keyboard contact\n"); return 1; }
  fprintf(stderr,"FAST %" PRIu64 " %" PRIu64 " %u\n",ticks,steps,peak);
  return fwrite(m.ram,1,size,stdout)!=size;
}
