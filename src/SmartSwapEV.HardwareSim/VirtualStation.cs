using System.Globalization;
using SmartSwapEV.Core.Domain;

namespace SmartSwapEV.HardwareSim;

/// <summary>
/// Thread-safe simulated 6-slot ESP32 Swap Station with physics, autonomous Edge Fail-Safe, and Tier 2 sync.
/// </summary>
public sealed class VirtualStation
{
    public string StationCode { get; }
    public string Name { get; }
    public string ApiKey { get; }
    public object SyncLock { get; } = new();

    public double CabinetTempC { get; set; } = 28.8;
    public double SmokePpm { get; set; } = 16.0;
    public bool FanOn { get; set; }
    public bool FireSuppressionOn { get; set; }
    public bool BuzzerOn { get; set; }
    public double MaxChargeCurrentA { get; set; } = 14.0;
    public bool MaintenanceMode { get; set; }
    public bool WifiConnected { get; set; } = true;
    public bool EdgeFailSafeActive { get; set; }
    public string FaultMode { get; set; } = "normal";
    public int? FaultSlotNumber { get; set; }

    public Dictionary<string, object?>? ActiveSwap { get; set; }
    public bool LastSyncOk { get; private set; }
    public string LastSyncError { get; private set; } = "";
    public Dictionary<int, Dictionary<string, object?>> Slots { get; } = new();

    private readonly Queue<string> _serialLogs = new(65);

    public VirtualStation(string stationCode, string name, string apiKey, Dictionary<int, Dictionary<string, object?>> initialSlots)
    {
        StationCode = stationCode;
        Name = name;
        ApiKey = apiKey;

        for (var num = 1; num <= 6; num++)
        {
            initialSlots.TryGetValue(num, out var seed);
            seed ??= new Dictionary<string, object?>();
            var soc = seed.AsDouble("soc", 95.0);
            Slots[num] = new Dictionary<string, object?>
            {
                ["slot_number"] = num,
                ["status"] = seed.AsString("status", "EMPTY"),
                ["battery_uid"] = seed.TryGetValue("battery_uid", out var bu) ? bu : null,
                ["soc"] = soc,
                ["soh"] = seed.AsDouble("soh", 96.0),
                ["voltage_v"] = Math.Round(60.0 + (soc / 100.0) * 7.2, 2),
                ["current_a"] = 0.0,
                ["slot_temp_c"] = seed.AsDouble("slot_temp_c", 29.0),
                ["cell_delta_mv"] = seed.AsDouble("cell_delta_mv", 12.0),
                ["bms_status"] = seed.AsString("bms_status", BmsStatuses.Ok),
                ["lock_engaged"] = seed.ContainsKey("lock_engaged") ? seed.AsBool("lock_engaged") : true,
                ["door_closed"] = seed.ContainsKey("door_closed") ? seed.AsBool("door_closed") : true,
                ["charger_on"] = seed.ContainsKey("charger_on") && seed.AsBool("charger_on"),
            };
        }

        AppendSerial($"[BOOT] ESP32 Controller initialized for {stationCode} (6 slots)");
    }

    public void AppendSerial(string line)
    {
        var ts = DateTime.Now.ToString("HH:mm:ss", CultureInfo.InvariantCulture);
        lock (SyncLock)
        {
            if (_serialLogs.Count >= 60)
                _serialLogs.Dequeue();
            _serialLogs.Enqueue($"[{ts}] {line}");
        }
    }

