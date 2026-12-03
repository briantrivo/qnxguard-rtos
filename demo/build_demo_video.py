"""Build a 1920x1080 ~65s narrated Devpost demo video for QNXGuard ($50K QNX Global Hackathon)."""

from __future__ import annotations

import asyncio
import http.server
import json
import socketserver
import subprocess
import threading
from pathlib import Path

import edge_tts
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
DEMO_DIR = ROOT / "demo"
FRAMES_DIR = DEMO_DIR / "frames"
AUDIO_DIR = DEMO_DIR / "audio"
OUTPUT_MP4 = DEMO_DIR / "qnxguard_demo_1080p.mp4"

VOICE = "en-US-AndrewNeural"
W, H = 1920, 1080

SCENES = [
    {
        "id": "01_nominal",
        "tag": "01 / 04  •  QNX GLOBAL HACKATHON · QNXGUARD RTOS WATCHDOG",
        "title": "QNXGuard: Deterministic IPC & CAN Telemetry Monitor for QNX Neutrino 8.0",
        "subtitle": "NOMINAL window: sub-200 us MsgSend latency across brake, steering & LiDAR channels.",
        "narration": (
            "Safety-critical robotics and automotive stacks on QNX Neutrino require deterministic "
            "inter-process timing guarantees. QNXGuard monitors fixed-window MsgSend latency and "
            "ClockCycles jitter across brake, steering, and LiDAR IPC channels in real time."
        ),
    },
    {
        "id": "02_jitter",
        "tag": "02 / 04  •  EARLY DEGRADATION WARNING · JITTER ENVELOPE",
        "title": "Detect High-Jitter Spikes Before Hard Deadlines Are Missed",
        "subtitle": "DEGRADED alert triggered when lidar-sync jumps to 660 us (> 250 us jitter limit).",
        "narration": (
            "Before a single hard deadline is missed, QNXGuard catches early timing drift. When "
            "LiDAR sync spikes past the 250-microsecond jitter envelope, the watchdog immediately "
            "flags a DEGRADED state while zero hard deadlines have been violated yet."
        ),
    },
    {
        "id": "03_fault",
        "tag": "03 / 04  •  HARD DEADLINE MISS & SEQUENCE GAP FAULT",
        "title": "Deterministic CRITICAL_FAULT on steer-act-1 Deadline Violation & Dropped Frames",
        "subtitle": "Flags 435 us > 300 us deadline miss + 2 dropped IPC heartbeat sequence numbers.",
        "narration": (
            "If steering actuation breaches its 300-microsecond budget or drops heartbeat sequences, "
            "both our C11 Neutrino core and Python analyzer emit CRITICAL_FAULT with exact per-channel "
            "miss counts and monotonic sequence gap diagnostics."
        ),
    },
    {
        "id": "04_outro",
        "tag": "04 / 04  •  OPEN SOURCE · C11 QNX NEUTRINO + 6 / 6 TESTS PASSING",
        "title": "Portable C11 Core + Live Interactive Telemetry Sandbox",
        "subtitle": "github.com/briantrivo/qnxguard-rtos  •  briantrivo.github.io/qnxguard-rtos/",
        "narration": (
            "QNXGuard includes a portable C11 Neutrino 8.0 watchdog core ready for QEMU targets, "
            "six passing unit tests, and an interactive telemetry sandbox hosted live on GitHub Pages. "
            "Thank you for watching."
        ),
    },
]


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    for p in (
        ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"]
        if bold
        else ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf"]
    ):
        if Path(p).exists():
            return ImageFont.truetype(p, size=size)
    return ImageFont.load_default()


def start_static_server() -> tuple[socketserver.TCPServer, int]:
    class QuietHandler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(ROOT / "src"), **kwargs)
        def log_message(self, format, *args):
            pass

    httpd = socketserver.TCPServer(("127.0.0.1", 0), QuietHandler)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, port


def capture_screenshots(base_url: str) -> dict[str, Path]:
    FRAMES_DIR.mkdir(parents=True, exist_ok=True)
    shots: dict[str, Path] = {}
    with sync_playwright() as p:
        browser = None
        for ch in ("chrome", "msedge", None):
            try:
                browser = p.chromium.launch(headless=True, **({"channel": ch} if ch else {}))
                break
            except Exception:
                continue
        if browser is None:
            raise RuntimeError("No Chromium/Chrome/Edge browser available.")
        page = browser.new_page(viewport={"width": 1280, "height": 820}, device_scale_factor=1.25)
        page.goto(base_url, wait_until="networkidle")
        page.wait_for_selector("#statusPill", timeout=10000)
        page.wait_for_timeout(300)

        for key, fn_call in [
            ("01_nominal", "simulate('nominal')"),
            ("02_jitter", "simulate('jitter')"),
            ("03_fault", "simulate('fault')"),
        ]:
            page.evaluate(fn_call)
            page.wait_for_timeout(250)
            out = FRAMES_DIR / f"raw_{key}.png"
            page.screenshot(path=str(out))
            shots[key] = out
        browser.close()
    return shots


