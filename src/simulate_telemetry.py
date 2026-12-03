"""
QNXGuard Live Telemetry Simulator & Stream Runner
Generates synthetic QNX Neutrino IPC + CAN bus telemetry windows (nominal and
injected fault/jitter scenarios) for verification and dashboard playback.
"""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import List

from qnx_watchdog import HeartbeatSample, evaluate_ipc_window


def generate_stream(scenario: str = "nominal", cycles: int = 24, seed: int = 42) -> List[HeartbeatSample]:
    """Generate deterministic multi-channel RTOS heartbeat samples."""
    rng = random.Random(seed)
    samples: List[HeartbeatSample] = []
    channels = [
        ("can-brake-0", 500.0),
        ("steer-act-1", 300.0),
        ("lidar-sync", 800.0),
    ]
    for i in range(1, cycles + 1):
        for ch, deadline in channels:
            seq = i
            lat = 110.0 + rng.uniform(10.0, 95.0)
            cpu = 18.0 + rng.uniform(0.0, 12.0)
            if scenario == "fault" and ch == "steer-act-1" and i == cycles - 2:
                # Inject a hard deadline miss + skipped sequence under CPU contention
                seq = i + 1
                lat = deadline + 135.0
                cpu = 89.4
            elif scenario == "jitter" and ch == "lidar-sync" and i == cycles // 2:
                lat = deadline - 140.0
                cpu = 61.2
            samples.append(
                HeartbeatSample(
                    channel_id=ch,
                    seq=seq,
                    msg_send_us=round(lat, 2),
                    deadline_us=deadline,
                    cpu_load_pct=round(cpu, 2),
                )
            )
    return samples


def run_simulation(scenario: str = "nominal", cycles: int = 24) -> dict:
    samples = generate_stream(scenario=scenario, cycles=cycles)
    report = evaluate_ipc_window(samples, max_jitter_us=250.0)
    report["scenario"] = scenario
    return report


if __name__ == "__main__":
    out_dir = Path(__file__).resolve().parents[1] / "data"
    out_dir.mkdir(parents=True, exist_ok=True)
    summary = {s: run_simulation(s) for s in ("nominal", "jitter", "fault")}
    (out_dir / "latest_telemetry.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    for k, v in summary.items():
        print(f"{k.upper()}: status={v['status']} maxLat={v['maxLatencyUs']}us jitter={v['jitterUs']}us misses={v['deadlineMisses']} gaps={v['sequenceGaps']}")