    public void StepPhysics()
    {
        lock (SyncLock)
        {
            if (FaultMode == "thermal_runaway" && FaultSlotNumber.HasValue && Slots.TryGetValue(FaultSlotNumber.Value, out var fSlot))
            {
                fSlot["slot_temp_c"] = Math.Min(82.0, fSlot.AsDouble("slot_temp_c") + 2.5);
                CabinetTempC = Math.Min(74.0, CabinetTempC + 1.8);
                SmokePpm = Math.Min(560.0, SmokePpm + 20.0);
            }
            else
            {
                var targetCab = FanOn ? 27.5 : 29.0;
                CabinetTempC += (targetCab - CabinetTempC) * 0.25;
                SmokePpm = Math.Max(14.0, SmokePpm - 25.0);
            }

            var maxSlotTemp = CabinetTempC;
            foreach (var slot in Slots.Values)
            {
                var batUid = slot["battery_uid"] as string;
                if (!string.IsNullOrEmpty(batUid))
                {
                    var soc = slot.AsDouble("soc");
                    if (slot.AsBool("charger_on") && !EdgeFailSafeActive && !MaintenanceMode && FaultMode != "thermal_runaway")
                    {
                        var chargeA = soc < 95.0 ? MaxChargeCurrentA : Math.Min(4.0, MaxChargeCurrentA * 0.3);
                        soc = Math.Min(100.0, soc + 0.35 * (chargeA / 14.0));
                        slot["soc"] = soc;
                        slot["current_a"] = Math.Round(chargeA, 1);
                        slot["voltage_v"] = Math.Round(60.0 + (soc / 100.0) * 7.2, 2);
                        slot["slot_temp_c"] = Math.Min(37.5, slot.AsDouble("slot_temp_c") + 0.15);
                        if (soc >= 98.0)
                        {
                            slot["charger_on"] = false;
                            slot["current_a"] = 0.0;
                            if (slot.AsString("status") == SlotStatuses.Charging)
                                slot["status"] = SlotStatuses.Ready;
                        }
                    }
                    else
                    {
                        slot["current_a"] = 0.0;
                        if (!(FaultMode == "thermal_runaway" && FaultSlotNumber == (int)slot.AsLong("slot_number")))
                        {
                            var coolTarget = CabinetTempC + 0.5;
                            var st = slot.AsDouble("slot_temp_c");
                            slot["slot_temp_c"] = st + (coolTarget - st) * 0.2;
                        }
                    }
                }
                var curTemp = slot.AsDouble("slot_temp_c");
                if (curTemp > maxSlotTemp) maxSlotTemp = curTemp;
            }

            if (maxSlotTemp >= 60.0 || CabinetTempC >= 60.0 || SmokePpm >= 380.0)
            {
                if (!EdgeFailSafeActive)
                {
                    AppendSerial(
                        $"[EDGE FAIL-SAFE] CRITICAL T={maxSlotTemp.ToString("F1", CultureInfo.InvariantCulture)}C Smoke={SmokePpm.ToString("F0", CultureInfo.InvariantCulture)}ppm -> Cutting ALL chargers, Fan ON, Fire Suppression ON!");
                }
                EdgeFailSafeActive = true;
                FanOn = true;
                FireSuppressionOn = true;
                BuzzerOn = true;
                foreach (var slot in Slots.Values)
                {
                    slot["charger_on"] = false;
                    if (FaultSlotNumber == (int)slot.AsLong("slot_number") || slot.AsDouble("slot_temp_c") >= 60.0)
                    {
                        slot["status"] = SlotStatuses.Quarantine;
                        slot["lock_engaged"] = true;
                    }
                }
            }
        }
    }

    public Dictionary<string, object?> BuildTelemetryPayload()
    {
        lock (SyncLock)
        {
            var list = new List<Dictionary<string, object?>>();
            for (var i = 1; i <= 6; i++)
            {
                var s = Slots[i];
                list.Add(new Dictionary<string, object?>
                {
                    ["slot_number"] = i,
                    ["slot_temp_c"] = Math.Round(s.AsDouble("slot_temp_c"), 2),
                    ["soc"] = Math.Round(s.AsDouble("soc"), 2),
                    ["soh"] = Math.Round(s.AsDouble("soh"), 2),
                    ["voltage_v"] = Math.Round(s.AsDouble("voltage_v"), 2),
                    ["current_a"] = Math.Round(s.AsDouble("current_a"), 2),
                    ["cell_delta_mv"] = Math.Round(s.AsDouble("cell_delta_mv"), 1),
                    ["bms_status"] = s.AsString("bms_status", BmsStatuses.Ok),
                    ["lock_engaged"] = s.AsBool("lock_engaged"),
                    ["door_closed"] = s.AsBool("door_closed"),
                    ["charger_on"] = s.AsBool("charger_on"),
                });
            }
            return new Dictionary<string, object?>
            {
                ["station_code"] = StationCode,
                ["api_key"] = ApiKey,
                ["cabinet_temp_c"] = Math.Round(CabinetTempC, 2),
                ["smoke_ppm"] = Math.Round(SmokePpm, 1),
                ["fan_on"] = FanOn,
                ["fire_suppression_on"] = FireSuppressionOn,
                ["buzzer_on"] = BuzzerOn,
                ["slots"] = list,
            };
        }
    }

