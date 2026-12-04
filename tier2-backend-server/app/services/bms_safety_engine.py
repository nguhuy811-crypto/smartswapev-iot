"""BMS health verification & anti-fire/thermal-runaway safety rule engine."""

from __future__ import annotations

from app.domain.models import AlertSeverity, BMSStatus, CommandType, SlotStatus, StationStatus
from app.repositories.alert_command_repo import AlertCommandRepository
from app.repositories.battery_telemetry_repo import BatteryTelemetryRepository
from app.repositories.station_slot_repo import StationSlotRepository
from app.services.sse_broker import SSEBroker


class BMSSafetyEngine:
    """Evaluates cabinet thermal/smoke metrics and per-slot BMS health."""

    def __init__(
        self,
        station_repo: StationSlotRepository,
        battery_repo: BatteryTelemetryRepository,
        alert_cmd_repo: AlertCommandRepository,
        sse_broker: SSEBroker,
    ):
        self.station_repo = station_repo
        self.battery_repo = battery_repo
        self.alert_cmd_repo = alert_cmd_repo
        self.sse_broker = sse_broker

    def _raise_dedup_alert(
        self,
        station_id: int,
        alert_type: str,
        severity: str,
        message: str,
        slot_id: int | None = None,
        battery_id: int | None = None,
        metric_value: float | None = None,
        threshold_value: float | None = None,
    ) -> dict | None:
        existing = self.alert_cmd_repo.find_open_alert(station_id, alert_type, slot_id=slot_id)
        if existing:
            return None
        alert = self.alert_cmd_repo.create_alert(
            station_id=station_id,
            alert_type=alert_type,
            severity=severity,
            message=message,
            slot_id=slot_id,
            battery_id=battery_id,
            metric_value=metric_value,
            threshold_value=threshold_value,
        )
        self.sse_broker.publish("alert", alert)
        return alert

    def evaluate_station_telemetry(
        self,
        station: dict,
        rule: dict,
        cabinet_temp_c: float,
        smoke_ppm: float,
        slot_reports: list[dict],
    ) -> dict:
        """Evaluate cabinet + slots telemetry, raise alerts and issue automatic safety commands."""
        station_id = station["id"]
        station_code = station["station_code"]
        new_alerts: list[dict] = []
        issued_commands: list[dict] = []

        # 1. Inspect each slot's thermal & BMS health
        hottest_slot: dict | None = None
        hottest_temp = cabinet_temp_c

        for sr in slot_reports:
            slot_num = int(sr["slot_number"])
            slot = self.station_repo.get_slot(station_id, slot_num)
            if not slot:
                continue

            slot_temp = float(sr.get("slot_temp_c", cabinet_temp_c))
            if slot_temp > hottest_temp:
                hottest_temp = slot_temp
                hottest_slot = slot

            bat_id = slot.get("battery_id")
            if not bat_id:
                continue

            soh = float(sr.get("soh", 95.0))
            cell_delta_mv = float(sr.get("cell_delta_mv", 15.0))
            bms_reported = str(sr.get("bms_status", BMSStatus.OK.value))

            # Critical thermal inside slot
            if slot_temp >= rule["max_temp_crit"]:
                self.battery_repo.update_battery(bat_id, bms_status=BMSStatus.OVERTEMP.value)
                self.station_repo.update_slot(
                    slot["id"],
                    status=SlotStatus.QUARANTINE.value,
                    charger_on=False,
                    lock_engaged=True,
                )
                alert = self._raise_dedup_alert(
                    station_id=station_id,
                    slot_id=slot["id"],
                    battery_id=bat_id,
                    alert_type="SLOT_THERMAL_RUNAWAY",
                    severity=AlertSeverity.CRITICAL.value,
                    message=(
                        f"NGUY CƠ CHÁY NỔ tại {station_code} Ngăn #{slot_num}: "
                        f"Nhiệt độ đạt {slot_temp:.1f}°C (ngưỡng {rule['max_temp_crit']:.1f}°C). "
                        "Đã cách ly ngăn & kích hoạt chữa cháy."
                    ),
                    metric_value=slot_temp,
                    threshold_value=rule["max_temp_crit"],
                )
                if alert:
                    new_alerts.append(alert)
                issued_commands.append(
                    self.alert_cmd_repo.create_command(
                        station_id=station_id,
                        slot_number=slot_num,
                        command_type=CommandType.QUARANTINE_SLOT.value,
                        payload={"reason": "OVERTEMP_CRITICAL"},
                        issued_by="BMS_SAFETY_ENGINE",
                    )
                )
                continue

            # BMS degradation / cell imbalance check
            bms_issue = None
            if cell_delta_mv > rule["max_cell_delta_mv"] or bms_reported == BMSStatus.CELL_IMBALANCE.value:
                bms_issue = (
                    BMSStatus.CELL_IMBALANCE.value,
                    f"Lệch áp cell nghiêm trọng tại {station_code} Ngăn #{slot_num}: "
                    f"ΔV = {cell_delta_mv:.0f}mV (ngưỡng {rule['max_cell_delta_mv']:.0f}mV).",
                    cell_delta_mv,
                    rule["max_cell_delta_mv"],
                )
            elif soh < rule["min_soh_healthy"] or bms_reported == BMSStatus.DEGRADED.value:
                bms_issue = (
                    BMSStatus.DEGRADED.value,
                    f"Sức khỏe pin suy giảm (SoH thấp) tại {station_code} Ngăn #{slot_num}: "
                    f"SoH = {soh:.1f}% (yêu cầu ≥ {rule['min_soh_healthy']:.1f}%).",
                    soh,
                    rule["min_soh_healthy"],
                )
            elif slot_temp >= rule["max_temp_warn"] or bms_reported == BMSStatus.OVERTEMP.value:
                bms_issue = (
                    BMSStatus.OVERTEMP.value,
                    f"Cảnh báo quá nhiệt pin tại {station_code} Ngăn #{slot_num}: "
                    f"Nhiệt độ {slot_temp:.1f}°C (ngưỡng cảnh báo {rule['max_temp_warn']:.1f}°C).",
                    slot_temp,
                    rule["max_temp_warn"],
                )

            if bms_issue:
                status_val, msg, m_val, t_val = bms_issue
                self.battery_repo.update_battery(bat_id, bms_status=status_val)
                if slot["status"] not in (SlotStatus.QUARANTINE.value, SlotStatus.RESERVED.value):
                    self.station_repo.update_slot(
                        slot["id"],
                        status=SlotStatus.FAULT.value,
                        charger_on=False,
                    )
                alert = self._raise_dedup_alert(
                    station_id=station_id,
                    slot_id=slot["id"],
                    battery_id=bat_id,
                    alert_type=f"BMS_{status_val}",
                    severity=AlertSeverity.WARNING.value,
                    message=msg,
                    metric_value=m_val,
                    threshold_value=t_val,
                )
                if alert:
                    new_alerts.append(alert)
                issued_commands.append(
                    self.alert_cmd_repo.create_command(
                        station_id=station_id,
                        slot_number=slot_num,
                        command_type=CommandType.SET_CHARGER.value,
                        payload={"charger_on": False},
                        issued_by="BMS_SAFETY_ENGINE",
                    )
                )

        # 2. Cabinet-level thermal & smoke check (Critical -> Emergency interlock)
        is_crit_temp = hottest_temp >= rule["max_temp_crit"]
        is_crit_smoke = smoke_ppm >= rule["max_smoke_crit"]
        if is_crit_temp or is_crit_smoke:
            self.station_repo.update_station_state(
                station_id,
                status=StationStatus.EMERGENCY.value,
                fan_on=True,
                fire_suppression_on=True,
                buzzer_on=True,
            )
            if is_crit_smoke:
                alert = self._raise_dedup_alert(
                    station_id=station_id,
                    alert_type="CABINET_SMOKE_CRITICAL",
                    severity=AlertSeverity.CRITICAL.value,
                    message=(
                        f"KHÓI NGUY HIỂM tại {station_code}: Nồng độ khói {smoke_ppm:.0f} ppm "
                        f"(ngưỡng {rule['max_smoke_crit']:.0f} ppm). Đã ngắt sạc toàn tủ & xả dập lửa!"
                    ),
                    metric_value=smoke_ppm,
                    threshold_value=rule["max_smoke_crit"],
                )
                if alert:
                    new_alerts.append(alert)
            if cabinet_temp_c >= rule["max_temp_crit"]:
                alert = self._raise_dedup_alert(
                    station_id=station_id,
                    alert_type="CABINET_OVERTEMP_CRITICAL",
                    severity=AlertSeverity.CRITICAL.value,
                    message=(
                        f"QUÁ NHIỆT TỦ PIN tại {station_code}: Nhiệt độ tủ {cabinet_temp_c:.1f}°C "
                        f"(ngưỡng {rule['max_temp_crit']:.1f}°C). Đã kích hoạt chế độ khẩn cấp!"
                    ),
                    metric_value=cabinet_temp_c,
                    threshold_value=rule["max_temp_crit"],
                )
                if alert:
                    new_alerts.append(alert)

            # Cut all chargers and turn on fan + fire suppression
            for slot in self.station_repo.list_slots_for_station(station_id):
                if slot["charger_on"]:
                    self.station_repo.update_slot(slot["id"], charger_on=False)
                if hottest_slot and slot["id"] == hottest_slot["id"]:
                    self.station_repo.update_slot(
                        slot["id"],
                        status=SlotStatus.QUARANTINE.value,
                        charger_on=False,
                        lock_engaged=True,
                    )
            issued_commands.extend(
                [
                    self.alert_cmd_repo.create_command(
                        station_id=station_id,
                        slot_number=None,
                        command_type=CommandType.SET_CHARGER.value,
                        payload={"charger_on": False, "all_slots": True},
                        issued_by="BMS_SAFETY_ENGINE",
                    ),
                    self.alert_cmd_repo.create_command(
                        station_id=station_id,
                        slot_number=None,
                        command_type=CommandType.SET_FAN.value,
                        payload={"fan_on": True},
                        issued_by="BMS_SAFETY_ENGINE",
                    ),
                    self.alert_cmd_repo.create_command(
                        station_id=station_id,
                        slot_number=None,
                        command_type=CommandType.TRIGGER_FIRE_SUPPRESSION.value,
                        payload={"active": True},
                        issued_by="BMS_SAFETY_ENGINE",
                    ),
                ]
            )
        elif cabinet_temp_c >= rule["max_temp_warn"] or smoke_ppm >= rule["max_smoke_warn"]:
            self.station_repo.update_station_state(station_id, fan_on=True)
            if cabinet_temp_c >= rule["max_temp_warn"]:
                alert = self._raise_dedup_alert(
                    station_id=station_id,
                    alert_type="CABINET_TEMP_WARNING",
                    severity=AlertSeverity.WARNING.value,
                    message=(
                        f"Cảnh báo nhiệt độ tủ cao tại {station_code}: {cabinet_temp_c:.1f}°C "
                        f"(ngưỡng {rule['max_temp_warn']:.1f}°C). Đã bật quạt tản nhiệt."
                    ),
                    metric_value=cabinet_temp_c,
                    threshold_value=rule["max_temp_warn"],
                )
                if alert:
                    new_alerts.append(alert)
            if smoke_ppm >= rule["max_smoke_warn"]:
                alert = self._raise_dedup_alert(
                    station_id=station_id,
                    alert_type="CABINET_SMOKE_WARNING",
                    severity=AlertSeverity.WARNING.value,
                    message=(
                        f"Phát hiện khói nhẹ tại {station_code}: {smoke_ppm:.0f} ppm "
                        f"(ngưỡng {rule['max_smoke_warn']:.0f} ppm)."
                    ),
                    metric_value=smoke_ppm,
                    threshold_value=rule["max_smoke_warn"],
                )
                if alert:
                    new_alerts.append(alert)
            issued_commands.append(
                self.alert_cmd_repo.create_command(
                    station_id=station_id,
                    slot_number=None,
                    command_type=CommandType.SET_FAN.value,
                    payload={"fan_on": True},
                    issued_by="BMS_SAFETY_ENGINE",
                )
            )

        return {"alerts": new_alerts, "commands": issued_commands}
