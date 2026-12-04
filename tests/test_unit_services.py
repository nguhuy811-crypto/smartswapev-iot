"""Unit tests for SmartSwapEV IoT Tier 2 Services (Auth, BMS Safety, Swap & Payment)."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
TIER2_DIR = PROJECT_ROOT / "tier2-backend-server"
if str(TIER2_DIR) not in sys.path:
    sys.path.insert(0, str(TIER2_DIR))

from app.domain.models import AppError
from main import build_backend_app


class TestSmartSwapServices(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp_dir.name) / "test_smartswapev.db"
        self.app, _ = build_backend_app(db_path=self.db_path, start_watchdog=False)

    def tearDown(self) -> None:
        self.app.db.close()
        self.tmp_dir.cleanup()

    def test_auth_login_qr_and_rbac(self) -> None:
        res = self.app.auth_service.login("rider01", "rider123")
        self.assertEqual(res["user"]["username"], "rider01")
        user = self.app.auth_service.authenticate_bearer(f"Bearer {res['token']}")
        self.assertEqual(user["role"], "RIDER")

        with self.assertRaises(AppError):
            self.app.auth_service.login("rider01", "wrong-pass")

        qr = self.app.auth_service.issue_qr_token(user["id"], "STN-HUST-01")
        self.assertTrue(qr["qr_token"].startswith("SWAPQR-"))
        payload = self.app.auth_service.verify_qr_token(qr["qr_token"], user["id"], "STN-HUST-01")
        self.assertEqual(payload["stn"], "STN-HUST-01")

        # Station mismatch must fail
        with self.assertRaises(AppError):
            self.app.auth_service.verify_qr_token(qr["qr_token"], user["id"], "STN-CG-02")

    def test_login_by_phone_email_and_register(self) -> None:
        by_phone = self.app.auth_service.login("+84 912 345 678", "rider123")
        self.assertEqual(by_phone["user"]["username"], "rider01")
        by_email = self.app.auth_service.login("HA.TRAN@gmail.com", "rider123")
        self.assertEqual(by_email["user"]["username"], "rider02")

        reg = self.app.auth_service.register("Lê Văn An", "0933 111 222", "an.le@gmail.com", "secret66", "29h1-11111")
        self.assertEqual(reg["user"]["wallet_balance_vnd"], 50000)
        self.assertIsNotNone(self.app.battery_repo.get_user_active_battery(reg["user"]["id"]))
        with self.assertRaises(AppError) as ctx:
            self.app.auth_service.register("Ai Đó", "0933111222", "x@gmail.com", "secret66")
        self.assertEqual(ctx.exception.code, "PHONE_TAKEN")
        self.assertEqual(self.app.auth_service.login("an.le@gmail.com", "secret66")["user"]["phone"], "0933111222")

    def test_sms_otp_login(self) -> None:
        sent = self.app.auth_service.request_otp("0912345678")
        with self.assertRaises(AppError):
            self.app.auth_service.verify_otp("0912345678", "000000" if sent["demo_otp"] != "000000" else "111111")
        res = self.app.auth_service.verify_otp("0912345678", sent["demo_otp"])
        self.assertEqual(res["login_method"], "SMS_OTP")
        with self.assertRaises(AppError):  # OTP chỉ dùng được 1 lần
            self.app.auth_service.verify_otp("0912345678", sent["demo_otp"])

    def test_biometric_enroll_login_and_revoke(self) -> None:
        user = self.app.user_repo.get_by_id(self.app.user_repo.get_by_username("rider01")["id"])
        enrolled = self.app.auth_service.enroll_biometric(user, "SIM-abcdef123456", "Chrome trên Windows", "SIMULATED")
        secret = enrolled["device_secret"]
        res = self.app.auth_service.biometric_login("SIM-abcdef123456", secret)
        self.assertEqual(res["user"]["username"], "rider01")
        self.assertEqual(res["login_method"], "BIOMETRIC")
        with self.assertRaises(AppError):
            self.app.auth_service.biometric_login("SIM-abcdef123456", "wrong-secret")
        self.assertEqual(self.app.auth_service.disable_biometric(user, "SIM-abcdef123456"), 1)
        with self.assertRaises(AppError):
            self.app.auth_service.biometric_login("SIM-abcdef123456", secret)

    def test_full_qr_swap_energy_and_billing(self) -> None:
        rider = self.app.user_repo.get_by_username("rider01")
        initial_balance = rider["wallet_balance_vnd"]  # 250000
        qr = self.app.auth_service.issue_qr_token(rider["id"], "STN-HUST-01")

        swap = self.app.swap_service.initiate_swap(
            user_id=rider["id"],
            station_code="STN-HUST-01",
            auth_method="QR",
            qr_token=qr["qr_token"],
        )
        self.assertEqual(swap["state"], "AWAITING_RETURN")
        self.assertEqual(swap["return_slot_number"], 5)  # empty slot on STN-HUST-01
        self.assertEqual(swap["dispense_slot_number"], 1)  # 98% SoC highest ready slot

        after_return = self.app.swap_service.confirm_battery_returned(swap["session_code"])
        self.assertEqual(after_return["state"], "DISPENSING")

        completed = self.app.swap_service.confirm_battery_dispensed(swap["session_code"])
        done_swap = completed["swap"]
        tx = completed["transaction"]

        # Energy delta: (98 - 18)% * 1800 Wh = 1440 Wh = 1.44 kWh
        # Fee: 10000 + 1.44 * 5000 = 17200 VND
        self.assertEqual(done_swap["state"], "COMPLETED")
        self.assertAlmostEqual(done_swap["energy_delta_wh"], 1440.0, places=1)
        self.assertEqual(done_swap["fee_vnd"], 17200)
        self.assertEqual(tx["amount_vnd"], -17200)
        self.assertEqual(tx["balance_after_vnd"], initial_balance - 17200)

        # Rider now holds BAT-LFP-001
        new_bat = self.app.battery_repo.get_user_active_battery(rider["id"])
        self.assertEqual(new_bat["battery_uid"], "BAT-LFP-001")

    def test_bms_degradation_marks_slot_fault_and_prevents_dispense(self) -> None:
        # Inject cell imbalance on Slot #1 (BAT-LFP-001) via telemetry
        self.app.iot_service.ingest_telemetry(
            "STN-HUST-01",
            "KEY-HUST-01",
            {
                "cabinet_temp_c": 31.0,
                "smoke_ppm": 20.0,
                "slots": [
                    {
                        "slot_number": 1,
                        "slot_temp_c": 35.0,
                        "soc": 98.0,
                        "soh": 97.0,
                        "cell_delta_mv": 185.0,
                        "bms_status": "CELL_IMBALANCE",
                    }
                ],
            },
        )
        station = self.app.station_repo.get_station_by_code("STN-HUST-01")
        slot1 = station["slots"][0]
        self.assertEqual(slot1["status"], "FAULT")
        self.assertEqual(slot1["bms_status"], "CELL_IMBALANCE")
        self.assertFalse(slot1["charger_on"])

        # Swap must skip FAULT slot #1 and choose slot #2 (95% SoC)
        rider = self.app.user_repo.get_by_username("rider01")
        qr = self.app.auth_service.issue_qr_token(rider["id"], "STN-HUST-01")
        swap = self.app.swap_service.initiate_swap(rider["id"], "STN-HUST-01", "QR", qr["qr_token"])
        self.assertEqual(swap["dispense_slot_number"], 2)

    def test_thermal_runaway_triggers_emergency_and_fire_suppression(self) -> None:
        res = self.app.iot_service.ingest_telemetry(
            "STN-HUST-01",
            "KEY-HUST-01",
            {
                "cabinet_temp_c": 63.5,
                "smoke_ppm": 450.0,
                "slots": [
                    {
                        "slot_number": 4,
                        "slot_temp_c": 69.0,
                        "soc": 74.0,
                        "soh": 95.0,
                        "cell_delta_mv": 22.0,
                    }
                ],
            },
        )
        st = res["station"]
        self.assertEqual(st["status"], "EMERGENCY")
        self.assertTrue(st["fire_suppression_on"])
        self.assertTrue(st["fan_on"])
        self.assertEqual(st["slots"][3]["status"], "QUARANTINE")

        cmd_types = {c["command_type"] for c in res["commands"]}
        self.assertIn("TRIGGER_FIRE_SUPPRESSION", cmd_types)
        self.assertIn("SET_FAN", cmd_types)
        self.assertIn("QUARANTINE_SLOT", cmd_types)

        alerts = self.app.alert_cmd_repo.list_alerts(status="OPEN")
        self.assertTrue(any(a["severity"] == "CRITICAL" for a in alerts))

        # Cannot initiate swap on EMERGENCY station
        rider = self.app.user_repo.get_by_username("rider01")
        qr = self.app.auth_service.issue_qr_token(rider["id"], "STN-HUST-01")
        with self.assertRaises(AppError) as ctx:
            self.app.swap_service.initiate_swap(rider["id"], "STN-HUST-01", "QR", qr["qr_token"])
        self.assertEqual(ctx.exception.code, "STATION_EMERGENCY")

    def test_insufficient_balance_and_wallet_topup(self) -> None:
        rider2 = self.app.user_repo.get_by_username("rider02")
        self.app.user_repo.update_wallet_balance(rider2["id"], 2000)

        qr = self.app.auth_service.issue_qr_token(rider2["id"], "STN-CG-02")
        with self.assertRaises(AppError) as ctx:
            self.app.swap_service.initiate_swap(rider2["id"], "STN-CG-02", "QR", qr["qr_token"])
        self.assertEqual(ctx.exception.code, "INSUFFICIENT_BALANCE")

        topup = self.app.swap_service.topup_wallet(rider2["id"], 50000, "MOMO_QR")
        self.assertEqual(topup["wallet_balance_vnd"], 52000)

        swap = self.app.swap_service.initiate_swap(rider2["id"], "STN-CG-02", "QR", qr["qr_token"])
        self.assertEqual(swap["state"], "AWAITING_RETURN")

    def test_admin_charge_current_buzzer_repair_and_maintenance(self) -> None:
        admin = self.app.user_repo.get_by_username("admin")
        rider = self.app.user_repo.get_by_username("rider01")

        # 1. Adjust charging current (valid & invalid)
        with self.assertRaises(AppError):
            self.app.iot_service.admin_control_station(
                "STN-HUST-01", admin, {"action": "SET_CHARGE_CURRENT", "current_a": 40.0}
            )
        res_cur = self.app.iot_service.admin_control_station(
            "STN-HUST-01", admin, {"action": "SET_CHARGE_CURRENT", "current_a": 20.0}
        )
        self.assertEqual(res_cur["station"]["max_charge_current_a"], 20.0)
        self.assertEqual(res_cur["command"]["command_type"], "SET_CHARGE_CURRENT")

        # 2. Toggle buzzer ON/OFF
        res_bz = self.app.iot_service.admin_control_station(
            "STN-HUST-01", admin, {"action": "SET_BUZZER", "buzzer_on": True}
        )
        self.assertTrue(res_bz["station"]["buzzer_on"])
        res_bz_off = self.app.iot_service.admin_control_station(
            "STN-HUST-01", admin, {"action": "SET_BUZZER", "buzzer_on": False}
        )
        self.assertFalse(res_bz_off["station"]["buzzer_on"])

        # 3. Fault slot #1 via BMS degradation, then REPAIR_SLOT
        self.app.iot_service.ingest_telemetry(
            "STN-HUST-01",
            "KEY-HUST-01",
            {
                "cabinet_temp_c": 30.0,
                "smoke_ppm": 18.0,
                "slots": [{"slot_number": 1, "soc": 98.0, "cell_delta_mv": 190.0, "soh": 68.0}],
            },
        )
        self.assertEqual(self.app.station_repo.get_station_by_code("STN-HUST-01")["slots"][0]["status"], "FAULT")
        repaired = self.app.iot_service.admin_control_station(
            "STN-HUST-01", admin, {"action": "REPAIR_SLOT", "slot_number": 1}
        )
        self.assertEqual(repaired["station"]["slots"][0]["status"], "READY")
        self.assertEqual(repaired["station"]["slots"][0]["bms_status"], "OK")
        self.assertEqual(len(self.app.alert_cmd_repo.list_alerts(status="OPEN")), 0)

        # 4. Maintenance mode blocks swap, restoring ONLINE re-enables swap
        self.app.iot_service.admin_control_station(
            "STN-HUST-01", admin, {"action": "SET_MAINTENANCE", "active": True}
        )
        qr = self.app.auth_service.issue_qr_token(rider["id"], "STN-HUST-01")
        with self.assertRaises(AppError) as ctx:
            self.app.swap_service.initiate_swap(rider["id"], "STN-HUST-01", "QR", qr["qr_token"])
        self.assertEqual(ctx.exception.code, "STATION_MAINTENANCE")

        self.app.iot_service.admin_control_station(
            "STN-HUST-01", admin, {"action": "SET_MAINTENANCE", "active": False}
        )
        sw = self.app.swap_service.initiate_swap(rider["id"], "STN-HUST-01", "QR", qr["qr_token"])
        self.assertEqual(sw["state"], "AWAITING_RETURN")

    def test_playbook_one_click_scenarios(self) -> None:
        admin = self.app.user_repo.get_by_username("admin")

        heat = self.app.iot_service.activate_playbook("STN-HUST-01", admin, "heat")
        self.assertEqual(heat["station"]["max_charge_current_a"], 6.0)
        self.assertTrue(heat["station"]["fan_on"])
        self.assertTrue(heat["station"]["buzzer_on"])
        self.assertEqual(heat["alert"]["severity"], "WARNING")
        self.assertIsNone(heat["notice_sent"])
        self.assertGreaterEqual(len(heat["resolution"]), 3)

        events = []
        _, q = self.app.sse_broker.subscribe()
        worst = self.app.iot_service.activate_playbook("STN-HUST-01", admin, "runaway", slot_number=4)
        while not q.empty():
            events.append(q.get_nowait()[0])
        st = worst["station"]
        self.assertEqual(st["status"], "EMERGENCY")
        self.assertTrue(st["fire_suppression_on"])
        self.assertFalse(any(s["charger_on"] for s in st["slots"]))
        self.assertEqual(st["slots"][3]["status"], "QUARANTINE")
        self.assertEqual(worst["alert"]["severity"], "CRITICAL")
        self.assertIsNotNone(worst["notice_sent"])
        self.assertIn("station_notice", events)
        self.assertIn("alert", events)

        again = self.app.iot_service.activate_playbook("STN-HUST-01", admin, "runaway", slot_number=4)
        self.assertEqual(again["alert"]["id"], worst["alert"]["id"])  # không tạo cảnh báo trùng

        with self.assertRaises(AppError):
            self.app.iot_service.activate_playbook("STN-HUST-01", admin, "khong-ton-tai")

    def test_incident_manual_and_auto_resolve(self) -> None:
        admin = self.app.user_repo.get_by_username("admin")
        svc = self.app.incident_service

        # 1. Xử lý THỦ CÔNG từng bước
        inc = svc.activate("STN-HUST-01", admin, "heat", auto=False)["incident"]
        self.assertEqual(inc["status"], "OPEN")
        self.assertFalse(inc["auto_mode"])
        for i in range(len(inc["steps"])):
            inc = svc.run_step(inc["id"], i, admin)
        self.assertEqual(inc["status"], "RESOLVED")
        self.assertEqual(self.app.station_repo.get_station_by_code("STN-HUST-01")["max_charge_current_a"], 14.0)
        self.assertEqual(self.app.alert_cmd_repo.get_alert_by_id(inc["alert_id"])["status"], "RESOLVED")

        # 2. TỰ ĐỘNG giải quyết (mỗi tick 1 bước)
        inc2 = svc.activate("STN-CG-02", admin, "smoke", auto=True)["incident"]
        for _ in range(8):
            svc.tick()
        inc2 = self.app.incident_repo.get(inc2["id"])
        self.assertEqual(inc2["status"], "RESOLVED")
        self.assertEqual(self.app.station_repo.get_station_by_code("STN-CG-02")["status"], "ONLINE")

        # 3. Tự động nhưng CHỜ điều kiện vật lý (nhiệt chưa nguội), rồi nguội thì tiếp tục
        self.app.iot_service.ingest_telemetry("STN-HUST-01", "KEY-HUST-01", {
            "cabinet_temp_c": 63.5, "smoke_ppm": 450.0,
            "slots": [{"slot_number": 4, "slot_temp_c": 69.0, "soc": 74.0, "soh": 95.0, "cell_delta_mv": 22.0}]})
        inc3 = svc.activate("STN-HUST-01", admin, "runaway", auto=True)["incident"]
        for _ in range(4):
            svc.tick()
        inc3 = self.app.incident_repo.get(inc3["id"])
        self.assertEqual(inc3["status"], "OPEN")
        self.assertTrue(inc3["steps"][0]["done"])
        self.assertFalse(inc3["steps"][1]["done"])
        self.assertIn("°C", inc3["steps"][1]["waiting"])
        with self.assertRaises(AppError) as ctx:
            svc.run_step(inc3["id"], 1, admin)
        self.assertEqual(ctx.exception.code, "CONDITION_NOT_MET")

        self.app.iot_service.ingest_telemetry("STN-HUST-01", "KEY-HUST-01", {
            "cabinet_temp_c": 30.0, "smoke_ppm": 15.0,
            "slots": [{"slot_number": 4, "slot_temp_c": 31.0, "soc": 74.0, "soh": 95.0, "cell_delta_mv": 22.0}]})
        for _ in range(5):
            svc.tick()
        inc3 = self.app.incident_repo.get(inc3["id"])
        self.assertEqual(inc3["status"], "RESOLVED")
        self.assertEqual(self.app.station_repo.get_station_by_code("STN-HUST-01")["status"], "ONLINE")

        # 4. Công tắc mặc định + đóng thủ công
        svc.set_auto_default(True, admin)
        self.assertTrue(svc.auto_default())
        inc4 = svc.activate("STN-CG-02", admin, "cell")["incident"]
        self.assertTrue(inc4["auto_mode"])
        svc.set_auto(inc4["id"], False, admin)
        closed = svc.close(inc4["id"], admin)
        self.assertEqual(closed["status"], "RESOLVED")

    def test_admin_credentials_guest_notices_and_migration(self) -> None:
        # 1. Admin: admin@gmail.com / admin (đăng nhập bằng Gmail hoặc username), mật khẩu cũ không còn dùng được
        self.assertEqual(self.app.auth_service.login("admin@gmail.com", "admin")["user"]["role"], "ADMIN")
        self.assertEqual(self.app.auth_service.login("admin", "admin")["user"]["role"], "ADMIN")
        with self.assertRaises(AppError):
            self.app.auth_service.login("admin@gmail.com", "admin123")

        # 2. Khách dùng thử: mỗi lần là tài khoản riêng, có ví + pin
        g1, g2 = self.app.auth_service.guest(), self.app.auth_service.guest()
        self.assertTrue(g1["guest"])
        self.assertNotEqual(g1["user"]["id"], g2["user"]["id"])
        self.assertEqual(g1["user"]["wallet_balance_vnd"], 50000)
        self.assertIsNotNone(self.app.battery_repo.get_user_active_battery(g1["user"]["id"]))

        # 3. Thông báo của Admin gửi tới khách
        admin = self.app.user_repo.get_by_username("admin")
        _, q = self.app.sse_broker.subscribe()
        n = self.app.incident_service.broadcast(admin, "Bảo trì", "Trạm bảo trì 2 giờ", "warn", "STN-HUST-01")
        events = []
        while not q.empty():
            events.append(q.get_nowait()[0])
        self.assertIn("station_notice", events)
        self.assertIn(n["id"], [x["id"] for x in self.app.incident_repo.list_notices()])
        self.app.incident_service.end_notice(n["id"], admin)
        self.assertNotIn(n["id"], [x["id"] for x in self.app.incident_repo.list_notices()])
        with self.assertRaises(AppError):
            self.app.incident_service.broadcast(admin, "", "", "info")

        # 4. Kịch bản có thông báo -> lưu thông báo; đóng sự cố -> thông báo tự kết thúc
        inc = self.app.incident_service.activate("STN-CG-02", admin, "smoke", auto=False)["incident"]
        active = [x for x in self.app.incident_repo.list_notices() if x["incident_id"] == inc["id"]]
        self.assertEqual(len(active), 1)
        self.app.incident_service.close(inc["id"], admin)
        self.assertFalse([x for x in self.app.incident_repo.list_notices() if x["incident_id"] == inc["id"]])

        # 5. Nâng cấp CSDL cũ (admin123 / admin@smartswapev.vn) -> admin@gmail.com / admin
        from app.database.db import Database, hash_password, verify_password
        old_path = Path(self.tmp_dir.name) / "old.db"
        d = Database(db_path=old_path)
        d.conn.execute("UPDATE users SET password_hash = ?, email = 'admin@smartswapev.vn' WHERE username = 'admin'",
                       (hash_password("admin123"),))
        d.close()
        d2 = Database(db_path=old_path)
        row = d2.conn.execute("SELECT * FROM users WHERE username = 'admin'").fetchone()
        self.assertEqual(row["email"], "admin@gmail.com")
        self.assertTrue(verify_password("admin", row["password_hash"]))
        d2.close()

    def test_admin_credit_wallet_and_riders_list(self) -> None:
        admin = self.app.user_repo.get_by_username("admin")
        rider = self.app.user_repo.get_by_username("rider01")
        before = rider["wallet_balance_vnd"]

        res = self.app.swap_service.admin_credit_wallet(rider["id"], 30000, "Hoàn tiền bảo trì", admin)
        self.assertEqual(res["wallet_balance_vnd"], before + 30000)
        self.assertEqual(res["transaction"]["tx_type"], "REFUND")

        riders = self.app.user_repo.list_riders_with_stats()
        self.assertEqual(len(riders), 2)
        r1 = next(r for r in riders if r["username"] == "rider01")
        self.assertEqual(r1["wallet_balance_vnd"], before + 30000)
        self.assertEqual(r1["active_battery_uid"], "BAT-LFP-011")

    def test_promos_loyalty_telemetry_prune_and_reset_alarm_cleanup(self) -> None:
        admin = self.app.user_repo.get_by_username("admin")
        rider = self.app.user_repo.get_by_username("rider01")

        # 1. Built-in promos seeded + custom promo CRUD
        promos = self.app.incident_repo.list_promos()
        codes = {p["code"] for p in promos}
        self.assertTrue({"CHAOBAN", "XANH2026", "TRIAN50", "GIOCAO"}.issubset(codes))
        created = self.app.incident_repo.upsert_promo(
            "TESTVIP", "VIP 25k", "Giảm 25.000đ", "fixed", 25000, 25000, tag="VIP"
        )
        self.assertEqual(created["code"], "TESTVIP")
        self.assertFalse(created["builtin"])
        self.assertTrue(self.app.incident_repo.delete_promo("TESTVIP"))
        self.assertIsNone(self.app.incident_repo.get_promo("TESTVIP"))

        # 2. User loyalty persistence
        l0 = self.app.incident_repo.get_loyalty(rider["id"])
        self.assertEqual(l0["bonusPoints"], 0)
        l0["bonusPoints"] = 35
        l0["claimedVouchers"].append("GOPY15")
        l0["feedbackRewarded"] = True
        self.app.incident_repo.save_loyalty(rider["id"], l0)
        l1 = self.app.incident_repo.get_loyalty(rider["id"])
        self.assertEqual(l1["bonusPoints"], 35)
        self.assertIn("GOPY15", l1["claimedVouchers"])
        self.assertTrue(l1["feedbackRewarded"])

        # 3. RESET_ALARM resolves open station alerts
        self.app.iot_service.ingest_telemetry("STN-HUST-01", "KEY-HUST-01", {
            "cabinet_temp_c": 64.0, "smoke_ppm": 450.0,
            "slots": [{"slot_number": 4, "slot_temp_c": 67.0, "soc": 74.0, "soh": 68.0, "cell_delta_mv": 185.0}],
        })
        self.assertTrue(any(a["station_code"] == "STN-HUST-01" and a["status"] == "OPEN" for a in self.app.alert_cmd_repo.list_alerts()))
        res = self.app.iot_service.admin_control_station("STN-HUST-01", admin, {"action": "RESET_ALARM"})
        self.assertEqual(res["station"]["status"], "ONLINE")
        self.assertEqual(res["station"]["cabinet_temp_c"], 29.0)
        self.assertFalse(any(a["station_code"] == "STN-HUST-01" and a["status"] != "RESOLVED" for a in self.app.alert_cmd_repo.list_alerts()))

        # 4. BMS telemetry pruning bounds rows
        self.app.battery_repo._insert_count = 199
        for _ in range(1300):
            self.app.battery_repo.insert_telemetry(station_id=1, cabinet_temp_c=29.0, smoke_ppm=16.0)
        cnt = self.app.db.conn.execute("SELECT COUNT(*) AS c FROM bms_telemetry WHERE station_id = 1").fetchone()["c"]
        self.assertLessEqual(cnt, 1400)

    def test_pending_reset_repair_and_stale_overtemp_do_not_retrigger_faults(self) -> None:
        admin = self.app.user_repo.get_by_username("admin")

        # Trigger thermal runaway on slot #4 and warning overtemp on adjacent slot #2
        self.app.iot_service.ingest_telemetry(
            "STN-HUST-01",
            "KEY-HUST-01",
            {
                "cabinet_temp_c": 64.0,
                "smoke_ppm": 450.0,
                "slots": [
                    {"slot_number": 2, "slot_temp_c": 52.0, "soc": 95.0, "soh": 97.0, "cell_delta_mv": 14.0, "bms_status": "OVERTEMP"},
                    {"slot_number": 4, "slot_temp_c": 67.0, "soc": 74.0, "soh": 95.0, "cell_delta_mv": 18.0, "bms_status": "OVERTEMP"},
                ],
            },
        )
        self.assertTrue(any(a["station_code"] == "STN-HUST-01" and a["status"] != "RESOLVED" for a in self.app.alert_cmd_repo.list_alerts()))

        # Pending RESET_ALARM must ignore stale hot OVERTEMP telemetry until ACKed
        reset_res = self.app.iot_service.admin_control_station("STN-HUST-01", admin, {"action": "RESET_ALARM"})
        reset_cmd_id = reset_res["command"]["id"]
        stale_res = self.app.iot_service.ingest_telemetry(
            "STN-HUST-01",
            "KEY-HUST-01",
            {
                "cabinet_temp_c": 65.0,
                "smoke_ppm": 440.0,
                "fire_suppression_on": True,
                "slots": [
                    {"slot_number": 2, "slot_temp_c": 52.0, "soc": 95.0, "soh": 97.0, "cell_delta_mv": 14.0, "bms_status": "OVERTEMP"},
                    {"slot_number": 4, "slot_temp_c": 66.5, "soc": 74.0, "soh": 95.0, "cell_delta_mv": 18.0, "bms_status": "OVERTEMP"},
                ],
            },
        )
        self.assertEqual(stale_res["station"]["status"], "ONLINE")
        self.assertFalse(any(s["status"] in ("FAULT", "QUARANTINE") for s in stale_res["station"]["slots"]))
        self.assertFalse(any(a["station_code"] == "STN-HUST-01" and a["status"] != "RESOLVED" for a in self.app.alert_cmd_repo.list_alerts()))
        self.app.iot_service.ack_command(reset_cmd_id)

        # Pending REPAIR_SLOT on slot #2 must shield slot #2 from in-flight hot telemetry
        repair_res = self.app.iot_service.admin_control_station("STN-HUST-01", admin, {"action": "REPAIR_SLOT", "slot_number": 2})
        repair_cmd_id = repair_res["command"]["id"]
        in_flight = self.app.iot_service.ingest_telemetry(
            "STN-HUST-01",
            "KEY-HUST-01",
            {
                "cabinet_temp_c": 29.0,
                "smoke_ppm": 14.0,
                "slots": [
                    {"slot_number": 2, "slot_temp_c": 55.0, "soc": 95.0, "soh": 97.0, "cell_delta_mv": 14.0, "bms_status": "OVERTEMP"},
                ],
            },
        )
        slot2 = next(s for s in in_flight["station"]["slots"] if s["slot_number"] == 2)
        self.assertNotEqual(slot2["status"], "FAULT")
        self.assertFalse(any(a["station_code"] == "STN-HUST-01" and a["status"] != "RESOLVED" for a in self.app.alert_cmd_repo.list_alerts()))
        self.app.iot_service.ack_command(repair_cmd_id)

        # Normal slot temperature (29.5C) with stale bms_status='OVERTEMP' must NOT raise BMS_OVERTEMP
        cool_res = self.app.iot_service.ingest_telemetry(
            "STN-HUST-01",
            "KEY-HUST-01",
            {
                "cabinet_temp_c": 29.0,
                "smoke_ppm": 14.0,
                "slots": [
                    {"slot_number": 2, "slot_temp_c": 29.5, "soc": 95.0, "soh": 97.0, "cell_delta_mv": 14.0, "bms_status": "OVERTEMP"},
                ],
            },
        )
        slot2_cool = next(s for s in cool_res["station"]["slots"] if s["slot_number"] == 2)
        self.assertNotEqual(slot2_cool["status"], "FAULT")
        self.assertFalse(any(a["station_code"] == "STN-HUST-01" and a["status"] != "RESOLVED" for a in self.app.alert_cmd_repo.list_alerts()))


if __name__ == "__main__":
    unittest.main()
