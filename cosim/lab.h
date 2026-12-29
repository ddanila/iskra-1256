/* Included by browser.c. The lab worker instantiates its own reactor.
 * Validate the complete candidate before touching the running image. */
#include "assembly.h"
#include "isa.h"
static iskra_unharvard card;
static uint8_t monitor[I_ROM], monitor_valid[I_ROM];
EXPORT(lab_monitor) uint8_t *lab_monitor(void) { return monitor; }
static char source[1024*1024];
static iskra_assembly candidate;
static uint8_t rom[I_ROM], provenance[I_ROM];
static uint32_t lines[I_ROM];

EXPORT(lab_source) char *lab_source(void) { return source; }
EXPORT(lab_capacity) unsigned lab_capacity(void) { return sizeof source; }
EXPORT(lab_error) const char *lab_error(void) { return candidate.error; }
EXPORT(lab_column) unsigned lab_column(void) { return candidate.error_column; }
EXPORT(lab_check) int lab_check(int wrap, int experimental) {
  return iskra_assemble_mode(&candidate,source,wrap,experimental);
}
EXPORT(lab_base) const uint8_t *lab_base(int use_trainer) { return use_trainer ? upper : image; }
EXPORT(lab_base_kind) const uint8_t *lab_base_kind(void) { return valid; }
EXPORT(lab_candidate) const uint8_t *lab_candidate(void) { return candidate.bytes; }
EXPORT(lab_mask) const uint8_t *lab_mask(void) { return candidate.kind; }
EXPORT(lab_mapping) const uint32_t *lab_mapping(void) { return candidate.line; }
EXPORT(lab_starts) const uint8_t *lab_starts(void) { return candidate.instruction; }
EXPORT(lab_origins) const uint16_t *lab_origins(void) { return candidate.origin; }
EXPORT(lab_checks) const uint8_t *lab_checks(void) { return candidate.check; }
EXPORT(lab_expected) const uint8_t *lab_expected(void) { return candidate.expected; }
EXPORT(lab_type) unsigned lab_type(unsigned i) { return i<candidate.count?candidate.symbols[i].type:0; }
EXPORT(lab_length) unsigned lab_length(unsigned i) { return i<candidate.count?candidate.symbols[i].length:0; }
EXPORT(lab_definition) unsigned lab_definition(unsigned i) { return i<candidate.count?candidate.symbols[i].line:0; }
EXPORT(lab_error_line) unsigned lab_error_line(void) { return candidate.error_line; }
EXPORT(lab_rom) const uint8_t *lab_rom(void) { return rom; }
EXPORT(lab_kind) const uint8_t *lab_kind(void) { return provenance; }
EXPORT(lab_lines) const uint32_t *lab_lines(void) { return lines; }
EXPORT(lab_ram) const uint8_t *lab_ram(void) { return cpu.ram; }
EXPORT(lab_symbol) const char *lab_symbol(unsigned i) {
  return i<candidate.count ? candidate.symbols[i].name : NULL;
}
EXPORT(lab_value) int lab_value(unsigned i) {
  return i<candidate.count ? candidate.symbols[i].value : 0;
}

/* The zones recorded since power-on, and the last ones that follow each other on tape.
 * The tape leaves their end when the program has recorded all of them. */
typedef struct { unsigned count, start, end; bool whole; } lab_recording;
static lab_recording recording;
EXPORT(lab_recorded) unsigned lab_recorded(void) { return recording.count; }
EXPORT(lab_recorded_start) unsigned lab_recorded_start(void) { return recording.start; }
EXPORT(lab_recorded_end) unsigned lab_recorded_end(void) { return recording.end; }
EXPORT(lab_recorded_whole) int lab_recorded_whole(void) { return recording.whole; }

EXPORT(lab_reset) void lab_reset(void) {
  memset(&recording,0,sizeof recording);
  pending = last_poll = 0;
  iskra_functional_init(&cpu, rom, provenance);
  cpu.ram_size = ram_bytes;
  cpu.printer = true;
  mount(0);
  iskra_screen_init(&screen);
}

