/*
 * QNXGuard — Neutrino 8.0 Deterministic IPC Heartbeat & Deadline Watchdog
 * Targets QNX SDP 8.0 (x86_64 / aarch64 under QEMU) using ClockCycles()
 * and POSIX/QNX Neutrino MsgReceive / MsgReply monotonic sequence telemetry.
 */
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#ifdef __QNXNTO__
#include <sys/neutrino.h>
#include <sys/syspage.h>
#endif

typedef struct {
    char channel_id[32];
    uint64_t seq;
    double msg_send_us;
    double deadline_us;
    double cpu_load_pct;
} qnx_heartbeat_t;

typedef struct {
    int sample_count;
    int deadline_misses;
    int sequence_gaps;
    double min_latency_us;
    double max_latency_us;
    double jitter_us;
    const char *status;
} qnx_window_verdict_t;

qnx_window_verdict_t qnxguard_evaluate_window(
    const qnx_heartbeat_t *samples,
    int count,
    double max_jitter_us
) {
    qnx_window_verdict_t out = {0, 0, 0, 0.0, 0.0, 0.0, "NO_SIGNAL"};
    if (!samples || count <= 0) {
        return out;
    }

    out.sample_count = count;
    out.min_latency_us = samples[0].msg_send_us < 0.0 ? 0.0 : samples[0].msg_send_us;
    out.max_latency_us = out.min_latency_us;

    for (int i = 0; i < count; ++i) {
        double lat = samples[i].msg_send_us < 0.0 ? 0.0 : samples[i].msg_send_us;
        if (lat < out.min_latency_us) out.min_latency_us = lat;
        if (lat > out.max_latency_us) out.max_latency_us = lat;
        if (lat > samples[i].deadline_us) {
            out.deadline_misses++;
        }
        /* Check immediate monotonic continuity on matching channel */
        for (int j = i - 1; j >= 0; --j) {
            if (strcmp(samples[j].channel_id, samples[i].channel_id) == 0) {
                if (samples[i].seq != samples[j].seq + 1) {
                    out.sequence_gaps += (samples[i].seq > samples[j].seq)
                        ? (int)(samples[i].seq - samples[j].seq - 1)
                        : 1;
                }
                break;
            }
        }
    }

    out.jitter_us = out.max_latency_us - out.min_latency_us;
    if (out.deadline_misses > 0 || out.sequence_gaps > 0) {
        out.status = "CRITICAL_FAULT";
    } else if (out.jitter_us > max_jitter_us) {
        out.status = "DEGRADED";
    } else {
        out.status = "NOMINAL";
    }
    return out;
}

#ifdef QNXGUARD_CLI_MAIN
int main(void) {
    const qnx_heartbeat_t demo[3] = {
        {"can-brake-0", 101, 138.4, 500.0, 18.2},
        {"can-brake-0", 102, 161.0, 500.0, 19.1},
        {"steer-act-1", 40,  184.5, 300.0, 22.4},
    };
    qnx_window_verdict_t v = qnxguard_evaluate_window(demo, 3, 250.0);
    printf("{\"status\":\"%s\",\"samples\":%d,\"misses\":%d,\"gaps\":%d,\"jitter_us\":%.2f}\n",
           v.status, v.sample_count, v.deadline_misses, v.sequence_gaps, v.jitter_us);
    return 0;
}
#endif
