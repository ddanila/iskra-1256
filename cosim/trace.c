#include "stop.h"
#include <errno.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static unsigned number(const char *arg, unsigned max) {
  char *end;
  errno = 0;
  unsigned long n = strtoul(arg, &end, 0);
  if (!*arg || *end || errno || n > max) {
    fprintf(stderr, "invalid number: %s\n", arg);
    exit(2);
  }
  return (unsigned)n;
}

int main(int argc, char **argv) {
  static uint8_t rom[ISKRA_ROM_SIZE];
  if (argc > 4 || fread(rom, 1, sizeof rom, stdin) != sizeof rom ||
      fgetc(stdin) != EOF || ferror(stdin)) {
    fputs("usage: trace [edges [break_address [strict_data]]] < 32768-byte-rom\n", stderr);
    return 2;
  }
  unsigned budget = argc > 1 ? number(argv[1], 10000000) : 4096;
  unsigned stop = argc > 2 ? number(argv[2], ISKRA_ROM_SIZE) : ISKRA_ROM_SIZE;
  puts("reset,x1_30,edge,clk,q1,q2,phase,period,request,address,data,valid,rgm,events,sp,usp,written,top,sample,m2,mode,f,known,w0,w1,w2,ao_n,ao_mask,acc,acc_mask,rio,rio_mask,rso,rso_mask,rso_enable,source,direct_amp_n,direct_amp_mask,direct_upper_n,drive,active_n,active_mask,write_pin,wide_n,resolved_n,resolved_mask,k_m4,k_mask,status");
  for (int id = 0; id < 4; ++id) {
    iskra_machine m;
    iskra_profile profile = {.x1_30_low = id & 2, .strict_data = argc > 3 && number(argv[3], 1)};
    if (!iskra_machine_init(&m, rom, sizeof rom, profile)) return 1;
    if (id & 1) {
      iskra_machine_reset(&m, true);
      iskra_machine_reset(&m, false);
    }
    for (;;) {
      /* Only the trace fields are needed before advancing. */
      iskra_state s;
      memcpy(&s, &m.state, offsetof(iskra_state, ram));
      iskra_address_pins pins = iskra_p2_direct_address(s.ao_n, s.p2.rso);
      iskra_memory_controls p = iskra_machine_memory_controls(&s);
      unsigned active = (p.address.amp_n.data << 1) | (p.address.upper_n == ISKRA_HIGH);
      unsigned mask = (p.address.amp_n.known << 1) | (p.address.upper_n != ISKRA_X);
      iskra_bus b = iskra_machine_observe(&m);
      iskra_result r = s.edges < budget ? iskra_machine_run(&m, 1, stop) : ISKRA_BUDGET;
      bool done = s.edges == m.state.edges;
      printf("%d,%d,%" PRIu64 ",%d,%d,%d,%d,%d,%d,%04x,%02x,%d,%02x,%03x,%x,%d,%04x,%04x,%d,%02x,%02x,%02x,%02x,%d,%d,%d,%02x,%02x,%02x,%02x,%02x,%02x,%02x,%02x,%d,%x,%04x,%04x,%d,%04x,%04x,%04x,%d,%d,%04x,%04x,%02x,%02x,%s\n",
             id & 1, !profile.x1_30_low, s.edges,
             s.timer.clk, s.timer.q1, s.timer.q2, s.timer.phase, s.timer.period,
             s.request, b.address, b.data, b.decoded, s.seq.rgm, s.events, s.seq.sp,
             s.seq.usp, s.seq.written, s.seq.stack[s.seq.sp],
             s.sampled, s.sample.m2.value, s.sample.select | (s.sample.logic << 4),
             s.sample.f.value, s.sample.f.known, s.regs.w0, s.regs.w1, s.regs.w2,
             s.ao_n.value, s.ao_n.known, s.regs.rgcm.value, s.regs.rgcm.known,
             s.p2.rio.value, s.p2.rio.known, s.p2.rso.value, s.p2.rso.known, s.rso_enable,
             (s.events & ISKRA_EV_ACCESS_SET) ?
               iskra_route_bus(s.commands_n, (iskra_sources){0}).p3_select : 0,
             pins.amp_n.data, pins.amp_n.known, pins.upper_n,
             p.drive, active, mask, p.write, p.wide_n, p.resolved_n.data, p.resolved_n.known,
             (s.events & ISKRA_EV_K_BUS) ? s.route.m4.value : 0,
             (s.events & ISKRA_EV_K_BUS) ? s.route.m4.known : 0,
             done ? reason(r) : "step");
      if (done) {
        fprintf(stderr, "%s X1:30=%d edge=%" PRIu64 " AP=%04x RgM=%02x stop=%s\n",
                id & 1 ? "reset" : "power",
                !profile.x1_30_low, s.edges, b.address, s.seq.rgm, reason(r));
        break;
      }
    }
  }
  return ferror(stdout) ? 1 : 0;
}