/* 0 standalone, 1 stock read-only, 2 explicit overlay. */
static int aliases;
EXPORT(lab_load_mode) int lab_load_mode(unsigned mode, int use_trainer, int wrap, int experimental) {
  if (mode > 2 || !iskra_assemble_mode(&candidate, mode==1 ? "" : source, wrap, experimental)) return -1;
  const uint8_t *base = use_trainer ? upper : image;
  for (unsigned i=0;i<I_ROM;i++) {
    if (candidate.check[i] && (!mode || (!use_trainer && !valid[i]) ||
        candidate.expected[i]!=base[i])) return (int)i+1;
  }
  aliases = experimental;
  trainer = mode && use_trainer;
  for (unsigned i=0;i<I_ROM;i++) {
    lines[i] = candidate.line[i];
    rom[i] = lines[i] ? candidate.bytes[i] : mode ? base[i] : 0;
    provenance[i] = lines[i] ? (candidate.kind[i] ? 3 : 0) :
                    !mode ? 0 : trainer ? 1 : valid[i];
  }
  lab_reset();
  return 0;
}

EXPORT(lab_load) int lab_load(unsigned mode, int use_trainer, int wrap) {
  return lab_load_mode(mode,use_trainer,wrap,0);
}

EXPORT(lab_key) int lab_key(unsigned key) {
  if (!cpu.keys.armed || key>255 || (key & 127)>=ISKRA_RESET-1) return 0;
  press(key);
  return 1;
}

EXPORT(lab_step) int lab_step(void) {
  const bool writing = tape.writing;
  int result = iskra_functional_step(&cpu);
  if (writing && !tape.writing && tape.offset==256) {
    ++recording.count;
    if (tape.position-256!=recording.end) recording.start = tape.position-256;
    recording.end = tape.position;
    recording.whole = false;
  } else if (tape.position!=recording.end) recording.whole = recording.count!=0;
  if (result==ISKRA_F_WAIT && trainer && trainer_continue(&cpu,&last_poll))
    result = iskra_functional_step(&cpu);
  if (result==ISKRA_F_DISPLAY) iskra_screen_write(&screen,cpu.output);
  if (result==ISKRA_F_PRINT && pending<sizeof paper) paper[pending++] = cpu.output;
  return result;
}

EXPORT(lab_state) const uint32_t *lab_state(void) {
  static uint32_t state[32];
  uint32_t registers[] = {cpu.pc,cpu.acc,cpu.w1,cpu.w2,cpu.bank,cpu.page,cpu.address,
    cpu.sp,cpu.device,cpu.input,cpu.output,cpu.written,cpu.keys.armed,cpu.fault,
    (uint32_t)cpu.instructions,cpu.ram_size};
  memcpy(state,registers,sizeof registers);
  for (unsigned i=0;i<16;i++) state[16+i]=cpu.stack[i];
  return state;
}

EXPORT(lab_present) int lab_present(unsigned address) {
  return iskra_program_present(&cpu,address);
}
EXPORT(lab_byte) unsigned lab_byte(unsigned address) {
  return iskra_program_byte(&cpu,address);
}
static char decoded[64];
EXPORT(lab_decode) const char *lab_decode(unsigned addr) {
  if (addr>=I_ROM || !lab_present(addr)) return ".hole";
  unsigned next=iskra_next(addr,1);
  unsigned size=iskra_disassemble_mode(decoded,addr,lab_byte(addr),lab_byte(next),aliases);
  return size==2 && !lab_present(next) ? ".incomplete" : decoded;
}
EXPORT(lab_manual) const char *lab_manual(unsigned addr) {
  if (addr>=I_ROM || !lab_present(addr)) return "";
  const iskra_instruction *d=iskra_describe_extended(lab_byte(addr));
  if (!d) return "guarded";
  if (!aliases && iskra_semantic(lab_byte(addr))!=lab_byte(addr)) return "experimental";
  return d->manual;
}
EXPORT(lab_size) unsigned lab_size(unsigned addr) {
  if (addr>=I_ROM || !lab_present(addr)) return 1;
  const iskra_instruction *d=iskra_describe_extended(lab_byte(addr));
  return d ? d->size : 1;
}

