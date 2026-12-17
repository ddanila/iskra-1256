/* Included by browser.c. The lab worker instantiates its own reactor.
 * Validate the complete candidate before touching the running image. */
#include "assembly.h"
#include "isa.h"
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

EXPORT(lab_reset) void lab_reset(void) {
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
  int result = iskra_functional_step(&cpu);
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

static char decoded[64];
EXPORT(lab_decode) const char *lab_decode(unsigned addr) {
  if (addr>=I_ROM || !provenance[addr]) return ".hole";
  unsigned next=iskra_next(addr,1);
  unsigned size=iskra_disassemble_mode(decoded,addr,rom[addr],rom[next],aliases);
  return size==2 && !provenance[next] ? ".incomplete" : decoded;
}
EXPORT(lab_manual) const char *lab_manual(unsigned addr) {
  if (addr>=I_ROM || !provenance[addr]) return "";
  const iskra_instruction *d=iskra_describe_extended(rom[addr]);
  if (!d) return "guarded";
  if (!aliases && iskra_semantic(rom[addr])!=rom[addr]) return "experimental";
  return d->manual;
}
EXPORT(lab_size) unsigned lab_size(unsigned addr) {
  if (addr>=I_ROM || !provenance[addr]) return 1;
  const iskra_instruction *d=iskra_describe_extended(rom[addr]);
  return d ? d->size : 1;
}
