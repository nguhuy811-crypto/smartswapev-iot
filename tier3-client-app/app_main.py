"""Entry point and Reverse-Proxy HTTP Server for Tier 3 Client Web/Mobile App."""

from __future__ import annotations

import argparse
import http.client
import mimetypes
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

APP_DIR = Path(__file__).resolve().parent
PUBLIC_DIR = APP_DIR / "public"


def make_client_handler(backend_url: str):
    parsed_backend = urlparse(backend_url.rstrip("/"))
    backend_host = parsed_backend.hostname or "127.0.0.1"
    backend_port = parsed_backend.port or (443 if parsed_backend.scheme == "https" else 80)

    class Tier3ClientHandler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, format: str, *args) -> None:
            return

        def _serve_static(self, rel_path: str) -> None:
            if not rel_path or rel_path == "/":
                rel_path = "index.html"
            target = (PUBLIC_DIR / rel_path.lstrip("/")).resolve()
            if not str(target).startswith(str(PUBLIC_DIR.resolve())) or not target.is_file():
                target = PUBLIC_DIR / "index.html"
            mime, _ = mimetypes.guess_type(str(target))
            data = target.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", f"{mime or 'application/octet-stream'}; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _proxy_to_backend(self, method: str) -> None:
            if self.path.startswith("/api/iot/") and os.environ.get("BLOCK_IOT_PROXY") == "1":
                msg = '{"error":"Endpoint phần cứng IoT không mở công khai","code":"FORBIDDEN"}'.encode("utf-8")
                self.send_response(403)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(msg)))
                self.end_headers()
                self.wfile.write(msg)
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
                    self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                    self.send_header("Cache-Control", "no-cache")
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
                    ctype = resp.getheader("Content-Type", "application/json; charset=utf-8")
                    self.send_header("Content-Type", ctype)
                    self.send_header("Content-Length", str(len(resp_body)))
                    self.end_headers()
                    self.wfile.write(resp_body)
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                pass
            except Exception as exc:
                err_bytes = f'{{"error":"Không kết nối được Tầng 2 Backend: {exc}"}}'.encode("utf-8")
                try:
                    self.send_response(502)
                    self.send_header("Content-Type", "application/json; charset=utf-8")
                    self.send_header("Content-Length", str(len(err_bytes)))
                    self.end_headers()
                    self.wfile.write(err_bytes)
                except Exception:
                    pass
            finally:
                conn.close()

        def do_OPTIONS(self) -> None:
            if self.path.startswith("/api/"):
                self._proxy_to_backend("OPTIONS")
            else:
                self.send_response(204)
                self.send_header("Content-Length", "0")
                self.end_headers()

        def do_GET(self) -> None:
            if self.path.startswith("/api/"):
                self._proxy_to_backend("GET")
            else:
                self._serve_static(urlparse(self.path).path)

        def do_POST(self) -> None:
            if self.path.startswith("/api/"):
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