/* Private lab instance only. Snapshot bytes never cross a project boundary.
 * Rebind all host pointers on restore. The worker saves tape contents separately. */
static struct {
  iskra_functional machine;
  iskra_unharvard card;
  bool attached;
  iskra_screen display;
  iskra_tape cassette;
  lab_recording recorded;
  uint64_t poll;
} checkpoint;

EXPORT(lab_snapshot_size) unsigned lab_snapshot_size(void) { return sizeof checkpoint; }
EXPORT(lab_snapshot) void *lab_snapshot(void) {
  checkpoint.machine = cpu;
  checkpoint.attached = cpu.card!=NULL;
  checkpoint.machine.card = NULL;
  if (cpu.card) {
    checkpoint.card = card;
    checkpoint.card.firmware = checkpoint.card.present = NULL;
  }
  checkpoint.machine.image = checkpoint.machine.valid = NULL;
  checkpoint.machine.tape = NULL;
  checkpoint.display = screen;
  checkpoint.cassette = tape;
  checkpoint.cassette.data = NULL;
  checkpoint.recorded = recording;
  checkpoint.poll = last_poll;
  return &checkpoint;
}
EXPORT(lab_restore) void lab_restore(void) {
  cpu = checkpoint.machine;
  if (checkpoint.attached) {
    card=checkpoint.card;
    card.firmware=image;
    card.present=valid;
    cpu.card=&card;
  }
  cpu.image = cpu.card ? monitor : rom;
  cpu.valid = cpu.card ? monitor_valid : provenance;
  tape = checkpoint.cassette;
  tape.data = media;
  cpu.tape = &tape;
  recording = checkpoint.recorded;
  screen = checkpoint.display;
  last_poll = checkpoint.poll;
  pending = 0;
}
/* The monitor loads the programs of a cassette of this many bytes, one after another.
 * Without a boot this is the size of one program, which lies in the ROM image. */
EXPORT(lab_unharvard) int lab_unharvard(unsigned length, int boot) {
  if (!length || length%256 || (!boot && length>ISKRA_CARD_SIZE)) return 0;
  card=(iskra_unharvard){.firmware=image,.present=valid};
  cpu.card=&card;
  memset(monitor_valid,1,8192);
  cpu.image=monitor;
  cpu.valid=monitor_valid;
  if (boot) return mount(length)==0;
  memcpy(card.bytes,rom+8192,length);
  memset(card.valid,1,length);
  cpu.pc=cpu.bank=8192;
  return 1;
}
EXPORT(lab_program) const uint8_t *lab_program(void) { return card.bytes; }
EXPORT(lab_program_valid) const uint8_t *lab_program_valid(void) { return card.valid; }

/* Private benchmark worker. Reproduce the CLI's two PRINT boundaries.
 * On entry source holds keyboard contacts. On success it holds CRT output
 * from the second PRINT through STOP. */
EXPORT(lab_p7_sample) double lab_p7_sample(unsigned count) {
  if (count>4096) return 0;
  iskra_functional_init(&cpu,image,valid);
  unsigned phase=0,key=0,out=0;
  uint64_t ticks=0;
  for (unsigned i=0;i<20000000;i++) {
    if (cpu.pc==0x20ed) {
      if (!phase) phase=1;
      else if (phase==2) { phase=3; cpu.continuous=false; }
    }
    if (cpu.pc==0x21e5) {
      if (phase==1) { phase=2; cpu.continuous=true; }
      else if (phase==2) ticks=cpu.ticks;
    }
    iskra_functional_result result=iskra_functional_step(&cpu);
    if (result==ISKRA_F_WAIT) {
      if (key==count) {
        source[out]=0;
        return phase==3 ? (double)ticks : 0;
      }
      if (!iskra_tap(&cpu,(uint8_t)source[key++])) return 0;
    } else if (result==ISKRA_F_DISPLAY) {
      if (phase==3 && out<4096) source[out++]=(char)cpu.output;
    } else if (result!=ISKRA_F_STEP) return 0;
  }
  return 0;
}
