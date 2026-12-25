#include "isa.h"
/* Native functional runner. stdin accepts 007-30 hex contacts. A suffix
 * +N presses ОСТАН after N displayed bytes following this contact.
 * stdout contains only bytes the firmware sent to device 5, command 9. */
#include "functional.h"
#include "trainer.h"
#include "rally.h"
#include "screen.h"
#include "adc.h"
#include "analog_fixture.h"
#include "daro.h"
#include "p12_trial.h"
#include "physical.h"
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "sample.h"
#include "journey_row.h"
#include "semantic.h"
#include "journey.h"
#include "transfer.h"
#include "contact_schedule.h"

enum { BUDGET = 20000000, HISTORY = 128 };

static int load(const char *path, uint8_t *bytes) {
  FILE *f = fopen(path, "rb");
  if (!f) { perror(path); return 0; }
  int ok = fread(bytes, 1, 16384, f) == 16384 && fgetc(f) == EOF;
  if (!ok) fprintf(stderr, "%s must have 16384 bytes\n", path);
  fclose(f);
  return ok;
}

static void press(iskra_keyboard *keys, unsigned key) {
  unsigned contact = 1 + (key & 127);
  if (key & 128) iskra_contact(keys, ISKRA_SHIFT, true);
  iskra_contact(keys, contact, true);
  iskra_contact(keys, contact, false);
  if (key & 128) iskra_contact(keys, ISKRA_SHIFT, false);
}

typedef struct {
  uint64_t step;
  uint16_t pc;
  uint8_t acc, w1, w2, page, sp;
} sample;

static void record(FILE *file, const uint8_t *rom, sample s) {
  fprintf(file,"%" PRIu64 ",%04x,%02x,%02x,%d,%d,%02x,%d\n",
          s.step,s.pc,rom[s.pc],s.acc,s.w1,s.w2,s.page,s.sp);
}

