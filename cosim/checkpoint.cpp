// Single-thread Linux process snapshots. No serialization of coroutine
// frames or reuse across ROMs. Branches open their own trace files.
#include "Vstartup_integrated.h"
#include <chrono>
#include <sys/wait.h>
#include <unistd.h>
#include <cstdio>
#include <cstdlib>

static Vstartup_integrated *model;
static int child;
using Clock = std::chrono::steady_clock;
static Clock::time_point start;

extern "C" int branch_start(int n) {
    std::fflush(nullptr);
    // All batch children finished. The parent owns only the prefix.
    if (!n) std::exit(0);
    model->prepareClone();
    pid_t pid = fork();
    model->atClone();
    if (pid < 0) std::abort();
    if (pid == 0) {
        char file[64];
        std::snprintf(file,sizeof file,"branch%d.rtl",n);
        if (!std::freopen(file,"w",stdout)) std::abort();
        child = n;
        start = Clock::now();
        return 1;
    }
    int status;
    if (waitpid(pid,&status,0)!=pid || !WIFEXITED(status) || WEXITSTATUS(status))
        std::abort();
    return 0;
}

int main(int argc,char **argv) {
    VerilatedContext context;
    context.threads(1);
    context.commandArgs(argc,argv);
    Vstartup_integrated top(&context);
    model=&top;
    start=Clock::now();
    while (!context.gotFinish()) {
        top.eval();
        if (!top.eventsPending()) break;
        context.time(top.nextTimeSlot());
    }
    top.final();
    double elapsed=std::chrono::duration<double>(Clock::now()-start).count();
    std::printf("elapsed %.9f\n",elapsed);
    std::fflush(nullptr);
    if (child) _exit(0);
}
