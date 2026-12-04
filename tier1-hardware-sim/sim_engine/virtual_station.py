"""Virtual ESP32 Smart Battery Swap Station Simulator & Edge Fail-Safe Engine."""

from __future__ import annotations

import json
import threading
import time
import urllib.error
import urllib.request
from collections import deque
from datetime import datetime


def _local_ts() -> str:
    return datetime.now().strftime("%H:%M:%S")


class VirtualStation:
    """Simulates one ESP32-based 6-slot battery swap cabinet with sensors, actuators, and Edge Fail-Safe."""

    def __init__(
        self,
        station_code: str,
        name: str,
        api_key: str,
        initial_slots: dict[int, dict],
    ):
        self.station_code = station_code
        self.name = name
        self.api_key = api_key
        self.lock = threading.RLock()

        self.cabinet_temp_c = 28.8
        self.smoke_ppm = 17.0
        self.fan_on = False
        self.fire_suppression_on = False
        self.buzzer_on = False
        self.max_charge_current_a = 14.0
        self.maintenance_mode = False
        self.wifi_connected = True
        self.edge_failsafe_active = False
        self.fault_mode = "normal"
        self.fault_slot_number: int | None = None
        self.last_sync_ok = False
        self.last_sync_error = ""
        self.active_swap: dict | None = None
        self.serial_logs: deque[str] = deque(maxlen=150)

        self.slots: dict[int, dict] = {}
        for num in range(1, 7):
            seed = initial_slots.get(num, {})
            self.slots[num] = {
                "slot_number": num,
                "status": seed.get("status", "EMPTY"),
                "battery_uid": seed.get("battery_uid"),
                "soc": float(seed.get("soc", 0.0)),
                "soh": float(seed.get("soh", 97.0)),
                "voltage_v": float(seed.get("voltage_v", 66.5)),
                "current_a": float(seed.get("current_a", 0.0)),
                "slot_temp_c": float(seed.get("slot_temp_c", 28.5)),
                "cell_delta_mv": float(seed.get("cell_delta_mv", 12.0)),
                "bms_status": seed.get("bms_status", "OK"),
                "lock_engaged": True,
                "door_closed": True,
                "charger_on": bool(seed.get("charger_on", False)),
            }

        self.append_serial(f"[BOOT] ESP32 Controller initialized for {station_code} (6 slots)")

    def append_serial(self, line: str) -> None:
        with self.lock:
            self.serial_logs.append(f"[{_local_ts()}] {line}")

    def step_physics(self) -> None:
        """Advance local physics simulation and evaluate autonomous Edge Fail-Safe."""
        with self.lock:
            # 1. Fault progression or cooling recovery
            if self.fault_mode == "thermal_runaway" and self.fault_slot_number:
                fslot = self.slots[self.fault_slot_number]
                fslot["slot_temp_c"] = min(82.0, fslot["slot_temp_c"] + 2.5)
                self.cabinet_temp_c = min(74.0, self.cabinet_temp_c + 1.8)
                self.smoke_ppm = min(560.0, self.smoke_ppm + 20.0)
            else:
                target_cab = 27.5 if self.fan_on else 29.0
                self.cabinet_temp_c += (target_cab - self.cabinet_temp_c) * 0.25
                self.smoke_ppm = max(14.0, self.smoke_ppm - 25.0)

            # 2. Charging physics per slot
            max_slot_temp = self.cabinet_temp_c
            for slot in self.slots.values():
                if slot["battery_uid"]:
                    if (
                        slot["charger_on"]
                        and not self.edge_failsafe_active
                        and not self.maintenance_mode
                        and self.fault_mode != "thermal_runaway"
                    ):
                        charge_a = self.max_charge_current_a if slot["soc"] < 95.0 else min(4.0, self.max_charge_current_a * 0.3)
                        slot["soc"] = min(100.0, slot["soc"] + 0.35 * (charge_a / 14.0))
                        slot["current_a"] = round(charge_a, 1)
                        slot["voltage_v"] = round(60.0 + (slot["soc"] / 100.0) * 7.2, 2)
                        slot["slot_temp_c"] = min(37.5, slot["slot_temp_c"] + 0.15)
                        if slot["soc"] >= 98.0:
                            slot["charger_on"] = False
                            slot["current_a"] = 0.0
                            if slot["status"] == "CHARGING":
                                slot["status"] = "READY"
                    else:
                        slot["current_a"] = 0.0
                        if not (self.fault_mode == "thermal_runaway" and slot["slot_number"] == self.fault_slot_number):
                            cool_target = self.cabinet_temp_c + 0.5
                            slot["slot_temp_c"] += (cool_target - slot["slot_temp_c"]) * 0.2
                max_slot_temp = max(max_slot_temp, slot["slot_temp_c"])

            # 3. Autonomous Edge Fail-Safe (works even without WiFi/Server!)
            if max_slot_temp >= 60.0 or self.cabinet_temp_c >= 60.0 or self.smoke_ppm >= 380.0:
                if not self.edge_failsafe_active:
                    self.append_serial(
                        f"[EDGE FAIL-SAFE] CRITICAL T={max_slot_temp:.1f}C Smoke={self.smoke_ppm:.0f}ppm "
                        "-> Cutting ALL chargers, Fan ON, Fire Suppression ON!"
                    )
                self.edge_failsafe_active = True
                self.fan_on = True
                self.fire_suppression_on = True
                self.buzzer_on = True
                for slot in self.slots.values():
                    slot["charger_on"] = False
                    if self.fault_slot_number == slot["slot_number"] or slot["slot_temp_c"] >= 60.0:
                        slot["status"] = "QUARANTINE"
                        slot["lock_engaged"] = True

    def build_telemetry_payload(self) -> dict:
        with self.lock:
            return {
                "station_code": self.station_code,
                "api_key": self.api_key,
                "cabinet_temp_c": round(self.cabinet_temp_c, 2),
                "smoke_ppm": round(self.smoke_ppm, 1),
                "fan_on": self.fan_on,
                "fire_suppression_on": self.fire_suppression_on,
                "buzzer_on": self.buzzer_on,
                "slots": [
                    {
                        "slot_number": s["slot_number"],
                        "slot_temp_c": round(s["slot_temp_c"], 2),
                        "lock_engaged": s["lock_engaged"],
                        "door_closed": s["door_closed"],
                        "charger_on": s["charger_on"],
                        "soc": round(s["soc"], 2),
                        "soh": round(s["soh"], 2),
                        "voltage_v": round(s["voltage_v"], 2),
                        "current_a": round(s["current_a"], 2),
                        "cell_delta_mv": round(s["cell_delta_mv"], 1),
                        "bms_status": s["bms_status"],
                    }
                    for s in self.slots.values()
                ],
            }

    def sync_with_backend(self, backend_url: str) -> dict | None:
        """Push telemetry to Tier 2, reconcile station state, and execute queued commands."""
        with self.lock:
            if not self.wifi_connected:
                self.last_sync_ok = False
                self.last_sync_error = "WiFi disconnected (Edge Autonomous Mode)"
                return None
            payload = self.build_telemetry_payload()

        try:
            res = _http_json(
                f"{backend_url.rstrip('/')}/api/iot/telemetry",
                method="POST",
                payload=payload,
                headers={"X-Station-Key": self.api_key},
            )
        except Exception as exc:
            with self.lock:
                self.last_sync_ok = False
                self.last_sync_error = str(exc)
            return None

        with self.lock:
            self.last_sync_ok = True
            self.last_sync_error = ""
            self.active_swap = res.get("active_swap")
            remote_station = res.get("station") or {}
            self._reconcile_from_remote(remote_station)
            commands = res.get("commands") or []

        for cmd in commands:
            self._execute_and_ack(backend_url, cmd)
        return res

    def _reconcile_from_remote(self, remote_station: dict) -> None:
        """Sync authoritative slot battery placement & status from Tier 2 DB."""
        for rslot in remote_station.get("slots", []):
            num = int(rslot["slot_number"])
            local = self.slots.get(num)
            if not local:
                continue
            prev_uid = local.get("battery_uid")
            local["status"] = rslot["status"]
            local["lock_engaged"] = bool(rslot["lock_engaged"])
            local["door_closed"] = bool(rslot["door_closed"])
            local["charger_on"] = bool(rslot["charger_on"])
            local["battery_uid"] = rslot.get("battery_uid")
            if rslot.get("battery_uid"):
                # Keep injected fault parameters if currently simulating fault on this slot
                is_injected = self.fault_mode != "normal" and self.fault_slot_number == num
                if not is_injected:
                    local["soc"] = float(rslot.get("soc") or local["soc"])
                    local["soh"] = float(rslot.get("soh") or local["soh"])
                    remote_bms = rslot.get("bms_status") or "OK"
                    if prev_uid != rslot.get("battery_uid") or remote_bms == "OK":
                        local["bms_status"] = remote_bms
            else:
                local["soc"] = 0.0
                local["current_a"] = 0.0
                local["bms_status"] = "OK"

    def _execute_and_ack(self, backend_url: str, cmd: dict) -> None:
        cmd_id = cmd["id"]
        ctype = cmd["command_type"]
        slot_num = cmd.get("slot_number")
        payload = cmd.get("payload") or {}

        with self.lock:
            if ctype == "UNLOCK_SLOT" and slot_num in self.slots:
                self.slots[slot_num]["lock_engaged"] = False
                self.slots[slot_num]["door_closed"] = False
                self.append_serial(f"[ACTUATOR] Solenoid UNLOCKED Slot #{slot_num}")
            elif ctype == "LOCK_SLOT" and slot_num in self.slots:
                self.slots[slot_num]["lock_engaged"] = True
                self.slots[slot_num]["door_closed"] = True
                if "charger_on" in payload:
                    self.slots[slot_num]["charger_on"] = bool(payload["charger_on"])
                self.append_serial(f"[ACTUATOR] Solenoid LOCKED Slot #{slot_num}")
            elif ctype == "SET_CHARGER":
                val = bool(payload.get("charger_on", False))
                if payload.get("all_slots"):
                    for s in self.slots.values():
                        s["charger_on"] = val
                    self.append_serial(f"[ACTUATOR] ALL chargers set -> {'ON' if val else 'OFF'}")
                elif slot_num in self.slots:
                    self.slots[slot_num]["charger_on"] = val
                    self.append_serial(f"[ACTUATOR] Slot #{slot_num} charger -> {'ON' if val else 'OFF'}")
            elif ctype == "SET_FAN":
                self.fan_on = bool(payload.get("fan_on", True))
                self.append_serial(f"[ACTUATOR] Cooling Fan -> {'ON' if self.fan_on else 'OFF'}")
            elif ctype == "SET_BUZZER":
                self.buzzer_on = bool(payload.get("buzzer_on", True))
                self.append_serial(f"[ACTUATOR] Alarm Buzzer -> {'ON' if self.buzzer_on else 'OFF'}")
            elif ctype == "SET_CHARGE_CURRENT":
                self.max_charge_current_a = float(payload.get("current_a", 14.0))
                self.append_serial(f"[CHARGER] Max Charge Current adjusted -> {self.max_charge_current_a:.1f}A")
            elif ctype == "TRIGGER_FIRE_SUPPRESSION":
                active = bool(payload.get("active", True))
                self.fire_suppression_on = active
                self.buzzer_on = active
                self.append_serial(f"[FIRE SAFETY] Aerosol suppression -> {'ACTIVE' if active else 'OFF'}")
            elif ctype == "QUARANTINE_SLOT" and slot_num in self.slots:
                self.slots[slot_num]["status"] = "QUARANTINE"
                self.slots[slot_num]["charger_on"] = False
                self.slots[slot_num]["lock_engaged"] = True
                self.append_serial(f"[SAFETY] Slot #{slot_num} placed in QUARANTINE")
            elif ctype == "REPAIR_SLOT" and slot_num in self.slots:
                s = self.slots[slot_num]
                if self.fault_slot_number == slot_num:
                    self.fault_mode = "normal"
                    self.fault_slot_number = None
                s["slot_temp_c"] = 29.0
                s["cell_delta_mv"] = 14.0
                s["bms_status"] = "OK"
                s["soh"] = max(float(s["soh"]), 92.0)
                s["lock_engaged"] = True
                if s["battery_uid"]:
                    s["status"] = "READY" if s["soc"] >= 90.0 else "CHARGING"
                else:
                    s["status"] = "EMPTY"
                    s["charger_on"] = False
                self.append_serial(f"[MAINTENANCE] Slot #{slot_num} repaired & BMS restored")
            elif ctype == "SET_MAINTENANCE":
                self.maintenance_mode = bool(payload.get("active", True))
                if self.maintenance_mode:
                    for s in self.slots.values():
                        s["charger_on"] = False
                self.append_serial(f"[SYSTEM] Maintenance Mode -> {'ON' if self.maintenance_mode else 'OFF'}")
            elif ctype == "RESET_ALARM":
                self.fault_mode = "normal"
                self.fault_slot_number = None
                self.edge_failsafe_active = False
                self.maintenance_mode = False
                self.fire_suppression_on = False
                self.buzzer_on = False
                self.fan_on = False
                self.cabinet_temp_c = 29.0
                self.smoke_ppm = 16.0
                for s in self.slots.values():
                    s["slot_temp_c"] = 29.0
                    s["cell_delta_mv"] = 14.0
                    s["bms_status"] = "OK"
                    s["soh"] = max(float(s["soh"]), 92.0)
                    s["lock_engaged"] = True
                    if s["battery_uid"]:
                        s["status"] = "READY" if s["soc"] >= 90.0 else "CHARGING"
                        s["charger_on"] = s["soc"] < 98.0
                    else:
                        s["status"] = "EMPTY"
                        s["charger_on"] = False
                self.append_serial("[SYSTEM] Alarm RESET executed from Backend")

        try:
            _http_json(
                f"{backend_url.rstrip('/')}/api/iot/commands/{cmd_id}/ack",
                method="POST",
                payload={"status": "ACKED", "detail": f"Executed {ctype}"},
            )
        except Exception:
            pass

    def tap_rfid(self, backend_url: str, rfid_uid: str) -> dict:
        if not self.wifi_connected:
            raise RuntimeError("Mất kết nối WiFi/4G, không thể xác thực thẻ RFID lên Server")
        self.append_serial(f"[MFRC522] RFID Card Scanned: {rfid_uid}")
        res = _http_json(
            f"{backend_url.rstrip('/')}/api/iot/rfid-tap",
            method="POST",
            payload={"station_code": self.station_code, "rfid_uid": rfid_uid},
            headers={"X-Station-Key": self.api_key},
        )
        swap = res.get("swap")
        with self.lock:
            self.active_swap = swap
            if swap and swap.get("return_slot_number") in self.slots:
                rnum = swap["return_slot_number"]
                self.slots[rnum]["lock_engaged"] = False
                self.slots[rnum]["door_closed"] = False
                self.slots[rnum]["status"] = "RESERVED"
        self.append_serial(
            f"[SWAP] Session {swap['session_code']} started -> Opened Return Slot #{swap['return_slot_number']}"
        )
        return res

    def trigger_swap_action(
        self,
        backend_url: str,
        action: str,
        measured_bms: dict | None = None,
    ) -> dict:
        if not self.wifi_connected:
            raise RuntimeError("Mất kết nối WiFi/4G, không thể đồng bộ sự kiện đổi pin")
        payload = {
            "station_code": self.station_code,
            "action": action,
        }
        if self.active_swap:
            payload["session_code"] = self.active_swap["session_code"]
        if measured_bms:
            payload["measured_bms"] = measured_bms

        res = _http_json(
            f"{backend_url.rstrip('/')}/api/iot/swap-event",
            method="POST",
            payload=payload,
            headers={"X-Station-Key": self.api_key},
        )
        # Immediately pull latest telemetry/state so UI reflects slot updates
        self.sync_with_backend(backend_url)
        if action.upper() == "BATTERY_INSERTED":
            self.append_serial("[SWAP] Old battery inserted & locked -> BMS OK -> Dispense slot unlocked")
        elif action.upper() == "BATTERY_TAKEN":
            self.append_serial("[SWAP] New full battery taken -> Slot locked -> Payment settled!")
        return res

    def to_dict(self) -> dict:
        with self.lock:
            return {
                "station_code": self.station_code,
                "name": self.name,
                "cabinet_temp_c": round(self.cabinet_temp_c, 2),
                "smoke_ppm": round(self.smoke_ppm, 1),
                "fan_on": self.fan_on,
                "fire_suppression_on": self.fire_suppression_on,
                "buzzer_on": self.buzzer_on,
                "max_charge_current_a": self.max_charge_current_a,
                "maintenance_mode": self.maintenance_mode,
                "wifi_connected": self.wifi_connected,
                "edge_failsafe_active": self.edge_failsafe_active,
                "fault_mode": self.fault_mode,
                "fault_slot_number": self.fault_slot_number,
                "last_sync_ok": self.last_sync_ok,
                "last_sync_error": self.last_sync_error,
                "active_swap": self.active_swap,
                "slots": [dict(self.slots[i]) for i in range(1, 7)],
                "serial_logs": list(self.serial_logs),
            }


