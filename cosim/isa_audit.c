/* Observe a real sequence without injecting the retained address between steps. */
#include "functional.h"
#include <stdio.h>
int main(void) {
    for (unsigned op=0x35; op<=0x36; ++op) {
        for (unsigned control=0; control<16; ++control) {
            /* ADD [43] loads the control. ADDK.ST then uses the address counter. */
            unsigned char rom[16384]={0x24,0x43,op,0x5c};
            iskra_functional m;
            iskra_functional_init(&m,rom,NULL);
            m.ram[0x43]=(unsigned char)control;
            m.ram[0]=0x22;
            m.ram[15]=0x11;
            for (int i=0;i<2;i++)
                if (iskra_functional_step(&m)!=ISKRA_F_STEP) return 1;
            unsigned ea=m.address, d0=m.ram[0];
            if (iskra_functional_step(&m)!=ISKRA_F_STEP) return 1;
            printf("%u %u %u %u %u %u\n",op,control,ea,d0,m.ram[0x43],m.ram[ea]);
        }
    }
}