int main(int argc, char **argv) {
  uint8_t rom[16384], valid[16384];
  if (argc != 3 || !load(argv[1], rom) || !load(argv[2], valid)) return 2;
  iskra_functional m;
  iskra_functional_init(&m, rom, valid);
  const char *size = getenv("ISKRA_RAM_KIB");
  if (size) {
    unsigned kib = 0;
    char extra;
    if (sscanf(size, "%3u%c", &kib, &extra) != 1 ||
        !(kib == 4 || kib == 8 || kib == 16 || kib == 32 || kib == 48 || kib == 64)) {
      fprintf(stderr, "Expected ISKRA_RAM_KIB=4,8,16,32,48 or 64\n");
      return 2;
    }
    m.ram_size = kib * 1024;
  }
  static uint8_t media[1024 * 1024];
  iskra_tape tape = {.data=media, .capacity=sizeof media};
  iskra_p12 p12 = {0};
  tape.p12 = p12_settings(&p12);
  const char *input = getenv("ISKRA_TAPE_IN"), *output = getenv("ISKRA_TAPE_OUT");
  const char *model=getenv("ISKRA_TAPE_MODEL");
  if (model && !strcmp(model,"physical")) physical_open(&tape,input);
  else if (input) {
    FILE *f = fopen(input,"rb");
    if (!f) { perror(input); return 2; }
    tape.length = fread(media,1,sizeof media,f);
    bool ok = tape.length && (tape.p12 || !(tape.length % 256)) && fgetc(f)==EOF && !ferror(f);
    if (fclose(f) || !ok) {
      fprintf(stderr, "Expected %s up to 1 MiB\n", tape.p12 ? "a block" : "complete 256-byte zones");
      return 2;
    }
  }
  if (tape.p12 && ((!input && !output) || model || getenv("ISKRA_TAPE_PROTECT") ||
                  !getenv("ISKRA_TRAINER"))) {
    fprintf(stderr, "ISKRA_P12 needs trainer media and its own transport settings\n");
    return 2;
  }
  iskra_transport drive={.inserted=true,.protected_media=getenv("ISKRA_TAPE_PROTECT")!=NULL};
  if (model && !strcmp(model,"transport")) tape.drive=&drive;
  else if (!tape.physical && model && strcmp(model,"instant")) {
    fprintf(stderr,"Expected ISKRA_TAPE_MODEL=instant, transport or physical\n");
    return 2;
  }
  if (tape.physical || input || output) m.tape = &tape;
  iskra_analog converters={0};
  if(getenv("ISKRA_ANALOG_LOOP")) {
    if(getenv("ISKRA_ADC")) return 2;
    analog_fixture(&converters);
    analog_model(&converters);
    m.analog=&converters;
  }
  iskra_adc adc = {0};
  const char *capture = getenv("ISKRA_ADC");
  if (capture) {
    if (!strcmp(capture, "demo")) demo_adc(&adc);
    else {
      FILE *f = fopen(capture, "rb");
      if (!f) { perror(capture); return 2; }
      bool ok = fread(adc.bytes, 1, sizeof adc.bytes, f) == sizeof adc.bytes &&
                fgetc(f) == EOF && !ferror(f);
      if (fclose(f) || !ok) {
        fprintf(stderr, "Expected two 512-byte ADC blocks\n");
        return 2;
      }
    }
    m.adc = &adc;
  }
  uint8_t reads[16384] = {0};
  const char *coverage = getenv("ISKRA_COVERAGE");
  if (coverage) m.reads = reads;
  const char *path = getenv("ISKRA_TRACE");
  FILE *trace = path ? fopen(path, "w") : NULL;
  if (path && !trace) { perror(path); return 2; }
  if (trace) fputs("step,pc,op,a,w1,w2,page,sp\n",trace);
  bool tail = getenv("ISKRA_TAIL") != NULL;
  sample recent[HISTORY];
  uint64_t start = 0, count = 0;
  const char *frames_path = getenv("ISKRA_FRAMES");
  FILE *frames = frames_path ? fopen(frames_path, "wb") : NULL;
  if (frames_path && !frames) { perror(frames_path); return 2; }
  const char *spool = getenv("ISKRA_PRINTER");
  FILE *paper = spool ? fopen(spool, "wbx") : NULL;
  if (spool && !paper) { perror(spool); return 2; }
  m.printer = paper != NULL;
  iskra_daro daro = {0};
  m.daro = daro_settings(&daro, m.printer);
  iskra_screen screen;
  iskra_screen_init(&screen);
  unsigned until_stop = 0;
  unsigned emitted = 0;
  bool stopping = false;
  const bool trainer = getenv("ISKRA_TRAINER") != NULL;
  const char *flow_path = getenv("ISKRA_FLOW");
  FILE *flow = flow_path ? fopen(flow_path, "a") : NULL;
  static unsigned char roles[16384];
  unsigned char *edges = flow ? calloc(16384, 2048) : NULL;
  if (flow_path && (!flow || !edges)) return 2;
  const char *profile = getenv("ISKRA_PROFILE");
  static uint64_t counts[256][256];
  const char *samples=getenv("ISKRA_SAMPLES");
  FILE *vectors=samples ? fopen(samples,"w") : NULL;
  if (samples && (!vectors || !profile)) return 2;
  const char *loop_path=getenv("ISKRA_LOOPS");
  FILE *loops=loop_path ? fopen(loop_path,"w") : NULL;
  if(loop_path && (!loops || !vectors)) return 2;
  bool recording=false;
  static unsigned char seen[256][256];
  iskra_observation obs;
  const char *semantic=getenv("ISKRA_SEMANTIC");
  semantic_log log={.watch=-1,.previous=16384,.flag_writer=16384};
  if (semantic && getenv("ISKRA_ENTRIES")) {
    log.entries=fopen(getenv("ISKRA_ENTRIES"),"w");
    if (!log.entries) return 2;
  }
  if (semantic && getenv("ISKRA_INVOCATIONS")) {
    const char *entry=getenv("ISKRA_WATCH_ENTRY");
    if (entry) {
      char *end;
      long value=strtol(entry,&end,16);
      if (end==entry || *end || value<0 || value>=16384) return 2;
      log.watch=(int)value;
    }
    log.calls=fopen(getenv("ISKRA_INVOCATIONS"),"w");
    if (!log.calls) return 2;
  }
  journey chronology={0};
  if (getenv("ISKRA_JOURNEY")) {
    chronology.out=fopen(getenv("ISKRA_JOURNEY"),"w");
    if (!chronology.out || m.ram_size>sizeof chronology.ram) return 2;
    memcpy(chronology.ram,m.ram,m.ram_size);
  }
  transfer_log transfer={0};
  if (getenv("ISKRA_TRANSFER")) {
    if (!trainer) return 2;
    transfer.out=fopen(getenv("ISKRA_TRANSFER"),"w");
    if (!transfer.out) return 2;
  }
  /* A compact, ordered view of the trainer program and translation area.
   * Keep RAM masks and physical addresses from the functional bus observer. */
  const char *path_compute = getenv("ISKRA_COMPUTATION");
  FILE *compute = path_compute ? fopen(path_compute, "w") : NULL;
  if (path_compute && !compute) return 2;
  const char *path_runtime = getenv("ISKRA_RUNTIME");
  FILE *runtime = path_runtime ? fopen(path_runtime, "w") : NULL;
  if (path_runtime && !runtime) return 2;
  FILE *program = NULL;
  bool display_trace=false;
  const bool full_display=getenv("ISKRA_PROGRAM_COMPACT")==NULL;
  if (getenv("ISKRA_PROGRAM_TRACE")) {
    if (!trainer || !(program=fopen(getenv("ISKRA_PROGRAM_TRACE"),"w"))) return 2;
  }
  const char *rom_events = getenv("ISKRA_ROM_EVENTS");
  semantic_log bus = {0};
  if(vectors || semantic || chronology.out || transfer.out || program || rom_events) m.observe=&obs;
  unsigned irq=0,polls=0,blocked=0,requests=0,armed=0,consumed=0,idle5=0,other=0;
  uint64_t last_poll = 0;
  /* A complete prefix of a cold recording can end in a loop. Never
   * report it as a keyboard wait or change the normal per-key limit. */
  uint64_t record_end = 0;
  if (getenv("ISKRA_RECORD_STEPS")) {
    const char *value = getenv("ISKRA_RECORD_STEPS");
    if (!chronology.out || !*value || strspn(value,"0123456789") != strlen(value))
      return 2;
    record_end = strtoull(value, NULL, 10);
    if (!record_end || record_end > BUDGET) return 2;
  }
  int status = 1;
  const bool digit_probe = getenv("ISKRA_DIGIT_PROBE") != NULL;
  const bool rally = getenv("ISKRA_RALLY") != NULL;
  uint64_t active = 0;
  const size_t budget = getenv("ISKRA_LONG_RUN") ? 600000000 : BUDGET;
  for (;;) {
    iskra_functional_result result;
    if (record_end && m.instructions == record_end) {
      fprintf(stderr, "recording boundary after %" PRIu64 " instructions\n", record_end);
      status = 0;
      break;
    }
    check_interrupt(m.instructions,&stopping);
    if (stopping && m.keys.armed) {
      press(&m.keys, 0x4e);
      irq+=m.keys.request;
      stopping = false;
    }
    if (m.instructions - start >= budget) result = ISKRA_F_LIMIT;
    else if (rally && !stopping && !until_stop && interrupt_idle(&m,active))
      result = ISKRA_F_WAIT;
    else if (tape.physical || digit_probe || trace || stopping || interrupt_at || profile || flow || rally || semantic || rom_events || chronology.out || transfer.out || program || compute || runtime) {
      if (trace && m.pc < 16384 && valid[m.pc]) {
        sample s = {m.instructions,m.pc,m.acc,m.w1,m.w2,m.page,m.sp};
        if (tail) recent[count++ % HISTORY] = s;
        else record(trace,rom,s);
      }
      /* Sample before, count only after retirement. A blocked poll may
       * enter step() repeatedly at the same instruction count. */
      uint64_t before = m.instructions;
      unsigned pc = m.pc, acc = m.acc, page = m.page, address = m.address;
      bool w1 = m.w1, w2 = m.w2;
      boundary b={0};
      unsigned old=0;
      if(vectors) { b=snapshot(&m); old=old_byte(&m); }
      unsigned input_state=semantic_state(&m), old_sp=m.sp;
      if (compute && display_trace && (
          pc==0x39ff || pc==0x3952 || pc==0x3acf || pc==0x3a46 || pc==0x3a48 ||
          pc==0x0705 || pc==0x3f7c || pc==0x3b9a || pc==0x3c96 ||
          pc==0x3a00 || pc==0x3a23 || pc==0x3a17 || pc==0x3af7)) {
        fprintf(compute,"%" PRIu64 " %04x %02x %04x %04x %04x ",before+1,pc,acc,
                (m.ram[0x6a]<<8)|m.ram[0x6b],m.stack[m.sp],m.stack[(m.sp+15)&15]);
        for(int i=7;i>=0;--i) fprintf(compute,"%02x",m.ram[i]);
        fprintf(compute,"%02x ",m.ram[0x22]);
        for(int i=15;i>=8;--i) fprintf(compute,"%02x",m.ram[i]);
        fprintf(compute,"%02x %02x %02x %02x %02x %02x %02x %02x %d\n",
                m.ram[0x23],m.ram[0x42],m.ram[0x5b],m.ram[0x1d],m.ram[0x44],
                m.ram[0x3a],m.ram[0x4e],m.ram[0x18],w1);
      }
      // Stop after the first invalid packed input. The functional result
      // is a search observation only, never a circuit expectation.
      bool witness=false;
      if(digit_probe && pc<sizeof rom && valid[pc] && (rom[pc]==0x35 || rom[pc]==0x36)) {
        unsigned offset=acc&7, src=(acc&8 ? 8 : 16)+offset;
        for(unsigned i=0;i<8-offset;i++) {
          unsigned a=m.ram[i], b=m.ram[src+i];
          if(a>=160 || (a&15)>9 || b>=160 || (b&15)>9) witness=true;
        }
        if(witness) {
          fprintf(stderr,"digit %" PRIu64 " %04x %02x %02x ",before,pc,rom[pc],acc);
          for(int i=0;i<24;i++) fprintf(stderr,"%02x",m.ram[i]);
        }
      }
      result = iskra_functional_step(&m);
      if (rom_events) {
        /* Use only CPU observations. The audit derives these addresses
         * separately from the instruction width and accumulator. */
        for (unsigned j = 0; j < obs.count; ++j) {
          const iskra_access *a = &obs.access[j];
          if (a->kind > ISKRA_LOOKUP) continue;
          unsigned tag = "OAL"[a->kind];
          if (before == m.instructions) tag += 32;
          observe_event(&bus, pc, tag, a->address, a->present ? a->value : 0,
                        (unsigned)before + 1);
        }
      }
      if(tape.physical && before!=m.instructions) physical_retire(rom[pc]);
      if(witness) {
        if(m.instructions!=before+1) return 2;
        fprintf(stderr," ");
        for(int i=0;i<8;i++) fprintf(stderr,"%02x",m.ram[i]);
        fprintf(stderr," %d%d\n",m.w1,m.w2);
        return 0;
      }
      /* Sample complete pointer pairs at trainer instruction boundaries.
       * Keep the incoming W2 and actual branch destination for limit checks. */
      if (runtime && display_trace && m.instructions!=before && (
          pc==0x20c1 || pc==0x2168 || pc==0x225a || pc==0x20ed || pc==0x2639 ||
          pc==0x3b9a || pc==0x3ca6 || pc==0x3623 || pc==0x3a00 || pc==0x3a11 ||
          pc==0x3a17 || pc==0x331c || pc==0x3af7 ||
          (pc==0x2133 && m.stack[m.sp]==0x2230)))
        fprintf(runtime,"%" PRIu64 " %04x %04x %d %04x %04x %04x %04x\n",
                m.instructions,pc,m.pc,w2,(m.ram[0x66]<<8)|m.ram[0x67],
                (m.ram[0x6c]<<8)|m.ram[0x6d],m.stack[m.sp],m.stack[(m.sp+15)&15]);
      if (program && m.instructions!=before) {
        for (unsigned i=0; i<obs.count; ++i) {
          iskra_access a=obs.access[i];
          if (!a.present || (a.kind!=ISKRA_RAM_READ && a.kind!=ISKRA_RAM_WRITE) ||
              (!display_trace && a.address<0xa8) || a.address>=0x1000) continue;
          fprintf(program,"%" PRIu64 " %04x %c %04x %02x %02x %04x %04x %04x %04x",
                  m.instructions,pc,a.kind==ISKRA_RAM_WRITE?'W':'R',a.address,a.value,a.mask,
                  (m.ram[0x74]<<8)|m.ram[0x75],
                  m.stack[m.sp],m.stack[(m.sp+15)&15],m.stack[(m.sp+14)&15]);
          /* Before the lower-bound subtraction, preserve the packed operand. */
          if (pc==0x3a6f && a.kind==ISKRA_RAM_WRITE) {
            fprintf(program," %02x:",m.ram[0x5b]);
            for (int j=7;j>=2;--j) fprintf(program,"%02x",m.ram[j]);
            fprintf(program,"%02x",m.ram[0x22]);
          }
          fputc('\n',program);
        }
      }
      if (transfer.out && m.instructions!=before) transfer_step(&transfer,&m,pc,input_state,old_sp);
      if (chronology.out && m.instructions!=before) journey_step(&chronology,&m,pc,input_state,old_sp);
      if (semantic && m.instructions!=before) semantic_step(&log,&m,pc,input_state,old_sp);
      if(vectors) {
        if(rom[pc]==I_POLL) {
          if(m.instructions==before) blocked++;
          else { polls++; requests+=b.request; }
        }
        armed+=!b.armed && m.keys.armed;
        consumed+=b.request && !m.keys.request;
        if(trainer && result==ISKRA_F_WAIT && m.pc==0x0f10 && m.keys.armed) {
          if(last_poll && m.instructions-last_poll==5) idle5++; else other++;
        }
      }
      if (flow && m.instructions != before) {
        unsigned op = iskra_semantic(rom[pc]);
        roles[pc] |= 1;
        if (iskra_operand(op) || op == I_DISPATCH) roles[iskra_next(pc, 1)] |= 2;
        if (op == I_TABLE) roles[(pc & 0x3f00) | acc] |= 4;
        if (op == I_DISPATCH) roles[iskra_next(pc, 2 + acc)] |= 4;
        if (m.pc < 16384 && (op < I_XOR || op == I_RET || (op >= I_BNW1 && op <= I_DISPATCH))) {
          unsigned index = pc * 2048 + m.pc / 8, flag = 1u << (m.pc & 7);
          if (!(edges[index] & flag)) fprintf(flow,"E %u %u\n",pc,m.pc);
          edges[index] |= flag;
        }
      }
      if (profile && m.instructions != before) {
        unsigned op = iskra_semantic(rom[pc]), detail = 0;
        if (op < 0x20 || op == 0x3b) detail = (pc ^ m.pc) >> 13;
        else if (op >= 0x2c && op <= 0x2e)
          detail = op == 0x2c ? !w1 : op == 0x2d ? w1 : w2;
        else if (op == 0x26 || op == 0x30) detail = acc;
        else if (op == 0x35 || op == 0x36) detail = acc;
        else if (op >= 0x58 && op <= 0x5f) detail = address >> 8;
        else if (op >= 0x40) detail = page;
        ++counts[rom[pc]][detail];
        if(vectors) {
          unsigned flag=1u<<(2*w1+w2);
          if(!(seen[rom[pc]][detail]&flag)) {
            seen[rom[pc]][detail]|=flag;
            dump_sample(vectors,b,&m,result,old);
            /* Record a continuous real suffix through RET, including
             * intervening instructions omitted by the sample filter. */
            if(loops && op==I_BCDSUB && pc==(trainer ? 0x7a1 : 0x1125)) {
              if(!recording) fputs("@\n",loops);
              recording=true;
            }
          }
        }
      }
      if(recording && m.instructions!=before) {
        dump_sample(loops,b,&m,result,old);
        if(rom[pc]==I_RET) recording=false;
      }
    } else result = iskra_functional_run(&m, budget - (size_t)(m.instructions - start));
    if (result == ISKRA_F_STEP) continue;
    if (result == ISKRA_F_PRINT) {
      if (!paper || fputc(m.output, paper) == EOF) return 2;
      continue;
    }
    if (result == ISKRA_F_DISPLAY) {
      putchar(m.output);
      active = m.instructions;
      ++emitted;
      iskra_screen_write(&screen,m.output);
      if (until_stop && !--until_stop) stopping = true;
      continue;
    }
    if (result == ISKRA_F_WAIT && m.keys.armed) {
      if (frames) {
        fprintf(frames,"%u %u %u %u %u %u\n",emitted,screen.width,screen.height,
                screen.x,screen.y,screen.bells);
        for (int i=0; i<screen.height; ++i)
          if (fwrite(screen.cells[i],1,screen.width,frames)!=screen.width) return 2;
      }
      if (trainer && trainer_continue(&m, &last_poll)) continue;
      unsigned key;
      char token[40];
      if (paper && fflush(paper)) return 2;
      fflush(stdout);
      if (until_stop || stopping || interrupt_at) {
        fprintf(stderr,"scheduled stop missed\n");
        break;
      }
      if (scanf("%39s", token) == EOF) {
        status = 0;
        fprintf(stderr,"keyboard wait %04x after %" PRIu64 " instructions\n",m.pc,m.instructions);
        break;
      }
      if (trainer && m.pc==0x0f10 && !strcmp(token,"reset")) {
        if (chronology.out) fputs("K reset\n",chronology.out);
        trainer_reset(&m);
        last_poll = log.phase = 0;
        log.previous = log.flag_writer = 16384;
        for (int i=0; i<16; ++i) {
          free(log.active[i].before);
          log.active[i]=(invocation){0};
          log.valid[i]=false;
        }
        active = start = m.instructions;
        continue;
      }
      if (!parse_contact(token,trainer,m.instructions,&key,&until_stop)) return 2;
      if ((key & 127) >= ISKRA_RESET-1) return 2;
      if (!log.phase) log.phase=1;
      if (key==(trainer?0x4d:0x4c)) log.phase=2;
      if (trainer && key==0x53) log.phase=3;
      if (chronology.out) fprintf(chronology.out,"K %u\n",key);
      display_trace=full_display && key==0x53;
      if (program) fprintf(program,"K %02x\n",key);
      press(&m.keys,key);
      irq+=m.keys.request;
      active = start = m.instructions;
      continue;
    }
    const char *why = result == ISKRA_F_HOLE ? "unknown P7 byte" :
                      result == ISKRA_F_ALIAS_PAGE ? "invalid DISPATCH.38 page" :
                      result == ISKRA_F_ALIAS_DIGIT ? "invalid alias BCD digit" :
                      result == ISKRA_F_OPCODE ? "unsupported opcode" :
                      result == ISKRA_F_STACK ? "missing return address" :
                      result == ISKRA_F_LIMIT ? "instruction limit" : "unarmed keyboard";
    fprintf(stderr,"%s pc=%04x fault=%04x after %" PRIu64 " instructions\n",
            why,m.pc,m.fault,m.instructions);
    break;
  }
  if (transfer.out && !transfer_save(&transfer,m.tape)) return 2;
  if (chronology.out && (ferror(chronology.out) || fclose(chronology.out))) return 2;
  if (rom_events && !semantic_save(&bus,rom_events)) return 2;
  if (semantic && !semantic_save(&log,semantic)) return 2;
  if (trace && tail) {
    fprintf(stderr,"registers pc=%04x acc=%02x page=%02x sp=%d w1=%d w2=%d B=",
            m.pc,m.acc,m.page,m.sp,m.w1,m.w2);
    for (int i=0x18; i<0x30; ++i) {
      if (i==0x20) fputs(" R=",stderr);
      fprintf(stderr,"%02x",m.ram[i]);
    }
    fputc('\n',stderr);
  }
  if (flow) {
    for (unsigned i=0; i<16384; i++)
      if (roles[i]) fprintf(flow,"R %u %u\n",i,roles[i]);
    free(edges);
    if (fclose(flow)) return 2;
  }
  if(loops && (fclose(loops) || recording)) return 2;
  if(vectors) {
    fprintf(vectors,"@ %u %u %u %u %u %u %u %u\n",polls,blocked,requests,armed,consumed,idle5,other,irq);
    if(fclose(vectors)) return 2;
  }
  if (profile && !status) {
    FILE *f = fopen(profile, "w");
    if (!f) { perror(profile); return 2; }
    for (unsigned op = 0; op < 256; ++op)
      for (unsigned i = 0; i < 256; ++i)
        if (counts[op][i]) fprintf(f, "%02x %02x %" PRIu64 "\n", op, i, counts[op][i]);
    if (fclose(f)) return 2;
  }
  if (paper && fclose(paper)) return 2;
  if (frames && fclose(frames)) return 2;
  if (coverage) {
    FILE *f = fopen(coverage,"w");
    if (!f) { perror(coverage); return 2; }
    for (unsigned i=0; i<sizeof reads; ++i)
      if (valid[i]==2 && reads[i]) fprintf(f,"%04x\n",i);
    if (fclose(f)) return 2;
  }
  if (tail && trace)
    for (uint64_t i=count>HISTORY ? count-HISTORY : 0; i<count; ++i)
      record(trace,rom,recent[i % HISTORY]);
  if (m.tape && tape.drive)
    fprintf(stderr,"005-33 virtual_us=%" PRIu64 " starts=%u stops=%u position=%zu length=%zu\n",
            drive.elapsed_us,drive.starts,drive.stops,tape.position,tape.length);
  if(tape.physical) physical_close(status ? NULL : output);
  if (!status && output && tape.length) {
    FILE *f = fopen(output,"wbx");
    if (!f) { perror(output); return 2; }
    size_t written = fwrite(media,1,tape.length,f);
    if (fclose(f) || written != tape.length) return 2;
  }
  if (program && fclose(program)) return 2;
  if (runtime && fclose(runtime)) return 2;
  if (compute && fclose(compute)) return 2;
  return status;
}