def _http_json(url: str, method: str = "GET", payload: dict | None = None, headers: dict | None = None) -> dict:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req_headers = {"Content-Type": "application/json"}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, data=data, headers=req_headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as err:
        raw = err.read().decode("utf-8", errors="ignore")
        try:
            err_json = json.loads(raw)
            msg = err_json.get("error", raw)
        except Exception:
            msg = raw or str(err)
        raise RuntimeError(msg) from err


class HardwareSimCluster:
    """Manages the fleet of simulated stations and background telemetry sync loop."""

    def __init__(self, backend_url: str, sync_interval: float = 1.5):
        self.backend_url = backend_url.rstrip("/")
        self.sync_interval = sync_interval
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

        self.stations: dict[str, VirtualStation] = {
            "STN-HUST-01": VirtualStation(
                station_code="STN-HUST-01",
                name="Trạm Đổi Pin Bách Khoa — Cổng Parabol",
                api_key="KEY-HUST-01",
                initial_slots={
                    1: {"status": "READY", "battery_uid": "BAT-LFP-001", "soc": 98.0, "soh": 98.0, "slot_temp_c": 29.0},
                    2: {"status": "READY", "battery_uid": "BAT-LFP-002", "soc": 95.0, "soh": 97.0, "slot_temp_c": 29.4},
                    3: {"status": "READY", "battery_uid": "BAT-LFP-003", "soc": 92.0, "soh": 96.0, "slot_temp_c": 30.1},
                    4: {"status": "CHARGING", "battery_uid": "BAT-LFP-004", "soc": 74.0, "soh": 95.0, "slot_temp_c": 34.2, "charger_on": True},
                    5: {"status": "EMPTY", "battery_uid": None, "soc": 0.0, "slot_temp_c": 27.5},
                    6: {"status": "CHARGING", "battery_uid": "BAT-LFP-005", "soc": 66.0, "soh": 97.0, "slot_temp_c": 35.0, "charger_on": True},
                },
            ),
            "STN-CG-02": VirtualStation(
                station_code="STN-CG-02",
                name="Trạm Đổi Pin Cầu Giấy — Xuân Thủy",
                api_key="KEY-CG-02",
                initial_slots={
                    1: {"status": "READY", "battery_uid": "BAT-LFP-006", "soc": 100.0, "soh": 99.0, "slot_temp_c": 28.4},
                    2: {"status": "READY", "battery_uid": "BAT-LFP-007", "soc": 94.0, "soh": 96.0, "slot_temp_c": 29.1},
                    3: {"status": "CHARGING", "battery_uid": "BAT-LFP-008", "soc": 78.0, "soh": 95.0, "slot_temp_c": 33.8, "charger_on": True},
                    4: {"status": "CHARGING", "battery_uid": "BAT-LFP-009", "soc": 68.0, "soh": 94.0, "slot_temp_c": 34.6, "charger_on": True},
                    5: {"status": "EMPTY", "battery_uid": None, "soc": 0.0, "slot_temp_c": 27.2},
                    6: {"status": "EMPTY", "battery_uid": None, "soc": 0.0, "slot_temp_c": 27.0},
                },
            ),
        }

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run_loop, daemon=True, name="HardwareSimLoop")
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=2.0)

    def tick_once(self) -> None:
        for st in self.stations.values():
            st.step_physics()
            st.sync_with_backend(self.backend_url)

    def _run_loop(self) -> None:
        while not self._stop_event.is_set():
            self.tick_once()
            self._stop_event.wait(self.sync_interval)

    def snapshot(self) -> dict:
        return {
            "backend_url": self.backend_url,
            "stations": [st.to_dict() for st in self.stations.values()],
        }