    public Dictionary<string, object?>? SyncWithBackend(IStationGateway gateway)
    {
        bool connected;
        lock (SyncLock) connected = WifiConnected;
        if (!connected)
        {
            lock (SyncLock)
            {
                LastSyncOk = false;
                LastSyncError = "WiFi/4G Disconnected (Edge Autonomous Mode)";
            }
            return null;
        }

        Dictionary<string, object?>? res;
        try
        {
            res = gateway.SyncTelemetry(StationCode, ApiKey, BuildTelemetryPayload());
        }
        catch (Exception ex)
        {
            lock (SyncLock)
            {
                LastSyncOk = false;
                LastSyncError = ex.Message;
            }
            return null;
        }

        if (res is null) return null;

        List<Dictionary<string, object?>> commands;
        lock (SyncLock)
        {
            LastSyncOk = true;
            LastSyncError = "";
            ActiveSwap = res.TryGetValue("active_swap", out var sw) ? sw as Dictionary<string, object?> : null;
            if (res.TryGetValue("station", out var rsObj) && rsObj is Dictionary<string, object?> remoteStation)
                ReconcileFromRemote(remoteStation);
            commands = (res.TryGetValue("commands", out var cmdsObj) && cmdsObj is List<Dictionary<string, object?>> cl)
                ? cl
                : new();
        }

        foreach (var cmd in commands)
            ExecuteAndAck(gateway, cmd);

        return res;
    }

    private void ReconcileFromRemote(Dictionary<string, object?> remoteStation)
    {
        if (remoteStation["slots"] is not IEnumerable<Dictionary<string, object?>> remoteSlots)
            return;
        foreach (var rslot in remoteSlots)
        {
            var num = (int)rslot.AsLong("slot_number");
            if (!Slots.TryGetValue(num, out var local)) continue;

            var prevUid = local["battery_uid"] as string;
            var newUid = rslot["battery_uid"] as string;
            local["status"] = rslot.AsString("status");
            local["lock_engaged"] = rslot.AsBool("lock_engaged");
            local["door_closed"] = rslot.AsBool("door_closed");
            local["charger_on"] = rslot.AsBool("charger_on");
            local["battery_uid"] = newUid;

            if (!string.IsNullOrEmpty(newUid))
            {
                var isInjected = FaultMode != "normal" && FaultSlotNumber == num;
                if (!isInjected)
                {
                    local["soc"] = rslot.ContainsKey("soc") && rslot["soc"] is not null ? rslot.AsDouble("soc") : local.AsDouble("soc");
                    local["soh"] = rslot.ContainsKey("soh") && rslot["soh"] is not null ? rslot.AsDouble("soh") : local.AsDouble("soh");
                    var remoteBms = string.IsNullOrWhiteSpace(rslot.AsString("bms_status")) ? BmsStatuses.Ok : rslot.AsString("bms_status");
                    if (prevUid != newUid || remoteBms == BmsStatuses.Ok)
                        local["bms_status"] = remoteBms;
                }
            }
            else
            {
                local["soc"] = 0.0;
                local["current_a"] = 0.0;
                local["bms_status"] = BmsStatuses.Ok;
            }
        }
    }

