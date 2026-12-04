"""Chạy Backend (Tầng 2) + Phần cứng mô phỏng (Tầng 1) NGAY TRONG TRÌNH DUYỆT bằng Pyodide.

Dùng cho bản "mở là chạy" trên GitHub Pages: không cần server. Mỗi người truy cập có một
hệ thống riêng (CSDL SQLite trong bộ nhớ, tự lưu vào localStorage của trình duyệt).
Toàn bộ logic nghiệp vụ là mã Python thật của dự án, không viết lại.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import io
import json
import os
import sys

os.environ.setdefault("SMARTSWAP_NO_WAL", "1")            # WAL không chạy trên hệ file ảo của trình duyệt
os.environ.setdefault("SMARTSWAP_PBKDF2_ITER", "20000")  # nhẹ hơn cho trình duyệt (chỉ bản demo)
os.environ.setdefault("SMARTSWAP_DATA_DIR", "/tmp/ssev")

ROOT = "/home/pyodide/ssev"
for p in (f"{ROOT}/tier2-backend-server", f"{ROOT}/tier1-hardware-sim"):
    if p not in sys.path:
        sys.path.insert(0, p)

if not hasattr(hashlib, "pbkdf2_hmac"):  # Pyodide có thể thiếu OpenSSL -> tự cài PBKDF2-HMAC-SHA256
    def _pbkdf2(name, password, salt, iterations, dklen=None):
        u = hmac.digest(password, salt + b"\x00\x00\x00\x01", name)
        t = int.from_bytes(u, "big")
        for _ in range(iterations - 1):
            u = hmac.digest(password, u, name)
            t ^= int.from_bytes(u, "big")
        return t.to_bytes(len(u), "big")[: dklen or len(u)]

    hashlib.pbkdf2_hmac = _pbkdf2

DB_FILE = "/tmp/ssev/smartswapev.db"
container = None
cluster = None
_Req = None


def _make_req_class(Handler):
    class FakeReq(Handler):
        """Gọi thẳng các route của Handler HTTP thật mà không cần socket."""

        def __init__(self, method, path, headers, body):
            self.command = method
            self.path = path
            self.headers = _Headers({k.lower(): v for k, v in headers.items()})
            raw = body.encode("utf-8")
            self.headers["content-length"] = str(len(raw))
            self.rfile = io.BytesIO(raw)
            self.wfile = io.BytesIO()
            self._status = 200
            self._hdrs = {}

        def send_response(self, code, message=None):
            self._status = code

        def send_header(self, key, value):
            self._hdrs[key] = value

        def end_headers(self):
            pass

    return FakeReq


class _Headers(dict):
    def get(self, key, default=None):
        return super().get(str(key).lower(), default)

    def __getitem__(self, key):
        return super().__getitem__(str(key).lower())

    def __setitem__(self, key, value):
        super().__setitem__(str(key).lower(), value)


def dispatch(method: str, path: str, headers_json: str, body: str) -> str:
    req = _Req(method, path, json.loads(headers_json or "{}"), body or "")
    getattr(req, "do_" + method)()
    return json.dumps({
        "status": req._status,
        "ctype": req._hdrs.get("Content-Type", "application/json"),
        "body": req.wfile.getvalue().decode("utf-8"),
    })


def _inproc_http(url, method="GET", payload=None, headers=None):
    """Thay urllib của Tầng 1: gọi thẳng Backend trong cùng trình duyệt."""
    path = url.split("inproc", 1)[1]
    res = json.loads(dispatch(method, path, json.dumps(headers or {}),
                              json.dumps(payload) if payload is not None else ""))
    data = json.loads(res["body"]) if res["body"] else {}
    if res["status"] >= 400:
        raise RuntimeError(data.get("error", f"HTTP {res['status']}"))
    return data


def boot(saved_b64: str = "") -> bool:
    global container, cluster, _Req
    os.makedirs("/tmp/ssev", exist_ok=True)
    if saved_b64:
        with open(DB_FILE, "wb") as f:
            f.write(base64.b64decode(saved_b64))
    from main import build_backend_app
    from app.presentation.http_handler import make_handler
    import sim_engine.virtual_station as vs

    container, _ = build_backend_app(db_path=DB_FILE, start_watchdog=False)
    _Req = _make_req_class(make_handler(container))
    vs._http_json = _inproc_http
    cluster = vs.HardwareSimCluster(backend_url="http://inproc")
    cluster.tick_once()
    return True


def sim_tick() -> bool:
    cluster.tick_once()
    return True


def resolver_tick() -> bool:
    container.incident_service.tick()
    return True


def sim_scenario(station_code: str, name: str, slot_number: int = 4) -> bool:
    from sim_engine.scenarios import apply_scenario

    st = cluster.stations[station_code]
    apply_scenario(st, name, slot_number=int(slot_number))
    st.step_physics()
    st.sync_with_backend(cluster.backend_url)
    return True


def stream_open() -> str:
    cid, _ = container.sse_broker.subscribe()
    return cid


def stream_pull(cid: str) -> str:
    subs = container.sse_broker._subscribers
    q = subs.get(cid)
    if q is None:
        return "null"
    items = []
    while not q.empty():
        et, payload = q.get_nowait()
        items.append([et, payload])
    return json.dumps(items)


def stream_close(cid: str) -> bool:
    container.sse_broker.unsubscribe(cid)
    return True


def export_db() -> str:
    conn = container.db.conn
    with container.db.lock:
        conn.execute("DELETE FROM bms_telemetry WHERE id NOT IN (SELECT id FROM bms_telemetry ORDER BY id DESC LIMIT 300)")
        conn.execute("VACUUM")
    with open(DB_FILE, "rb") as f:
        return base64.b64encode(f.read()).decode("ascii")
