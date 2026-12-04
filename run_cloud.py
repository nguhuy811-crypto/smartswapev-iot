"""Chạy cả 3 tầng bằng MỘT lệnh (dùng cho cloud/Docker hoặc chạy nhanh).

- Tầng 2 (Backend) và Tầng 1 (Phần cứng mô phỏng) chỉ lắng nghe nội bộ 127.0.0.1.
- Tầng 3 (App web/mobile) là cổng công khai duy nhất: biến môi trường PORT (mặc định 3000),
  đồng thời proxy /api/* sang Tầng 2. Endpoint phần cứng /api/iot/* bị chặn khỏi Internet.

    python run_cloud.py
"""

from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PUBLIC_PORT = os.environ.get("PORT", "3000")
BACKEND = "http://127.0.0.1:8000"


def main() -> int:
    env = dict(os.environ, BLOCK_IOT_PROXY="1", PYTHONUNBUFFERED="1")
    py = sys.executable
    procs: list[subprocess.Popen] = []

    def start(args: list[str]) -> None:
        procs.append(subprocess.Popen([py, *args], env=env, cwd=str(ROOT)))

    start(["tier2-backend-server/main.py", "--host", "127.0.0.1", "--port", "8000"])
    time.sleep(2.5)
    start(["tier1-hardware-sim/simulator_main.py", "--host", "127.0.0.1", "--port", "8081", "--backend-url", BACKEND])
    start(["tier3-client-app/app_main.py", "--host", "0.0.0.0", "--port", PUBLIC_PORT, "--backend-url", BACKEND])
    print(f"[run_cloud] SmartSwapEV đang chạy — mở cổng công khai {PUBLIC_PORT}", flush=True)

    try:
        while all(p.poll() is None for p in procs):
            time.sleep(2)
        print("[run_cloud] Một tiến trình đã dừng — tắt toàn bộ.", flush=True)
        return 1
    except KeyboardInterrupt:
        return 0
    finally:
        for p in procs:
            if p.poll() is None:
                p.terminate()
        for p in procs:
            try:
                p.wait(timeout=5)
            except Exception:
                p.kill()


if __name__ == "__main__":
    raise SystemExit(main())