def compose_slide(sc: dict[str, str], shot_path: Path | None, out_path: Path) -> None:
    img = Image.new("RGB", (W, H), (7, 13, 24))
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, W, 118], fill=(15, 25, 45))
    draw.line([0, 118, W, 118], fill=(30, 49, 82), width=2)

    f_tag = load_font(20, bold=True)
    f_title = load_font(33, bold=True)
    f_sub = load_font(22, bold=False)
    f_big = load_font(44, bold=True)
    f_med = load_font(26, bold=True)
    f_mono = load_font(23, bold=False)

    draw.text((54, 18), sc["tag"], fill=(46, 229, 157), font=f_tag)
    draw.text((54, 52), sc["title"], fill=(230, 240, 255), font=f_title)

    if shot_path and shot_path.exists():
        shot = Image.open(shot_path).convert("RGB")
        max_w, max_h = W - 108, H - 252
        scale = min(max_w / shot.width, max_h / shot.height)
        nw, nh = int(shot.width * scale), int(shot.height * scale)
        x0, y0 = (W - nw) // 2, 136 + (max_h - nh) // 2
        draw.rounded_rectangle([x0 - 4, y0 - 4, x0 + nw + 4, y0 + nh + 4], radius=14, outline=(46, 229, 157), width=3)
        img.paste(shot.resize((nw, nh), Image.Resampling.LANCZOS), (x0, y0))
    else:
        draw.rounded_rectangle([80, 155, W - 80, H - 135], radius=24, fill=(15, 25, 45), outline=(30, 49, 82), width=3)
        draw.text((130, 200), "QNXGuard — Neutrino 8.0 RTOS Watchdog", fill=(46, 229, 157), font=f_big)
        bullets = [
            "1. C11 Neutrino Kernel Interface: MsgSend / ClockCycles() latency ring buffer",
            "2. Three Deterministic Safety Envelopes: NOMINAL, DEGRADED (Jitter), CRITICAL_FAULT",
            "3. Per-Channel Sequence Continuity: Detects dropped/reordered CAN-bus heartbeats",
            "4. Verified Core: 6 / 6 deterministic unit tests passing (0.001s)",
            "5. Live Telemetry Sandbox: https://briantrivo.github.io/qnxguard-rtos/",
            "6. Public Repository: https://github.com/briantrivo/qnxguard-rtos",
        ]
        y = 310
        for b in bullets:
            draw.text((138, y), b, fill=(230, 240, 255), font=f_med if "Live" in b or "Public" in b else f_mono)
            y += 74

    draw.rectangle([0, H - 92, W, H], fill=(15, 25, 45))
    draw.line([0, H - 92, W, H - 92], fill=(30, 49, 82), width=2)
    draw.text((54, H - 62), sc["subtitle"], fill=(210, 224, 245), font=f_sub)
    img.save(out_path, quality=95)


async def synth_all() -> dict[str, Path]:
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    out: dict[str, Path] = {}
    for sc in SCENES:
        mp3 = AUDIO_DIR / f"{sc['id']}.mp3"
        await edge_tts.Communicate(sc["narration"], VOICE, rate="+4%").save(str(mp3))
        out[sc["id"]] = mp3
    return out


def ffprobe_dur(path: Path) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        text=True,
    ).strip()
    return float(out)


def main() -> None:
    httpd, port = start_static_server()
    try:
        shots = capture_screenshots(f"http://127.0.0.1:{port}/dashboard.html")
    finally:
        httpd.shutdown()

    audios = asyncio.run(synth_all())
    segs: list[Path] = []
    durs: dict[str, float] = {}
    for sc in SCENES:
        sid = sc["id"]
        slide = FRAMES_DIR / f"slide_{sid}.png"
        compose_slide(sc, shots.get(sid), slide)
        dur = ffprobe_dur(audios[sid]) + 0.55
        durs[sid] = round(dur, 2)
        seg = FRAMES_DIR / f"seg_{sid}.mp4"
        subprocess.run(
            [
                "ffmpeg", "-y", "-loop", "1", "-i", str(slide), "-i", str(audios[sid]),
                "-c:v", "libx264", "-tune", "stillimage", "-c:a", "aac", "-b:a", "192k",
                "-pix_fmt", "yuv420p", "-vf", f"scale={W}:{H}", "-t", f"{dur:.3f}", "-shortest", str(seg),
            ],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        segs.append(seg)

    concat_txt = FRAMES_DIR / "concat.txt"
    concat_txt.write_text("\n".join(f"file '{s.resolve().as_posix()}'" for s in segs), encoding="utf-8")
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c:v", "libx264", "-c:a", "aac", "-movflags", "+faststart", str(OUTPUT_MP4)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    print(json.dumps({
        "output": str(OUTPUT_MP4),
        "total_duration_sec": round(ffprobe_dur(OUTPUT_MP4), 2),
        "size_mb": round(OUTPUT_MP4.stat().st_size / (1024 * 1024), 2),
        "scene_durations": durs,
    }, indent=2))


if __name__ == "__main__":
    main()
