#include "fetch.h"
#include <stdio.h>

static const char *event_name[] = {"wait", "capture", "increment", "period_edge", "stop"};

int main(void) {
  static uint8_t rom[ISKRA_ROM_SIZE];
  if (fread(rom, 1, sizeof rom, stdin) != sizeof rom ||
      fgetc(stdin) != EOF || ferror(stdin)) {
    fputs("expected exactly 32768 bytes\n", stderr);
    return 1;
  }
  puts("reset,x1_30,edge,clk,q1,q2,phase,period,timing,request,address,data,valid,rgm,strobes,p4_d1,p4_d3,p5_d1,p5_d2,p5_d3,event");
  for (int entry = 0; entry < 4; ++entry) {
    iskra_fetch f;
    iskra_fetch_start(&f, entry & 1, entry & 2);
    for (unsigned edge = 0; ; ++edge) {
      if (edge > 12) return 1;
      iskra_event e = edge ? iskra_fetch_step(&f, rom) : ISKRA_WAIT;
      iskra_bus b = iskra_observe(&f.seq, rom);
      iskra_timing t = f.timer;
      printf("%d,%d,%u,%d,%d,%d,%d,%d,%04x,%d,%04x,%02x,%d,%02x,%x,%04x,%04x,%04x,%04x,%04x,%s\n",
             entry & 1, !(entry & 2), edge, t.clk, t.q1, t.q2, t.phase, t.period,
             iskra_timing_lines(&t), f.request, b.address, b.data, b.decoded, f.seq.rgm,
             b.strobes, b.lines.p4_d1, b.lines.p4_d3, b.lines.p5_d1, b.lines.p5_d2,
             b.lines.p5_d3, edge ? event_name[e] : "release");
      if (e == ISKRA_PERIOD_EDGE) break;
    }
  }
  return 0;
}
