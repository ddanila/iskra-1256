#include "analog.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>

static FILE *vectors;
static void step(iskra_analog *b, bool reset, int mv) {
  if(reset) iskra_analog_io(b,32,1,0);
  else {
    b->mv[b->active&31]=mv;
    iskra_analog_advance(b,b->next-b->now);
  }
  fprintf(vectors,"%u %u %u %u %d %u %u %u %u %u\n",reset,b->held,
          b->model==ISKRA_ADC_SAR_TOLERANCE,b->selector,mv,b->active,
          b->phase,b->partial,b->sample,b->trial);
}

static int edge(void *arg,unsigned channel,uint64_t time) {
  assert(channel==3);
  return time<*(uint64_t *)arg ? -300 : 15;
}

static void timing(void) {
  uint64_t change=701;
  iskra_analog b={.installed=3,.model=ISKRA_ADC_SAR,.voltage=edge,.context=&change};
  iskra_analog_io(&b,32,11,3);
  iskra_analog_advance(&b,700); // phase 5 kept 256
  assert(b.partial==768 && b.trial==384);
  iskra_analog_advance(&b,299);
  assert(!b.sample);
  iskra_analog_advance(&b,1);
  assert(b.sample==768);
  assert(iskra_analog_io(&b,32,12,0).data==129);
  iskra_analog_advance(&b,960);
  assert(b.sample==768 && b.partial==15);
  assert(iskra_analog_io(&b,32,12,0).data==129);
  assert(!iskra_analog_io(&b,32,14,0).data);
  iskra_analog_advance(&b,480);
  assert(b.sample==15);
  b.loop[3]=1;
  iskra_analog_io(&b,36,10,127);
  iskra_analog_advance(&b,1440);
  assert(b.sample==127 && !b.out[0].due);
  iskra_analog_io(&b,32,1,0);
  iskra_analog_advance(&b,9000);
  assert(!b.running && !b.sample && !b.trial);
  b.voltage=NULL;
  b.mv[0]=-256;
  b.mv[31]=2555;
  iskra_analog_io(&b,32,11,0);
  iskra_analog_advance(&b,580);
  iskra_analog_io(&b,32,11,63);
  iskra_analog_advance(&b,420);
  assert(b.active==0 && b.sample==768);
  iskra_analog_advance(&b,480);
  assert(b.active==63 && b.sample==255);
  b.model=ISKRA_ADC_SAR_TOLERANCE;
  iskra_analog_advance(&b,480);
  assert(b.sample==256);
}

static void traces(unsigned tolerance, unsigned wide) {
  iskra_analog b={.installed=1,.model=tolerance ? ISKRA_ADC_SAR_TOLERANCE : ISKRA_ADC_SAR};
  unsigned q=wide ? 10 : 1;
  step(&b,true,0);
  iskra_analog_io(&b,32,11,wide*32);
  for(int n=-512;n<=512;n++) {
    int mv=n*(int)q;
    for(int p=0;p<16;p++) step(&b,false,mv);
    assert(b.sample==iskra_quantize(mv,q));
    if(n==-512) assert(b.now==(wide?500:1000));
  }
  unsigned seed=1256;
  for(unsigned i=0;i<4096;i++) {
    seed=1664525u*seed+1013904223u;
    if(i%139==0) step(&b,true,0);
    if(!b.running || i%23==0) iskra_analog_io(&b,32,11,seed>>16);
    if(i%29==0) iskra_analog_io(&b,32,12,0);
    if(i%29==21) iskra_analog_io(&b,32,14,0);
    step(&b,false,(int)(seed%10001)-5000);
  }
}

// stdin: profile, range, 16 phase-end voltages. Independent conversions.
static void measure(void) {
  unsigned model,wide;
  while(scanf("%u %u",&model,&wide)==2) {
    iskra_analog b={.installed=1,.model=model};
    iskra_analog_io(&b,32,11,wide*32);
    for(unsigned p=0;p<16;p++) {
      if(scanf("%d",&b.mv[0])!=1) exit(2);
      iskra_analog_advance(&b,p ? 30 : (wide ? 50 : 550));
      printf("%u %u %u ",b.trial,b.partial,b.sample);
    }
    puts("");
  }
}

int main(int argc,char **argv) {
  (void)argv;
  if(argc>1) { measure(); return 0; }
  vectors=fopen("build/fidelity/phases.txt","w");
  assert(vectors);
  timing();
  for(unsigned t=0;t<2;t++) for(unsigned w=0;w<2;w++) traces(t,w);
  return fclose(vectors);
}
