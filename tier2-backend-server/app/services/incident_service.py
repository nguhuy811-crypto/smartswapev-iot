"""Quản lý sự cố: checklist bước giải quyết, thủ công từng bước hoặc Tự động giải quyết (Auto-Resolve)."""

from __future__ import annotations

import threading
from datetime import datetime, timezone

from app.database.db import Database, utc_now_iso
from app.domain.models import AppError
from app.repositories.alert_command_repo import AlertCommandRepository
from app.repositories.incident_repo import IncidentRepository
from app.repositories.station_slot_repo import StationSlotRepository
from app.services.iot_service import PLAYBOOKS, IoTService
from app.services.sse_broker import SSEBroker

AUTO_ACTOR = {"id": None, "username": "AUTO-RESOLVER", "role": "ADMIN"}


def S(label, kind="manual", action=None, extra=None, cond=None):
    """Một bước giải quyết.
    kind: 'system' (hệ thống tự thực thi lệnh) | 'wait' (chờ điều kiện vật lý) | 'manual' (người làm)."""
    return {"label": label, "kind": kind, "action": action, "extra": extra or {}, "cond": cond,
            "done": False, "done_at": None, "done_by": None, "note": "", "waiting": None}


RESOLUTION_PLANS = {
    "heat": [
        S("Chờ nhiệt ngăn/tủ hạ xuống dưới 45°C", "wait", cond="cool45"),
        S("Tăng dòng sạc lại 10A", "system", "SET_CHARGE_CURRENT", {"current_a": 10.0}, "cool45"),
        S("Khôi phục dòng sạc mặc định 14A", "system", "SET_CHARGE_CURRENT", {"current_a": 14.0}, "cool45"),
        S("Tắt còi báo", "system", "SET_BUZZER", {"buzzer_on": False}),
        S("Kiểm tra quạt, lọc gió, vị trí đặt tủ (nắng trực tiếp?)"),
    ],
    "cell": [
        S("Kỹ thuật viên kiểm tra & cân bằng cell tại chỗ"),
        S("Sửa & khôi phục ngăn", "system", "REPAIR_SLOT"),
        S("Thay pin dự phòng từ kho nếu pin không phục hồi"),
    ],
    "offline": [
        S("Kiểm tra nguồn điện, WiFi/4G, khởi động lại ESP32"),
        S("Chờ trạm kết nối lại", "wait", cond="online"),
        S("Mở lại hoạt động trạm", "system", "SET_MAINTENANCE", {"active": False}, "online"),
    ],
    "customer": [
        S("Xác nhận ngăn đã nguội và khách đã lấy được pin"),
        S("Cách ly ngăn lỗi", "system", "QUARANTINE_SLOT"),
        S("Hoàn tiền cho khách (Khách hàng & Doanh thu → Cộng/Hoàn tiền)"),
    ],
    "smoke": [
        S("Chờ khói xuống dưới ngưỡng cảnh báo", "wait", cond="smoke_ok"),
        S("Kiểm tra hiện trường, xác định ngăn nguồn khói"),
        S("Cách ly ngăn nguồn khói", "system", "QUARANTINE_SLOT"),
        S("Tắt còi báo", "system", "SET_BUZZER", {"buzzer_on": False}),
        S("Mở lại hoạt động trạm", "system", "SET_MAINTENANCE", {"active": False}, "smoke_ok"),
    ],
    "runaway": [
        S("Sơ tán người xung quanh ≥ 10 m và gọi 114"),
        S("Chờ nhiệt ngăn nguội dưới 45°C", "wait", cond="cool45"),
        S("Mở chốt an toàn để đưa pin ra khu cách ly (Safety Latch)", "system", "UNLOCK_SLOT", {}, "cool45"),
        S("Kiểm tra các ngăn kế bên và lập biên bản sự cố"),
        S("Reset báo động & đưa trạm về hoạt động", "system", "RESET_ALARM", {}, "cool45"),
    ],
}


