#include "raster.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

// Pack one comparison per dot, high byte first for Verilog $fread.
static void emit(unsigned n) {
  putchar(n>>16); putchar((n>>8)&255); putchar(n&255);
}
static void frames(unsigned album, unsigned count) {
  iskra_beam b={.variant=album ? ISKRA_BOSI_068 : ISKRA_BOSGI_144};
  iskra_screen s;
  iskra_screen_init(&s);
  for(unsigned i=0;i<1024;i++) s.cells[i/64][i%64]=32+i%96;
  unsigned cycles=0;
  for(unsigned f=0;f<count;f++) {
    unsigned width=b.enlarged ? 32 : 64;
    s.x=f&2 ? 0 : width-1;
    s.y=f&2 ? 0 : width/4-1;
    unsigned visible=0,fetches=0;
    bool end=false;
    do {
      iskra_video v=iskra_video_at(&b,&s,true);
      if(v.visible) {
        assert(v.address%64<width && v.address/64<width/4);
        ++visible;
      } else assert(!v.fetch && !v.pixel);
      fetches+=v.fetch;
      end=iskra_beam_tick(&b);
      ++cycles;
      emit(v.address | v.scan<<10 | v.column<<14 | v.visible<<17 |
           v.fetch<<18 | v.pixel<<19 | end<<20);
    } while(!end);
    assert(visible==512*256 && fetches==width*256);
    b.enlarged=!b.enlarged;
  }
  if(count==4) assert(cycles==iskra_crt_hz(b.variant)/50*count && !b.residue);
}

// Read one saved terminal frame in native width. Produce one byte per dot.
static int render(void) {
  iskra_screen s;
  iskra_screen_init(&s);
  int width=getchar();
  if(width!=32 && width!=64) return 1;
  s.x=getchar(); s.y=getchar();
  for(int y=0;y<width/4;y++) if(fread(s.cells[y],1,width,stdin)!=(unsigned)width) return 1;
  iskra_beam b={.enlarged=width==32};
  do {
    iskra_video v=iskra_video_at(&b,&s,true);
    if(v.visible) putchar(v.pixel);
  } while(!iskra_beam_tick(&b));
  return ferror(stdout)!=0;
}
// Inputs are the 40 home-delimited frames, stripped of setup and STOP.
// Compare codes fetched at the first ink line with completed strips.
// Separately count changes during the remaining six ink lines.
static int motion(unsigned album,unsigned offset) {
  iskra_beam b={.variant=album ? ISKRA_BOSI_068 : ISKRA_BOSGI_144};
  unsigned hz=iskra_crt_hz(b.variant),frame=0,partial=0,sweeps=0,collisions=0;
  unsigned writes=0,byte,split=0;
  unsigned long long tick,origin=0,clock=0,last=0;
  bool torn=false;
  uint8_t complete[41][720],observed[720];
  iskra_screen s;
  iskra_screen_init(&s);
  memset(complete,32,sizeof complete);
  while(scanf("%llu %u",&tick,&byte)==2) {
    if(byte==1 && !frame) origin=tick;
    if(tick<origin || byte>255) return 1;
    unsigned long long target=(tick-origin)*hz/10000000+offset;
    // Fetch on the leading clock of every eight. Skip intervening clocks.
    while(clock<target) {
      if(b.line<256 && b.dot<512) {
        unsigned y=b.line/16,x=b.dot/8;
        if(y>=2 && y<14 && x<60 && b.line%16>=2 && b.line%16<=8) {
          unsigned i=(y-2)*60+x;
          if(b.line%16==2) observed[i]=s.cells[y][x];
          else torn|=observed[i]!=s.cells[y][x];
        }
      }
      b.dot+=7;
      if(iskra_beam_tick(&b)) {
        ++sweeps;
        unsigned i=0;
        while(i<=frame && (i*720>writes || memcmp(observed,complete[i],720))) ++i;
        if(i>frame) ++partial;
        if(torn) ++split;
        torn=false;
      }
      clock+=8;
    }
    if(byte==1) { ++frame; last=tick; }
    if(byte>=32) {
      ++writes;
      if(clock==target && b.line<256 && b.dot<512) ++collisions;
      if(s.x>=64 || s.y>=16) return 1;
      if(!frame || frame>40 || s.y<2 || s.y>=14 || s.x>=60) return 1;
      complete[frame][(s.y-2)*60+s.x]=byte&127;
    }
    iskra_screen_write(&s,byte);
  }
  if(frame!=40 || writes!=frame*720 || last<=origin) return 1;
  printf("%u %u %u %u %llu %u %u\n",sweeps,partial,collisions,writes,last-origin,hz,split);
  return 0;
}

int main(int argc,char **argv) {
  if(argc==4 && !strcmp(argv[1],"motion")) return motion(atoi(argv[2]),atoi(argv[3]));
  if(argc==2 && !strcmp(argv[1],"render")) return render();
  for(unsigned v=0;v<2;v++) frames(v,argc==2 ? 4 : 2);
  return ferror(stdout)!=0;
}
