/* Reference vectors in operation, A, B and Cn order. */
#include "alu.h"
#include <assert.h>
#include <stdio.h>
int main(void) {
  static const unsigned select[]={9,14,11};
  for(unsigned op=0;op<3;op++)
    for(unsigned a=0;a<256;a++)
      for(unsigned b=0;b<256;b++)
        for(unsigned cn=0;cn<2;cn++) {
          iskra_alu_output p=iskra_alu(255-a,255-b,select[op],true,cn);
          unsigned v=op==0 ? a^b : op==1 ? a&b : a|b;
          assert(v==255u-p.f);
          if(op==0 && !cn) assert(p.carry8_n==(a+b>=256));
          printf("%03x\n",v<<3 | (!v)<<2 | p.carry4_n<<1 | p.carry8_n);
        }
  return ferror(stdout);
}
