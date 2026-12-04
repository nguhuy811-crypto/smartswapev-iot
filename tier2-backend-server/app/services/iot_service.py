"""IoT hardware telemetry ingestion, RFID/swap event bridge, admin controls, and watchdog."""

from __future__ import annotations

import threading
from datetime import datetime, timezone

from app.database.db import Database, utc_now_iso
from app.domain.models import (
    AlertSeverity,
    AppError,
    BMSStatus,
    CommandType,
    SlotStatus,
    StationStatus,
)
from app.repositories.alert_command_repo import AlertCommandRepository
from app.repositories.battery_telemetry_repo import BatteryTelemetryRepository
from app.repositories.station_slot_repo import StationSlotRepository
from app.repositories.swap_payment_repo import SwapPaymentRepository
from app.services.auth_service import AuthService
from app.services.bms_safety_engine import BMSSafetyEngine
from app.services.sse_broker import SSEBroker
from app.services.swap_payment_service import SwapPaymentService
from config import HEARTBEAT_TIMEOUT_SECONDS, WATCHDOG_INTERVAL_SECONDS


PLAYBOOKS = {
    "heat": {
        "title": "Pin nóng dần khi sạc", "severity": "WARNING", "notify_riders": False,
        "steps": [("SET_CHARGE_CURRENT", {"current_a": 6.0}, "Giảm dòng sạc xuống 6A (Smart Throttle)"), ("SET_FAN", {"fan_on": True}, "Bật quạt tản nhiệt"), ("SET_BUZZER", {"buzzer_on": True}, "Bật còi cấp 1 báo nhân viên trực")],
        "resolution": ["Theo dõi nhiệt ngăn mỗi phút trong 5 phút đầu.", "Nếu nhiệt < 45°C: tăng dòng sạc lại dần 10A → 14A.", "Nếu nhiệt vẫn tăng hoặc ≥ ngưỡng nguy hiểm: kích hoạt kịch bản Khói hoặc Thermal runaway.", "Kiểm tra quạt, lọc gió và vị trí đặt tủ (có bị nắng chiếu trực tiếp không?)."],
    },
    "cell": {
        "title": "Pin lệch cell / SoH thấp", "severity": "WARNING", "notify_riders": False,
        "steps": [("SET_CHARGER", {"charger_on": False}, "Ngắt sạc ngăn lỗi"), ("QUARANTINE_SLOT", {}, "Cách ly ngăn (Safety Interlock) — không cấp cho khách")],
        "resolution": ["Gửi kỹ thuật viên kiểm tra pin tại chỗ (đo áp từng cell).", "Cân bằng cell; nếu ΔV < ngưỡng thì bấm 'Sửa & khôi phục ngăn'.", "Nếu không phục hồi: thay pin dự phòng từ kho, gửi pin lỗi về nhà cung cấp."],
    },
    "offline": {
        "title": "Trạm mất kết nối mạng", "severity": "WARNING", "notify_riders": True, "notice": ("warn", "Trạm tạm ngưng nhận đổi pin", "Trạm đang bảo trì kết nối. Vui lòng chọn trạm gần nhất khác."),
        "steps": [("SET_MAINTENANCE", {"active": True}, "Chuyển trạm sang Bảo trì — chặn khách đổi pin")],
        "resolution": ["Kiểm tra nguồn điện, WiFi/4G và khởi động lại ESP32.", "Edge Fail-safe vẫn tự ngắt sạc nếu quá nhiệt/khói trong lúc mất mạng.", "Khi kết nối lại: kiểm tra log, mở lại hoạt động trạm."],
    },
    "customer": {
        "title": "Khách gặp lỗi giữa phiên đổi pin", "severity": "WARNING", "notify_riders": False,
        "steps": [("UNLOCK_SLOT", {}, "Mở chốt an toàn ngăn (Safety Latch) để khách lấy pin")],
        "resolution": ["Xác nhận ngăn đã nguội trước khi khách lấy pin.", "Cách ly ngăn lỗi sau khi khách lấy pin.", "Vào 'Khách hàng & Doanh thu' → Cộng/Hoàn tiền kèm lý do để ghi nhật ký."],
    },
    "smoke": {
        "title": "Phát hiện khói trong tủ", "severity": "CRITICAL", "notify_riders": True, "notice": ("danger", "Trạm tạm dừng — phát hiện khói", "Vui lòng giữ khoảng cách an toàn với tủ và dùng trạm khác."),
        "steps": [("SET_FAN", {"fan_on": True}, "Bật quạt hút tối đa"), ("SET_BUZZER", {"buzzer_on": True}, "Bật còi cấp 2"), ("CUT_ALL", {}, "Master Cut-off: ngắt dòng sạc toàn tủ"), ("SET_MAINTENANCE", {"active": True}, "Chuyển bảo trì — chặn khách")],
        "resolution": ["Cử người ra hiện trường, giữ khoảng cách ≥ 5 m, KHÔNG mở cửa tủ.", "Xác định ngăn nguồn khói (xem nhiệt ngăn) và cách ly ngăn đó.", "Nếu khói tăng hoặc nhiệt ≥ ngưỡng nguy hiểm: kích hoạt Thermal runaway.", "Khi khói < ngưỡng cảnh báo: kiểm tra điện/pin, mở lại trạm."],
    },
    "runaway": {
        "title": "Thermal runaway — cháy lan", "severity": "CRITICAL", "notify_riders": True, "notice": ("danger", "KHẨN CẤP — sự cố cháy pin tại trạm", "Tránh xa trạm ≥ 10 m. Trạm đã tự ngắt điện và xả dập cháy. Không tự ý mở tủ."),
        "steps": [("CUT_ALL", {}, "Master Cut-off: ngắt dòng sạc toàn tủ"), ("QUARANTINE_SLOT", {}, "Khóa liên động: cách ly ngăn đang nóng"), ("TRIGGER_FIRE_SUPPRESSION", {"active": True}, "Xả dập cháy + bật quạt + còi; trạm chuyển KHẨN CẤP")],
        "resolution": ["Sơ tán người xung quanh ≥ 10 m và gọi 114 ngay.", "TUYỆT ĐỐI KHÔNG mở ngăn đang cháy; giữ trạm ở trạng thái KHẨN CẤP.", "Chỉ mở chốt an toàn khi nhiệt ngăn < 45°C để đưa pin ra khu cách ly.", "Kiểm tra các ngăn kế bên, lập biên bản sự cố.", "Sau khi an toàn: nhấn Reset báo động để đưa trạm về hoạt động."],
    },
}