    private void ExecuteAndAck(IStationGateway gateway, Dictionary<string, object?> cmd)
    {
        var cmdId = cmd.AsLong("id");
        var ctype = cmd.AsString("command_type");
        var slotNum = (int?)cmd.AsNullableLong("slot_number");
        var payload = (cmd.TryGetValue("payload", out var pObj) && pObj is IDictionary<string, object?> pDict)
            ? pDict
            : new Dictionary<string, object?>();

        lock (SyncLock)
        {
            if (ctype == CommandTypes.UnlockSlot && slotNum.HasValue && Slots.TryGetValue(slotNum.Value, out var uSlot))
            {
                uSlot["lock_engaged"] = false;
                uSlot["door_closed"] = false;
                AppendSerial($"[ACTUATOR] Solenoid UNLOCKED Slot #{slotNum}");
            }
            else if (ctype == CommandTypes.LockSlot && slotNum.HasValue && Slots.TryGetValue(slotNum.Value, out var lSlot))
            {
                lSlot["lock_engaged"] = true;
                lSlot["door_closed"] = true;
                if (payload.ContainsKey("charger_on"))
                    lSlot["charger_on"] = payload.AsBool("charger_on");
                AppendSerial($"[ACTUATOR] Solenoid LOCKED Slot #{slotNum}");
            }
            else if (ctype == CommandTypes.SetCharger)
            {
                var val = payload.ContainsKey("charger_on") && payload.AsBool("charger_on");
                if (payload.AsBool("all_slots"))
                {
                    foreach (var s in Slots.Values) s["charger_on"] = val;
                    AppendSerial($"[ACTUATOR] ALL chargers set -> {(val ? "ON" : "OFF")}");
                }
                else if (slotNum.HasValue && Slots.TryGetValue(slotNum.Value, out var cSlot))
                {
                    cSlot["charger_on"] = val;
                    AppendSerial($"[ACTUATOR] Slot #{slotNum} charger -> {(val ? "ON" : "OFF")}");
                }
            }
            else if (ctype == CommandTypes.SetFan)
            {
                FanOn = !payload.ContainsKey("fan_on") || payload.AsBool("fan_on");
                AppendSerial($"[ACTUATOR] Cooling Fan -> {(FanOn ? "ON" : "OFF")}");
            }
            else if (ctype == CommandTypes.SetBuzzer)
            {
                BuzzerOn = !payload.ContainsKey("buzzer_on") || payload.AsBool("buzzer_on");
                AppendSerial($"[ACTUATOR] Alarm Buzzer -> {(BuzzerOn ? "ON" : "OFF")}");
            }
            else if (ctype == CommandTypes.SetChargeCurrent)
            {
                MaxChargeCurrentA = payload.ContainsKey("current_a") ? payload.AsDouble("current_a", 14.0) : 14.0;
                AppendSerial($"[CHARGER] Max Charge Current adjusted -> {MaxChargeCurrentA.ToString("F1", CultureInfo.InvariantCulture)}A");
            }
            else if (ctype == CommandTypes.TriggerFireSuppression)
            {
                var active = !payload.ContainsKey("active") || payload.AsBool("active");
                FireSuppressionOn = active;
                BuzzerOn = active;
                AppendSerial($"[FIRE SAFETY] Aerosol suppression -> {(active ? "ACTIVE" : "OFF")}");
            }
            else if (ctype == CommandTypes.QuarantineSlot && slotNum.HasValue && Slots.TryGetValue(slotNum.Value, out var qSlot))
            {
                qSlot["status"] = SlotStatuses.Quarantine;
                qSlot["charger_on"] = false;
                qSlot["lock_engaged"] = true;
                AppendSerial($"[SAFETY] Slot #{slotNum} placed in QUARANTINE");
            }
            else if (ctype == CommandTypes.RepairSlot && slotNum.HasValue && Slots.TryGetValue(slotNum.Value, out var rSlot))
            {
                if (FaultSlotNumber == slotNum.Value)
                {
                    FaultMode = "normal";
                    FaultSlotNumber = null;
                }
                rSlot["slot_temp_c"] = 29.0;
                rSlot["cell_delta_mv"] = 14.0;
                rSlot["bms_status"] = BmsStatuses.Ok;
                rSlot["soh"] = Math.Max(rSlot.AsDouble("soh"), 92.0);
                rSlot["lock_engaged"] = true;
                if (!string.IsNullOrEmpty(rSlot["battery_uid"] as string))
                    rSlot["status"] = rSlot.AsDouble("soc") >= 90.0 ? SlotStatuses.Ready : SlotStatuses.Charging;
                else
                {
                    rSlot["status"] = SlotStatuses.Empty;
                    rSlot["charger_on"] = false;
                }
                AppendSerial($"[MAINTENANCE] Slot #{slotNum} repaired & BMS restored");
            }
            else if (ctype == CommandTypes.SetMaintenance)
            {
                MaintenanceMode = !payload.ContainsKey("active") || payload.AsBool("active");
                if (MaintenanceMode)
                    foreach (var s in Slots.Values) s["charger_on"] = false;
                AppendSerial($"[SYSTEM] Maintenance Mode -> {(MaintenanceMode ? "ON" : "OFF")}");
            }
            else if (ctype == CommandTypes.ResetAlarm)
            {
                FaultMode = "normal";
                FaultSlotNumber = null;
                EdgeFailSafeActive = false;
                MaintenanceMode = false;
                FireSuppressionOn = false;
                BuzzerOn = false;
                FanOn = false;
                CabinetTempC = 29.0;
                SmokePpm = 16.0;
                foreach (var s in Slots.Values)
                {
                    s["slot_temp_c"] = 29.0;
                    s["cell_delta_mv"] = 14.0;
                    s["bms_status"] = BmsStatuses.Ok;
                    s["soh"] = Math.Max(s.AsDouble("soh"), 92.0);
                    s["lock_engaged"] = true;
                    if (!string.IsNullOrEmpty(s["battery_uid"] as string))
                    {
                        var soc = s.AsDouble("soc");
                        s["status"] = soc >= 90.0 ? SlotStatuses.Ready : SlotStatuses.Charging;
                        s["charger_on"] = soc < 98.0;
                    }
                    else
                    {
                        s["status"] = SlotStatuses.Empty;
                        s["charger_on"] = false;
                    }
                }
                AppendSerial("[SYSTEM] Alarm RESET executed from Backend");
            }
        }

        try
        {
            gateway.AckCommand(cmdId, "ACKED", $"Executed {ctype}");
        }
        catch { /* resilient */ }
    }

