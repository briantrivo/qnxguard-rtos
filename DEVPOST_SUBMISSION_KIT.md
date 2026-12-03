# QNXGuard — QNX Global Hackathon ($50,000) Devpost Submission Kit

- **Project Name:** QNXGuard
- **Tagline:** Deterministic QNX Neutrino 8.0 IPC heartbeat & CAN deadline-miss watchdog with live telemetry dashboard.
- **Hackathon:** QNX Global Hackathon (`https://qnx.devpost.com/`, **$50,000 USD**, Deadline: `2026-12-15`)
- **GitHub Repository:** `https://github.com/briantrivo/qnxguard-rtos`
- **Live Interactive Demo (GitHub Pages):** `https://briantrivo.github.io/qnxguard-rtos/`
- **YouTube Demo Video (1080p Public):** `https://youtu.be/fY_ov0svy2A`
- **Local 1080p Demo Video:** `d:\AGENT OHANA\solana-bounty-team\hackathon-qnx-2026\demo\qnxguard_demo_1080p.mp4` (`58.45s`, `1.16 MB`)

## Built With
`qnx-neutrino-8.0`, `c11`, `posix`, `python3`, `html5`, `canvas`

## Elevator Pitch / What It Does
Safety-critical automotive and robotics subsystems running over QNX Neutrino microkernel IPC (`MsgSend` / `MsgReceive` / `ClockCycles()`) must catch deadline slips, jitter spikes, and dropped packet sequences deterministically before an actuator stalls. **QNXGuard** implements a zero-allocation C11 sliding-window RTOS monitor (`src/qnx_ipc_watchdog.c`) paired with a deterministic verification simulator (`src/qnx_watchdog.py`) and an interactive telemetry cockpit (`index.html`).

## How to Verify
```bash
python -m unittest discover -s tests -v   # 6/6 deterministic tests PASS
make                                     # Portable host binary
make qnx8                                # QNX Neutrino 8.0 x86_64 target (qcc)
```
