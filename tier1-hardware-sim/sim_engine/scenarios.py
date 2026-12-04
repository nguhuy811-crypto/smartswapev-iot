"""Fault and demo scenario injectors for Tier 1 Virtual Swap Stations."""

from __future__ import annotations


SCENARIO_DESCRIPTIONS = {
    "normal": "Bình thường — Tắt tiêm lỗi, đưa nhiệt độ & khói về mức an toàn",
    "thermal_runaway": "Quá nhiệt & Cháy nổ Pin (Thermal Runaway > 65°C, Khói > 420ppm)",
    "bms_fault": "Lỗi BMS Pin (Lệch áp cell ΔV = 185mV, SoH = 68%)",
    "wifi_loss": "Mất kết nối WiFi/4G (Kiểm chứng Edge Fail-safe tại chỗ)",
    "restore_wifi": "Khôi phục kết nối WiFi/4G lên Tier 2 Server",
}


def apply_scenario(station, scenario_name: str, slot_number: int = 4) -> dict:
    """Apply a named hardware scenario to a VirtualStation instance."""
    name = scenario_name.lower().strip()
    slot_num = max(1, min(6, int(slot_number)))

    with station.lock:
        if name == "normal":
            station.fault_mode = "normal"
            station.fault_slot_number = None
            station.wifi_connected = True
            station.maintenance_mode = False
            station.cabinet_temp_c = 28.8
            station.smoke_ppm = 16.0
            station.fan_on = False
            station.fire_suppression_on = False
            station.buzzer_on = False
            station.edge_failsafe_active = False
            for slot in station.slots.values():
                slot["slot_temp_c"] = 29.0
                if slot["battery_uid"]:
                    slot["bms_status"] = "OK"
                    slot["cell_delta_mv"] = 14.0
                    if slot["soh"] < 80.0:
                        slot["soh"] = 95.0
                    slot["status"] = "READY" if slot["soc"] >= 90.0 else "CHARGING"
                    slot["charger_on"] = slot["soc"] < 98.0
                else:
                    slot["status"] = "EMPTY"
                    slot["charger_on"] = False
            station.append_serial("[SCENARIO] Reset all sensors & actuators to NORMAL operation")

        elif name == "thermal_runaway":
            station.fault_mode = "thermal_runaway"
            station.fault_slot_number = slot_num
            slot = station.slots[slot_num]
            slot["slot_temp_c"] = 66.5
            station.cabinet_temp_c = 62.4
            station.smoke_ppm = 440.0
            if slot["battery_uid"]:
                slot["bms_status"] = "OVERTEMP"
            station.append_serial(
                f"[FAULT INJECT] THERMAL RUNAWAY on Slot #{slot_num}: "
                f"T_slot=66.5C, T_cab=62.4C, Smoke=440ppm"
            )

        elif name == "bms_fault":
            station.fault_mode = "bms_fault"
            station.fault_slot_number = slot_num
            slot = station.slots[slot_num]
            if not slot["battery_uid"]:
                # Pick first occupied slot if requested slot is empty
                for candidate in station.slots.values():
                    if candidate["battery_uid"]:
                        slot = candidate
                        station.fault_slot_number = candidate["slot_number"]
                        break
            slot["cell_delta_mv"] = 185.0
            slot["soh"] = 68.0
            slot["bms_status"] = "CELL_IMBALANCE"
            slot["charger_on"] = False
            station.append_serial(
                f"[FAULT INJECT] BMS DEGRADATION on Slot #{station.fault_slot_number}: "
                "dV=185mV, SoH=68.0%"
            )

        elif name == "wifi_loss":
            station.wifi_connected = False
            station.append_serial("[NET] WiFi/4G link DROPPED -> Operating in Edge Autonomous Mode")

        elif name == "restore_wifi":
            station.wifi_connected = True
            station.append_serial("[NET] WiFi/4G link RESTORED -> Re-syncing with Tier 2 Server")

        else:
            raise ValueError(f"Unknown scenario: {scenario_name}")

        return station.to_dict()
