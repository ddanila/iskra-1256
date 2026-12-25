#include "connector005.h"
#include <assert.h>
#include <stdio.h>
/* Drive the connector without sending CPU commands or loading a ROM. */
static iskra_drive005 d;
static iskra_036_reply cycle(unsigned ms,iskra_036_pins p) {
  return iskra_036_cycle(&d,ms*P12_MS,p);
}
int main(void) {
  iskra_flux flux[16];
  iskra_drive_init(&d,flux,16,6000*P12_MS);
  for(unsigned n=400;n<=460;n++) {
    assert(iskra_005_markers(&d,n,n));
    assert(!iskra_005_first_block(&d,d.bot+165*P12_MS-1));
    assert(iskra_005_first_block(&d,d.bot+165*P12_MS));
    assert(!iskra_005_first_block(&d,d.eot));
  }
  assert(!iskra_005_markers(&d,399,430));
  assert(!iskra_005_markers(&d,430,461));
  assert(iskra_005_markers(&d,430,430));
  iskra_036_pins write={.select=true,.forward=true,.record=true,.strobes=1};
  iskra_036_pins reverse={.select=true,.reverse=true,.play=true};
  iskra_036_pins idle={.select=true};
  iskra_drive_insert(&d,false,false);
  assert(!cycle(0,write).ready && !d.count);
  iskra_drive_insert(&d,true,true);
  assert(cycle(1,write).protected_media && !d.count);
  iskra_drive_insert(&d,true,false);
  write.reverse=true;
  assert(cycle(2,write).conflict && !d.motion);
  write.reverse=false;
  d.origin=d.bot+165*P12_MS;
  cycle(3,write);
  write.strobes=2; cycle(53,write);
  write.strobes=3; cycle(63,write);
  cycle(73,idle); cycle(94,idle);
  assert(d.count==3 && !d.motion && d.origin==d.bot+225*P12_MS);
  cycle(95,reverse);
  for(unsigned i=3;i>0;i--) {
    uint64_t edge=iskra_drive_cross(&d,flux[i-1].position);
    assert(iskra_036_cycle(&d,edge,reverse).tracks==i);
    assert(!iskra_036_cycle(&d,edge+d.pulse_ns,reverse).tracks);
  }
  assert(cycle(350,reverse).begin);
  iskra_036_pins wind={.select=true,.wind_forward=true};
  cycle(351,wind);
  assert(cycle(521,wind).end && !d.motion);
  assert(!cycle(522,idle).ready && cycle(722,idle).ready);
  wind.wind_forward=false; wind.wind_reverse=true;
  cycle(723,wind);
  assert(cycle(893,wind).begin);
  assert(!cycle(894,(iskra_036_pins){0}).ready);
  puts("PASS 005-33 marker geometry and 005-36-01 connector fixture");
}
