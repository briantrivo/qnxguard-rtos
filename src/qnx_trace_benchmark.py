"""Deterministic QNX 8.0 telemetry CSV replay & benchmark CLI for QNXGuard."""

from __future__ import annotations

import json
from pathlib import Path

from qnx_watchdog import HeartbeatSample, evaluate_ipc_window, load_csv_trace

DEFAULT_TRACE = Path(__file__).resolve().parents[1] / "data" / "qnx8_can_sample_trace.csv"


def run_benchmark(trace_path: Path = DEFAULT_TRACE) -> dict:
    """Evaluate a recorded QNX IPC CSV trace alongside an injected fault scenario."""
    nominal_samples = load_csv_trace(trace_path)
    nominal_verdict = evaluate_ipc_window(nominal_samples, max_jitter_us=250.0)

    fault_samples = list(nominal_samples) + [
        HeartbeatSample("steer-act-1", 43, 412.5, 300.0, 68.4),  # seq 42 dropped + deadline miss
    ]
    fault_verdict = evaluate_ipc_window(fault_samples, max_jitter_us=250.0)
    return {
        "trace": trace_path.name,
        "nominal": nominal_verdict,
        "fault_injected": fault_verdict,
    }


if __name__ == "__main__":
    print(json.dumps(run_benchmark(), indent=2))
