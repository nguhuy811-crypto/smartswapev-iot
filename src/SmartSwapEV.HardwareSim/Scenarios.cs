using SmartSwapEV.Core.Domain;

namespace SmartSwapEV.HardwareSim;

/// <summary>
/// Fault and demo scenario injectors for Tier 1 Virtual Swap Stations.
/// </summary>
public static class Scenarios
{
    public static readonly IReadOnlyDictionary<string, string> Descriptions = new Dictionary<string, string>
    {
        ["normal"] = "Bình thường — Tắt tiêm lỗi, đưa nhiệt độ & khói về mức an toàn",
        ["thermal_runaway"] = "Quá nhiệt & Cháy nổ Pin (Thermal Runaway > 65°C, Khói > 420ppm)",
        ["bms_fault"] = "Lỗi BMS Pin (Lệch áp cell ΔV = 185mV, SoH = 68%)",
        ["wifi_loss"] = "Mất kết nối WiFi/4G (Kiểm chứng Edge Fail-safe tại chỗ)",
        ["restore_wifi"] = "Khôi phục kết nối WiFi/4G lên Tier 2 Server",
    };

    public static Dictionary<string, object?> Apply(VirtualStation station, string scenarioName, int slotNumber = 4)
    {
        var name = (scenarioName ?? "normal").Trim().ToLowerInvariant();
        var slotNum = Math.Clamp(slotNumber, 1, 6);

        lock (station.SyncLock)
        {
            switch (name)
            {
                case "normal":
                    station.FaultMode = "normal";
                    station.FaultSlotNumber = null;
                    station.WifiConnected = true;
                    station.MaintenanceMode = false;
                    station.CabinetTempC = 28.8;
                    station.SmokePpm = 16.0;
                    station.FanOn = false;
                    station.FireSuppressionOn = false;
                    station.BuzzerOn = false;
                    station.EdgeFailSafeActive = false;
                    foreach (var slot in station.Slots.Values)
                    {
                        slot["slot_temp_c"] = 29.0;
                        if (!string.IsNullOrEmpty(slot["battery_uid"] as string))
                        {
                            slot["bms_status"] = BmsStatuses.Ok;
                            slot["cell_delta_mv"] = 14.0;
                            if (slot.AsDouble("soh") < 80.0) slot["soh"] = 95.0;
                            var soc = slot.AsDouble("soc");
                            slot["status"] = soc >= 90.0 ? SlotStatuses.Ready : SlotStatuses.Charging;
                            slot["charger_on"] = soc < 98.0;
                        }
                        else
                        {
                            slot["status"] = SlotStatuses.Empty;
                            slot["charger_on"] = false;
                        }
                    }
                    station.AppendSerial("[SCENARIO] Reset all sensors & actuators to NORMAL operation");
                    break;

                case "thermal_runaway":
                {
                    station.FaultMode = "thermal_runaway";
                    station.FaultSlotNumber = slotNum;
                    var slot = station.Slots[slotNum];
                    slot["slot_temp_c"] = 66.5;
                    station.CabinetTempC = 62.4;
                    station.SmokePpm = 440.0;
                    if (!string.IsNullOrEmpty(slot["battery_uid"] as string))
                        slot["bms_status"] = BmsStatuses.Overtemp;
                    station.AppendSerial($"[FAULT INJECT] THERMAL RUNAWAY on Slot #{slotNum}: T_slot=66.5C, T_cab=62.4C, Smoke=440ppm");
                    break;
                }

                case "bms_fault":
                {
                    station.FaultMode = "bms_fault";
                    station.FaultSlotNumber = slotNum;
                    var slot = station.Slots[slotNum];
                    if (string.IsNullOrEmpty(slot["battery_uid"] as string))
                    {
                        foreach (var cand in station.Slots.Values)
                        {
                            if (!string.IsNullOrEmpty(cand["battery_uid"] as string))
                            {
                                slot = cand;
                                station.FaultSlotNumber = (int)cand.AsLong("slot_number");
                                break;
                            }
                        }
                    }
                    slot["cell_delta_mv"] = 185.0;
                    slot["soh"] = 68.0;
                    slot["bms_status"] = BmsStatuses.CellImbalance;
                    slot["charger_on"] = false;
                    station.AppendSerial($"[FAULT INJECT] BMS DEGRADATION on Slot #{station.FaultSlotNumber}: dV=185mV, SoH=68.0%");
                    break;
                }

                case "wifi_loss":
                    station.WifiConnected = false;
                    station.AppendSerial("[NET] WiFi/4G link DROPPED -> Operating in Edge Autonomous Mode");
                    break;

                case "restore_wifi":
                    station.WifiConnected = true;
                    station.AppendSerial("[NET] WiFi/4G link RESTORED -> Re-syncing with Tier 2 Server");
                    break;

                default:
                    throw new ArgumentException($"Unknown scenario: {scenarioName}");
            }
        }

        return station.ToDictionary();
    }
}