class IoTService:
    """Handles Tier-1 hardware telemetry sync, command queue, RFID/swap events, and admin controls."""

    def __init__(
        self,
        db: Database,
        station_repo: StationSlotRepository,
        battery_repo: BatteryTelemetryRepository,
        swap_repo: SwapPaymentRepository,
        alert_cmd_repo: AlertCommandRepository,
        auth_service: AuthService,
        bms_engine: BMSSafetyEngine,
        swap_service: SwapPaymentService,
        sse_broker: SSEBroker,
    ):
        self.db = db
        self.station_repo = station_repo
        self.battery_repo = battery_repo
        self.swap_repo = swap_repo
        self.alert_cmd_repo = alert_cmd_repo
        self.auth_service = auth_service
        self.bms_engine = bms_engine
        self.swap_service = swap_service
        self.sse_broker = sse_broker

    def _authenticate_station(self, station_code: str, api_key: str) -> dict:
        station = self.station_repo.get_station_by_code(station_code, include_secret=True)
        if not station:
            raise AppError(f"Trạm {station_code} không tồn tại", 404, "STATION_NOT_FOUND")
        if not api_key or api_key != station["api_key"]:
            raise AppError("Xác thực API Key của tủ phần cứng thất bại", 401, "INVALID_STATION_KEY")
        return station

    def ingest_telemetry(self, station_code: str, api_key: str, payload: dict) -> dict:
        station = self._authenticate_station(station_code, api_key)
        station_id = station["id"]
        now = utc_now_iso()

        cabinet_temp_c = float(payload.get("cabinet_temp_c", station["cabinet_temp_c"]))
        smoke_ppm = float(payload.get("smoke_ppm", station["smoke_ppm"]))
        fan_on = bool(payload.get("fan_on", station["fan_on"]))
        fire_suppression_on = bool(payload.get("fire_suppression_on", station["fire_suppression_on"]))
        buzzer_on = bool(payload.get("buzzer_on", station["buzzer_on"]))
        slot_reports = payload.get("slots", [])

        with self.db.lock:
            pending_before = self.alert_cmd_repo.list_pending_commands(station_id)
            pending_types = {c["command_type"] for c in pending_before}

            if CommandType.RESET_ALARM.value in pending_types:
                # Keep the freshly reset station/slots intact until hardware ACKs RESET_ALARM
                self.station_repo.update_station_state(station_id, last_seen_at=now)
                updated_station = self.station_repo.get_station_by_code(station_code)
                pending_commands = pending_before
                active_swap = self.swap_repo.get_active_swap_for_station(station_id)
            else:
                pending_repair_slots = {
                    int(c["slot_number"])
                    for c in pending_before
                    if c["command_type"] == CommandType.REPAIR_SLOT.value and c.get("slot_number") is not None
                }
                eval_slot_reports = [
                    sr for sr in slot_reports if int(sr["slot_number"]) not in pending_repair_slots
                ]

                if station["status"] == StationStatus.EMERGENCY.value or fire_suppression_on:
                    new_status = StationStatus.EMERGENCY.value
                elif station["status"] == StationStatus.MAINTENANCE.value:
                    new_status = StationStatus.MAINTENANCE.value
                else:
                    new_status = StationStatus.ONLINE.value

                self.station_repo.update_station_state(
                    station_id,
                    status=new_status,
                    cabinet_temp_c=cabinet_temp_c,
                    smoke_ppm=smoke_ppm,
                    fan_on=None if CommandType.SET_FAN.value in pending_types else fan_on,
                    fire_suppression_on=(
                        None if CommandType.TRIGGER_FIRE_SUPPRESSION.value in pending_types else fire_suppression_on
                    ),
                    buzzer_on=None if CommandType.SET_BUZZER.value in pending_types else buzzer_on,
                    last_seen_at=now,
                )

                rule = self.station_repo.get_safety_rule(station_id)
                avg_soc_vals: list[float] = []
                max_slot_temp = cabinet_temp_c

                for sr in eval_slot_reports:
                    slot_num = int(sr["slot_number"])
                    slot = self.station_repo.get_slot(station_id, slot_num)
                    if not slot:
                        continue

                    slot_temp = float(sr.get("slot_temp_c", cabinet_temp_c))
                    max_slot_temp = max(max_slot_temp, slot_temp)
                    lock_engaged = bool(sr.get("lock_engaged", slot["lock_engaged"]))
                    door_closed = bool(sr.get("door_closed", slot["door_closed"]))
                    charger_on = bool(sr.get("charger_on", slot["charger_on"]))

                    bat_id = slot.get("battery_id")
                    slot_status = slot["status"]
                    if bat_id and slot_status not in (
                        SlotStatus.RESERVED.value,
                        SlotStatus.FAULT.value,
                        SlotStatus.QUARANTINE.value,
                    ):
                        soc = float(sr.get("soc", 80.0))
                        if soc >= 90.0:
                            slot_status = SlotStatus.READY.value
                        else:
                            slot_status = SlotStatus.CHARGING.value

                    self.station_repo.update_slot(
                        slot["id"],
                        status=slot_status,
                        lock_engaged=lock_engaged,
                        door_closed=door_closed,
                        charger_on=charger_on,
                        slot_temp_c=slot_temp,
                    )

                    if bat_id:
                        soc = float(sr.get("soc", 80.0))
                        soh = float(sr.get("soh", 96.0))
                        voltage_v = float(sr.get("voltage_v", 65.5))
                        current_a = float(sr.get("current_a", 12.0 if charger_on else 0.0))
                        cell_delta_mv = float(sr.get("cell_delta_mv", 14.0))
                        avg_soc_vals.append(soc)

                        self.battery_repo.update_battery(
                            bat_id,
                            soc=soc,
                            soh=soh,
                            voltage_v=voltage_v,
                            current_a=current_a,
                            temp_c=slot_temp,
                            cell_delta_mv=cell_delta_mv,
                        )
                        self.battery_repo.insert_telemetry(
                            station_id=station_id,
                            slot_id=slot["id"],
                            battery_id=bat_id,
                            cabinet_temp_c=cabinet_temp_c,
                            smoke_ppm=smoke_ppm,
                            slot_temp_c=slot_temp,
                            soc=soc,
                            soh=soh,
                            voltage_v=voltage_v,
                            current_a=current_a,
                            cell_delta_mv=cell_delta_mv,
                        )

                if not eval_slot_reports:
                    self.battery_repo.insert_telemetry(
                        station_id=station_id,
                        cabinet_temp_c=cabinet_temp_c,
                        smoke_ppm=smoke_ppm,
                        slot_temp_c=max_slot_temp,
                    )

                self.bms_engine.evaluate_station_telemetry(
                    station=station,
                    rule=rule,
                    cabinet_temp_c=cabinet_temp_c,
                    smoke_ppm=smoke_ppm,
                    slot_reports=eval_slot_reports,
                )

                updated_station = self.station_repo.get_station_by_code(station_code)
                pending_commands = self.alert_cmd_repo.list_pending_commands(station_id)
                active_swap = self.swap_repo.get_active_swap_for_station(station_id)

        self.sse_broker.publish("telemetry", updated_station)
        return {
            "station": updated_station,
            "commands": pending_commands,
            "active_swap": active_swap,
        }

    def ack_command(self, command_id: int, status: str = "ACKED", detail: str = "") -> dict:
        cmd = self.alert_cmd_repo.ack_command(command_id, status=status, detail=detail)
        if not cmd:
            raise AppError(f"Không tìm thấy lệnh #{command_id}", 404, "COMMAND_NOT_FOUND")
        self.sse_broker.publish("command", cmd)
        return cmd

    def handle_rfid_tap(self, station_code: str, api_key: str, rfid_uid: str) -> dict:
        self._authenticate_station(station_code, api_key)
        user = self.auth_service.lookup_rfid(rfid_uid)
        return self.swap_service.initiate_swap(
            user_id=user["id"],
            station_code=station_code,
            auth_method="RFID",
        )

    def handle_hardware_swap_event(
        self,
        station_code: str,
        api_key: str,
        action: str,
        session_code: str | None = None,
        measured_bms: dict | None = None,
    ) -> dict:
        station = self._authenticate_station(station_code, api_key)
        if not session_code:
            active = self.swap_repo.get_active_swap_for_station(station["id"])
            if not active:
                raise AppError("Không có phiên đổi pin đang hoạt động tại trạm này", 404, "NO_ACTIVE_SWAP")
            session_code = active["session_code"]

        act = action.upper().strip()
        if act == "BATTERY_INSERTED":
            return self.swap_service.confirm_battery_returned(
                session_code,
                measured_bms=measured_bms,
                actor_username=f"HW:{station_code}",
            )
        if act == "BATTERY_TAKEN":
            return self.swap_service.confirm_battery_dispensed(
                session_code,
                actor_username=f"HW:{station_code}",
            )
        raise AppError(f"Sự kiện phần cứng '{action}' không hợp lệ", 400, "INVALID_HW_ACTION")

    def admin_control_station(self, station_code: str, actor: dict, payload: dict) -> dict:
        station = self.station_repo.get_station_by_code(station_code)
        if not station:
            raise AppError(f"Không tìm thấy trạm {station_code}", 404, "STATION_NOT_FOUND")

        action = str(payload.get("action", "")).upper().strip()
        slot_number = payload.get("slot_number")
        station_id = station["id"]

        with self.db.lock:
            if action == "UNLOCK_SLOT":
                slot = self.station_repo.get_slot(station_id, int(slot_number))
                if not slot:
                    raise AppError("Ngăn tủ không hợp lệ", 400, "INVALID_SLOT")
                self.station_repo.update_slot(slot["id"], lock_engaged=False)
                cmd = self.alert_cmd_repo.create_command(
                    station_id, CommandType.UNLOCK_SLOT.value, slot_number=int(slot_number),
                    payload={"manual": True}, issued_by=actor["username"],
                )
            elif action == "LOCK_SLOT":
                slot = self.station_repo.get_slot(station_id, int(slot_number))
                if not slot:
                    raise AppError("Ngăn tủ không hợp lệ", 400, "INVALID_SLOT")
                self.station_repo.update_slot(slot["id"], lock_engaged=True, door_closed=True)
                cmd = self.alert_cmd_repo.create_command(
                    station_id, CommandType.LOCK_SLOT.value, slot_number=int(slot_number),
                    payload={"manual": True}, issued_by=actor["username"],
                )
            elif action == "SET_CHARGER":
                slot = self.station_repo.get_slot(station_id, int(slot_number))
                if not slot:
                    raise AppError("Ngăn tủ không hợp lệ", 400, "INVALID_SLOT")
                charger_on = bool(payload.get("charger_on", True))
                if charger_on and (
                    station["status"] == StationStatus.EMERGENCY.value
                    or slot["status"] in (SlotStatus.QUARANTINE.value, SlotStatus.FAULT.value, SlotStatus.EMPTY.value)
                ):
                    raise AppError(
                        "Khóa liên động an toàn: không thể bật sạc khi ngăn trống, lỗi BMS hoặc tủ đang khẩn cấp",
                        409,
                        "SAFETY_INTERLOCK",
                    )
                self.station_repo.update_slot(slot["id"], charger_on=charger_on)
                cmd = self.alert_cmd_repo.create_command(
                    station_id, CommandType.SET_CHARGER.value, slot_number=int(slot_number),
                    payload={"charger_on": charger_on}, issued_by=actor["username"],
                )
            elif action == "SET_FAN":
                fan_on = bool(payload.get("fan_on", True))
                self.station_repo.update_station_state(station_id, fan_on=fan_on)
                cmd = self.alert_cmd_repo.create_command(
                    station_id, CommandType.SET_FAN.value, payload={"fan_on": fan_on},
                    issued_by=actor["username"],
                )
            elif action == "SET_BUZZER":
                buzzer_on = bool(payload.get("buzzer_on", True))
                self.station_repo.update_station_state(station_id, buzzer_on=buzzer_on)
                cmd = self.alert_cmd_repo.create_command(
                    station_id, CommandType.SET_BUZZER.value, payload={"buzzer_on": buzzer_on},
                    issued_by=actor["username"],
                )
            elif action == "SET_CHARGE_CURRENT":
                try:
                    current_a = round(float(payload.get("current_a", 14.0)), 1)
                except (TypeError, ValueError) as exc:
                    raise AppError("Dòng điện sạc không hợp lệ", 400, "INVALID_CURRENT") from exc
                if current_a < 2.0 or current_a > 25.0:
                    raise AppError("Dòng điện sạc phải nằm trong khoảng 2.0A – 25.0A", 400, "INVALID_CURRENT")
                self.station_repo.update_station_state(station_id, max_charge_current_a=current_a)
                for s in self.station_repo.list_slots_for_station(station_id):
                    if s["charger_on"] and s["battery_id"]:
                        self.battery_repo.update_battery(s["battery_id"], current_a=current_a)
                cmd = self.alert_cmd_repo.create_command(
                    station_id, CommandType.SET_CHARGE_CURRENT.value,
                    payload={"current_a": current_a}, issued_by=actor["username"],
                )
            elif action == "QUARANTINE_SLOT":
                slot = self.station_repo.get_slot(station_id, int(slot_number))
                if not slot:
                    raise AppError("Ngăn tủ không hợp lệ", 400, "INVALID_SLOT")
                self.station_repo.update_slot(
                    slot["id"], status=SlotStatus.QUARANTINE.value, charger_on=False, lock_engaged=True
                )
                cmd = self.alert_cmd_repo.create_command(
                    station_id, CommandType.QUARANTINE_SLOT.value, slot_number=int(slot_number),
                    payload={"manual": True}, issued_by=actor["username"],
                )
            elif action == "REPAIR_SLOT":
                slot = self.station_repo.get_slot(station_id, int(slot_number))
                if not slot:
                    raise AppError("Ngăn tủ không hợp lệ", 400, "INVALID_SLOT")
                if slot["battery_id"]:
                    bat = self.battery_repo.get_by_id(slot["battery_id"])
                    restored_soh = max(float(bat["soh"]), 92.0) if bat else 95.0
                    self.battery_repo.update_battery(
                        slot["battery_id"],
                        bms_status=BMSStatus.OK.value,
                        cell_delta_mv=14.0,
                        soh=restored_soh,
                        temp_c=29.0,
                    )
                    restored_status = SlotStatus.READY.value if bat and bat["soc"] >= 90 else SlotStatus.CHARGING.value
                    self.station_repo.update_slot(
                        slot["id"], status=restored_status, slot_temp_c=29.0, lock_engaged=True
                    )
                else:
                    self.station_repo.update_slot(
                        slot["id"], status=SlotStatus.EMPTY.value, slot_temp_c=29.0, charger_on=False, lock_engaged=True
                    )
                self.alert_cmd_repo.resolve_alerts_for_slot(station_id, slot["id"], actor["id"])
                cmd = self.alert_cmd_repo.create_command(
                    station_id, CommandType.REPAIR_SLOT.value, slot_number=int(slot_number),
                    payload={"repaired": True}, issued_by=actor["username"],
                )
            elif action == "SET_MAINTENANCE":
                active = bool(payload.get("active", True))
                new_st = StationStatus.MAINTENANCE.value if active else StationStatus.ONLINE.value
                self.station_repo.update_station_state(station_id, status=new_st)
                if active:
                    for s in self.station_repo.list_slots_for_station(station_id):
                        if s["charger_on"]:
                            self.station_repo.update_slot(s["id"], charger_on=False)
                cmd = self.alert_cmd_repo.create_command(
                    station_id, CommandType.SET_MAINTENANCE.value, payload={"active": active},
                    issued_by=actor["username"],
                )
            elif action == "TRIGGER_FIRE_SUPPRESSION":
                active = bool(payload.get("active", True))
                self.station_repo.update_station_state(
                    station_id,
                    status=StationStatus.EMERGENCY.value if active else StationStatus.ONLINE.value,
                    fire_suppression_on=active,
                    buzzer_on=active,
                    fan_on=True if active else False,
                )
                cmd = self.alert_cmd_repo.create_command(
                    station_id, CommandType.TRIGGER_FIRE_SUPPRESSION.value,
                    payload={"active": active}, issued_by=actor["username"],
                )
            elif action == "RESET_ALARM":
                self.station_repo.update_station_state(
                    station_id,
                    status=StationStatus.ONLINE.value,
                    cabinet_temp_c=29.0,
                    smoke_ppm=16.0,
                    fire_suppression_on=False,
                    buzzer_on=False,
                    fan_on=False,
                )
                for s in self.station_repo.list_slots_for_station(station_id):
                    if s["battery_id"]:
                        bat = self.battery_repo.get_by_id(s["battery_id"])
                        restored_soh = max(float(bat["soh"]), 92.0) if bat else 95.0
                        self.battery_repo.update_battery(
                            s["battery_id"],
                            bms_status=BMSStatus.OK.value,
                            cell_delta_mv=14.0,
                            soh=restored_soh,
                            temp_c=29.0,
                        )
                        if s["status"] in (SlotStatus.QUARANTINE.value, SlotStatus.FAULT.value):
                            restored = SlotStatus.READY.value if bat and bat["soc"] >= 90 else SlotStatus.CHARGING.value
                            self.station_repo.update_slot(s["id"], status=restored, slot_temp_c=29.0, lock_engaged=True)
                        else:
                            self.station_repo.update_slot(s["id"], slot_temp_c=29.0)
                    elif s["status"] in (SlotStatus.QUARANTINE.value, SlotStatus.FAULT.value):
                        self.station_repo.update_slot(s["id"], status=SlotStatus.EMPTY.value, slot_temp_c=29.0, charger_on=False, lock_engaged=True)
                self.alert_cmd_repo.resolve_alerts_for_station(station_id, actor["id"])
                cmd = self.alert_cmd_repo.create_command(
                    station_id, CommandType.RESET_ALARM.value, payload={}, issued_by=actor["username"],
                )
            else:
                raise AppError(f"Lệnh điều khiển '{action}' không được hỗ trợ", 400, "INVALID_CONTROL_ACTION")

            self.alert_cmd_repo.add_audit_log(
                action=f"ADMIN_CONTROL_{action}",
                target_type="STATION",
                target_id=station_code,
                detail=payload,
                actor_user_id=actor["id"],
                actor_username=actor["username"],
            )
            updated_station = self.station_repo.get_station_by_code(station_code)

        self.sse_broker.publish("command", cmd)
        self.sse_broker.publish("telemetry", updated_station)
        return {"station": updated_station, "command": cmd}

    def activate_playbook(self, station_code: str, actor: dict, playbook_id: str, slot_number: int | None = None) -> dict:
        """Bấm 1 phát: tự cài đặt thiết bị theo kịch bản, tạo cảnh báo, gửi thông báo, trả về hướng giải quyết."""
        pb = PLAYBOOKS.get(str(playbook_id))
        if not pb:
            raise AppError(f"Kịch bản '{playbook_id}' không tồn tại", 404, "PLAYBOOK_NOT_FOUND")
        station = self.station_repo.get_station_by_code(station_code)
        if not station:
            raise AppError(f"Không tìm thấy trạm {station_code}", 404, "STATION_NOT_FOUND")

        if slot_number is None:
            occ = [s for s in station["slots"] if s["battery_id"]]
            hot = max(occ, key=lambda s: s["slot_temp_c"]) if occ else None
            slot_number = hot["slot_number"] if hot else 1
        slot_number = int(slot_number)

        done: list[str] = []
        for action, extra, label in pb["steps"]:
            if action == "CUT_ALL":
                for s in self.station_repo.list_slots_for_station(station["id"]):
                    if s["charger_on"]:
                        self.admin_control_station(
                            station_code, actor,
                            {"action": "SET_CHARGER", "slot_number": s["slot_number"], "charger_on": False},
                        )
            else:
                self.admin_control_station(
                    station_code, actor, {"action": action, "slot_number": slot_number, **extra}
                )
            done.append(label)

        slot = self.station_repo.get_slot(station["id"], slot_number)
        alert_type = f"PLAYBOOK_{str(playbook_id).upper()}"
        existing = self.alert_cmd_repo.find_open_alert(station["id"], alert_type, slot_id=slot["id"] if slot else None)
        if existing:
            alert = existing
        else:
            alert = self.alert_cmd_repo.create_alert(
                station_id=station["id"],
                alert_type=alert_type,
                severity=pb["severity"],
                message=f"[Kịch bản] {pb['title']} tại {station_code} Ngăn #{slot_number} — đã tự động thực hiện {len(done)} bước xử lý.",
                slot_id=slot["id"] if slot else None,
                battery_id=slot["battery_id"] if slot else None,
            )
            self.sse_broker.publish("alert", alert)

        notice = None
        if pb.get("notify_riders"):
            level, title, message = pb["notice"]
            notice = {"station_code": station_code, "level": level, "title": title, "message": message}
            self.sse_broker.publish("station_notice", notice)

        self.alert_cmd_repo.add_audit_log(
            action="PLAYBOOK_ACTIVATED", target_type="STATION", target_id=station_code,
            detail={"playbook": playbook_id, "slot": slot_number, "steps": done},
            actor_user_id=actor["id"], actor_username=actor["username"],
        )
        return {
            "playbook": {"id": playbook_id, "title": pb["title"], "severity": pb["severity"]},
            "slot_number": slot_number,
            "steps_done": done,
            "alert": alert,
            "notice_sent": notice,
            "resolution": pb["resolution"],
            "station": self.station_repo.get_station_by_code(station_code),
        }


