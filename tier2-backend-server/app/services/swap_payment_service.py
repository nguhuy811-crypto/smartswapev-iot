"""Automated battery swap workflow, BMS return inspection, and IoT billing service."""

from __future__ import annotations

import secrets

from app.database.db import Database, utc_now_iso
from app.domain.models import (
    AlertSeverity,
    AppError,
    BMSStatus,
    CommandType,
    SlotStatus,
    StationStatus,
    SwapState,
)
from app.repositories.alert_command_repo import AlertCommandRepository
from app.repositories.battery_telemetry_repo import BatteryTelemetryRepository
from app.repositories.station_slot_repo import StationSlotRepository
from app.repositories.swap_payment_repo import SwapPaymentRepository
from app.repositories.user_repo import UserRepository
from app.services.auth_service import AuthService
from app.services.sse_broker import SSEBroker


class SwapPaymentService:
    """Orchestrates QR/RFID swap sessions, slot locking, BMS checks, and wallet payment."""

    def __init__(
        self,
        db: Database,
        user_repo: UserRepository,
        station_repo: StationSlotRepository,
        battery_repo: BatteryTelemetryRepository,
        swap_repo: SwapPaymentRepository,
        alert_cmd_repo: AlertCommandRepository,
        auth_service: AuthService,
        sse_broker: SSEBroker,
    ):
        self.db = db
        self.user_repo = user_repo
        self.station_repo = station_repo
        self.battery_repo = battery_repo
        self.swap_repo = swap_repo
        self.alert_cmd_repo = alert_cmd_repo
        self.auth_service = auth_service
        self.sse_broker = sse_broker

    def initiate_swap(
        self,
        user_id: int,
        station_code: str,
        auth_method: str,
        qr_token: str | None = None,
    ) -> dict:
        method = auth_method.upper().strip()
        if method not in ("QR", "RFID"):
            raise AppError("Phương thức xác thực phải là QR hoặc RFID", 400, "INVALID_AUTH_METHOD")

        if method == "QR":
            self.auth_service.verify_qr_token(qr_token or "", user_id, station_code)

        with self.db.lock:
            user = self.user_repo.get_by_id(user_id)
            if not user:
                raise AppError("Không tìm thấy tài khoản người dùng", 404, "USER_NOT_FOUND")

            existing = self.swap_repo.get_active_swap_for_user(user_id)
            if existing:
                raise AppError(
                    f"Bạn đang có phiên đổi pin chưa hoàn tất ({existing['session_code']})",
                    409,
                    "ACTIVE_SWAP_EXISTS",
                )

            station = self.station_repo.get_station_by_code(station_code)
            if not station:
                raise AppError(f"Không tìm thấy trạm {station_code}", 404, "STATION_NOT_FOUND")

            if station["status"] == StationStatus.EMERGENCY.value:
                raise AppError(
                    f"Trạm {station_code} đang ở chế độ KHẨN CẤP chống cháy nổ",
                    409,
                    "STATION_EMERGENCY",
                )
            if station["status"] == StationStatus.MAINTENANCE.value:
                raise AppError(
                    f"Trạm {station_code} đang tạm dừng để bảo trì kỹ thuật",
                    409,
                    "STATION_MAINTENANCE",
                )
            if station["status"] == StationStatus.OFFLINE.value:
                raise AppError(
                    f"Trạm {station_code} đang mất kết nối (OFFLINE)",
                    409,
                    "STATION_OFFLINE",
                )

            rule = station["safety_rule"]
            if user["wallet_balance_vnd"] < rule["swap_base_fee_vnd"]:
                raise AppError(
                    f"Số dư ví ({user['wallet_balance_vnd']:,}đ) thấp hơn phí mở tủ tối thiểu "
                    f"({rule['swap_base_fee_vnd']:,}đ). Vui lòng nạp thêm tiền!",
                    400,
                    "INSUFFICIENT_BALANCE",
                )

            user_battery = self.battery_repo.get_user_active_battery(user_id)
            if not user_battery:
                raise AppError(
                    "Tài khoản hiện không gắn viên pin nào trên xe để trả lại tủ",
                    400,
                    "NO_USER_BATTERY",
                )

            return_slot = self.station_repo.find_empty_slot(station["id"])
            if not return_slot:
                raise AppError(
                    f"Trạm {station_code} không còn ngăn trống để nhận pin cũ",
                    409,
                    "NO_EMPTY_SLOT",
                )

            dispense_slot = self.station_repo.find_best_ready_slot(
                station["id"],
                min_soc=rule["min_soc_ready"],
                min_soh=rule["min_soh_healthy"],
            )
            if not dispense_slot:
                raise AppError(
                    f"Trạm {station_code} hiện không có pin đầy đạt chuẩn BMS sẵn sàng",
                    409,
                    "NO_READY_BATTERY",
                )

            dispensed_battery = self.battery_repo.get_by_id(dispense_slot["battery_id"])
            session_code = f"SWP-{secrets.token_hex(3).upper()}"

            self.db.conn.execute("BEGIN")
            try:
                swap = self.swap_repo.create_swap_session(
                    session_code=session_code,
                    user_id=user_id,
                    station_id=station["id"],
                    auth_method=method,
                    qr_token=qr_token if method == "QR" else None,
                    state=SwapState.AWAITING_RETURN.value,
                    return_slot_id=return_slot["id"],
                    dispense_slot_id=dispense_slot["id"],
                    returned_battery_id=user_battery["id"],
                    dispensed_battery_id=dispensed_battery["id"],
                    return_soc=float(user_battery["soc"]),
                    dispense_soc=float(dispensed_battery["soc"]),
                )

                self.station_repo.update_slot(
                    return_slot["id"],
                    status=SlotStatus.RESERVED.value,
                    reserved_for_session_id=swap["id"],
                    lock_engaged=False,
                    charger_on=False,
                )
                self.station_repo.update_slot(
                    dispense_slot["id"],
                    status=SlotStatus.RESERVED.value,
                    reserved_for_session_id=swap["id"],
                    charger_on=False,
                )

                cmd = self.alert_cmd_repo.create_command(
                    station_id=station["id"],
                    slot_number=return_slot["slot_number"],
                    command_type=CommandType.UNLOCK_SLOT.value,
                    payload={"session_code": session_code, "purpose": "RETURN_OLD_BATTERY"},
                    issued_by=user["username"],
                )
                self.alert_cmd_repo.add_audit_log(
                    action="SWAP_INITIATED",
                    target_type="SWAP_SESSION",
                    target_id=session_code,
                    detail={
                        "station_code": station_code,
                        "auth_method": method,
                        "return_slot": return_slot["slot_number"],
                        "dispense_slot": dispense_slot["slot_number"],
                    },
                    actor_user_id=user["id"],
                    actor_username=user["username"],
                )
                self.db.conn.execute("COMMIT")
            except Exception:
                self.db.conn.execute("ROLLBACK")
                raise

        swap = self.swap_repo.get_swap_by_id(swap["id"])
        self.sse_broker.publish("swap_update", swap)
        self.sse_broker.publish("command", cmd)
        return swap

    def confirm_battery_returned(
        self,
        session_identifier: str,
        measured_bms: dict | None = None,
        actor_username: str = "HARDWARE",
    ) -> dict:
        with self.db.lock:
            swap = self.swap_repo.get_swap_by_code_or_id(session_identifier)
            if not swap:
                raise AppError("Không tìm thấy phiên đổi pin", 404, "SWAP_NOT_FOUND")
            if swap["state"] not in (SwapState.INITIATED.value, SwapState.AWAITING_RETURN.value):
                raise AppError(
                    f"Phiên {swap['session_code']} đang ở trạng thái {swap['state']}, không thể xác nhận trả pin",
                    409,
                    "INVALID_SWAP_STATE",
                )

            station = self.station_repo.get_station_by_id(swap["station_id"])
            rule = self.station_repo.get_safety_rule(swap["station_id"])
            returned_bat = self.battery_repo.get_by_id(swap["returned_battery_id"])
            return_slot = self.station_repo.get_slot_by_id(swap["return_slot_id"])
            dispense_slot = self.station_repo.get_slot_by_id(swap["dispense_slot_id"])

            bms = measured_bms or {}
            soc = float(bms.get("soc", returned_bat["soc"]))
            soh = float(bms.get("soh", returned_bat["soh"]))
            temp_c = float(bms.get("temp_c", returned_bat["temp_c"]))
            cell_delta_mv = float(bms.get("cell_delta_mv", returned_bat["cell_delta_mv"]))
            voltage_v = float(bms.get("voltage_v", returned_bat["voltage_v"]))

            # Inspect returned battery BMS health
            is_overtemp = temp_c >= rule["max_temp_crit"]
            is_imbalanced = cell_delta_mv > rule["max_cell_delta_mv"]
            is_degraded = soh < rule["min_soh_healthy"]

            if is_overtemp:
                new_bms_status = BMSStatus.OVERTEMP.value
                new_slot_status = SlotStatus.QUARANTINE.value
                charger_on = False
            elif is_imbalanced:
                new_bms_status = BMSStatus.CELL_IMBALANCE.value
                new_slot_status = SlotStatus.FAULT.value
                charger_on = False
            elif is_degraded:
                new_bms_status = BMSStatus.DEGRADED.value
                new_slot_status = SlotStatus.FAULT.value
                charger_on = False
            else:
                new_bms_status = BMSStatus.OK.value
                new_slot_status = SlotStatus.READY.value if soc >= 95.0 else SlotStatus.CHARGING.value
                charger_on = soc < 98.0

            self.db.conn.execute("BEGIN")
            try:
                self.battery_repo.update_battery(
                    returned_bat["id"],
                    soc=soc,
                    soh=soh,
                    temp_c=temp_c,
                    cell_delta_mv=cell_delta_mv,
                    voltage_v=voltage_v,
                    current_a=14.0 if charger_on else 0.0,
                    bms_status=new_bms_status,
                    holder_type="SLOT",
                    holder_user_id=None,
                    cycle_count=int(returned_bat["cycle_count"]) + 1,
                )

                self.station_repo.update_slot(
                    return_slot["id"],
                    status=new_slot_status,
                    battery_id=returned_bat["id"],
                    lock_engaged=True,
                    door_closed=True,
                    charger_on=charger_on,
                    slot_temp_c=temp_c,
                    reserved_for_session_id=None,
                )

                self.station_repo.update_slot(
                    dispense_slot["id"],
                    lock_engaged=False,
                    charger_on=False,
                )

                updated_swap = self.swap_repo.update_swap(
                    swap["id"],
                    state=SwapState.DISPENSING.value,
                    return_soc=soc,
                )

                cmd_lock = self.alert_cmd_repo.create_command(
                    station_id=swap["station_id"],
                    slot_number=return_slot["slot_number"],
                    command_type=CommandType.LOCK_SLOT.value,
                    payload={"session_code": swap["session_code"], "charger_on": charger_on},
                    issued_by=actor_username,
                )
                cmd_unlock = self.alert_cmd_repo.create_command(
                    station_id=swap["station_id"],
                    slot_number=dispense_slot["slot_number"],
                    command_type=CommandType.UNLOCK_SLOT.value,
                    payload={"session_code": swap["session_code"], "purpose": "DISPENSE_FULL_BATTERY"},
                    issued_by=actor_username,
                )

                alert_created = None
                if new_bms_status != BMSStatus.OK.value:
                    severity = (
                        AlertSeverity.CRITICAL.value if is_overtemp else AlertSeverity.WARNING.value
                    )
                    alert_created = self.alert_cmd_repo.create_alert(
                        station_id=swap["station_id"],
                        slot_id=return_slot["id"],
                        battery_id=returned_bat["id"],
                        alert_type=f"RETURN_BMS_{new_bms_status}",
                        severity=severity,
                        message=(
                            f"Pin trả lại {returned_bat['battery_uid']} tại {station['station_code']} "
                            f"Ngăn #{return_slot['slot_number']} có lỗi BMS ({new_bms_status}). Đã ngắt sạc cách ly."
                        ),
                        metric_value=temp_c if is_overtemp else (cell_delta_mv if is_imbalanced else soh),
                        threshold_value=(
                            rule["max_temp_crit"]
                            if is_overtemp
                            else (rule["max_cell_delta_mv"] if is_imbalanced else rule["min_soh_healthy"])
                        ),
                    )

                self.db.conn.execute("COMMIT")
            except Exception:
                self.db.conn.execute("ROLLBACK")
                raise

        self.sse_broker.publish("swap_update", updated_swap)
        self.sse_broker.publish("command", cmd_lock)
        self.sse_broker.publish("command", cmd_unlock)
        if alert_created:
            self.sse_broker.publish("alert", alert_created)
        return updated_swap

    def confirm_battery_dispensed(
        self,
        session_identifier: str,
        actor_username: str = "HARDWARE",
        discount_vnd: int = 0,
        voucher_code: str | None = None,
    ) -> dict:
        with self.db.lock:
            swap = self.swap_repo.get_swap_by_code_or_id(session_identifier)
            if not swap:
                raise AppError("Không tìm thấy phiên đổi pin", 404, "SWAP_NOT_FOUND")
            if swap["state"] != SwapState.DISPENSING.value:
                raise AppError(
                    f"Phiên {swap['session_code']} đang ở trạng thái {swap['state']}, chưa sẵn sàng lấy pin",
                    409,
                    "INVALID_SWAP_STATE",
                )

            user = self.user_repo.get_by_id(swap["user_id"])
            rule = self.station_repo.get_safety_rule(swap["station_id"])
            dispense_slot = self.station_repo.get_slot_by_id(swap["dispense_slot_id"])
            dispensed_bat = self.battery_repo.get_by_id(swap["dispensed_battery_id"])

            capacity_wh = float(dispensed_bat["capacity_wh"])
            return_soc = float(swap["return_soc"] or 0.0)
            dispense_soc = float(dispensed_bat["soc"])
            energy_delta_wh = max(0.0, (dispense_soc - return_soc) / 100.0 * capacity_wh)
            raw_fee = rule["swap_base_fee_vnd"] + (energy_delta_wh / 1000.0) * rule["price_per_kwh_vnd"]
            base_fee = int(round(raw_fee / 100.0) * 100)
            applied_discount = max(0, min(int(discount_vnd or 0), base_fee))
            fee_vnd = max(0, base_fee - applied_discount)
            code_clean = (voucher_code or "").strip()[:32] or None

            if user["wallet_balance_vnd"] < fee_vnd:
                raise AppError(
                    f"Số dư ví ({user['wallet_balance_vnd']:,}đ) không đủ thanh toán hóa đơn {fee_vnd:,}đ. "
                    "Hãy nạp thêm tiền rồi xác nhận lại!",
                    400,
                    "INSUFFICIENT_BALANCE",
                )

            new_balance = user["wallet_balance_vnd"] - fee_vnd
            now = utc_now_iso()
            tx_code = f"TX-{secrets.token_hex(4).upper()}"

            self.db.conn.execute("BEGIN")
            try:
                self.user_repo.update_wallet_balance(user["id"], new_balance)
                self.battery_repo.update_battery(
                    dispensed_bat["id"],
                    holder_type="USER",
                    holder_user_id=user["id"],
                    current_a=0.0,
                )
                self.station_repo.update_slot(
                    dispense_slot["id"],
                    status=SlotStatus.EMPTY.value,
                    battery_id=None,
                    lock_engaged=True,
                    door_closed=True,
                    charger_on=False,
                    reserved_for_session_id=None,
                )
                completed_swap = self.swap_repo.update_swap(
                    swap["id"],
                    state=SwapState.COMPLETED.value,
                    dispense_soc=dispense_soc,
                    energy_delta_wh=round(energy_delta_wh, 2),
                    fee_vnd=fee_vnd,
                    completed_at=now,
                )
                tx = self.swap_repo.create_transaction(
                    tx_code=tx_code,
                    user_id=user["id"],
                    swap_session_id=swap["id"],
                    tx_type="SWAP_PAYMENT",
                    amount_vnd=-fee_vnd,
                    balance_after_vnd=new_balance,
                    payment_method=f"AUTO_WALLET_{swap['auth_method']}",
                    description=(
                        f"Đổi pin {swap['station_code']} ({return_soc:.0f}% → {dispense_soc:.0f}%, "
                        f"+{energy_delta_wh / 1000.0:.2f} kWh)"
                        + (f" · Giảm {code_clean or 'ưu đãi'} -{applied_discount:,}đ" if applied_discount > 0 else "")
                    ),
                )
                cmd_lock = self.alert_cmd_repo.create_command(
                    station_id=swap["station_id"],
                    slot_number=dispense_slot["slot_number"],
                    command_type=CommandType.LOCK_SLOT.value,
                    payload={"session_code": swap["session_code"], "completed": True},
                    issued_by=actor_username,
                )
                self.alert_cmd_repo.add_audit_log(
                    action="SWAP_COMPLETED_AND_PAID",
                    target_type="SWAP_SESSION",
                    target_id=swap["session_code"],
                    detail={
                        "fee_vnd": fee_vnd,
                        "discount_vnd": applied_discount,
                        "voucher_code": code_clean,
                        "energy_delta_wh": round(energy_delta_wh, 2),
                        "tx_code": tx_code,
                        "balance_after_vnd": new_balance,
                    },
                    actor_user_id=user["id"],
                    actor_username=user["username"],
                )
                self.db.conn.execute("COMMIT")
            except Exception:
                self.db.conn.execute("ROLLBACK")
                raise

        self.sse_broker.publish("swap_update", completed_swap)
        self.sse_broker.publish("payment", tx)
        self.sse_broker.publish("command", cmd_lock)
        return {"swap": completed_swap, "transaction": tx}

    def cancel_swap(self, session_identifier: str, actor: dict) -> dict:
        with self.db.lock:
            swap = self.swap_repo.get_swap_by_code_or_id(session_identifier)
            if not swap:
                raise AppError("Không tìm thấy phiên đổi pin", 404, "SWAP_NOT_FOUND")
            if actor["role"] != "ADMIN" and swap["user_id"] != actor["id"]:
                raise AppError("Bạn không có quyền hủy phiên đổi pin này", 403, "FORBIDDEN")
            if swap["state"] not in (SwapState.INITIATED.value, SwapState.AWAITING_RETURN.value):
                raise AppError(
                    "Chỉ có thể hủy phiên khi chưa đưa pin cũ vào tủ",
                    409,
                    "CANNOT_CANCEL_SWAP",
                )

            return_slot = self.station_repo.get_slot_by_id(swap["return_slot_id"])
            dispense_slot = self.station_repo.get_slot_by_id(swap["dispense_slot_id"])

            self.db.conn.execute("BEGIN")
            try:
                if return_slot:
                    self.station_repo.update_slot(
                        return_slot["id"],
                        status=SlotStatus.EMPTY.value,
                        lock_engaged=True,
                        door_closed=True,
                        reserved_for_session_id=None,
                    )
                if dispense_slot:
                    bat = self.battery_repo.get_by_id(dispense_slot["battery_id"]) if dispense_slot["battery_id"] else None
                    restored_status = SlotStatus.READY.value if bat and bat["soc"] >= 80 else SlotStatus.CHARGING.value
                    self.station_repo.update_slot(
                        dispense_slot["id"],
                        status=restored_status,
                        lock_engaged=True,
                        door_closed=True,
                        reserved_for_session_id=None,
                    )
                cancelled = self.swap_repo.update_swap(
                    swap["id"],
                    state=SwapState.CANCELLED.value,
                )
                cmd_lock = self.alert_cmd_repo.create_command(
                    station_id=swap["station_id"],
                    slot_number=return_slot["slot_number"] if return_slot else None,
                    command_type=CommandType.LOCK_SLOT.value,
                    payload={"session_code": swap["session_code"], "cancelled": True},
                    issued_by=actor["username"],
                )
                self.db.conn.execute("COMMIT")
            except Exception:
                self.db.conn.execute("ROLLBACK")
                raise

        self.sse_broker.publish("swap_update", cancelled)
        self.sse_broker.publish("command", cmd_lock)
        return cancelled

    def _credit_wallet_tx(
        self,
        user_id: int,
        amount_vnd: int,
        tx_type: str,
        payment_method: str,
        description: str,
        audit_action: str,
        actor: dict | None = None,
    ) -> dict:
        if amount_vnd <= 0 or amount_vnd > 50_000_000:
            raise AppError("Số tiền không hợp lệ (1đ - 50,000,000đ)", 400, "INVALID_AMOUNT")

        with self.db.lock:
            user = self.user_repo.get_by_id(user_id)
            if not user:
                raise AppError("Không tìm thấy tài khoản", 404, "USER_NOT_FOUND")
            new_balance = int(user["wallet_balance_vnd"]) + int(amount_vnd)
            tx_code = f"TX-{secrets.token_hex(4).upper()}"
            actor_id = actor["id"] if actor else user["id"]
            actor_name = actor["username"] if actor else user["username"]

            self.db.conn.execute("BEGIN")
            try:
                self.user_repo.update_wallet_balance(user_id, new_balance)
                tx = self.swap_repo.create_transaction(
                    tx_code=tx_code,
                    user_id=user_id,
                    swap_session_id=None,
                    tx_type=tx_type,
                    amount_vnd=int(amount_vnd),
                    balance_after_vnd=new_balance,
                    payment_method=payment_method,
                    description=description,
                )
                self.alert_cmd_repo.add_audit_log(
                    action=audit_action,
                    target_type="USER",
                    target_id=user["username"],
                    detail={"amount_vnd": int(amount_vnd), "balance_after_vnd": new_balance, "reason": description},
                    actor_user_id=actor_id,
                    actor_username=actor_name,
                )
                self.db.conn.execute("COMMIT")
            except Exception:
                self.db.conn.execute("ROLLBACK")
                raise

        self.sse_broker.publish("payment", tx)
        return {"wallet_balance_vnd": new_balance, "transaction": tx}

    def topup_wallet(self, user_id: int, amount_vnd: int, payment_method: str = "MOMO_QR") -> dict:
        return self._credit_wallet_tx(
            user_id=user_id,
            amount_vnd=amount_vnd,
            tx_type="TOPUP",
            payment_method=payment_method,
            description=f"Nạp tiền vào ví SmartSwapEV qua {payment_method}",
            audit_action="WALLET_TOPUP",
        )

    def admin_credit_wallet(self, user_id: int, amount_vnd: int, reason: str, actor: dict) -> dict:
        desc = (reason or "").strip() or f"Hoàn/cộng tiền từ quản trị viên ({actor['username']})"
        return self._credit_wallet_tx(
            user_id=user_id,
            amount_vnd=amount_vnd,
            tx_type="REFUND",
            payment_method="ADMIN_CREDIT",
            description=desc,
            audit_action="ADMIN_WALLET_CREDIT",
            actor=actor,
        )
