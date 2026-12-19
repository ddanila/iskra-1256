#ifndef ISKRA_DARO_H
#define ISKRA_DARO_H

#include "functional.h"
#include "device_option.h"

/* Specify how many busy replies precede completion after a reset
 * and a byte, followed by the paper-out input. No time units. */
static iskra_daro *parse_daro(iskra_daro *d, bool attached, const char *config) {
  if (!config) return NULL;
  unsigned fault;
  if (!attached || !read_device_field(&config, &d->reset_polls, ',') ||
      !read_device_field(&config, &d->byte_polls, ',') ||
      !read_device_field(&config, &fault, '\0') || fault > 1) {
    fprintf(stderr, "Expected printer and ISKRA_DARO=reset,byte,paper_out\n");
    exit(2);
  }
  d->paper_out = fault;
  return d;
}

static inline iskra_daro *daro_settings(iskra_daro *d, bool attached) {
  return parse_daro(d, attached, getenv("ISKRA_DARO"));
}

#endif
