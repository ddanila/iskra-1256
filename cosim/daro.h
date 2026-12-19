#ifndef ISKRA_DARO_H
#define ISKRA_DARO_H

#include "functional.h"
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>

static bool read_daro_field(const char **config, unsigned *out, char delimiter) {
  const char *s = *config;
  unsigned v = 0;
  if (*s < '0' || *s > '9') return false;
  do {
    unsigned digit = *s++ - '0';
    if (v > (UINT_MAX - digit) / 10) return false;
    v = v * 10 + digit;
  } while (*s >= '0' && *s <= '9');
  if (*s != delimiter) return false;
  *out = v;
  *config = s + 1;
  return true;
}

/* Specify how many busy replies precede completion after a reset
 * and a byte, followed by the paper-out input. No time units. */
static iskra_daro *parse_daro(iskra_daro *d, bool attached, const char *config) {
  if (!config) return NULL;
  unsigned fault;
  if (!attached || !read_daro_field(&config, &d->reset_polls, ',') ||
      !read_daro_field(&config, &d->byte_polls, ',') ||
      !read_daro_field(&config, &fault, '\0') || fault > 1) {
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
