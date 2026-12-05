"""Start SmartSwapEV.Web.exe on an isolated temp port/DB, seed realistic demo data,
capture 20 live UI screenshots via headless Chrome CDP, and cleanly tear down.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import shutil
import socket
import struct
import subprocess
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
WEB_DIR = ROOT_DIR / "src" / "SmartSwapEV.Web"
WEB_EXE = WEB_DIR / "bin" / "Debug" / "net10.0" / "SmartSwapEV.Web.exe"
OUT_DIR = ROOT_DIR / "docs" / "report_assets" / "screenshots"
CHROME_EXE = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")

SERVER_PORT = 18300
CDP_PORT = 19222
BASE_URL = f"http://127.0.0.1:{SERVER_PORT}"


def http_json(method: str, path: str, body: dict | None = None, token: str | None = None) -> tuple[int, dict]:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(BASE_URL + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            raw = resp.read().decode("utf-8")
            return resp.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace")
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, {"raw": raw}


def wait_for_http(url: str, timeout: float = 25.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as resp:
                if resp.status == 200:
                    return
        except Exception:
            time.sleep(0.3)
    raise TimeoutError(f"Timed out waiting for {url}")


class CdpClient:
    """Minimal RFC 6455 WebSocket + Chrome DevTools Protocol client (stdlib only)."""

    def __init__(self, ws_url: str) -> None:
        parsed = urllib.parse.urlparse(ws_url)
        host = parsed.hostname or "127.0.0.1"
        port = parsed.port or 80
        path = parsed.path + (f"?{parsed.query}" if parsed.query else "")

        self.sock = socket.create_connection((host, port), timeout=30)
        key = base64.b64encode(os.urandom(16)).decode("ascii")
        handshake = (
            f"GET {path} HTTP/1.1\r\n"
            f"Host: {host}:{port}\r\n"
            f"Upgrade: websocket\r\n"
            f"Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            f"Sec-WebSocket-Version: 13\r\n\r\n"
        )
        self.sock.sendall(handshake.encode("ascii"))

        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise ConnectionError("CDP WebSocket handshake closed")
            buf += chunk
        hdr, rest = buf.split(b"\r\n\r\n", 1)
        if b"101 " not in hdr.split(b"\r\n", 1)[0]:
            raise ConnectionError(f"CDP handshake failed: {hdr!r}")
        self._buf = rest
        self._msg_id = 0

    def _recv_exact(self, n: int) -> bytes:
        while len(self._buf) < n:
            chunk = self.sock.recv(65536)
            if not chunk:
                raise ConnectionError("CDP socket closed mid-frame")
            self._buf += chunk
        out = self._buf[:n]
        self._buf = self._buf[n:]
        return out

    def _send_frame(self, opcode: int, payload: bytes) -> None:
        mask = os.urandom(4)
        length = len(payload)
        header = bytearray([0x80 | opcode])
        if length < 126:
            header.append(0x80 | length)
        elif length < 65536:
            header.append(0x80 | 126)
            header.extend(struct.pack("!H", length))
        else:
            header.append(0x80 | 127)
            header.extend(struct.pack("!Q", length))
        header.extend(mask)
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        self.sock.sendall(bytes(header) + masked)

    def _recv_message(self) -> str:
        chunks: list[bytes] = []
        while True:
            b1, b2 = self._recv_exact(2)
            fin = (b1 & 0x80) != 0
            opcode = b1 & 0x0F
            masked = (b2 & 0x80) != 0
            length = b2 & 0x7F
            if length == 126:
                length = struct.unpack("!H", self._recv_exact(2))[0]
            elif length == 127:
                length = struct.unpack("!Q", self._recv_exact(8))[0]
            mask_key = self._recv_exact(4) if masked else b""
            data = self._recv_exact(length)
            if masked:
                data = bytes(b ^ mask_key[i % 4] for i, b in enumerate(data))
            if opcode == 0x8:
                raise ConnectionError("WebSocket closed by server")
            if opcode == 0x9:
                self._send_frame(0xA, data)
                continue
            if opcode == 0xA:
                continue
            chunks.append(data)
            if fin:
                return b"".join(chunks).decode("utf-8", errors="replace")

    def call(self, method: str, params: dict | None = None) -> dict:
        self._msg_id += 1
        cid = self._msg_id
        self._send_frame(0x1, json.dumps({"id": cid, "method": method, "params": params or {}}).encode("utf-8"))
        while True:
            msg = json.loads(self._recv_message())
            if msg.get("id") == cid:
                if "error" in msg:
                    raise RuntimeError(f"CDP {method} error: {msg['error']}")
                return msg.get("result", {})

    def eval_js(self, expr: str):
        res = self.call("Runtime.evaluate", {"expression": expr, "awaitPromise": True, "returnByValue": True})
        if "exceptionDetails" in res:
            raise RuntimeError(f"JS error: {res['exceptionDetails']}")
        return res.get("result", {}).get("value")

    def set_viewport(self, width: int, height: int, mobile: bool = False) -> None:
        self.call(
            "Emulation.setDeviceMetricsOverride",
            {"width": width, "height": height, "deviceScaleFactor": 2, "mobile": mobile},
        )

    def screenshot(self, out_path: Path) -> None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        res = self.call("Page.captureScreenshot", {"format": "png", "fromSurface": True})
        out_path.write_bytes(base64.b64decode(res["data"]))

    def close(self) -> None:
        try:
            self.sock.close()
        except Exception:
            pass


def wait_for_cdp_ws() -> str:
    wait_for_http(f"http://127.0.0.1:{CDP_PORT}/json/version", timeout=20)
    with urllib.request.urlopen(f"http://127.0.0.1:{CDP_PORT}/json/list", timeout=5) as resp:
        targets = json.loads(resp.read().decode("utf-8"))
    for t in targets:
        if t.get("type") == "page" and t.get("webSocketDebuggerUrl"):
            return t["webSocketDebuggerUrl"]
    req = urllib.request.Request(f"http://127.0.0.1:{CDP_PORT}/json/new?about:blank", method="PUT")
    with urllib.request.urlopen(req, timeout=5) as resp:
        t = json.loads(resp.read().decode("utf-8"))
    return t["webSocketDebuggerUrl"]


def main() -> None:
    if not WEB_EXE.exists():
        raise FileNotFoundError(f"Built web binary missing: {WEB_EXE}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    tmp_data = Path(tempfile.mkdtemp(prefix="ssev_report_data_"))
    tmp_chrome = Path(tempfile.mkdtemp(prefix="ssev_report_chrome_"))
    server_proc = None
    chrome_proc = None
    cdp = None

    try:
        env = os.environ.copy()
        env["ASPNETCORE_URLS"] = BASE_URL
        env["SMARTSWAP_DATA_DIR"] = str(tmp_data)
        env["BLOCK_IOT_PROXY"] = "0"

        server_proc = subprocess.Popen(
            [str(WEB_EXE)],
            cwd=str(WEB_DIR),
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        wait_for_http(f"{BASE_URL}/api/health", timeout=25)
        time.sleep(3.5)  # allow HardwareSimHostedService to generate telemetry history points

        # Seed realistic activity via REST API
        st, r1_login = http_json("POST", "/api/auth/login", {"identifier": "0912345678", "password": "rider123"})
        assert st == 200, r1_login
        r1_token = r1_login["token"]

        st, r2_login = http_json("POST", "/api/auth/login", {"identifier": "0987654321", "password": "rider123"})
        assert st == 200, r2_login
        r2_token = r2_login["token"]

        st, adm_login = http_json("POST", "/api/auth/login", {"identifier": "admin@gmail.com", "password": "admin"})
        assert st == 200, adm_login
        adm_token = adm_login["token"]

        # Rider01 topup + 1 completed QR swap on STN-HUST-01 (with CHAOBAN discount)
        http_json("POST", "/api/wallet/topup", {"amount_vnd": 100000, "payment_method": "MOMO_QR"}, r1_token)
        st, qr_res = http_json("POST", "/api/auth/qr-token", {"station_code": "STN-HUST-01"}, r1_token)
        assert st == 200, qr_res
        st, sw_init = http_json(
            "POST",
            "/api/swaps/initiate",
            {"station_code": "STN-HUST-01", "auth_method": "QR", "qr_token": qr_res["qr_token"]},
            r1_token,
        )
        assert st == 201, sw_init
        scode1 = sw_init["swap"]["session_code"]
        http_json("POST", f"/api/swaps/{scode1}/return", {"soc": 18, "soh": 96, "temp_c": 31.0, "cell_delta_mv": 19.0}, r1_token)
        http_json("POST", f"/api/swaps/{scode1}/dispense", {"discount_vnd": 10000, "discount_label": "CHAOBAN"}, r1_token)

        # Rider02 submits 5-star feedback + Admin broadcasts welcome info notice
        http_json(
            "POST",
            "/api/feedback",
            {"rating": 5, "category": "swap", "comment": "Đổi pin QR rất nhanh, dữ liệu BMS và ví điện tử minh bạch!"},
            r2_token,
        )
        http_json(
            "POST",
            "/api/notices",
            {
                "station_code": "STN-HUST-01",
                "level": "info",
                "title": "Ưu đãi sinh viên Bách Khoa",
                "message": "Nhập mã CHAOBAN để giảm ngay 10.000đ cho lần đổi pin đầu tiên tại trạm Cổng Parabol.",
            },
            adm_token,
        )

        # Start headless Chrome with CDP
        chrome_proc = subprocess.Popen(
            [
                str(CHROME_EXE),
                "--headless=new",
                "--disable-gpu",
                "--no-sandbox",
                "--hide-scrollbars",
                "--remote-allow-origins=*",
                f"--remote-debugging-port={CDP_PORT}",
                f"--user-data-dir={tmp_chrome}",
                "about:blank",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        ws_url = wait_for_cdp_ws()
        cdp = CdpClient(ws_url)
        cdp.call("Page.enable")
        cdp.call("Runtime.enable")

        def nav(url: str, wait_s: float = 1.2) -> None:
            cdp.call("Page.navigate", {"url": url})
            time.sleep(wait_s)

        def wait_app_ready(timeout_s: float = 10.0) -> None:
            deadline = time.time() + timeout_s
            while time.time() < deadline:
                ready = cdp.eval_js(
                    "Boolean(document.querySelector('#shell:not(.hidden)') && "
                    "document.querySelector('#page') && "
                    "document.querySelector('#page').innerHTML.trim().length > 40 && "
                    "!document.querySelector('#page .skel-page') && "
                    "typeof state !== 'undefined' && state.user && state.stations && state.stations.length > 0)"
                )
                if ready:
                    time.sleep(0.5)
                    return
                time.sleep(0.2)
            raise TimeoutError("Timed out waiting for SmartSwapEV SPA shell to render")

        def login_browser(token: str, page: str = "home", theme: str = "light", preview: bool = False) -> None:
            # Ensure origin is loaded before touching localStorage
            cur = cdp.eval_js("location.origin")
            if cur != BASE_URL:
                nav(f"{BASE_URL}/", 0.8)
            cdp.eval_js(
                f"""(() => {{
                    localStorage.setItem('smartswapev_token', {json.dumps(token)});
                    localStorage.setItem('ssev_theme', {json.dumps(theme)});
                    localStorage.setItem('ssev_preview', {json.dumps('1' if preview else '0')});
                    history.replaceState(null, '', '/#{page}');
                }})()"""
            )
            cdp.call("Page.reload", {"ignoreCache": True})
            wait_app_ready()
            cdp.eval_js("closeModal(); window.scrollTo(0, 0);")
            time.sleep(0.4)

        def go_page(page: str, scroll_y: int = 0, wait_s: float = 0.9) -> None:
            cdp.eval_js(f"closeModal(); go({json.dumps(page)}); window.scrollTo(0, {scroll_y});")
            time.sleep(wait_s)

        # Clear any obsolete screenshots from previous runs
        for old_png in OUT_DIR.glob("*.png"):
            old_png.unlink(missing_ok=True)

        shots: list[tuple[str, str]] = []

        # 1. Login & Register screens (light theme, zero error banners)
        cdp.set_viewport(1366, 840)
        nav(f"{BASE_URL}/", 1.0)
        cdp.eval_js("localStorage.clear(); localStorage.setItem('ssev_theme', 'light'); location.reload();")
        time.sleep(1.3)
        cdp.screenshot(OUT_DIR / "fig23_ui_login.png")
        shots.append(("fig23_ui_login.png", "Giao diện Đăng nhập hệ thống (Mật khẩu, OTP SMS, Đăng ký)"))

        cdp.eval_js("setAuthTab('register');")
        time.sleep(0.5)
        cdp.screenshot(OUT_DIR / "fig24_ui_register.png")
        shots.append(("fig24_ui_register.png", "Giao diện Đăng ký tài khoản khách hàng mới"))

        # 2. Rider App screens (rider01, normal healthy state)
        cdp.set_viewport(1366, 900)
        login_browser(r1_token, page="home", theme="light", preview=False)
        cdp.screenshot(OUT_DIR / "fig25_rider_home.png")
        shots.append(("fig25_rider_home.png", "Giao diện Trang chủ của khách hàng (Pin trên xe, Ví điện tử, Tác động xanh)"))

        go_page("stations", wait_s=0.9)
        cdp.screenshot(OUT_DIR / "fig26_rider_stations.png")
        shots.append(("fig26_rider_stations.png", "Giao diện Bản đồ trạm đổi pin và lưới 6 ngăn tủ"))

        go_page("swap", wait_s=0.8)
        cdp.eval_js("genQr();")
        time.sleep(0.9)
        cdp.eval_js("if ($('toastRoot')) $('toastRoot').innerHTML = '';")
        time.sleep(0.2)
        cdp.screenshot(OUT_DIR / "fig27_rider_swap_qr.png")
        shots.append(("fig27_rider_swap_qr.png", "Giao diện Đổi pin với mã QR động và các bước đổi pin"))

        # Active swap stepper view using rider02 on STN-CG-02
        st, qr2 = http_json("POST", "/api/auth/qr-token", {"station_code": "STN-CG-02"}, r2_token)
        assert st == 200, qr2
        st, sw2 = http_json(
            "POST",
            "/api/swaps/initiate",
            {"station_code": "STN-CG-02", "auth_method": "QR", "qr_token": qr2["qr_token"]},
            r2_token,
        )
        assert st == 201, sw2
        scode2 = sw2["swap"]["session_code"]
        login_browser(r2_token, page="swap", theme="light", preview=False)
        cdp.screenshot(OUT_DIR / "fig28_rider_swap_active.png")
        shots.append(("fig28_rider_swap_active.png", "Giao diện Phiên đổi pin đang thực hiện và lịch sử đổi pin"))
        # Finish rider02 swap cleanly so all stations return to clean normal state
        http_json("POST", f"/api/swaps/{scode2}/return", {"soc": 24, "soh": 94, "temp_c": 30.5, "cell_delta_mv": 21.0}, r2_token)
        http_json("POST", f"/api/swaps/{scode2}/dispense", {}, r2_token)

        # Back to rider01 for remaining Rider pages
        login_browser(r1_token, page="wallet", theme="light", preview=False)
        cdp.screenshot(OUT_DIR / "fig29_rider_wallet.png")
        shots.append(("fig29_rider_wallet.png", "Giao diện Ví điện tử, nạp tiền và biểu đồ chi tiêu 7 ngày"))

        go_page("battery", wait_s=0.8)
        cdp.screenshot(OUT_DIR / "fig30_rider_battery.png")
        shots.append(("fig30_rider_battery.png", "Giao diện Theo dõi thông số pin đang sử dụng (SoC, SoH, điện áp, nhiệt độ)"))

        go_page("rewards", wait_s=0.8)
        cdp.screenshot(OUT_DIR / "fig31_rider_rewards.png")
        shots.append(("fig31_rider_rewards.png", "Giao diện Ưu đãi, điểm danh 7 ngày và tính tiết kiệm xe điện"))

        go_page("feedback", wait_s=0.8)
        cdp.eval_js("if (typeof setFbStar === 'function') setFbStar(5);")
        time.sleep(0.4)
        cdp.screenshot(OUT_DIR / "fig32_rider_feedback.png")
        shots.append(("fig32_rider_feedback.png", "Giao diện Gửi đánh giá trải nghiệm dịch vụ"))

        go_page("profile", wait_s=0.8)
        cdp.screenshot(OUT_DIR / "fig33_rider_profile.png")
        shots.append(("fig33_rider_profile.png", "Giao diện Hồ sơ cá nhân và cài đặt bảo mật tài khoản"))

        # Mobile responsive viewport
        cdp.set_viewport(430, 860, mobile=True)
        login_browser(r1_token, page="home", theme="light", preview=False)
        cdp.screenshot(OUT_DIR / "fig34_rider_mobile.png")
        shots.append(("fig34_rider_mobile.png", "Giao diện Ứng dụng khách hàng trên màn hình điện thoại (Responsive)"))

        # 3. Admin NOC views (strictly normal healthy operation)
        cdp.set_viewport(1366, 920, mobile=False)
        login_browser(adm_token, page="home", theme="light", preview=False)
        time.sleep(0.4)
        cdp.screenshot(OUT_DIR / "fig35_admin_noc_home.png")
        shots.append(("fig35_admin_noc_home.png", "Giao diện Trang tổng quan quản trị (Doanh thu 7 ngày và tình trạng 12 ngăn pin)"))

        go_page("stations", wait_s=1.0)
        cdp.screenshot(OUT_DIR / "fig36_admin_stations.png")
        shots.append(("fig36_admin_stations.png", "Giao diện Quản lý mạng lưới trạm và thông số kỹ thuật tủ pin"))

        go_page("battery", wait_s=0.9)
        cdp.screenshot(OUT_DIR / "fig37_admin_fleet_bms.png")
        shots.append(("fig37_admin_fleet_bms.png", "Giao diện Quản lý đội pin và thông số BMS toàn hệ thống"))

        go_page("safety", wait_s=0.9)
        cdp.eval_js("const m = document.querySelector('.zone-row'); if (m && m.closest('.analytics')) m.closest('.analytics').scrollIntoView({block: 'start'});")
        time.sleep(0.6)
        cdp.screenshot(OUT_DIR / "fig38_admin_safety_matrix.png")
        shots.append(("fig38_admin_safety_matrix.png", "Giao diện Giám sát chỉ số an toàn tủ pin ở trạng thái hoạt động bình thường"))

        cdp.eval_js("const r = document.getElementById('chargeRange'); if (r && r.closest('.grid-2')) r.closest('.grid-2').scrollIntoView({block: 'start'});")
        time.sleep(0.6)
        cdp.screenshot(OUT_DIR / "fig39_admin_control_rules.png")
        shots.append(("fig39_admin_control_rules.png", "Giao diện Điều khiển ngăn tủ, cấu hình ngưỡng an toàn và nhật ký hoạt động"))

        go_page("customers", wait_s=0.9)
        cdp.screenshot(OUT_DIR / "fig40_admin_customers.png")
        shots.append(("fig40_admin_customers.png", "Giao diện Quản lý khách hàng, doanh thu, hỗ trợ ví và danh sách đánh giá"))

        go_page("rewards", wait_s=0.9)
        cdp.screenshot(OUT_DIR / "fig41_admin_rewards.png")
        shots.append(("fig41_admin_rewards.png", "Giao diện Quản lý chương trình ưu đãi và hạng thành viên (Quản trị viên)"))

        print(f"Captured {len(shots)} screenshots into {OUT_DIR}:")
        for fname, cap in shots:
            sz = (OUT_DIR / fname).stat().st_size
            print(f"  - {fname} ({sz:,} bytes): {cap}")
    finally:
        if cdp is not None:
            cdp.close()
        if chrome_proc is not None:
            chrome_proc.terminate()
            try:
                chrome_proc.wait(timeout=5)
            except Exception:
                chrome_proc.kill()
        if server_proc is not None:
            server_proc.terminate()
            try:
                server_proc.wait(timeout=5)
            except Exception:
                server_proc.kill()
        shutil.rmtree(tmp_data, ignore_errors=True)
        shutil.rmtree(tmp_chrome, ignore_errors=True)


if __name__ == "__main__":
    main()
