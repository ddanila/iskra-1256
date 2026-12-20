/* Replay the same records as the verified Rattle driver. */
#include <stdio.h>
#include "reference.h"

int main(void) {
    unsigned char in[8];
    while (fread(in, 1, 8, stdin) == 8) {
        expected x = reference(in[0], in[2], in[3], in[4], in[1], in[5], in[6], in[7]);
        unsigned char out[] = {x.pg,x.pc,x.val,x.w1,x.w2,x.f,x.c4,x.c8};
        if (fwrite(out, 1, 8, stdout) != 8) return 1;
    }
    return ferror(stdin) || fflush(stdout);
}