    public Dictionary<string, object?> TapRfid(IStationGateway gateway, string rfidUid)
    {
        lock (SyncLock)
        {
            if (!WifiConnected)
                throw new InvalidOperationException("Mất kết nối WiFi/4G, không thể xác thực thẻ RFID lên Server");
        }
        AppendSerial($"[MFRC522] RFID Card Scanned: {rfidUid}");
        var swap = gateway.TapRfid(StationCode, ApiKey, rfidUid);
        lock (SyncLock)
        {
            ActiveSwap = swap;
            var rnum = (int?)swap.AsNullableLong("return_slot_number");
            if (rnum.HasValue && Slots.TryGetValue(rnum.Value, out var rs))
            {
                rs["lock_engaged"] = false;
                rs["door_closed"] = false;
                rs["status"] = SlotStatuses.Reserved;
            }
        }
        AppendSerial($"[SWAP] Session {swap.AsString("session_code")} started -> Opened Return Slot #{swap.AsLong("return_slot_number")}");
        return new Dictionary<string, object?> { ["swap"] = swap };
    }

    public Dictionary<string, object?> TriggerSwapAction(
        IStationGateway gateway, string action, IDictionary<string, object?>? measuredBms = null)
    {
        string? sessionCode;
        lock (SyncLock)
        {
            if (!WifiConnected)
                throw new InvalidOperationException("Mất kết nối WiFi/4G, không thể đồng bộ sự kiện đổi pin");
            sessionCode = ActiveSwap?.AsString("session_code");
        }

        var res = gateway.SendSwapEvent(StationCode, ApiKey, action, sessionCode, measuredBms);
        SyncWithBackend(gateway);
        var act = action.ToUpperInvariant();
        if (act == "BATTERY_INSERTED")
            AppendSerial("[SWAP] Old battery inserted & locked -> BMS OK -> Dispense slot unlocked");
        else if (act == "BATTERY_TAKEN")
            AppendSerial("[SWAP] New full battery taken -> Slot locked -> Payment settled!");
        return res;
    }

    public Dictionary<string, object?> ToDictionary()
    {
        lock (SyncLock)
        {
            var slots = new List<Dictionary<string, object?>>(6);
            for (var i = 1; i <= 6; i++)
                slots.Add(new Dictionary<string, object?>(Slots[i], StringComparer.Ordinal));

            return new Dictionary<string, object?>
            {
                ["station_code"] = StationCode,
                ["name"] = Name,
                ["cabinet_temp_c"] = Math.Round(CabinetTempC, 2),
                ["smoke_ppm"] = Math.Round(SmokePpm, 1),
                ["fan_on"] = FanOn,
                ["fire_suppression_on"] = FireSuppressionOn,
                ["buzzer_on"] = BuzzerOn,
                ["max_charge_current_a"] = MaxChargeCurrentA,
                ["maintenance_mode"] = MaintenanceMode,
                ["wifi_connected"] = WifiConnected,
                ["edge_failsafe_active"] = EdgeFailSafeActive,
                ["fault_mode"] = FaultMode,
                ["fault_slot_number"] = FaultSlotNumber,
                ["last_sync_ok"] = LastSyncOk,
                ["last_sync_error"] = LastSyncError,
                ["active_swap"] = ActiveSwap,
                ["slots"] = slots,
                ["serial_logs"] = _serialLogs.ToList(),
            };
        }
    }
}
