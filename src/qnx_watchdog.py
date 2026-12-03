"""
QNXGuard RTOS Telemetry & Deadline-Miss Watchdog Core
Deterministic fixed-window IPC heartbeat & CAN-frame latency analyzer
designed for QNX Neutrino 8.0 virtual targets (QEMU x86_64 / aarch64).
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Iterable, List


@dataclass(frozen=True)
class HeartbeatSample:
    channel_id: str
    seq: int
    msg_send_us: float
    deadline_us: float
    cpu_load_pct: float


def evaluate_ipc_window(samples: Iterable[HeartbeatSample], max_jitter_us: float = 250.0) -> dict:
    """Evaluate a deterministic telemetry window for deadline misses, jitter spikes, and packet gaps."""
    items: List[HeartbeatSample] = list(samples)
    if not items:
        return {
            "status": "NO_SIGNAL",
            "sampleCount": 0,
            "deadlineMisses": 0,
            "sequenceGaps": 0,
            "maxLatencyUs": 0.0,
            "p99LatencyUs": 0.0,
            "jitterUs": 0.0,
            "alerts": ["Telemetry stream idle: no IPC samples received."],
        }

    latencies = sorted(max(0.0, float(s.msg_send_us)) for s in items)
    deadline_misses = [s for s in items if s.msg_send_us > s.deadline_us]
    max_lat = latencies[-1]
    min_lat = latencies[0]
    jitter = round(max_lat - min_lat, 3)
    p99_idx = min(len(latencies) - 1, max(0, int(0.99 * (len(latencies) - 1))))
    p99_lat = round(latencies[p99_idx], 3)

    # Check monotonic sequence continuity per channel
    last_seq: dict[str, int] = {}
    seq_gaps = 0
    for s in items:
        prev = last_seq.get(s.channel_id)
        if prev is not None and s.seq != prev + 1:
            seq_gaps += max(1, s.seq - prev - 1) if s.seq > prev else 1
        last_seq[s.channel_id] = s.seq

    alerts: List[str] = []
    if deadline_misses:
        alerts.append(f"HARD_DEADLINE_MISS: {len(deadline_misses)} IPC cycle(s) exceeded channel deadline.")
    if jitter > max_jitter_us:
        alerts.append(f"JITTER_EXCEEDED: measured span {jitter} us > limit {max_jitter_us} us.")
    if seq_gaps > 0:
        alerts.append(f"IPC_SEQ_GAP: detected {seq_gaps} dropped or out-of-order heartbeat(s).")

    status = "NOMINAL"
    if deadline_misses or seq_gaps > 0:
        status = "CRITICAL_FAULT"
    elif alerts:
        status = "DEGRADED"

    return {
        "status": status,
        "sampleCount": len(items),
        "deadlineMisses": len(deadline_misses),
        "sequenceGaps": seq_gaps,
        "maxLatencyUs": round(max_lat, 3),
        "p99LatencyUs": p99_lat,
        "jitterUs": jitter,
        "alerts": alerts,
        "lastChannels": {k: asdict(next(s for s in reversed(items) if s.channel_id == k)) for k in sorted(last_seq)},
    }
