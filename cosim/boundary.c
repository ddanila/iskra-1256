#include "functional.h"
#include "power.h"
#include <stdio.h>
#include <string.h>
#include "sample.h"

static iskra_functional m;
static iskra_observation obs;
static uint8_t rom[16384], valid[16384];

static int step(void) {
  boundary b=snapshot(&m);
  unsigned old=old_byte(&m);
  unsigned r=iskra_functional_step(&m);
  dump_sample(stdout,b,&m,r,old);
  return r;
}

int main(int argc,char **argv) {
  if(argc==1) {
    for(unsigned op=0;op<256;op++) for(unsigned i=0;i<32;i++) {
      iskra_functional_init(&m,rom,NULL);
      m.observe=&obs;
      m.pc=0x12ff;
      rom[m.pc]=op;
      rom[0x1200]=0x23;
      m.acc=(i&1 ? 0x80 : 0)|(i>>1);
      m.page=i&1 ? 16 : 1;
      m.address=0x12ae;
      m.bank=0x2000;
      m.sp=i%16; m.stack[m.sp]=0x3fff; m.written=1u<<m.sp;
      m.w1=i&1; m.w2=i&2;
      memset(m.ram,i&1 ? 0x99 : 0x01,sizeof m.ram);
      step();
    }
  } else {
    if(strcmp(argv[1],"matrix") || fread(rom,1,16384,stdin)!=16384 ||
       fread(valid,1,16384,stdin)!=16384) return 2;
    for(unsigned i=0;i<sizeof seeds/sizeof *seeds;i++) {
      iskra_ram ram={0};
      fill(&ram,i);
      for(int stage=0;stage<3;stage++) {
        if(stage!=1) {
          iskra_functional_init(&m,rom,valid);
          m.observe=&obs;
          for(unsigned j=0;j<4096;j++) {
            unsigned a=j/2, xy=(a&0x35f)|((a&128)>>2)|((a&32)<<2);
            unsigned byte=ram.cells[j>>11][xy].data>>((j&1)*8);
            for(unsigned k=0;k<8;k++) m.ram[j]|=((byte>>k)&1)<<(7-k);
          }
        }
        if(stage) {
          m.pc=0x100;
          m.bank=m.sp=m.written=m.acc=m.w1=m.w2=0;
        }
        printf("@%s %s\n",seeds[i],stage==0?"power":stage==1?"reset_after_stop":"immediate_reset");
        unsigned limit;
        if(scanf("%u",&limit)!=1) return 2;
        for(unsigned n=0;n<limit;n++) {
          if(n+1==limit) {
            iskra_functional saved=m;
            step();
            m=saved;
          } else if(step()) break;
        }
      }
    }
  }
  return ferror(stdout);
}
