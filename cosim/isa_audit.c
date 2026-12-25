/* Observe a real sequence without injecting the retained address between steps. */
#include "functional.h"
#include <stdio.h>
int main(void) {
    for (unsigned op=0x35; op<=0x36; ++op) {
        /* ADD [43] loads 0f, selecting a single pair at O1[7]. */
        unsigned char rom[16384]={0x24,0x43,op,0x5c};
        iskra_functional m;
        iskra_functional_init(&m,rom,NULL);
        m.ram[0x43]=15;
        m.ram[0]=0x22;
        m.ram[15]=0x11;
        for (int i=0;i<3;i++) {
            if (iskra_functional_step(&m)!=ISKRA_F_STEP) return 1;
            printf("%u %u %u %u %u %u\n",op,m.pc,m.address,m.acc,m.ram[0],m.ram[0x43]);
        }
    }
}
