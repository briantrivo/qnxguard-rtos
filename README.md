# QNXGuard — Deterministic RTOS IPC & CAN Telemetry Watchdog (`QNX Global Hackathon 2026`)

Built for **QNX Global Hackathon** (`https://qnx.devpost.com/`, **$50,000 USD**, deadline `2026-12-15`).

## Live Interactive Telemetry & Architecture
- **Devpost Submission (`QNX Global Hackathon`):** `https://devpost.com/software/qnxguard-z7k4bu`
- **Live Telemetry Sandbox (GitHub Pages):** `https://briantrivo.github.io/qnxguard-rtos/`
- **YouTube 1080p Demo (Public):** `https://youtu.be/fY_ov0svy2A`
- **GitHub Repository:** `https://github.com/briantrivo/qnxguard-rtos`
- **C11 Neutrino 8.0 Core (`src/qnx_ipc_watchdog.c` + `Makefile`):** Deterministic fixed-window `MsgSend` / `ClockCycles()` latency & monotonic sequence continuity analyzer (`__QNXNTO__` + portable host build).
- **Python Reference Engine (`src/qnx_watchdog.py`) & Simulator (`src/simulate_telemetry.py`):** Evaluates hard deadline misses (`msg_send_us > deadline_us`), p99 latency, jitter envelopes (`max_jitter_us`), and per-channel sequence continuity across `NOMINAL`, `DEGRADED`, `CRITICAL_FAULT`, and `NO_SIGNAL` windows.
- **Interactive Dashboard (`index.html` -> `src/dashboard.html`):** Browser-playable live telemetry switcher simulating QNX Neutrino CAN-brake, steering actuator, and LiDAR sync IPC channels.

## Quick Verification
```bash
python -m unittest discover -s tests -v   # 8/8 deterministic unit & trace tests PASS
python src/qnx_trace_benchmark.py        # Replay recorded QNX CAN telemetry trace + fault injection
```

To build the standalone C11 binary:
```bash
make            # portable host CLI (gcc)
make qnx8       # QNX Neutrino 8.0 x86_64 target (qcc -Vgcc_ntox86_64)
```

## Architecture (QNX 8.0 Deterministic Safety Monitor)
1. **QNX Neutrino Kernel Probes (`src/qnx_ipc_watchdog.c`)**: Zero-allocation sliding-window evaluator tracking `ClockCycles()` / `MsgSend` latency (`msg_send_us <= deadline_us`) and strict monotonic packet sequence continuity per IPC channel (`can-brake-0`, `steer-act-1`, `lidar-sync`).
2. **Trace Replay & Fault Benchmark (`src/qnx_trace_benchmark.py` + `data/qnx8_can_sample_trace.csv`)**: Replays deterministic CAN/steering/LiDAR telemetry traces and verifies `NOMINAL` -> `DEGRADED` -> `CRITICAL_FAULT` transition boundaries.
3. **Interactive Telemetry Cockpit (`index.html`)**: Browser-based QNX safety dashboard (`https://briantrivo.github.io/qnxguard-rtos/`).
