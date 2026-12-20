#ifndef ISKRA_PHYSICAL_H
#define ISKRA_PHYSICAL_H
#include "cassette.h"
#include "isa.h"
#include <stdio.h>
#include <stdlib.h>
#include <inttypes.h>

/* Retire on the table 1 timeline in both runners. The bus call is at
 * instruction entry. IO uses the answered minimum, decimal the lower bound.
 * No conversion of the research CPU's service edges to wall time. */
static inline unsigned physical_ns(unsigned opcode) {
  unsigned op=iskra_semantic(opcode);
  static const unsigned short page[32]={
    28,28,28,26,34,32,34,13,13,16,0,0,28,28,28,28,
    40,13,0,0,0,63,63,0,0,0,0,16,0,0,0,13};
  if(op<32) return 2600;
  if(op<64) return page[op-32]*100;
  if((op&248)==104) return 1300;
  if((op&248)==120 || (op>=128 && (op&8) && (op&48))) return op>=192 ? 3600 : 4000;
  return 2000;
}
static iskra_drive005 unit;
static FILE *vectors,*bus;
static unsigned speed_percent=100;

static void physical_trace(const iskra_p12_board *b,unsigned event,unsigned arg,unsigned reply,void *context) {
  (void)context;
  /* Coalesce consecutive side-effect-free polls between pin edges. */
  static unsigned previous=~0u;
  if(vectors && (previous!=event || (event!=4 && event!=15))) fprintf(vectors,"%" PRIu64 " %x %x %x %x %x %x %x %x %x %x %x %x %x %x\n",
    b->now,event,arg,reply,b->rg1,b->rg2,b->count,b->divider,b->request,b->status,b->write_n,iskra_p12_marker(b),iskra_p12_controls(b->motion),b->d6_1,b->d6_2);
  previous=event;
  if(bus && event<16 && (event!=15 && (event!=4 || reply>>8!=1)))
    fprintf(bus,"%" PRIu64 " %x %02x %x %02x\n",b->now,event,arg,reply>>8,reply&255);
}
static FILE *physical_file(const char *path,const char *mode) {
  FILE *f=fopen(path,mode);
  if(!f) {perror(path); exit(2);}
  return f;
}
static void physical_open(iskra_tape *t,const char *input) {
  enum { CAPACITY=2000000 };
  if(t->p12) {fprintf(stderr,"Choose physical or ISKRA_P12\n"); exit(2);}
  iskra_flux *points=calloc(CAPACITY,sizeof(*points));
  if(!points) exit(2);
  iskra_drive_init(&unit,points,CAPACITY,1800ULL*1000*P12_MS);
  if(input) {
    FILE *f=physical_file(input,"r");
    uint64_t end,pos;
    unsigned mask;
    if(fscanf(f,"P12/1 %" SCNu64,&end)!=1 || !end || end>3600000*P12_MS) goto bad;
    unit.end=end;
    int n;
    while((n=fscanf(f," %" SCNu64 " %u",&pos,&mask))==2) {
      if(!mask || mask>3 || pos>=end || unit.count==CAPACITY ||
         (unit.count && points[unit.count-1].position>=pos)) goto bad;
      points[unit.count++]=(iskra_flux){pos,mask};
    }
    if(n!=EOF || ferror(f) || fclose(f)) goto bad;
  }
  if(getenv("ISKRA_P12_VECTORS")) vectors=physical_file(getenv("ISKRA_P12_VECTORS"),"wx");
  if(getenv("ISKRA_P12_BUS")) bus=physical_file(getenv("ISKRA_P12_BUS"),"wx");
  unit.board.trace=physical_trace;
  uint8_t unused;
  iskra_p12_event(&unit.board,P12_RESET,0,&unused);
  iskra_p12_event(&unit.board,P12_SENSE,P12_READY,&unused);
  const char *profile=getenv("ISKRA_005");
  if(profile && !strcmp(profile,"base")) unit.pulse_ns=210000;
  else if(profile && strcmp(profile,"01") && strcmp(profile,"02")) goto bad;
  if(getenv("ISKRA_CPU_PERCENT")) {
    speed_percent=atoi(getenv("ISKRA_CPU_PERCENT"));
    if(speed_percent<50 || speed_percent>200) goto bad;
  }
  iskra_drive_insert(&unit,true,getenv("ISKRA_TAPE_PROTECT")!=NULL);
  t->physical=&unit;
  return;
bad:
  fprintf(stderr,"Invalid physical tape or drive configuration\n");
  exit(2);
}
static void physical_close(const char *output) {
  iskra_drive_advance(&unit,unit.time);
  iskra_drive_erase(&unit,iskra_drive_position(&unit,unit.time),true);
  if(unit.overflow || (vectors && fclose(vectors)) || (bus && fclose(bus))) exit(2);
  if(output) {
    FILE *f=physical_file(output,"wx");
    fprintf(f,"P12/1 %" PRIu64 "\n",unit.end);
    for(size_t i=0;i<unit.count;i++)
      fprintf(f,"%" PRIu64 " %u\n",unit.points[i].position,unit.points[i].mask);
    if(fclose(f)) exit(2);
  }
  free(unit.points);
}
static inline void physical_retire(unsigned op) {
  unit.time+=physical_ns(op)*speed_percent/100;
}
#endif
