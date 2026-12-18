#include "datapath.h"
#include <stdio.h>

int main(void) {
  iskra_registers saved = {0};
  for (unsigned i = 0; i < 8192; ++i) {
    printf("%x ",iskra_direct_commands(i & 16,i & 32,1u << (i & 15)));
    unsigned pins = i & 63, commands = (i * 197 + i / 64) & 511;
    iskra_registers r = {.rgcm = {(uint8_t)(i * 197 + i / 121), 255},
                         .w0 = 1 + ((i >> 8) & 1), .w1 = 1 + ((i >> 9) & 1),
                         .w2 = 1 + ((i >> 10) & 1)};
    iskra_byte m1 = {(uint8_t)(i * 17 + i / 75), 255};
    iskra_sources buses = {.m3=m1, .io={{3,255},{17,255},{29,255}},
                           .rio={37,255}, .rso={59,255}};
    iskra_route rbus = iskra_route_bus(commands, buses);
    unsigned mux = rbus.p3_select;
    iskra_byte correction = {(i & 1) ? 0x66 : 0x60, 255};
    iskra_datapath d = iskra_p3(r,pins,mux,rbus.m1,correction);
    iskra_p3_write(&saved,d,!(i & 16),!(i & 32),i & 8);
    printf("%x %x %x %x ",saved.rgcm.value,saved.rgcm.known,saved.w1,saved.w2);
    unsigned op = 0x2c + (i >> 11);
    printf("%x %x %x %x ",commands,rbus.m4.value,rbus.m1.value,rbus.m1.known);
    printf("%x %x %x %x %x %x %x %x %x %x %x %x %x %x %x %x %x\n",
           pins,mux,m1.value,correction.value,r.rgcm.value,r.w0-1,r.w1-1,r.w2-1,op,
           d.m2.value,d.select,d.logic,d.f.value,d.c4_n-1,d.c8_n-1,d.equal-1,
           iskra_p4_condition(r,op)-1);
  }
  return ferror(stdout);
}
