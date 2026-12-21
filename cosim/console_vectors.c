/* Reference transactions, with physical switch numbers rather than codes. */
#include "keyboard.h"
#include "screen.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static iskra_keyboard k;
static void record(unsigned kind,unsigned a,unsigned b,iskra_reply r) {
  printf("%u %u %u %d %u %u %u %u %u %u\n",kind,a,b,r.status,r.data,r.valid_mask,
         k.armed,k.request,k.ready,iskra_reset_pressed(&k));
}

static void contact(unsigned sw,bool down) {
  assert(iskra_contact(&k,sw,down));
  record(1,sw,down,(iskra_reply){0});
}

static void command(unsigned cmd,unsigned data) {
  iskra_reply r=cmd==13 && k.ready ? (iskra_reply){.status=1} :
      iskra_keyboard_command(&k,cmd,data);
  record(0,cmd,data,r);
}

static void keys(void) {
  command(0,1);
  command(13,0);
  contact(1,true);
  command(4,0); // no IRQ enabled
  contact(1,false);
  for(unsigned shift=0;shift<2;shift++) {
    contact(ISKRA_SHIFT,shift);
    for(unsigned sw=1;sw<ISKRA_RESET;sw++) {
      command(2,0);
      command(13,0);
      command(4,0);
      contact(sw,true);
      command(0,1);
      command(13,0); // preserve an unread code
      command(4,0);
      command(13,0);
      contact(sw,true); // held switches must not repeat
      contact(sw,false);
      command(4,0);
    }
  }
  contact(ISKRA_SHIFT,false);
  contact(ISKRA_LOCK,true); contact(ISKRA_LOCK,false);
  contact(100,true); contact(100,false); command(4,0);
  // 1986 §18.11. Read S100 after a second LOCK and after SHIFT release.
  contact(ISKRA_LOCK,true); contact(ISKRA_LOCK,false);
  command(13,0); contact(100,true); contact(100,false); command(4,0);
  contact(ISKRA_SHIFT,true); contact(ISKRA_SHIFT,false);
  command(13,0); contact(100,true); contact(100,false); command(4,0);
  contact(ISKRA_LAT,true); command(15,0);
  contact(ISKRA_LAT,false); command(15,0);
  contact(ISKRA_RESET,true); contact(ISKRA_RESET,false);
  command(7,0); command(1,0); command(4,0);
  command(0,7); command(0,1);
}

static void display(void) {
  iskra_screen s;
  iskra_screen_init(&s);
  for(unsigned mode=0;mode<2;mode++) {
    unsigned width=mode ? 64 : 32;
    unsigned count=width*(width/4+2);
    printf("%u\n",count+258);
    for(unsigned i=0;i<count+258;i++) {
      unsigned value=i<256 ? i : i==256 ? 14+mode :
                     i==count+257 ? 8 : 32+(i%96);
      iskra_screen_write(&s,value);
      printf("%u %u %u %u %u\n",value,s.x,s.y,s.width,s.bells);
    }
    for(unsigned i=0;i<sizeof s.cells;i++) printf("%02x\n",((uint8_t*)s.cells)[i]);
    uint8_t raster[ISKRA_RASTER_BYTES];
    iskra_screen_render(&s,1,raster);
    for(unsigned i=0;i<width*width/4*12;i++) printf("%02x\n",raster[i]);
  }
}

int main(int argc,char **argv) {
  if(argc!=2) return 2;
  if(!strcmp(argv[1],"keyboard")) keys();
  else if(!strcmp(argv[1],"crt")) display();
  else return 2;
  return ferror(stdout);
}
