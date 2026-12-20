#include <assert.h>
#include "physical.h"

static uint8_t input;
static unsigned call(unsigned cmd,unsigned arg) {
  unit.time+=1000;
  return iskra_drive_call(&unit,cmd,arg,&input);
}
static void edge(unsigned pins,unsigned us) {
  unit.board.now=unit.time+=us*1000;
  iskra_p12_event(&unit.board,P12_READ,pins,&input);
}
static void pulse(unsigned pins) {
  edge(pins,395);
  edge(3,105);
}
static void advance(unsigned us) {
  unit.time+=us*1000;
  iskra_drive_advance(&unit,unit.time);
}
static void reading(void) {
  assert(call(0,8)==2 && call(0,136)==2 && !call(0,7));
  for(unsigned rev=0;rev<2;++rev) {
    call(11,12+rev);
    call(12,0);
    pulse(1);
    assert(call(4,0)==3);
    call(12,0);
    edge(2,395); edge(0,55); edge(1,50); edge(3,55);
    assert(call(4,0)==2);
    for(unsigned n=0;n<512;++n) {
      assert(call(13,0)==1 && call(4,0)==1);
      for(unsigned j=0;j<9;++j) pulse((n>>(rev ? 8-j : j))&1 ? 2 : 1);
      pulse(0);
      assert(call(4,0)==2 && input==(n&255));
      assert(call(15,0)==2 && !!(input&P12_MARK)==(n>>8));
    }
    call(13,0);
    pulse(0);
    assert(call(4,0)==3);
    call(13,0);
    for(int j=0;j<10;j++) pulse(1);
    assert(call(4,0)==3);
  }
  call(1,0);
  advance(20000);
}
static void writing(void) {
  iskra_drive_insert(&unit,false,false);
  call(11,4);
  assert(call(15,0)==2 && !(input&P12_READY));
  iskra_drive_insert(&unit,true,true);
  call(11,4);
  call(8,0);
  assert(!unit.erasing && !unit.board.active);
  iskra_drive_insert(&unit,true,false);
  call(11,4);
  advance(40000);
  assert(iskra_drive_sensors(&unit)<8);
  assert(call(8,0x85)==1 && unit.board.write_n==0);
  advance(100);
  assert(unit.board.write_n==3);
  advance(5398);
  assert(call(4,0)==1);
  assert(call(4,0)==2 && unit.board.write_n==2);
  assert(call(9,0x31)==1);
  advance(4997);
  assert(call(4,0)==1 && call(4,0)==2);
  advance(5010);
  assert(!unit.board.active && unit.count==21);
  assert(unit.points[1].position-unit.points[0].position==5500000);
  assert(unit.points[10].mask==3 && unit.points[20].mask==3);
  call(11,0);
  advance(20000);
  call(11,15);
  advance(20000);
  assert(call(15,0)==2 && (input&P12_BOT) && !(input&P12_READY));
  advance(200000);
  assert(call(15,0)==2 && (input&P12_READY));
  call(11,12);
  call(12,0);
  advance(41000);
  assert(call(4,0)==2);
  call(13,0);
  advance(10000);
  assert(call(4,0)==2 && input==0x85);
  call(13,0);
  iskra_drive_insert(&unit,false,false);
  assert(!unit.board.request && !unit.motion);
}
static void transport(void) {
  unit.origin=0;
  unit.end=100*P12_MS;
  unit.bot=5*P12_MS;
  unit.eot=90*P12_MS;
  iskra_drive_insert(&unit,true,false);
  call(11,14);
  advance(501);
  assert(call(15,0)==2 && (input&P12_START));
  advance(9000);
  assert(call(15,0)==2 && (input&P12_EOT) && !(input&P12_READY));
  advance(200000);
  assert(unit.origin==unit.eot);
  call(11,15);
  advance(210000);
  assert(unit.origin==unit.bot && (unit.board.sense&P12_BOT));
  // A short erase must preserve both the prefix and unvisited suffix.
  unit.points[0]=(iskra_flux){P12_MS,2};
  unit.points[1]=(iskra_flux){10*P12_MS,3};
  unit.points[2]=(iskra_flux){70*P12_MS,1};
  unit.count=3;
  call(11,4);
  advance(40000);
  assert(iskra_drive_position(&unit,unit.time)==25*P12_MS);
  assert(iskra_drive_sensors(&unit)&1);
  call(11,0);
  advance(20000);
  assert(unit.count==2 && unit.points[0].position==P12_MS &&
         unit.points[1].position==70*P12_MS && unit.origin==35*P12_MS+1000);
  call(11,13);
  advance(60000);
  assert(unit.origin==unit.bot);
  call(1,0);
}

int main(void) {
  iskra_tape tape={0};
  physical_open(&tape,NULL);
  reading();
  // Fresh blank reel for timed recording.
  unit.origin=0;
  writing();
  transport();
  physical_close(NULL);
  return 0;
}