class HeartbeatWatchdog(threading.Thread):
    """Background thread marking stations OFFLINE when telemetry heartbeat stops."""

    def __init__(
        self,
        station_repo: StationSlotRepository,
        alert_cmd_repo: AlertCommandRepository,
        sse_broker: SSEBroker,
        timeout_seconds: int = HEARTBEAT_TIMEOUT_SECONDS,
        interval_seconds: int = WATCHDOG_INTERVAL_SECONDS,
    ):
        super().__init__(daemon=True, name="HeartbeatWatchdog")
        self.station_repo = station_repo
        self.alert_cmd_repo = alert_cmd_repo
        self.sse_broker = sse_broker
        self.timeout_seconds = timeout_seconds
        self.interval_seconds = interval_seconds
        self._stop_event = threading.Event()

    def stop(self) -> None:
        self._stop_event.set()

    def run(self) -> None:
        while not self._stop_event.wait(self.interval_seconds):
            try:
                now_dt = datetime.now(timezone.utc)
                for st in self.station_repo.list_stations():
                    if st["status"] == StationStatus.OFFLINE.value:
                        continue
                    last_seen = datetime.strptime(st["last_seen_at"], "%Y-%m-%dT%H:%M:%SZ").replace(
                        tzinfo=timezone.utc
                    )
                    delta = (now_dt - last_seen).total_seconds()
                    if delta > self.timeout_seconds:
                        self.station_repo.update_station_state(
                            st["id"], status=StationStatus.OFFLINE.value
                        )
                        existing = self.alert_cmd_repo.find_open_alert(st["id"], "STATION_OFFLINE")
                        if not existing:
                            alert = self.alert_cmd_repo.create_alert(
                                station_id=st["id"],
                                alert_type="STATION_OFFLINE",
                                severity=AlertSeverity.WARNING.value,
                                message=(
                                    f"Mất kết nối tới trạm {st['station_code']} quá {int(delta)} giây "
                                    "(Edge Fail-safe vẫn hoạt động độc lập tại tủ)."
                                ),
                                metric_value=round(delta, 1),
                                threshold_value=float(self.timeout_seconds),
                            )
                            self.sse_broker.publish("alert", alert)
                        updated = self.station_repo.get_station_by_code(st["station_code"])
                        if updated:
                            self.sse_broker.publish("telemetry", updated)
            except Exception:
                # Keep watchdog alive on transient errors
                pass
