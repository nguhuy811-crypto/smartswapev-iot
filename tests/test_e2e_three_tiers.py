"""End-to-End 3-Tier Integration Tests across Tier 1 Hardware, Tier 2 Backend, and Tier 3 Client App."""

from __future__ import annotations

import http.client
import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
TIER1_DIR = PROJECT_ROOT / "tier1-hardware-sim"
TIER2_DIR = PROJECT_ROOT / "tier2-backend-server"
TIER3_DIR = PROJECT_ROOT / "tier3-client-app"

for p in (str(TIER2_DIR), str(TIER1_DIR), str(TIER3_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from app_main import create_client_server
from main import create_server as create_tier2_server
from simulator_main import create_simulator_server


def http_json(url: str, method: str = "GET", payload: dict | None = None, token: str | None = None) -> tuple[int, dict]:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        return err.code, json.loads(err.read().decode("utf-8"))


class TestThreeTiersEndToEnd(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp_dir.name) / "e2e_smartswapev.db"

        # Boot Tier 2 on ephemeral port
        self.tier2_server, self.tier2_container, self.watchdog = create_tier2_server(
            host="127.0.0.1",
            port=0,
            db_path=self.db_path,
            start_watchdog=False,
        )
        t2_port = self.tier2_server.server_address[1]
        self.tier2_url = f"http://127.0.0.1:{t2_port}"
        threading.Thread(target=self.tier2_server.serve_forever, daemon=True).start()

        # Boot Tier 1 Hardware Simulator on ephemeral port pointing to Tier 2
        self.tier1_server, self.cluster = create_simulator_server(
            host="127.0.0.1",
            port=0,
            backend_url=self.tier2_url,
            start_loop=False,
        )
        t1_port = self.tier1_server.server_address[1]
        self.tier1_url = f"http://127.0.0.1:{t1_port}"
        threading.Thread(target=self.tier1_server.serve_forever, daemon=True).start()

        # Boot Tier 3 Client App Reverse Proxy on ephemeral port pointing to Tier 2
        self.tier3_server = create_client_server(
            host="127.0.0.1",
            port=0,
            backend_url=self.tier2_url,
        )
        t3_port = self.tier3_server.server_address[1]
        self.tier3_port = t3_port
        self.tier3_url = f"http://127.0.0.1:{t3_port}"
        threading.Thread(target=self.tier3_server.serve_forever, daemon=True).start()

    def tearDown(self) -> None:
        self.tier3_server.shutdown()
        self.tier3_server.server_close()
        self.cluster.stop()
        self.tier1_server.shutdown()
        self.tier1_server.server_close()
        if self.watchdog:
            self.watchdog.stop()
        self.tier2_server.shutdown()
        self.tier2_server.server_close()
        self.tier2_container.db.close()
        self.tmp_dir.cleanup()

    def test_e2e_qr_swap_through_tier3_and_tier1_hardware(self) -> None:
        # 1. Login rider01 via Tier 3 Proxy
        status, login_res = http_json(
            f"{self.tier3_url}/api/auth/login",
            method="POST",
            payload={"username": "rider01", "password": "rider123"},
        )
        self.assertEqual(status, 200)
        token = login_res["token"]

        # 2. Generate QR token & initiate swap via Tier 3 Proxy
        status, qr_res = http_json(
            f"{self.tier3_url}/api/auth/qr-token",
            method="POST",
            payload={"station_code": "STN-HUST-01"},
            token=token,
        )
        self.assertEqual(status, 200)

        status, swap_res = http_json(
            f"{self.tier3_url}/api/swaps/initiate",
            method="POST",
            payload={
                "station_code": "STN-HUST-01",
                "auth_method": "QR",
                "qr_token": qr_res["qr_token"],
            },
            token=token,
        )
        self.assertEqual(status, 201)
        self.assertEqual(swap_res["swap"]["state"], "AWAITING_RETURN")

        # 3. Tier 1 syncs with Tier 2 -> receives UNLOCK_SLOT #5 and ACKs it
        status, sync_res = http_json(
            f"{self.tier1_url}/sim/sync-now",
            method="POST",
            payload={"station_code": "STN-HUST-01"},
        )
        self.assertEqual(status, 200)
        self.assertTrue(sync_res["station"]["last_sync_ok"])
        self.assertEqual(sync_res["station"]["active_swap"]["session_code"], swap_res["swap"]["session_code"])

        # 4. Rider physically inserts old battery & takes full battery on Tier 1 Workbench
        status, _ = http_json(
            f"{self.tier1_url}/sim/swap-event",
            method="POST",
            payload={"station_code": "STN-HUST-01", "action": "BATTERY_INSERTED"},
        )
        self.assertEqual(status, 200)

        status, done_res = http_json(
            f"{self.tier1_url}/sim/swap-event",
            method="POST",
            payload={"station_code": "STN-HUST-01", "action": "BATTERY_TAKEN"},
        )
        self.assertEqual(status, 200)
        self.assertEqual(done_res["swap"]["state"], "COMPLETED")
        self.assertEqual(done_res["swap"]["fee_vnd"], 17200)

        # 5. Verify updated wallet & new battery via Tier 3 Proxy
        status, me_res = http_json(f"{self.tier3_url}/api/auth/me", token=token)
        self.assertEqual(status, 200)
        self.assertEqual(me_res["active_battery"]["battery_uid"], "BAT-LFP-001")
        self.assertEqual(me_res["user"]["wallet_balance_vnd"], 232800)

    def test_e2e_rfid_swap_and_edge_failsafe_during_wifi_loss(self) -> None:
        # 1. Tap rider02 RFID card on Tier 1 STN-CG-02
        status, rfid_res = http_json(
            f"{self.tier1_url}/sim/rfid-tap",
            method="POST",
            payload={"station_code": "STN-CG-02", "rfid_uid": "E5F60718"},
        )
        self.assertEqual(status, 200)
        self.assertEqual(rfid_res["swap"]["auth_method"], "RFID")

        status, _ = http_json(
            f"{self.tier1_url}/sim/swap-event",
            method="POST",
            payload={"station_code": "STN-CG-02", "action": "BATTERY_INSERTED"},
        )
        self.assertEqual(status, 200)

        status, done_res = http_json(
            f"{self.tier1_url}/sim/swap-event",
            method="POST",
            payload={"station_code": "STN-CG-02", "action": "BATTERY_TAKEN"},
        )
        self.assertEqual(status, 200)
        self.assertEqual(done_res["swap"]["state"], "COMPLETED")

        # 2. Drop WiFi on STN-CG-02 and inject thermal runaway -> verify Edge Fail-Safe activates autonomously
        status, _ = http_json(
            f"{self.tier1_url}/sim/scenario",
            method="POST",
            payload={"station_code": "STN-CG-02", "scenario": "wifi_loss"},
        )
        self.assertEqual(status, 200)

        status, fault_res = http_json(
            f"{self.tier1_url}/sim/scenario",
            method="POST",
            payload={"station_code": "STN-CG-02", "scenario": "thermal_runaway", "slot_number": 3},
        )
        self.assertEqual(status, 200)
        st = fault_res["station"]
        self.assertFalse(st["wifi_connected"])
        self.assertTrue(st["edge_failsafe_active"])
        self.assertTrue(st["fire_suppression_on"])
        self.assertFalse(st["slots"][2]["charger_on"])

        # 3. Restore WiFi and sync -> Tier 2 immediately enters EMERGENCY and creates CRITICAL alert
        status, _ = http_json(
            f"{self.tier1_url}/sim/scenario",
            method="POST",
            payload={"station_code": "STN-CG-02", "scenario": "restore_wifi"},
        )
        self.assertEqual(status, 200)

        status, alerts_res = http_json(f"{self.tier3_url}/api/alerts?status=OPEN")
        self.assertEqual(status, 200)
        self.assertTrue(
            any(a["station_code"] == "STN-CG-02" and a["severity"] == "CRITICAL" for a in alerts_res["alerts"])
        )

    def test_e2e_auth_channels_through_tier3_proxy(self) -> None:
        # Đăng nhập bằng SĐT
        status, res = http_json(f"{self.tier3_url}/api/auth/login", "POST", {"identifier": "0912345678", "password": "rider123"})
        self.assertEqual(status, 200)
        token = res["token"]

        # Bật vân tay -> đăng nhập lại chỉ bằng thiết bị
        status, enr = http_json(f"{self.tier3_url}/api/auth/biometric/enroll", "POST",
                                {"credential_id": "SIM-0123456789abcdef", "device_name": "Test PC", "method": "SIMULATED"}, token)
        self.assertEqual(status, 201)
        status, bio = http_json(f"{self.tier3_url}/api/auth/biometric/login", "POST",
                                {"credential_id": "SIM-0123456789abcdef", "device_secret": enr["device_secret"]})
        self.assertEqual(status, 200)
        self.assertEqual(bio["login_method"], "BIOMETRIC")
        status, bad = http_json(f"{self.tier3_url}/api/auth/biometric/login", "POST",
                                {"credential_id": "SIM-0123456789abcdef", "device_secret": "sai"})
        self.assertEqual(status, 401)

        # Tắt vân tay -> thu hồi
        status, _ = http_json(f"{self.tier3_url}/api/auth/biometric/disable", "POST", {}, token)
        self.assertEqual(status, 200)
        status, _ = http_json(f"{self.tier3_url}/api/auth/biometric/login", "POST",
                              {"credential_id": "SIM-0123456789abcdef", "device_secret": enr["device_secret"]})
        self.assertEqual(status, 401)

        # OTP qua SĐT
        status, otp = http_json(f"{self.tier3_url}/api/auth/otp/request", "POST", {"phone": "0987654321"})
        self.assertEqual(status, 200)
        status, ok = http_json(f"{self.tier3_url}/api/auth/otp/verify", "POST", {"phone": "0987654321", "otp": otp["demo_otp"]})
        self.assertEqual(status, 200)
        self.assertEqual(ok["user"]["username"], "rider02")

        # Đăng ký + thống kê
        status, reg = http_json(f"{self.tier3_url}/api/auth/register", "POST",
                                {"full_name": "Phạm Mai", "phone": "0977000111", "email": "mai@gmail.com", "password": "abcdef"})
        self.assertEqual(status, 201)
        status, stats = http_json(f"{self.tier3_url}/api/stats/me", token=reg["token"])
        self.assertEqual(status, 200)
        self.assertEqual(stats["total_swaps"], 0)
        self.assertEqual(len(stats["daily_spending"]), 7)

    def test_e2e_sse_stream_via_tier3_proxy(self) -> None:
        conn = http.client.HTTPConnection("127.0.0.1", self.tier3_port, timeout=5)
        conn.request("GET", "/api/stream")
        resp = conn.getresponse()
        self.assertEqual(resp.status, 200)

        # Read initial connected event
        first_chunk = b""
        for _ in range(4):
            line = resp.readline()
            first_chunk += line
            if line == b"\n":
                break
        self.assertIn(b"event: connected", first_chunk)

        # Trigger Tier 1 sync -> Tier 2 emits SSE telemetry -> Tier 3 streams it immediately
        status, _ = http_json(
            f"{self.tier1_url}/sim/sync-now",
            method="POST",
            payload={"station_code": "STN-HUST-01"},
        )
        self.assertEqual(status, 200)

        second_chunk = b""
        for _ in range(6):
            line = resp.readline()
            second_chunk += line
            if line == b"\n" and b"event: telemetry" in second_chunk:
                break
        self.assertIn(b"event: telemetry", second_chunk)
        conn.close()

    def test_e2e_admin_noc_controls_and_overview(self) -> None:
        # 1. Rider cannot access admin overview (RBAC 403)
        _, rider_login = http_json(
            f"{self.tier3_url}/api/auth/login", "POST", {"identifier": "rider01", "password": "rider123"}
        )
        status, _ = http_json(f"{self.tier3_url}/api/admin/overview", token=rider_login["token"])
        self.assertEqual(status, 403)

        # 2. Admin login + overview + wallet credit
        _, admin_login = http_json(
            f"{self.tier3_url}/api/auth/login", "POST", {"identifier": "admin@gmail.com", "password": "admin"}
        )
        admin_tok = admin_login["token"]
        status, ov = http_json(f"{self.tier3_url}/api/admin/overview", token=admin_tok)
        self.assertEqual(status, 200)
        self.assertEqual(len(ov["riders"]), 2)
        rider1_id = next(r["id"] for r in ov["riders"] if r["username"] == "rider01")

        status, cr = http_json(
            f"{self.tier3_url}/api/admin/users/{rider1_id}/credit",
            "POST",
            {"amount_vnd": 25000, "reason": "Hỗ trợ khách hàng"},
            token=admin_tok,
        )
        self.assertEqual(status, 200)
        self.assertEqual(cr["wallet_balance_vnd"], 275000)

        # 3. Admin sets charge current & buzzer -> Tier 1 sync executes both commands
        status, _ = http_json(
            f"{self.tier3_url}/api/stations/STN-HUST-01/control",
            "POST",
            {"action": "SET_CHARGE_CURRENT", "current_a": 18.5},
            token=admin_tok,
        )
        self.assertEqual(status, 200)
        status, _ = http_json(
            f"{self.tier3_url}/api/stations/STN-HUST-01/control",
            "POST",
            {"action": "SET_BUZZER", "buzzer_on": True},
            token=admin_tok,
        )
        self.assertEqual(status, 200)

        status, sync_res = http_json(
            f"{self.tier1_url}/sim/sync-now", "POST", {"station_code": "STN-HUST-01"}
        )
        self.assertEqual(status, 200)
        self.assertEqual(sync_res["station"]["max_charge_current_a"], 18.5)
        self.assertTrue(sync_res["station"]["buzzer_on"])


    def test_e2e_customer_sync_with_admin_notices(self) -> None:
        t3 = self.tier3_url
        status, guest = http_json(f"{t3}/api/auth/guest", "POST", {})
        self.assertEqual(status, 201)
        gtok = guest["token"]
        _, admin = http_json(f"{t3}/api/auth/login", "POST", {"identifier": "admin@gmail.com", "password": "admin"})
        atok = admin["token"]

        # Khách không được gửi thông báo / kích hoạt kịch bản
        status, _ = http_json(f"{t3}/api/notices", "POST", {"title": "x", "message": "y"}, gtok)
        self.assertEqual(status, 403)
        status, _ = http_json(f"{t3}/api/stations/STN-CG-02/playbook", "POST", {"playbook": "smoke"}, gtok)
        self.assertEqual(status, 403)

        # Admin gửi thông báo -> khách thấy
        status, _ = http_json(f"{t3}/api/notices", "POST",
                              {"title": "Bảo trì", "message": "Trạm Bách Khoa bảo trì 1 giờ", "level": "warn",
                               "station_code": "STN-HUST-01"}, atok)
        self.assertEqual(status, 201)
        status, lst = http_json(f"{t3}/api/notices", token=gtok)
        self.assertEqual(status, 200)
        self.assertTrue(any(n["title"] == "Bảo trì" for n in lst["notices"]))

        # Admin chuyển trạm sang bảo trì -> khách thấy trạng thái và không thể đổi pin
        http_json(f"{t3}/api/stations/STN-HUST-01/control", "POST", {"action": "SET_MAINTENANCE", "active": True}, atok)
        _, stations = http_json(f"{t3}/api/stations", token=gtok)
        self.assertEqual(next(s for s in stations["stations"] if s["station_code"] == "STN-HUST-01")["status"], "MAINTENANCE")
        _, qr = http_json(f"{t3}/api/auth/qr-token", "POST", {"station_code": "STN-HUST-01"}, gtok)
        status, err = http_json(f"{t3}/api/swaps/initiate", "POST",
                                {"station_code": "STN-HUST-01", "auth_method": "QR", "qr_token": qr["qr_token"]}, gtok)
        self.assertEqual(status, 409)
        self.assertEqual(err["code"], "STATION_MAINTENANCE")

        # Kích hoạt kịch bản -> thông báo sự cố cho khách; đóng sự cố -> tự kết thúc
        status, pb = http_json(f"{t3}/api/stations/STN-CG-02/playbook", "POST", {"playbook": "smoke"}, atok)
        self.assertEqual(status, 200)
        inc_id = pb["incident"]["id"]
        _, lst = http_json(f"{t3}/api/notices", token=gtok)
        self.assertTrue(any(n.get("incident_id") == inc_id for n in lst["notices"]))
        http_json(f"{t3}/api/incidents/{inc_id}/close", "POST", {}, atok)
        _, lst = http_json(f"{t3}/api/notices", token=gtok)
        self.assertFalse(any(n.get("incident_id") == inc_id for n in lst["notices"]))


    def test_e2e_feedback_collection(self) -> None:
        t3 = self.tier3_url
        _, guest = http_json(f"{t3}/api/auth/guest", "POST", {})
        gtok = guest["token"]
        _, rider = http_json(f"{t3}/api/auth/login", "POST", {"identifier": "0912345678", "password": "rider123"})
        rtok = rider["token"]
        _, admin = http_json(f"{t3}/api/auth/login", "POST", {"identifier": "admin@gmail.com", "password": "admin"})
        atok = admin["token"]

        status, mine0 = http_json(f"{t3}/api/feedback/me", token=gtok)
        self.assertEqual(status, 200)
        self.assertIsNone(mine0["feedback"])

        status, _ = http_json(f"{t3}/api/feedback", "POST", {"rating": 0, "comment": "x"}, gtok)
        self.assertEqual(status, 400)
        status, _ = http_json(f"{t3}/api/feedback", "POST", {"rating": 5, "category": "ui", "comment": "Giao diện rất đẹp"}, gtok)
        self.assertEqual(status, 201)

        status, mine1 = http_json(f"{t3}/api/feedback/me", token=gtok)
        self.assertEqual(status, 200)
        self.assertEqual(mine1["feedback"]["rating"], 5)
        self.assertEqual(mine1["feedback"]["comment"], "Giao diện rất đẹp")

        # Mỗi tài khoản chỉ được gửi đánh giá 1 lần duy nhất
        status, dup = http_json(f"{t3}/api/feedback", "POST", {"rating": 4, "category": "swap", "comment": "Gửi lại lần 2"}, gtok)
        self.assertEqual(status, 409)
        self.assertEqual(dup["code"], "FEEDBACK_ALREADY_SUBMITTED")

        # Tài khoản khác vẫn gửi đánh giá 1 lần bình thường
        status, _ = http_json(f"{t3}/api/feedback", "POST", {"rating": 5, "category": "swap", "comment": "Đổi pin rất nhanh và ổn định"}, rtok)
        self.assertEqual(status, 201)

        status, _ = http_json(f"{t3}/api/feedback", token=gtok)
        self.assertEqual(status, 403)  # khách không xem được góp ý của người khác
        status, res = http_json(f"{t3}/api/feedback", token=atok)
        self.assertEqual(status, 200)
        self.assertEqual(res["summary"]["count"], 2)
        self.assertEqual(res["summary"]["avg"], 5)
        self.assertEqual(res["feedback"][1]["comment"], "Giao diện rất đẹp")
        self.assertEqual(res["feedback"][1]["full_name"], guest["user"]["full_name"])

    def test_e2e_promos_loyalty_sim_proxy_and_cors(self) -> None:
        t3 = self.tier3_url
        _, rider = http_json(f"{t3}/api/auth/login", "POST", {"identifier": "0912345678", "password": "rider123"})
        rtok = rider["token"]
        _, admin = http_json(f"{t3}/api/auth/login", "POST", {"identifier": "admin@gmail.com", "password": "admin"})
        atok = admin["token"]

        # 1. GET /api/promos works & CORS headers + SSE buffering header are present
        conn = http.client.HTTPConnection("127.0.0.1", self.tier3_port, timeout=5)
        conn.request("GET", "/api/promos")
        resp = conn.getresponse()
        resp.read()
        self.assertEqual(resp.status, 200)
        self.assertEqual(resp.getheader("Access-Control-Allow-Origin"), "*")
        conn.close()

        conn = http.client.HTTPConnection("127.0.0.1", self.tier3_port, timeout=5)
        conn.request("GET", "/api/stream")
        sresp = conn.getresponse()
        self.assertEqual(sresp.status, 200)
        self.assertEqual(sresp.getheader("Access-Control-Allow-Origin"), "*")
        self.assertEqual(sresp.getheader("X-Accel-Buffering"), "no")
        conn.close()

        # 2. Admin creates & deletes custom promo; Rider forbidden; cannot delete builtin
        status, _ = http_json(f"{t3}/api/promos", "POST", {"code": "HACK", "title": "x", "type": "fixed", "value": 5000}, rtok)
        self.assertEqual(status, 403)
        status, created = http_json(
            f"{t3}/api/promos", "POST", {"code": "TETVIP26", "title": "Tết VIP", "type": "fixed", "value": 15000}, atok
        )
        self.assertEqual(status, 201)
        self.assertEqual(created["promo"]["code"], "TETVIP26")

        status, plist = http_json(f"{t3}/api/promos", token=rtok)
        self.assertEqual(status, 200)
        self.assertTrue(any(p["code"] == "TETVIP26" for p in plist["promos"]))

        status, _ = http_json(f"{t3}/api/promos/CHAOBAN", "DELETE", token=atok)
        self.assertEqual(status, 400)
        status, _ = http_json(f"{t3}/api/promos/TETVIP26", "DELETE", token=rtok)
        self.assertEqual(status, 403)
        status, del_res = http_json(f"{t3}/api/promos/TETVIP26", "DELETE", token=atok)
        self.assertEqual(status, 200)
        self.assertTrue(del_res["deleted"])

        # 3. Loyalty sync per user across requests
        status, l1 = http_json(f"{t3}/api/loyalty/me", "PUT", {"bonusPoints": 20, "claimedVouchers": ["CHAOBAN", "GOPY15"], "feedbackRewarded": True}, rtok)
        self.assertEqual(status, 200)
        status, l2 = http_json(f"{t3}/api/loyalty/me", token=rtok)
        self.assertEqual(status, 200)
        self.assertEqual(l2["loyalty"]["bonusPoints"], 20)
        self.assertIn("GOPY15", l2["loyalty"]["claimedVouchers"])

        # 4. /api/admin/sim allowed for ADMIN, blocked for RIDER, triggers Tier 1 & clears cleanly on normal
        prev_sim = os.environ.get("SMARTSWAP_SIM_URL")
        os.environ["SMARTSWAP_SIM_URL"] = self.tier1_url
        try:
            status, _ = http_json(f"{t3}/api/admin/sim", "POST", {"station_code": "STN-HUST-01", "scenario": "thermal_runaway"}, rtok)
            self.assertEqual(status, 403)
            status, sim_res = http_json(f"{t3}/api/admin/sim", "POST", {"station_code": "STN-HUST-01", "scenario": "thermal_runaway", "slot_number": 4}, atok)
            self.assertEqual(status, 200)
            # Advance real Tier 1 physics + sync cycles so cabinet heat spreads >48C to neighboring slots
            hust_sim = self.cluster.stations["STN-HUST-01"]
            for _ in range(12):
                hust_sim.step_physics()
                hust_sim.sync_with_backend(self.tier2_url)
            _, sts = http_json(f"{t3}/api/stations", token=atok)
            hust = next(s for s in sts["stations"] if s["station_code"] == "STN-HUST-01")
            self.assertEqual(hust["status"], "EMERGENCY")

            status, norm_res = http_json(f"{t3}/api/admin/sim", "POST", {"station_code": "STN-HUST-01", "scenario": "normal", "slot_number": 4}, atok)
            self.assertEqual(status, 200)
            # Run multiple real Tier 1 physics + telemetry sync cycles after reset
            for _ in range(5):
                hust_sim.step_physics()
                hust_sim.sync_with_backend(self.tier2_url)
            _, sts2 = http_json(f"{t3}/api/stations", token=atok)
            hust2 = next(s for s in sts2["stations"] if s["station_code"] == "STN-HUST-01")
            self.assertEqual(hust2["status"], "ONLINE")
            self.assertFalse(any(s["status"] in ("FAULT", "QUARANTINE") for s in hust2["slots"]))
            _, al_res = http_json(f"{t3}/api/alerts", token=atok)
            open_hust_alerts = [
                a for a in al_res.get("alerts", [])
                if a.get("station_code") == "STN-HUST-01" and a.get("status") != "RESOLVED"
            ]
            self.assertEqual(open_hust_alerts, [])
        finally:
            if prev_sim is None:
                os.environ.pop("SMARTSWAP_SIM_URL", None)
            else:
                os.environ["SMARTSWAP_SIM_URL"] = prev_sim


if __name__ == "__main__":
    unittest.main()
