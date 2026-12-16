/* Native functional runner. stdin accepts 007-30 key codes as hex, stdout
 * contains only bytes the firmware sent to device 5 with command 9. */
#include "functional.h"
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>

static int load(const char *path, uint8_t *bytes) {
  FILE *f = fopen(path, "rb");
  if (!f) { perror(path); return 0; }
  int ok = fread(bytes, 1, 16384, f) == 16384 && fgetc(f) == EOF;
  if (!ok) fprintf(stderr, "%s must have 16384 bytes\n", path);
  fclose(f);
  return ok;
}

int main(int argc, char **argv) {
  uint8_t rom[16384], valid[16384];
  if (argc != 3 || !load(argv[1], rom) || !load(argv[2], valid)) return 2;
  iskra_functional m;
  iskra_functional_init(&m, rom, valid);
  const char *path = getenv("ISKRA_TRACE");
  FILE *trace = path ? fopen(path, "w") : NULL;
  if (path && !trace) { perror(path); return 2; }
  if (trace) fputs("step,pc,op,a,w1,w2,page,sp\n",trace);
  uint64_t start = 0;
  for (;;) {
    iskra_functional_result result;
    if (m.instructions - start >= 5000000) result = ISKRA_F_LIMIT;
    else if (trace) {
      if (m.pc < 16384 && valid[m.pc])
        fprintf(trace,"%" PRIu64 ",%04x,%02x,%02x,%d,%d,%02x,%d\n",
                m.instructions,m.pc,rom[m.pc],m.acc,m.w1,m.w2,m.page,m.sp);
      result = iskra_functional_step(&m);
    } else result = iskra_functional_run(&m, 5000000 - (size_t)(m.instructions - start));
    if (result == ISKRA_F_STEP) continue;
    if (result == ISKRA_F_DISPLAY) {
      putchar(m.output);
      continue;
    }
    if (result == ISKRA_F_WAIT && m.keys.armed) {
      unsigned key;
      fflush(stdout);
      int parsed = scanf("%x", &key);
      if (parsed == EOF) {
        fprintf(stderr,"keyboard wait %04x after %" PRIu64 " instructions\n",m.pc,m.instructions);
        return 0;
      }
      if (!parsed || key > 255 || (key & 127) >= ISKRA_RESET-1) return 2;
      unsigned contact = 1 + (key & 127);
      if (key & 128) iskra_contact(&m.keys, ISKRA_SHIFT, true);
      iskra_contact(&m.keys, contact, true);
      iskra_contact(&m.keys, contact, false);
      if (key & 128) iskra_contact(&m.keys, ISKRA_SHIFT, false);
      start = m.instructions;
      continue;
    }
    const char *why = result == ISKRA_F_HOLE ? "unknown P7 byte" :
                      result == ISKRA_F_OPCODE ? "unsupported opcode" :
                      result == ISKRA_F_STACK ? "missing return address" :
                      result == ISKRA_F_LIMIT ? "instruction limit" : "unarmed keyboard";
    fprintf(stderr,"%s pc=%04x fault=%04x after %" PRIu64 " instructions\n",
            why,m.pc,m.fault,m.instructions);
    return 1;
  }
}