class IncidentService:
    def __init__(self, db: Database, repo: IncidentRepository, iot: IoTService,
                 station_repo: StationSlotRepository, alert_repo: AlertCommandRepository, sse: SSEBroker):
        self.db, self.repo, self.iot = db, repo, iot
        self.station_repo, self.alert_repo, self.sse = station_repo, alert_repo, sse

    # ------------------------------------------------------------ settings
    def auto_default(self) -> bool:
        return self.repo.get_setting("auto_resolve_default", "0") == "1"

    def set_auto_default(self, enabled: bool, actor: dict) -> bool:
        self.repo.set_setting("auto_resolve_default", "1" if enabled else "0")
        self.alert_repo.add_audit_log("SET_AUTO_RESOLVE_DEFAULT", "SETTING", "auto_resolve_default",
                                      {"enabled": enabled}, actor["id"], actor["username"])
        return enabled

    def overview(self) -> dict:
        return {"incidents": self.repo.list(20), "auto_default": self.auto_default()}

    # ------------------------------------------------------------ activate
    def activate(self, station_code: str, actor: dict, playbook_id: str, slot_number=None, auto=None) -> dict:
        res = self.iot.activate_playbook(station_code, actor, playbook_id, slot_number)
        st = res["station"]
        slot_no = res["slot_number"]
        inc = self.repo.find_open(st["id"], playbook_id, slot_no)
        if not inc:
            auto_mode = self.auto_default() if auto is None else bool(auto)
            steps = [dict(s) for s in RESOLUTION_PLANS.get(playbook_id, [])]
            inc = self.repo.create(st["id"], playbook_id, res["playbook"]["title"], res["playbook"]["severity"],
                                   slot_no, res["alert"]["id"] if res.get("alert") else None, steps, auto_mode)
            if res.get("notice_sent"):
                nt = res["notice_sent"]
                self.repo.create_notice(nt["title"], nt["message"], nt["level"], station_code, "INCIDENT", inc["id"], actor["username"])
                self.sse.publish("notices", {"incident_id": inc["id"]})
            self._log(inc, f"Kích hoạt kịch bản bởi {actor['username']}" + (" · Tự động giải quyết: BẬT" if auto_mode else ""))
            inc = self.repo.save(inc)
        self.sse.publish("incident", inc)
        if inc["auto_mode"]:
            self.tick()
            inc = self.repo.get(inc["id"])
        res["incident"] = inc
        return res

    # ------------------------------------------------------------ notices
    def broadcast(self, actor: dict, title: str, message: str, level: str = "info", station_code: str | None = None) -> dict:
        title, message = (title or "").strip(), (message or "").strip()
        if not title or not message:
            raise AppError("Vui lòng nhập tiêu đề và nội dung thông báo", 400, "INVALID_NOTICE")
        if level not in ("info", "warn", "danger"):
            level = "info"
        n = self.repo.create_notice(title, message, level, station_code or None, "ADMIN", None, actor["username"])
        self.alert_repo.add_audit_log("BROADCAST_NOTICE", "NOTICE", str(n["id"]), {"title": title, "level": level},
                                      actor["id"], actor["username"])
        self.sse.publish("station_notice", {"station_code": station_code or "Tất cả trạm", "level": level, "title": title, "message": message})
        self.sse.publish("notices", {"id": n["id"]})
        return n

    def end_notice(self, notice_id: int, actor: dict) -> dict:
        n = self.repo.end_notice(notice_id)
        if not n:
            raise AppError("Không tìm thấy thông báo", 404, "NOTICE_NOT_FOUND")
        self.sse.publish("notices", {"id": notice_id})
        return n

    # ------------------------------------------------------------ helpers
    @staticmethod
    def _log(inc: dict, msg: str) -> None:
        inc["log"].append({"ts": utc_now_iso(), "msg": msg})

    def _cond(self, cond: str, station: dict) -> tuple[bool, str]:
        rule = station.get("safety_rule") or {}
        temps = [s["slot_temp_c"] for s in station["slots"] if s.get("battery_id")] + [station["cabinet_temp_c"]]
        hottest = max(temps)
        if cond == "cool45":
            return hottest < 45.0, f"Nhiệt ngăn/tủ còn {hottest:.1f}°C — chờ xuống dưới 45°C"
        if cond == "smoke_ok":
            lim = float(rule.get("max_smoke_warn", 200.0))
            return station["smoke_ppm"] < lim, f"Khói còn {station['smoke_ppm']:.0f} ppm — chờ xuống dưới {lim:.0f} ppm"
        if cond == "online":
            try:
                last = datetime.strptime(station["last_seen_at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
                age = (datetime.now(timezone.utc) - last).total_seconds()
            except Exception:
                age = 9999
            return age < 15, f"Trạm chưa gửi telemetry ({int(age)} giây trước) — chờ kết nối lại"
        return True, ""

    # ------------------------------------------------------------ run one step
    def run_step(self, incident_id: int, idx: int, actor: dict, auto: bool = False) -> dict:
        with self.db.lock:
            inc = self.repo.get(incident_id)
            if not inc:
                raise AppError("Không tìm thấy sự cố", 404, "INCIDENT_NOT_FOUND")
            if inc["status"] != "OPEN":
                raise AppError("Sự cố đã được đóng", 409, "INCIDENT_CLOSED")
            if idx < 0 or idx >= len(inc["steps"]):
                raise AppError("Bước không hợp lệ", 400, "INVALID_STEP")
            step = inc["steps"][idx]
            if step["done"]:
                return inc
            station = self.station_repo.get_station_by_code(inc["station_code"])
            if step.get("cond"):
                ok, msg = self._cond(step["cond"], station)
                if not ok:
                    if auto:
                        if step.get("waiting") != msg:
                            step["waiting"] = msg
                            inc = self.repo.save(inc)
                            self.sse.publish("incident", inc)
                        return inc
                    raise AppError(msg, 409, "CONDITION_NOT_MET")
            if step["kind"] == "system":
                self.iot.admin_control_station(
                    inc["station_code"], actor,
                    {"action": step["action"], "slot_number": inc["slot_number"] or 1, **(step.get("extra") or {})},
                )
            step.update(done=True, done_at=utc_now_iso(), done_by=actor["username"], waiting=None)
            if auto and step["kind"] == "manual":
                step["note"] = "Tự động ghi nhận (mô phỏng): đã gửi nhắc việc cho nhân viên trực"
            self._log(inc, f"{'[Tự động] ' if auto else ''}Hoàn thành: {step['label']}")
            if all(s["done"] for s in inc["steps"]):
                self._finish(inc, actor)
            inc = self.repo.save(inc)
        self.sse.publish("incident", inc)
        return inc

    def _finish(self, inc: dict, actor: dict) -> None:
        inc["status"] = "RESOLVED"
        inc["resolved_at"] = utc_now_iso()
        self._log(inc, "Sự cố đã được giải quyết xong")
        if inc.get("alert_id"):
            self.alert_repo.resolve_alert(inc["alert_id"], actor["id"])
            alert = self.alert_repo.get_alert_by_id(inc["alert_id"])
            if alert:
                self.sse.publish("alert", alert)
        self.alert_repo.add_audit_log("INCIDENT_RESOLVED", "STATION", inc["station_code"],
                                      {"playbook": inc["playbook_id"], "by": actor["username"]}, actor["id"], actor["username"])
        pb = PLAYBOOKS.get(inc["playbook_id"], {})
        if self.repo.end_notices_for_incident(inc["id"]):
            self.sse.publish("notices", {"incident_id": inc["id"]})
        if pb.get("notify_riders"):
            self.sse.publish("station_notice", {"station_code": inc["station_code"], "level": "info",
                                                "title": "Trạm đã hoạt động trở lại",
                                                "message": f"Sự cố \"{inc['title']}\" đã được xử lý xong."})

    # ------------------------------------------------------------ auto mode
    def set_auto(self, incident_id: int, enabled: bool, actor: dict) -> dict:
        with self.db.lock:
            inc = self.repo.get(incident_id)
            if not inc:
                raise AppError("Không tìm thấy sự cố", 404, "INCIDENT_NOT_FOUND")
            if inc["status"] != "OPEN":
                raise AppError("Sự cố đã được đóng", 409, "INCIDENT_CLOSED")
            inc["auto_mode"] = bool(enabled)
            self._log(inc, f"{actor['username']} {'BẬT' if enabled else 'TẮT'} chế độ Tự động giải quyết")
            inc = self.repo.save(inc)
        self.sse.publish("incident", inc)
        if enabled:
            self.tick()
            inc = self.repo.get(incident_id)
        return inc

    def close(self, incident_id: int, actor: dict) -> dict:
        with self.db.lock:
            inc = self.repo.get(incident_id)
            if not inc:
                raise AppError("Không tìm thấy sự cố", 404, "INCIDENT_NOT_FOUND")
            if inc["status"] == "OPEN":
                inc["auto_mode"] = False
                self._log(inc, f"{actor['username']} đóng sự cố thủ công (bỏ qua các bước còn lại)")
                self._finish(inc, actor)
                inc = self.repo.save(inc)
        self.sse.publish("incident", inc)
        return inc

    def tick(self) -> None:
        """Mỗi lượt thực hiện tối đa 1 bước cho mỗi sự cố đang bật tự động."""
        for inc in self.repo.list_open_auto():
            idx = next((i for i, s in enumerate(inc["steps"]) if not s["done"]), None)
            if idx is None:
                continue
            try:
                self.run_step(inc["id"], idx, AUTO_ACTOR, auto=True)
            except Exception:
                pass


class IncidentAutoResolver(threading.Thread):
    """Luồng nền: định kỳ chạy các bước giải quyết cho sự cố đang bật Tự động."""

    def __init__(self, service: IncidentService, interval_seconds: float = 3.0):
        super().__init__(daemon=True, name="IncidentAutoResolver")
        self.service, self.interval = service, interval_seconds
        self._stop_event = threading.Event()

    def stop(self) -> None:
        self._stop_event.set()

    def run(self) -> None:
        while not self._stop_event.wait(self.interval):
            try:
                self.service.tick()
            except Exception:
                pass
