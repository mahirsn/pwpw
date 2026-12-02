#define _GNU_SOURCE
#include <errno.h>
#include <inttypes.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <time.h>
#include <x86intrin.h>

struct counters { uint64_t aperf, mperf, tsc; };

static uint64_t read_pru(unsigned selector)
{
    unsigned lo, hi;
    __asm__ volatile(".byte 0x0f, 0x01, 0xfd" : "=a"(lo), "=d"(hi) : "c"(selector));
    return ((uint64_t)hi << 32) | lo;
}

static int snapshot(struct counters samples[32], const cpu_set_t *allowed)
{
    for (int cpu = 0; cpu < 32; ++cpu) {
        if (!CPU_ISSET(cpu, allowed))
            continue;
        cpu_set_t one;
        CPU_ZERO(&one);
        CPU_SET(cpu, &one);
        if (sched_setaffinity(0, sizeof(one), &one) != 0)
            return -1;
        samples[cpu] = (struct counters){ read_pru(1), read_pru(0), __rdtsc() };
    }
    return 0;
}

int main(void)
{
    cpu_set_t allowed;
    struct counters old[32], now[32];
    if (sched_getaffinity(0, sizeof(allowed), &allowed) != 0 ||
        snapshot(old, &allowed) != 0)
        return 1;

    puts("window\tcpu\tC0_pct\tfrequency_MHz\tAPERF_delta\tMPERF_delta\tTSC_delta");
    for (int n = 1; n <= 12; ++n) {
        struct timespec wait = { .tv_sec = 1 };
        while (nanosleep(&wait, &wait) != 0 && errno == EINTR)
            ;
        if (snapshot(now, &allowed) != 0)
            return 1;
        for (int cpu = 0; cpu < 32; ++cpu) {
            if (!CPU_ISSET(cpu, &allowed))
                continue;
            const uint64_t a = now[cpu].aperf - old[cpu].aperf;
            const uint64_t m = now[cpu].mperf - old[cpu].mperf;
            const uint64_t t = now[cpu].tsc - old[cpu].tsc;
            if (m && t)
                printf("%d\t%d\t%.2f\t%.2f\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\n",
                       n, cpu, 100.0 * m / t, 2401.0 * a / m, a, m, t);
            old[cpu] = now[cpu];
        }
    }
}
