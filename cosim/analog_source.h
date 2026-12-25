/* A free-running, uniformly sampled source. Time zero is CPU startup.
 * Input rows are signed millivolts, held until the next sample. */
#ifndef ISKRA_ANALOG_SOURCE_H
#define ISKRA_ANALOG_SOURCE_H
typedef struct {
  uint64_t start;
  unsigned hz,count;
  int *levels;
} voltage_source;

static voltage_source wave;
static bool loader_trace;
static uint64_t loader_ticks;
static unsigned loader_acc;

static void loader_open(void) {
  const char *path=getenv("ISKRA_VOLTAGE");
  const char *raw=getenv("ISKRA_ADC_CONTROL");
  loader_trace=getenv("ISKRA_LOADER_TRACE")!=NULL;
  if(raw) {
    if(path || analog || converters.installed) exit(2);
    FILE *f=fopen(raw,"rb");
    if(!f || fread(adc.bytes[0],1,512,f)!=512 || fgetc(f)!=EOF || fclose(f)) exit(2);
    analog=true;
  }
  if(!path) return;
  if(analog || converters.installed) exit(2);
  FILE *f=fopen(path,"r");
  if(!f || fscanf(f,"MV1 %" SCNu64 " %u %u",&wave.start,&wave.hz,&wave.count)!=3 ||
     !wave.hz || wave.hz>10000000 || !wave.count || wave.count>4000000) exit(2);
  wave.levels=calloc(wave.count,sizeof(int));
  if(!wave.levels) exit(2);
  for(unsigned i=0;i<wave.count;i++)
    if(fscanf(f,"%d",&wave.levels[i])!=1 || wave.levels[i]<-5000 || wave.levels[i]>5000) exit(2);
  char extra;
  if(fscanf(f," %c",&extra)==1 || fclose(f)) exit(2);
  converters.installed=1;
}

/* The longest retirement is shorter than one conversion period.
 * Stage the external level for the next completion, including while held. */
static void loader_retire(unsigned pc,unsigned op,unsigned acc,unsigned w1,
                          unsigned device,unsigned out,unsigned in) {
  if(loader_trace && op==I_IO && (device==32 || (device&127)==8))
    printf("I %" PRIu64 " %04x %u %u %u %u %u %u\n",loader_ticks,pc,device,
           loader_acc,out,acc,in,w1);
  loader_ticks+=iskra_duration(op,loader_acc,w1==2);
  loader_acc=acc;
  if(wave.levels && converters.running) {
    uint64_t time=converters.next;
    uint64_t index=time>=wave.start ? (time-wave.start)*wave.hz/10000000 : wave.count;
    converters.mv[0]=index<wave.count ? wave.levels[index] : 0;
  }
}
#endif
