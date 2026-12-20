// Process CPU time. Only the instrumented build calls these functions.
#include <cstdint>
#include <ctime>
#include <cstdio>

static std::uint64_t total[3][8], samples[3][8], start[3];
extern "C" void sample_cost(int phase, int kind, int timer) {
    timespec t;
    clock_gettime(CLOCK_PROCESS_CPUTIME_ID, &t);
    std::uint64_t now=t.tv_sec*1000000000ULL+t.tv_nsec;
    if (kind>=0) {
        total[phase][kind]+=now-start[timer];
        ++samples[phase][kind];
    }
    start[timer]=now;
}
extern "C" void costs_done() {
    const char *phases[]={"boot","entry","execution"};
    const char *kinds[]={"clock","ram","io","coverage","compare","devices","snapshot","video"};
    for (int p=0;p<3;++p)
        for (int k=0;k<8;++k)
            std::printf("PROFILE %s %s %llu %llu\n",phases[p],kinds[k],
                (unsigned long long)samples[p][k],(unsigned long long)total[p][k]);
}
