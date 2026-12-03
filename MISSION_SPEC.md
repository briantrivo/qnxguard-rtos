# QNX Global Hackathon 2026 — Mission Spec (`$50,000 USD`)

- **Hackathon:** QNX Global Hackathon (`https://qnx.devpost.com/`)
- **Prize Pool:** **$50,000 USD**
- **Deadline:** `2026-12-15` (immediately after Solana `$51K` & Reddit `$35K` wrap up on `2026-12-08`)
- **Eligibility:** Open to individual builders in Vietnam; `$0` capital via free **QNX Software Development Platform 8.0 (Non-Commercial)** + **QNX QEMU x86_64/aarch64 virtual target**
- **Target Project Concept (`QNXGuard RTOS Telemetry & Watchdog`):**
  - Deterministic POSIX / QNX Neutrino real-time IPC heartbeat monitor (`MsgSend`/`MsgReceive` latency histogram & deadline-miss detector) running inside QEMU QNX 8.0 VM, paired with a live WebSocket/HTTP health dashboard & anomaly simulator for automotive/robotics safety telemetry.
- **Execution Plan (`09/12 – 14/12`):**
  1. Download free QNX 8.0 SDP + QEMU VM image and boot verified virtual target.
  2. Implement C/Python deterministic deadline-miss watchdog + simulated CAN/sensor stream + live host dashboard.
  3. Record `<3 min` terminal + QEMU demo video, push public GitHub repo, and submit on Devpost before `2026-12-15`.
