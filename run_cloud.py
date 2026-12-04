"""Chạy cả 3 tầng bằng MỘT lệnh (dùng cho cloud/Docker hoặc chạy nhanh).

- Tầng 2 (Backend) và Tầng 1 (Phần cứng mô phỏng) chỉ lắng nghe nội bộ 127.0.0.1.
- Tầng 3 (App web/mobile) là cổng công khai duy nhất: biến môi trường PORT (mặc định 3000),
  đồng thời proxy /api/* sang Tầng 2. Endpoint phần cứng /api/iot/* bị chặn khỏi Internet.

    python run_cloud.py
"""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PUBLIC_PORT = os.environ.get("PORT", "3000")
BACKEND = "http://127.0.0.1:8000"
SIM_URL = "http://127.0.0.1:8081"


def wait_backend_ready(timeout_sec: float = 20.0, backend_proc: subprocess.Popen | None = None) -> bool:
    deadline = time.monotonic() + timeout_sec
    while time.monotonic() < deadline:
        if backend_proc is not None and backend_proc.poll() is not None:
            return False
        try:
            with urllib.request.urlopen(f"{BACKEND}/api/health", timeout=1.5) as resp:
                if resp.status == 200:
                    return True
        except Exception:
            pass
        time.sleep(0.3)
    return False


def main() -> int:
    env = dict(os.environ, BLOCK_IOT_PROXY="1", PYTHONUNBUFFERED="1", SMARTSWAP_SIM_URL=SIM_URL)
    py = sys.executable
    stopping = False

    def handle_sig(_signum, _frame):
        nonlocal stopping
        stopping = True

    signal.signal(signal.SIGTERM, handle_sig)
    signal.signal(signal.SIGINT, handle_sig)

    def spawn(args: list[str]) -> subprocess.Popen:
        return subprocess.Popen([py, *args], env=env, cwd=str(ROOT))

    backend_args = ["tier2-backend-server/main.py", "--host", "127.0.0.1", "--port", "8000"]
    sim_args = ["tier1-hardware-sim/simulator_main.py", "--host", "127.0.0.1", "--port", "8081", "--backend-url", BACKEND]
    client_args = ["tier3-client-app/app_main.py", "--host", "0.0.0.0", "--port", PUBLIC_PORT, "--backend-url", BACKEND]

    p_backend = spawn(backend_args)
    if not wait_backend_ready(20.0, p_backend):
        print("[run_cloud] Tầng 2 Backend không khởi động được.", flush=True)
        if p_backend.poll() is None:
            p_backend.terminate()
        return 1

    p_sim = spawn(sim_args)
    p_client = spawn(client_args)
    print(f"[run_cloud] SmartSwapEV đang chạy — mở cổng công khai {PUBLIC_PORT}", flush=True)

    try:
        while not stopping:
            if p_backend.poll() is not None or p_client.poll() is not None:
                print("[run_cloud] Tiến trình chính (Tầng 2/3) đã dừng — tắt toàn bộ.", flush=True)
                return 1
            if p_sim.poll() is not None and not stopping:
                print("[run_cloud] Tầng 1 Simulator tạm dừng — đang tự động khởi động lại...", flush=True)
                time.sleep(2.0)
                if not stopping:
                    p_sim = spawn(sim_args)
            time.sleep(1.0)
        return 0
    except KeyboardInterrupt:
        return 0
    finally:
        stopping = True
        for p in (p_client, p_sim, p_backend):
            if p.poll() is None:
                p.terminate()
        for p in (p_client, p_sim, p_backend):
            try:
                p.wait(timeout=5)
            except Exception:
                p.kill()


if __name__ == "__main__":
    raise SystemExit(main())
