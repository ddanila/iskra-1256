/* Independent benches. The guest transcript is verified separately. */
#include "analog_fixture.h"
#include "connector005.h"

#define EXPORT(name) __attribute__((export_name(#name)))
static iskra_analog bus;
static iskra_drive005 tape;
static iskra_flux flux[8];

EXPORT(convert) int convert(unsigned channel,unsigned port,int mv,int wide) {
  if(channel<1 || channel>32 || (port && (port<36 || port>39)) ||
     mv < -5000 || mv>5000 || (!wide && (mv < -500 || mv>500))) return -1;
  bus=(iskra_analog){0};
  analog_fixture(&bus);
  unsigned range=wide ? 32 : 0;
  unsigned n=iskra_quantize(mv,wide ? 10 : 1);
  bus.loop[channel-1]=port ? port-35 : 0;
  bus.mv[channel-1]=mv;
  if(port) {
    iskra_analog_io(&bus,port,11,range);
    iskra_analog_io(&bus,port,8,((n>>2)&128)|(n>>8&1));
    iskra_analog_io(&bus,port,10,n);
    iskra_analog_advance(&bus,1000);
  }
  iskra_analog_io(&bus,32,11,range+channel-1);
  iskra_analog_advance(&bus,bus.next-bus.now);
  unsigned hi=iskra_analog_io(&bus,32,12,0).data;
  return (hi<<8)|iskra_analog_io(&bus,32,14,0).data;
}
EXPORT(micros) int micros(void) { return bus.now/10; }

/* Write a two-track strobe, brake, then cross it in reverse. */
EXPORT(reverse) int reverse(unsigned tracks,int protect) {
  if(tracks<1 || tracks>3) return -1;
  iskra_drive_init(&tape,flux,8,6000*P12_MS);
  iskra_005_markers(&tape,430,430);
  iskra_drive_insert(&tape,true,protect);
  tape.origin=tape.bot+165*P12_MS;
  iskra_036_pins write={.select=true,.forward=true,.record=true};
  iskra_036_cycle(&tape,0,write);
  write.strobes=tracks;
  iskra_036_cycle(&tape,50*P12_MS,write);
  iskra_036_cycle(&tape,70*P12_MS,(iskra_036_pins){.select=true});
  iskra_036_pins read={.select=true,.reverse=true,.play=true};
  iskra_036_cycle(&tape,100*P12_MS,read);
  if(!tape.count) return 0;
  return iskra_036_cycle(&tape,iskra_drive_cross(&tape,flux[0].position),read).tracks;
}
