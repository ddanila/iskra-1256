/* HH+N schedules contact 4E after N display bytes. The trainer's CHAR
 * mode can run without output. HH@6000 requests the same contact after
 * one paced browser slice, measured from the preceding key press. */
#include <stdbool.h>
#include <stdio.h>
#include <stdint.h>

static uint64_t interrupt_at;

static bool parse_contact(const char *token, bool trainer, uint64_t retired,
                          unsigned *key, unsigned *display) {
  char extra;
  unsigned delay;
  if (sscanf(token,"%2x%c",key,&extra)==1) return true;
  if (sscanf(token,"%2x+%9u%c",key,display,&extra)==2) return true;
  if (trainer && sscanf(token,"%2x@%9u%c",key,&delay,&extra)==2 && delay==6000) {
    interrupt_at=retired+delay;
    return true;
  }
  return false;
}

static void check_interrupt(uint64_t retired, bool *stopping) {
  if (interrupt_at && retired>=interrupt_at) {
    interrupt_at=0;
    *stopping=true;
  }
}
