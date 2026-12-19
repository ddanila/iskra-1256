#ifndef ISKRA_P12_TRIAL_H
#define ISKRA_P12_TRIAL_H

#include "cassette.h"
#include "device_option.h"

/* Configuration only. Each machine starts with an empty set of latches. */
static iskra_p12 *parse_p12(iskra_p12 *p, const char *s) {
  if (!s) return NULL;
  unsigned start, protect;
  if (!read_device_field(&s, &p->byte_polls, ',') ||
      !read_device_field(&s, &p->rewind_polls, ',') ||
      !read_device_field(&s, &p->bad_frame, ',') ||
      !read_device_field(&s, &p->loss_at, ',') ||
      !read_device_field(&s, &p->disconnect_after, ',') ||
      !read_device_field(&s, &start, ',') || start > 1 ||
      !read_device_field(&s, &protect, '\0') || protect > 1) {
    fprintf(stderr, "Expected ISKRA_P12=byte,rewind,framing,ready_loss,disconnect,begin,protect\n");
    exit(2);
  }
  p->at_beginning = start;
  p->protected_media = protect;
  return p;
}

static inline iskra_p12 *p12_settings(iskra_p12 *p) {
  return parse_p12(p, getenv("ISKRA_P12"));
}

#ifdef ISKRA_P12_CIRCUIT
/* Independent pin stimulus for the commands used by the trainer. The
 * functional run uses iskra_tape_command instead. Use table 10 of
 * 3.030.002 ТО (П12, 3.055.146) for the status pair and table 11
 * for the information bus. No timing is inferred from CPU steps. */
typedef struct {
  unsigned requests, transfers, rewind, busy, frame;
  bool ready, at_start, moving;
  uint8_t command, send, receive;
} p12_lines;

static iskra_reply p12_reply(p12_lines *s, iskra_tape *t, unsigned cmd, uint8_t output) {
  const iskra_p12 *cfg = t->p12;
  if (cfg->disconnect_after && s->requests >= cfg->disconnect_after)
    return (iskra_reply){.status=-1};
  if (!s->requests++) {
    s->ready = true;
    s->at_start = cfg->at_beginning;
  }
  iskra_reply reply = {.status=2, .valid_mask=255};
  if (cmd==0) return reply;
  if (cmd==11) {
    /* At the stop/rewind commands discard any incomplete transfer. */
    s->command = 0;
    s->frame = 0;
    s->at_start = false;
    s->rewind = output==15 && s->ready ? cfg->rewind_polls : 0;
    t->reading = output==12 && s->ready;
    t->writing = output==4 && s->ready && !cfg->protected_media;
    s->moving = t->reading || t->writing || (output==15 && s->ready);
    t->status = 2;
    return reply;
  }
  if (cmd==15) {
    if (s->moving && !t->reading && !t->writing) {
      if (!s->rewind) {
        s->moving = false;
        s->at_start = true;
        t->position = 0;
      } else --s->rewind;
    }
    reply.data = s->ready | (s->at_start<<1) | (s->moving<<3) |
                 (cfg->protected_media<<4);
    return reply;
  }
  if (cmd!=4) {
    if ((cmd!=8 && cmd!=9 && cmd!=12 && cmd!=13) ||
        (t->writing ? cmd>=12 : !t->reading || cmd<12) || s->command)
      abort(); /* Outside the documented forward-transfer experiment. */
    if (++s->transfers==cfg->loss_at) {
      s->ready=s->moving=t->reading=t->writing=false;
    } else {
      ++s->frame;
      s->command=cmd;
      s->busy=cfg->byte_polls;
      s->send=output;
      t->status=1;
    }
    reply.status=1;
    return reply;
  }
  if (s->busy) {
    --s->busy;
    reply.status=1;
    return reply;
  }
  if (s->command) {
    t->status=2;
    if (t->reading && s->frame==cfg->bad_frame) t->status=3;
    else if (t->reading && t->position==t->length) t->status=1;
    else if (s->command==13) s->receive=t->data[t->position++];
    else if (t->writing && t->position==t->capacity) t->status=1;
    else if (t->writing) {
      t->data[t->position++]=s->send;
      t->length=t->position;
    }
    s->command=0;
  }
  reply.status=t->status;
  reply.data=s->receive;
  return reply;
}
#endif
#endif
