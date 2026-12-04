"""Entry point and Workbench HTTP Server for Tier 1 Hardware Simulator."""

from __future__ import annotations

import argparse
import json
import mimetypes
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

SIM_DIR = Path(__file__).resolve().parent
WEB_UI_DIR = SIM_DIR / "web_ui"
if str(SIM_DIR) not in sys.path:
    sys.path.insert(0, str(SIM_DIR))

from sim_engine.scenarios import SCENARIO_DESCRIPTIONS, apply_scenario
from sim_engine.virtual_station import HardwareSimCluster


def make_sim_handler(cluster: HardwareSimCluster):
    class SimRequestHandler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, format: str, *args) -> None:
            return

        def _send_json(self, status_code: int, payload: dict) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status_code)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _read_json(self) -> dict:
            length = int(self.headers.get("Content-Length", "0") or "0")
            if length == 0:
                return {}
            return json.loads(self.rfile.read(length).decode("utf-8"))

        def _serve_static(self, rel_path: str) -> None:
            target = (WEB_UI_DIR / rel_path).resolve()
            if not str(target).startswith(str(WEB_UI_DIR.resolve())) or not target.is_file():
                self.send_error(404, "Not Found")
                return
            mime, _ = mimetypes.guess_type(str(target))
            body = target.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", f"{mime or 'application/octet-stream'}; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            path = urlparse(self.path).path.rstrip("/") or "/"
            if path == "/sim/state":
                self._send_json(
                    200,
                    {
                        **cluster.snapshot(),
                        "scenarios": SCENARIO_DESCRIPTIONS,
                    },
                )
                return
            if path == "/":
                self._serve_static("index.html")
                return
            self._serve_static(path.lstrip("/"))

        def do_POST(self) -> None:
            path = urlparse(self.path).path.rstrip("/") or "/"
            try:
                body = self._read_json()
                station_code = str(body.get("station_code", "STN-HUST-01"))
                station = cluster.stations.get(station_code)
                if not station:
                    self._send_json(404, {"error": f"Unknown station {station_code}"})
                    return

                if path == "/sim/scenario":
                    scenario = str(body.get("scenario", "normal"))
                    slot_number = int(body.get("slot_number", 4))
                    updated = apply_scenario(station, scenario, slot_number=slot_number)
                    station.step_physics()
                    station.sync_with_backend(cluster.backend_url)
                    self._send_json(200, {"station": station.to_dict(), "applied": updated["fault_mode"]})
                    return

                if path == "/sim/rfid-tap":
                    rfid_uid = str(body.get("rfid_uid", "")).strip()
                    res = station.tap_rfid(cluster.backend_url, rfid_uid)
                    self._send_json(200, res)
                    return

                if path == "/sim/swap-event":
                    action = str(body.get("action", "")).strip()
                    measured_bms = body.get("measured_bms")
                    res = station.trigger_swap_action(
                        cluster.backend_url,
                        action=action,
                        measured_bms=measured_bms,
                    )
                    self._send_json(200, res)
                    return

                if path == "/sim/sync-now":
                    res = station.sync_with_backend(cluster.backend_url)
                    self._send_json(200, {"station": station.to_dict(), "sync_result": res})
                    return

                self._send_json(404, {"error": f"Unknown simulator route {path}"})
            except Exception as exc:
                self._send_json(400, {"error": str(exc)})

    return SimRequestHandler


def create_simulator_server(
    host: str = "0.0.0.0",
    port: int = 8081,
    backend_url: str = "http://127.0.0.1:8000",
    sync_interval: float = 1.5,
    start_loop: bool = True,
) -> tuple[ThreadingHTTPServer, HardwareSimCluster]:
    cluster = HardwareSimCluster(backend_url=backend_url, sync_interval=sync_interval)
    if start_loop:
        cluster.start()
    server = ThreadingHTTPServer((host, port), make_sim_handler(cluster))
    server.daemon_threads = True
    return server, cluster


def main() -> None:
    parser = argparse.ArgumentParser(description="SmartSwapEV IoT Tier 1 Hardware Simulator")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8081)
    parser.add_argument("--backend-url", default="http://127.0.0.1:8000")
    args = parser.parse_args()

    server, cluster = create_simulator_server(
        host=args.host,
        port=args.port,
        backend_url=args.backend_url,
        start_loop=True,
    )
    print(f"[Tier 1 Hardware] Workbench UI: http://127.0.0.1:{args.port}")
    print(f"[Tier 1 Hardware] Backend Target: {args.backend_url}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[Tier 1 Hardware] Shutting down...")
    finally:
        cluster.stop()
        server.server_close()


if __name__ == "__main__":
    main()
