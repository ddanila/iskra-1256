/* Reference vectors in operation, A, B and Cn order. */
#include "alu.h"
#include "functional.h"
#include <assert.h>
#include <stdio.h>
int main(void) {
  uint8_t rom[16384]={0};
  iskra_functional m;
  iskra_functional_init(&m,rom,NULL);
  static const unsigned select[]={9,14,11};
  for(unsigned op=0;op<3;op++)
    for(unsigned a=0;a<256;a++)
      for(unsigned b=0;b<256;b++)
        for(unsigned cn=0;cn<2;cn++) {
          iskra_alu_output p=iskra_alu(255-a,255-b,select[op],true,cn);
          unsigned v=op==0 ? a^b : op==1 ? a&b : a|b;
          assert(v==255u-p.f);
          if(!cn) {
            rom[0]=0x20+op;
            rom[1]=b;
            m.pc=0;
            m.acc=a;
            m.w2=!p.carry8_n;
            assert(iskra_functional_step(&m)==ISKRA_F_STEP);
            assert(m.acc==v && m.w1==!v && m.w2==p.carry8_n);
          }
          printf("%03x\n",v<<3 | (!v)<<2 | p.carry4_n<<1 | p.carry8_n);
        }
  return ferror(stdout);
}
