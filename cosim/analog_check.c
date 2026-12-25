#include "analog.h"
#include <assert.h>
#include <stdio.h>
#include <inttypes.h>
static iskra_analog b={.installed=31};
static uint64_t codes;
static FILE *vectors;

static uint8_t io(unsigned addr,unsigned cmd,unsigned x) {
  unsigned ch=b.selector&31;
  bool update=b.running && b.next<=b.now+500;
  unsigned sample=iskra_quantize(b.mv[ch],b.selector&32 ? 10 : 1);
  iskra_analog_advance(&b,500);
  iskra_reply r=iskra_analog_io(&b,addr,cmd,x);
  if(addr>=36 && (cmd==1 || cmd==10)) {
    unsigned i=addr-36;
    iskra_output o=b.out[i];
    unsigned magnitude=(o.target<0 ? -o.target : o.target)/(o.range ? 10 : 1);
    uint64_t packed=magnitude | ((o.first&128)<<2) | ((o.range&32)<<5);
    codes=(codes&~(UINT64_C(2047)<<(11*i)))|(packed<<(11*i));
  }
  fprintf(vectors,"%x %x %x %x %x %x %x %x %x %" PRIx64 "\n",addr,cmd,x,update,sample,r.status,r.data,b.selector,b.held,codes);
  return r.data;
}
int main(void) {
  iskra_analog clocked={.installed=1};
  assert(iskra_analog_io(&clocked,36,4,0).status==-1);
  iskra_analog_io(&clocked,32,11,0);
  clocked.mv[0]=42;
  iskra_analog_advance(&clocked,999);
  assert(!clocked.sample);
  iskra_analog_advance(&clocked,1);
  assert(clocked.sample==42);
  clocked.mv[0]=-300;
  iskra_analog_advance(&clocked,479);
  assert(clocked.sample==42);
  iskra_analog_advance(&clocked,1);
  assert(clocked.sample==812);
  vectors=fopen("build/adoption/analog.vec","w");
  assert(vectors);
  for(unsigned a=32;a<=39;a++) {
    if(a>32 && a<36) continue;
    for(unsigned cmd=0;cmd<16;cmd++) io(a,cmd,0);
    io(a,1,0);
  }
  for(unsigned s=0;s<64;s++) {
    unsigned ch=s&31,scale=s&32 ? 10 : 1;
    io(32,11,s);
    assert(b.next-b.now==(s&32 ? 500 : 1000));
    for(unsigned n=0;n<1024;n++) {
      int sign=n&512 ? -1 : 1;
      b.mv[ch]=(int)((n&511)*scale)*sign;
      io(32,4,0);
      unsigned upper=io(32,12,0);
      assert(upper==((n>>8&1)|(n>>2&128)) || (n==512 && upper==0));
      b.mv[ch]=123;
      assert(io(32,12,0)==upper);
      assert(io(32,14,0)==(n&255));
    }
    io(32,11,s);
    assert(b.next-b.now==500);
    io(32,12,0); io(32,1,0);
    assert(!b.held && !b.running);
  }
  for(unsigned a=36;a<40;a++) for(unsigned wide=0;wide<2;wide++) {
    io(a,11,wide*32);
    for(unsigned n=0;n<1024;n++) {
      int mv=(int)(n&511)*(wide ? 10 : 1)*(n&512 ? -1 : 1);
      iskra_output *o=&b.out[a-36];
      int last=o->mv;
      io(a,8,(n>>8&1)|(n>>2&128));
      assert(o->mv==last);
      io(a,10,n&255);
      iskra_analog_advance(&b,999);
      assert(o->mv==last);
      iskra_analog_advance(&b,1);
      assert(o->mv==mv);
    }
    io(a,1,0);
  }
  assert(!fclose(vectors));
  assert(iskra_analog_io(&b,35,0,35).status==-1);
  assert(iskra_analog_io(&b,32,8,0).status==0);
  assert(iskra_analog_io(&b,36,12,0).status==0);
  for(unsigned i=0;i<4;i++) {
    unsigned a=36+i;
    b.loop[i]=i+1;
    iskra_analog_io(&b,a,11,32);
    iskra_analog_io(&b,a,8,129);
    iskra_analog_io(&b,a,10,44);
    iskra_analog_io(&b,32,11,32+i);
    iskra_analog_advance(&b,500);
    assert(b.sample==0);
    iskra_analog_advance(&b,500);
    assert(b.sample==0); /* 98 us sample precedes DAC settling at 100 us */
    iskra_analog_advance(&b,460);
    assert(iskra_analog_io(&b,32,12,0).data==129);
    assert(iskra_analog_io(&b,32,14,0).data==44);
  }
  puts("PASS all converter codes, holds, settling and four loopbacks");
}
