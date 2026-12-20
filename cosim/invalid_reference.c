/* Join the RTL sweep with one real functional instruction per source bank.
 * Invalid rows are comparisons, never expectations for hardware. */
#include "functional.h"
#include <stdio.h>
#include <string.h>

int main(void) {
  static iskra_functional m;
  static uint8_t rom[16384];
  iskra_functional_init(&m,rom,NULL);
  char header[128];
  if (!fgets(header,sizeof header,stdin) ||
      strcmp(header,"sub\tin\ta\tb\tslice\tbyte\tw1\tw2\tvalid\n")) return 1;
  puts("sub\tin\ta\tb\tbase\tslice\tbyte\tw1\tw2\tfunctional\tfast_w1\tfast_w2\tvalid");
  unsigned disagreements[2][2][2]={0};
  for(unsigned i=0;i<262144;i++) {
    unsigned sub,in,a,b,slice,wide,w1,w2,valid;
    if(scanf("%u%u%x%x%x%x%u%u%u",&sub,&in,&a,&b,&slice,&wide,&w1,&w2,&valid)!=9 ||
       sub!=i>>17 || in!=((i>>16)&1) || a!=((i>>8)&255) || b!=(i&255) ||
       valid!=(a<160 && b<160 && (a&15)<10 && (b&15)<10)) return 1;
    rom[0]=sub ? 0x36 : 0x35;
    for(unsigned base=8;base<=16;base+=8) {
      m.pc=0;
      m.acc=(in<<7)|(base==8 ? 15 : 7);
      m.ram[0]=a;
      m.ram[15]=m.ram[23]=0;
      m.ram[base+7]=b;
      unsigned high=sub && base==16 ? w1 : w2;
      if(iskra_functional_step(&m)!=ISKRA_F_STEP || m.pc!=1 || m.acc) return 1;
      bool flags=m.w1!=w1 || m.w2!=high;
      bool x=flags || m.ram[0]!=slice, y=flags || m.ram[0]!=wide;
      if(valid && (x || y)) {
        fprintf(stderr,"valid mismatch %05x base %u\n",i,base);
        return 1;
      }
      if(!valid) disagreements[sub][x][y]++;
      printf("%u\t%u\t%02x\t%02x\t%u\t%02x\t%02x\t%u\t%u\t%02x\t%u\t%u\t%u\n",
             sub,in,a,b,base,slice,wide,w1,high,m.ram[0],m.w1,m.w2,valid);
    }
  }
  if(scanf(" %c",header)!=EOF || ferror(stdin) || fflush(stdout)) return 1;
  for(unsigned sub=0;sub<2;sub++) {
    unsigned (*d)[2]=disagreements[sub];
    fprintf(stderr,"%s invalid rows matching functional: both %u, slice only %u, byte only %u, neither %u\n",
            sub ? "sub" : "add",d[0][0],d[0][1],d[1][0],d[1][1]);
  }
}
