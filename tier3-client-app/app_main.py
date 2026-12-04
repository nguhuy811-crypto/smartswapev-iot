"""Entry point and Reverse-Proxy HTTP Server for Tier 3 Client Web/Mobile App."""

from __future__ import annotations

import argparse
import http.client
import json
import mimetypes
import os
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

APP_DIR = Path(__file__).resolve().parent
PUBLIC_DIR = APP_DIR / "public"
TEXT_MIMES = {"application/javascript", "application/json", "image/svg+xml", "application/manifest+json"}


def make_client_handler(backend_url: str):
    parsed_backend = urlparse(backend_url.rstrip("/"))
    backend_host = parsed_backend.hostname or "127.0.0.1"
    backend_port = parsed_backend.port or (443 if parsed_backend.scheme == "https" else 80)

    class Tier3ClientHandler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, format: str, *args) -> None:
            return

        def _send_cors_headers(self) -> None:
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
            self.send_header(
                "Access-Control-Allow-Headers",
                "Content-Type, Authorization, X-Station-Key",
            )

        def _send_json_cors(self, status_code: int, payload: dict) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status_code)
            self._send_cors_headers()
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _serve_static(self, rel_path: str) -> None:
            if not rel_path or rel_path == "/":
                rel_path = "index.html"
            target = (PUBLIC_DIR / rel_path.lstrip("/")).resolve()
            if not str(target).startswith(str(PUBLIC_DIR.resolve())) or not target.is_file():
                target = PUBLIC_DIR / "index.html"
            mime, _ = mimetypes.guess_type(str(target))
            mime = mime or "application/octet-stream"
            ctype = f"{mime}; charset=utf-8" if (mime.startswith("text/") or mime in TEXT_MIMES) else mime
            data = target.read_bytes()
            self.send_response(200)
            self._send_cors_headers()
            self.send_header("Content-Type", ctype)
            if target.suffix in {".html", ".js", ".css", ".json"}:
                self.send_header("Cache-Control", "no-cache")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _handle_admin_sim(self) -> None:
            auth = self.headers.get("Authorization") or ""
            if not auth.startswith("Bearer "):
                self._send_json_cors(401, {"error": "Thiếu token xác thực quản trị", "code": "UNAUTHORIZED"})
                return

            # Xác thực token & quyền ADMIN qua Tầng 2
            conn = http.client.HTTPConnection(backend_host, backend_port, timeout=10)
            try:
                conn.request("GET", "/api/auth/me", headers={"Authorization": auth})
                resp = conn.getresponse()
                raw = resp.read()
                if resp.status != 200:
                    self.send_response(resp.status)
                    self._send_cors_headers()
                    self.send_header("Content-Type", "application/json; charset=utf-8")
                    self.send_header("Content-Length", str(len(raw)))
                    self.end_headers()
                    self.wfile.write(raw)
                    return
                me_data = json.loads(raw.decode("utf-8"))
                if (me_data.get("user") or {}).get("role") != "ADMIN":
                    self._send_json_cors(403, {"error": "Chỉ quản trị viên mới được điều khiển mô phỏng", "code": "FORBIDDEN"})
                    return
            except Exception as exc:
                self._send_json_cors(502, {"error": f"Không kết nối được Tầng 2: {exc}"})
                return
            finally:
                conn.close()

            length = int(self.headers.get("Content-Length", "0") or "0")
            try:
                body = json.loads(self.rfile.read(length).decode("utf-8")) if length > 0 else {}
            except Exception:
                self._send_json_cors(400, {"error": "Dữ liệu JSON không hợp lệ", "code": "INVALID_JSON"})
                return

            scenario = str(body.get("scenario", "")).lower().strip()
            station_code = str(body.get("station_code", "STN-HUST-01"))
            if scenario == "normal":
                ctl_conn = http.client.HTTPConnection(backend_host, backend_port, timeout=10)
                try:
                    ctl_body = json.dumps({"action": "RESET_ALARM"}).encode("utf-8")
                    ctl_conn.request(
                        "POST",
                        f"/api/stations/{urllib.parse.quote(station_code, safe='')}/control",
                        body=ctl_body,
                        headers={"Authorization": auth, "Content-Type": "application/json"},
                    )
                    ctl_conn.getresponse().read()
                except Exception:
                    pass
                finally:
                    ctl_conn.close()

            sim_url = os.environ.get("SMARTSWAP_SIM_URL", "http://127.0.0.1:8081").rstrip("/")
            req = urllib.request.Request(
                f"{sim_url}/sim/scenario",
                data=json.dumps(body).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=6) as r:
                    sim_res = json.loads(r.read().decode("utf-8"))
            except urllib.error.HTTPError as exc:
                self._send_json_cors(exc.code, {"error": exc.read().decode("utf-8", errors="ignore")})
                return
            except Exception as exc:
                self._send_json_cors(502, {"error": f"Không kết nối được Tầng 1 Simulator: {exc}"})
                return

            self._send_json_cors(200, sim_res)

        def _proxy_to_backend(self, method: str) -> None:
            if self.path.startswith("/api/iot/") and os.environ.get("BLOCK_IOT_PROXY") == "1":
                self._send_json_cors(403, {"error": "Endpoint phần cứng IoT không mở công khai", "code": "FORBIDDEN"})
                return
            length = int(self.headers.get("Content-Length", "0") or "0")
            body = self.rfile.read(length) if length > 0 else None

            forward_headers = {}
            for hdr in ("Content-Type", "Authorization", "Accept", "X-Station-Key"):
                if self.headers.get(hdr):
                    forward_headers[hdr] = self.headers.get(hdr)

            is_sse = urlparse(self.path).path == "/api/stream"
            conn = http.client.HTTPConnection(
                backend_host,
                backend_port,
                timeout=None if is_sse else 15,
            )
            try:
                conn.request(method, self.path, body=body, headers=forward_headers)
                resp = conn.getresponse()

                if is_sse:
                    self.send_response(resp.status)
                    self._send_cors_headers()
                    self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                    self.send_header("Cache-Control", "no-cache")
                    self.send_header("X-Accel-Buffering", "no")
                    self.send_header("Connection", "keep-alive")
                    self.end_headers()
                    while True:
                        line = resp.readline()
                        if not line:
                            break
                        self.wfile.write(line)
                        self.wfile.flush()
                else:
                    resp_body = resp.read()
                    self.send_response(resp.status)
                    self._send_cors_headers()
                    ctype = resp.getheader("Content-Type", "application/json; charset=utf-8")
                    self.send_header("Content-Type", ctype)
                    self.send_header("Content-Length", str(len(resp_body)))
                    self.end_headers()
                    self.wfile.write(resp_body)
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                pass
            except Exception as exc:
                try:
                    self._send_json_cors(502, {"error": f"Không kết nối được Tầng 2 Backend: {exc}"})
                except Exception:
                    pass
            finally:
                conn.close()

        def do_OPTIONS(self) -> None:
            if self.path.startswith("/api/") and urlparse(self.path).path != "/api/admin/sim":
                self._proxy_to_backend("OPTIONS")
            else:
                self.send_response(204)
                self._send_cors_headers()
                self.send_header("Content-Length", "0")
                self.end_headers()

        def do_GET(self) -> None:
            if self.path.startswith("/api/"):
                self._proxy_to_backend("GET")
            else:
                self._serve_static(urlparse(self.path).path)

        def do_POST(self) -> None:
            if urlparse(self.path).path == "/api/admin/sim":
                self._handle_admin_sim()
            elif self.path.startswith("/api/"):
                self._proxy_to_backend("POST")
            else:
                self.send_error(405, "Method Not Allowed")

        def do_PUT(self) -> None:
            if self.path.startswith("/api/"):
                self._proxy_to_backend("PUT")
            else:
                self.send_error(405, "Method Not Allowed")

        def do_DELETE(self) -> None:
            if self.path.startswith("/api/"):
                self._proxy_to_backend("DELETE")
            else:
                self.send_error(405, "Method Not Allowed")

    return Tier3ClientHandler


def create_client_server(
    host: str = "0.0.0.0",
    port: int = 3000,
    backend_url: str = "http://127.0.0.1:8000",
) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer((host, port), make_client_handler(backend_url))
    server.daemon_threads = True
    return server


def main() -> None:
    parser = argparse.ArgumentParser(description="SmartSwapEV IoT Tier 3 Client App")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=3000)
    parser.add_argument("--backend-url", default="http://127.0.0.1:8000")
    args = parser.parse_args()

    server = create_client_server(host=args.host, port=args.port, backend_url=args.backend_url)
    print(f"[Tier 3 Client App] Web/Mobile UI: http://127.0.0.1:{args.port}")
    print(f"[Tier 3 Client App] Reverse Proxy: /api/* -> {args.backend_url}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[Tier 3 Client App] Shutting down...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
