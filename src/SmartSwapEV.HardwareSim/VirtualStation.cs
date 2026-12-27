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
    public string StationStatus { get; set; } = StationStatuses.Online;
    public double EdgeMaxTempWarnC { get; set; } = 48.0;
    public double EdgeMaxTempCritC { get; set; } = 60.0;
    public double EdgeMaxSmokeWarnPpm { get; set; } = 200.0;
    public double EdgeMaxSmokeCritPpm { get; set; } = 380.0;
    public double MinSocReady { get; set; } = 80.0;
    public bool BmsFaultSwitch { get; set; }
    public bool ManualSensorOverride { get; set; }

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

    public void ClearSerialLogs()
    {
        lock (SyncLock)
        {
            _serialLogs.Clear();
            _serialLogs.Enqueue($"[{DateTime.Now.ToString("HH:mm:ss", CultureInfo.InvariantCulture)}] [SYS] Serial monitor cleared");
        }
    }

    public void HydrateFromStation(IDictionary<string, object?> dbStation)
    {
        lock (SyncLock)
        {
            StationStatus = dbStation.AsString("status", StationStatuses.Online);
            CabinetTempC = dbStation.ContainsKey("cabinet_temp_c") ? dbStation.AsDouble("cabinet_temp_c", 28.8) : CabinetTempC;
            SmokePpm = dbStation.ContainsKey("smoke_ppm") ? dbStation.AsDouble("smoke_ppm", 16.0) : SmokePpm;
            FanOn = dbStation.AsBool("fan_on");
            FireSuppressionOn = dbStation.AsBool("fire_suppression_on");
            BuzzerOn = dbStation.AsBool("buzzer_on");
            MaxChargeCurrentA = dbStation.ContainsKey("max_charge_current_a") ? dbStation.AsDouble("max_charge_current_a", 14.0) : 14.0;
            MaintenanceMode = StationStatus == StationStatuses.Maintenance;
            EdgeFailSafeActive = StationStatus == StationStatuses.Emergency || FireSuppressionOn;

            if (dbStation.TryGetValue("safety_rule", out var srObj) && srObj is IDictionary<string, object?> sr)
                ApplyRuleThresholdsLocked(sr);

            if (dbStation.TryGetValue("slots", out var slotsObj) && slotsObj is IEnumerable<Dictionary<string, object?>> dbSlots)
            {
                foreach (var rs in dbSlots)
                {
                    var num = (int)rs.AsLong("slot_number");
                    if (!Slots.TryGetValue(num, out var local)) continue;
                    var buid = rs.TryGetValue("battery_uid", out var bu) ? bu as string : null;
                    local["status"] = rs.AsString("status", SlotStatuses.Empty);
                    local["battery_uid"] = string.IsNullOrEmpty(buid) ? null : buid;
                    local["lock_engaged"] = rs.AsBool("lock_engaged");
                    local["door_closed"] = rs.AsBool("door_closed");
                    local["charger_on"] = rs.AsBool("charger_on");
                    local["slot_temp_c"] = rs.ContainsKey("slot_temp_c") && rs["slot_temp_c"] is not null ? rs.AsDouble("slot_temp_c", CabinetTempC) : CabinetTempC;
                    if (!string.IsNullOrEmpty(buid))
                    {
                        var soc = rs.ContainsKey("soc") && rs["soc"] is not null ? rs.AsDouble("soc", 90.0) : 90.0;
                        local["soc"] = soc;
                        local["soh"] = rs.ContainsKey("soh") && rs["soh"] is not null ? rs.AsDouble("soh", 96.0) : 96.0;
                        local["voltage_v"] = rs.ContainsKey("voltage_v") && rs["voltage_v"] is not null ? rs.AsDouble("voltage_v", Math.Round(60.0 + (soc / 100.0) * 7.2, 2)) : Math.Round(60.0 + (soc / 100.0) * 7.2, 2);
                        local["current_a"] = rs.ContainsKey("current_a") && rs["current_a"] is not null ? rs.AsDouble("current_a", 0.0) : 0.0;
                        local["cell_delta_mv"] = rs.ContainsKey("cell_delta_mv") && rs["cell_delta_mv"] is not null ? rs.AsDouble("cell_delta_mv", 14.0) : 14.0;
                        local["bms_status"] = string.IsNullOrWhiteSpace(rs.AsString("bms_status")) ? BmsStatuses.Ok : rs.AsString("bms_status");
                    }
                    else
                    {
                        local["soc"] = 0.0;
                        local["voltage_v"] = 0.0;
                        local["current_a"] = 0.0;
                        local["cell_delta_mv"] = 0.0;
                        local["bms_status"] = BmsStatuses.Ok;
                    }
                }
            }

            AppendSerial($"[HYDRATE] Loaded DB state ({StationStatus}, {Slots.Values.Count(s => s["battery_uid"] is string)} batteries)");
        }
    }

    public void MirrorExternalTelemetry(IDictionary<string, object?> payload, IDictionary<string, object?> ingestResult)
    {
        lock (SyncLock)
        {
            LastSyncOk = true;
            LastSyncError = "";
            WifiConnected = true;
            ActiveSwap = ingestResult.TryGetValue("active_swap", out var sw) ? sw as Dictionary<string, object?> : null;
            if (ingestResult.TryGetValue("station", out var rsObj) && rsObj is Dictionary<string, object?> remoteStation)
            {
                CabinetTempC = remoteStation.ContainsKey("cabinet_temp_c") ? remoteStation.AsDouble("cabinet_temp_c", CabinetTempC) : CabinetTempC;
                SmokePpm = remoteStation.ContainsKey("smoke_ppm") ? remoteStation.AsDouble("smoke_ppm", SmokePpm) : SmokePpm;
                FanOn = remoteStation.AsBool("fan_on");
                FireSuppressionOn = remoteStation.AsBool("fire_suppression_on");
                BuzzerOn = remoteStation.AsBool("buzzer_on");
                ReconcileFromRemote(remoteStation);
            }
            else if (payload.ContainsKey("cabinet_temp_c"))
            {
                CabinetTempC = payload.AsDouble("cabinet_temp_c", CabinetTempC);
                SmokePpm = payload.AsDouble("smoke_ppm", SmokePpm);
            }
        }
        AppendSerial($"[WOKWI/ESP32] Telemetry synced T={CabinetTempC.ToString("F1", CultureInfo.InvariantCulture)}C Smoke={SmokePpm.ToString("F0", CultureInfo.InvariantCulture)}ppm");
    }

    private void ApplyRuleThresholdsLocked(IDictionary<string, object?> sr)
    {
        if (sr.ContainsKey("max_temp_warn")) EdgeMaxTempWarnC = sr.AsDouble("max_temp_warn", EdgeMaxTempWarnC);
        if (sr.ContainsKey("max_temp_crit")) EdgeMaxTempCritC = sr.AsDouble("max_temp_crit", EdgeMaxTempCritC);
        if (sr.ContainsKey("max_smoke_warn")) EdgeMaxSmokeWarnPpm = sr.AsDouble("max_smoke_warn", EdgeMaxSmokeWarnPpm);
        if (sr.ContainsKey("max_smoke_crit")) EdgeMaxSmokeCritPpm = sr.AsDouble("max_smoke_crit", EdgeMaxSmokeCritPpm);
        if (sr.ContainsKey("min_soc_ready")) MinSocReady = sr.AsDouble("min_soc_ready", MinSocReady);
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
            else if (!ManualSensorOverride)
            {
                var targetCab = FanOn ? 26.8 : 29.0;
                var coolRate = FanOn ? 0.35 : 0.25;
                CabinetTempC += (targetCab - CabinetTempC) * coolRate;
                SmokePpm = Math.Max(14.0, SmokePpm - (FanOn ? 35.0 : 25.0));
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
                        if (!ManualSensorOverride)
                        {
                            var chargeTarget = 29.0 + (MaxChargeCurrentA / 25.0) * 14.5 - (FanOn ? 3.5 : 0.0);
                            slot["slot_temp_c"] = Math.Min(Math.Max(chargeTarget, 31.0), slot.AsDouble("slot_temp_c") + 0.15);
                        }
                        if (soc >= MinSocReady && slot.AsString("status") == SlotStatuses.Charging)
                            slot["status"] = SlotStatuses.Ready;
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
                        if (!ManualSensorOverride && !(FaultMode == "thermal_runaway" && FaultSlotNumber == (int)slot.AsLong("slot_number")))
                        {
                            var coolTarget = CabinetTempC + 0.5;
                            var st = slot.AsDouble("slot_temp_c");
                            slot["slot_temp_c"] = st + (coolTarget - st) * (FanOn ? 0.3 : 0.2);
                        }
                    }
                }
                else
                {
                    slot["current_a"] = 0.0;
                    if (!ManualSensorOverride && !(FaultMode == "thermal_runaway" && FaultSlotNumber == (int)slot.AsLong("slot_number")))
                    {
                        var st = slot.AsDouble("slot_temp_c");
                        slot["slot_temp_c"] = st + (CabinetTempC - st) * 0.25;
                    }
                }
                var curTemp = slot.AsDouble("slot_temp_c");
                if (curTemp > maxSlotTemp) maxSlotTemp = curTemp;
            }

            if (maxSlotTemp >= EdgeMaxTempCritC || CabinetTempC >= EdgeMaxTempCritC || SmokePpm >= EdgeMaxSmokeCritPpm)
            {
                if (!EdgeFailSafeActive)
                {
                    AppendSerial(
                        $"[EDGE FAIL-SAFE] CRITICAL T={maxSlotTemp.ToString("F1", CultureInfo.InvariantCulture)}C Smoke={SmokePpm.ToString("F0", CultureInfo.InvariantCulture)}ppm -> Cutting ALL chargers, Fan ON, Fire Suppression ON!");
                }
                EdgeFailSafeActive = true;
                StationStatus = StationStatuses.Emergency;
                FanOn = true;
                FireSuppressionOn = true;
                BuzzerOn = true;
                foreach (var slot in Slots.Values)
                {
                    slot["charger_on"] = false;
                    slot["current_a"] = 0.0;
                    if (FaultSlotNumber == (int)slot.AsLong("slot_number") || slot.AsDouble("slot_temp_c") >= EdgeMaxTempCritC)
                    {
                        slot["status"] = SlotStatuses.Quarantine;
                        slot["lock_engaged"] = true;
                        slot["door_closed"] = true;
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
        StationStatus = remoteStation.AsString("status", StationStatus);
        MaintenanceMode = StationStatus == StationStatuses.Maintenance;
        if (StationStatus == StationStatuses.Emergency || remoteStation.AsBool("fire_suppression_on"))
            EdgeFailSafeActive = true;
        if (remoteStation.ContainsKey("max_charge_current_a") && remoteStation["max_charge_current_a"] is not null)
            MaxChargeCurrentA = remoteStation.AsDouble("max_charge_current_a", MaxChargeCurrentA);
        if (remoteStation.TryGetValue("safety_rule", out var ruleObj) && ruleObj is IDictionary<string, object?> rule)
            ApplyRuleThresholdsLocked(rule);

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
                var isInjected = (FaultMode != "normal" && FaultSlotNumber == num) || ManualSensorOverride;
                if (!isInjected)
                {
                    var soc = rslot.ContainsKey("soc") && rslot["soc"] is not null ? rslot.AsDouble("soc") : local.AsDouble("soc");
                    local["soc"] = soc;
                    local["soh"] = rslot.ContainsKey("soh") && rslot["soh"] is not null ? rslot.AsDouble("soh") : local.AsDouble("soh");
                    var remoteBms = string.IsNullOrWhiteSpace(rslot.AsString("bms_status")) ? BmsStatuses.Ok : rslot.AsString("bms_status");
                    if (prevUid != newUid || remoteBms == BmsStatuses.Ok)
                        local["bms_status"] = remoteBms;
                    if (prevUid != newUid)
                    {
                        var rVolt = rslot.ContainsKey("voltage_v") && rslot["voltage_v"] is not null ? rslot.AsDouble("voltage_v") : 0.0;
                        local["voltage_v"] = rVolt > 0 ? rVolt : Math.Round(60.0 + (soc / 100.0) * 7.2, 2);
                        local["cell_delta_mv"] = rslot.ContainsKey("cell_delta_mv") && rslot["cell_delta_mv"] is not null ? rslot.AsDouble("cell_delta_mv") : 14.0;
                        local["slot_temp_c"] = rslot.ContainsKey("slot_temp_c") && rslot["slot_temp_c"] is not null ? rslot.AsDouble("slot_temp_c") : CabinetTempC;
                    }
                }
            }
            else
            {
                local["soc"] = 0.0;
                local["voltage_v"] = 0.0;
                local["current_a"] = 0.0;
                local["cell_delta_mv"] = 0.0;
                local["slot_temp_c"] = CabinetTempC;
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
                if (active)
                {
                    FanOn = true;
                    EdgeFailSafeActive = true;
                    StationStatus = StationStatuses.Emergency;
                    foreach (var s in Slots.Values)
                    {
                        s["charger_on"] = false;
                        s["current_a"] = 0.0;
                    }
                }
                else
                {
                    FanOn = false;
                    EdgeFailSafeActive = false;
                    StationStatus = MaintenanceMode ? StationStatuses.Maintenance : StationStatuses.Online;
                }
                AppendSerial($"[FIRE SAFETY] Aerosol suppression -> {(active ? "ACTIVE (ALL CHARGERS CUT)" : "OFF")}");
            }
            else if (ctype == CommandTypes.QuarantineSlot && slotNum.HasValue && Slots.TryGetValue(slotNum.Value, out var qSlot))
            {
                qSlot["status"] = SlotStatuses.Quarantine;
                qSlot["charger_on"] = false;
                qSlot["current_a"] = 0.0;
                qSlot["lock_engaged"] = true;
                qSlot["door_closed"] = true;
                AppendSerial($"[SAFETY] Slot #{slotNum} placed in QUARANTINE");
            }
            else if (ctype == CommandTypes.RepairSlot && slotNum.HasValue && Slots.TryGetValue(slotNum.Value, out var rSlot))
            {
                if (FaultSlotNumber == slotNum.Value)
                {
                    FaultMode = "normal";
                    FaultSlotNumber = null;
                    ManualSensorOverride = false;
                }
                rSlot["slot_temp_c"] = 29.0;
                rSlot["cell_delta_mv"] = 14.0;
                rSlot["bms_status"] = BmsStatuses.Ok;
                rSlot["soh"] = Math.Max(rSlot.AsDouble("soh"), 92.0);
                rSlot["current_a"] = 0.0;
                rSlot["lock_engaged"] = true;
                rSlot["door_closed"] = true;
                if (!string.IsNullOrEmpty(rSlot["battery_uid"] as string))
                {
                    var soc = rSlot.AsDouble("soc");
                    rSlot["status"] = soc >= MinSocReady ? SlotStatuses.Ready : SlotStatuses.Charging;
                    rSlot["charger_on"] = soc < 98.0;
                }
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
                StationStatus = MaintenanceMode ? StationStatuses.Maintenance : (FireSuppressionOn ? StationStatuses.Emergency : StationStatuses.Online);
                if (MaintenanceMode)
                    foreach (var s in Slots.Values) { s["charger_on"] = false; s["current_a"] = 0.0; }
                AppendSerial($"[SYSTEM] Maintenance Mode -> {(MaintenanceMode ? "ON" : "OFF")}");
            }
            else if (ctype == CommandTypes.ResetAlarm)
            {
                FaultMode = "normal";
                FaultSlotNumber = null;
                ManualSensorOverride = false;
                BmsFaultSwitch = false;
                EdgeFailSafeActive = false;
                MaintenanceMode = false;
                FireSuppressionOn = false;
                BuzzerOn = false;
                FanOn = false;
                StationStatus = StationStatuses.Online;
                MaxChargeCurrentA = 14.0;
                CabinetTempC = 29.0;
                SmokePpm = 16.0;
                var retSlotNum = ActiveSwap?.AsNullableLong("return_slot_number");
                var dispSlotNum = ActiveSwap?.AsNullableLong("dispense_slot_number");
                foreach (var s in Slots.Values)
                {
                    var sn = s.AsLong("slot_number");
                    var isActiveSwapSlot = ActiveSwap is not null && (sn == retSlotNum || sn == dispSlotNum);
                    s["slot_temp_c"] = 29.0;
                    s["cell_delta_mv"] = 14.0;
                    s["bms_status"] = BmsStatuses.Ok;
                    s["soh"] = Math.Max(s.AsDouble("soh"), 92.0);
                    s["current_a"] = 0.0;
                    if (isActiveSwapSlot) continue;

                    s["lock_engaged"] = true;
                    s["door_closed"] = true;
                    if (!string.IsNullOrEmpty(s["battery_uid"] as string))
                    {
                        var soc = s.AsDouble("soc");
                        s["status"] = soc >= MinSocReady ? SlotStatuses.Ready : SlotStatuses.Charging;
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
        {
            if (res.AsString("state") == SwapStates.Rejected)
                AppendSerial($"[SWAP] BMS REJECTED ({res.AsString("rejection_reason")}) -> Ejecting battery & refunding deposit!");
            else
                AppendSerial("[SWAP] Old battery inserted & locked -> BMS OK -> Dispense slot unlocked");
        }
        else if (act == "BATTERY_TAKEN")
        {
            AppendSerial("[SWAP] New full battery taken -> Slot locked -> Payment settled!");
        }
        return res;
    }

    public Dictionary<string, object?> ApplySensorOverride(
        double? cabinetTempC = null,
        double? smokePpm = null,
        int? slotNumber = null,
        double? slotTempC = null,
        double? cellDeltaMv = null,
        double? soh = null)
    {
        lock (SyncLock)
        {
            ManualSensorOverride = true;
            if (cabinetTempC.HasValue) CabinetTempC = Math.Clamp(cabinetTempC.Value, 15.0, 95.0);
            if (smokePpm.HasValue) SmokePpm = Math.Clamp(smokePpm.Value, 5.0, 800.0);

            if (slotNumber.HasValue && Slots.TryGetValue(Math.Clamp(slotNumber.Value, 1, 6), out var slot))
            {
                if (slotTempC.HasValue) slot["slot_temp_c"] = Math.Clamp(slotTempC.Value, 15.0, 95.0);
                if (cellDeltaMv.HasValue) slot["cell_delta_mv"] = Math.Clamp(cellDeltaMv.Value, 0.0, 500.0);
                if (soh.HasValue) slot["soh"] = Math.Clamp(soh.Value, 10.0, 100.0);
                AppendSerial(
                    $"[SENSOR] Cab={CabinetTempC.ToString("F1", CultureInfo.InvariantCulture)}C Smoke={SmokePpm.ToString("F0", CultureInfo.InvariantCulture)}ppm Slot#{slotNumber}={slot.AsDouble("slot_temp_c").ToString("F1", CultureInfo.InvariantCulture)}C");
            }
            else
            {
                AppendSerial(
                    $"[SENSOR] Cab={CabinetTempC.ToString("F1", CultureInfo.InvariantCulture)}C Smoke={SmokePpm.ToString("F0", CultureInfo.InvariantCulture)}ppm");
            }
        }
        return ToDictionary();
    }

    public Dictionary<string, object?>? ToggleHardwareSwitch(
        IStationGateway gateway,
        string switchType,
        int? slotNumber = null,
        bool? explicitValue = null,
        IDictionary<string, object?>? overrideBms = null)
    {
        var kind = (switchType ?? "").Trim().ToLowerInvariant();
        string? autoSwapAction = null;
        IDictionary<string, object?>? autoBms = null;

        lock (SyncLock)
        {
            switch (kind)
            {
                case "wifi":
                    WifiConnected = explicitValue ?? !WifiConnected;
                    AppendSerial(WifiConnected
                        ? "[SWITCH] GPIO39 WiFi ON -> Re-syncing Tier 2 Server"
                        : "[SWITCH] GPIO39 WiFi OFF -> Edge Autonomous Mode");
                    break;

                case "bms_fault":
                    BmsFaultSwitch = explicitValue ?? !BmsFaultSwitch;
                    AppendSerial($"[SWITCH] GPIO15 BMS Fault Override -> {(BmsFaultSwitch ? "ON (dV=185mV)" : "OFF (Normal)")}");
                    break;

                case "fan":
                    FanOn = explicitValue ?? !FanOn;
                    AppendSerial($"[SWITCH] GPIO25 Cooling Fan -> {(FanOn ? "ON" : "OFF")}");
                    break;

                case "buzzer":
                    BuzzerOn = explicitValue ?? !BuzzerOn;
                    AppendSerial($"[SWITCH] GPIO27 Alarm Buzzer -> {(BuzzerOn ? "ON" : "OFF")}");
                    break;

                case "slot_lock":
                {
                    var snum = Math.Clamp(slotNumber ?? 1, 1, 6);
                    var sl = Slots[snum];
                    var nextLock = explicitValue ?? !sl.AsBool("lock_engaged");
                    if (!nextLock && EdgeFailSafeActive && sl.AsDouble("slot_temp_c") >= EdgeMaxTempWarnC)
                        throw new InvalidOperationException($"Khóa liên động nhiệt: Ngăn #{snum} đang nóng ({sl.AsDouble("slot_temp_c"):F1}°C), chờ nguội < {EdgeMaxTempWarnC:F0}°C mới mở khóa!");
                    sl["lock_engaged"] = nextLock;
                    AppendSerial($"[SWITCH] Solenoid Slot #{snum} -> {(nextLock ? "LOCKED" : "UNLOCKED")}");
                    break;
                }

                case "slot_charger":
                {
                    var snum = Math.Clamp(slotNumber ?? 1, 1, 6);
                    var sl = Slots[snum];
                    var nextChg = explicitValue ?? !sl.AsBool("charger_on");
                    var stVal = sl.AsString("status");
                    if (nextChg && (EdgeFailSafeActive || MaintenanceMode || string.IsNullOrEmpty(sl["battery_uid"] as string) || stVal is SlotStatuses.Quarantine or SlotStatuses.Fault))
                        throw new InvalidOperationException("Khóa liên động an toàn: không thể bật sạc khi ngăn trống, lỗi BMS hoặc tủ đang sự cố");
                    sl["charger_on"] = nextChg;
                    if (!nextChg) sl["current_a"] = 0.0;
                    AppendSerial($"[SWITCH] Charger Slot #{snum} -> {(nextChg ? "ON" : "OFF")}");
                    break;
                }

                case "slot_door":
                {
                    var snum = Math.Clamp(slotNumber ?? 1, 1, 6);
                    var sl = Slots[snum];
                    var wasClosed = sl.AsBool("door_closed");
                    var nextClosed = explicitValue ?? !wasClosed;
                    sl["door_closed"] = nextClosed;
                    if (!nextClosed)
                    {
                        var expectedOpen = ActiveSwap is not null
                            && (ActiveSwap.AsNullableLong("return_slot_number") == snum
                                || ActiveSwap.AsNullableLong("dispense_slot_number") == snum);
                        if (!expectedOpen && sl.AsBool("lock_engaged"))
                            AppendSerial($"[SECURITY] CANH BAO: Ngan #{snum} mo cua bat thuong ngoai phien!");
                        else
                            AppendSerial($"[DOOR SW] Slot #{snum} OPENED");
                    }
                    else
                    {
                        if (ActiveSwap is not null
                            && ActiveSwap.AsString("state") == SwapStates.AwaitingReturn
                            && ActiveSwap.AsNullableLong("return_slot_number") == snum
                            && WifiConnected)
                        {
                            autoSwapAction = "BATTERY_INSERTED";
                            autoBms = overrideBms ?? (BmsFaultSwitch
                                ? new Dictionary<string, object?> { ["soc"] = 18.0, ["soh"] = 72.0, ["temp_c"] = 39.0, ["cell_delta_mv"] = 185.0 }
                                : null);
                        }
                        else if (ActiveSwap is not null
                            && ActiveSwap.AsString("state") == SwapStates.Dispensing
                            && ActiveSwap.AsNullableLong("dispense_slot_number") == snum
                            && WifiConnected)
                        {
                            autoSwapAction = "BATTERY_TAKEN";
                        }
                        else
                        {
                            sl["lock_engaged"] = true;
                            AppendSerial($"[DOOR SW] Slot #{snum} CLOSED");
                        }
                    }
                    break;
                }

                default:
                    throw new ArgumentException($"Unknown hardware switch: {switchType}");
            }
        }

        if (autoSwapAction is not null)
            return TriggerSwapAction(gateway, autoSwapAction, autoBms);

        return null;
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
                ["station_status"] = StationStatus,
                ["cabinet_temp_c"] = Math.Round(CabinetTempC, 2),
                ["smoke_ppm"] = Math.Round(SmokePpm, 1),
                ["fan_on"] = FanOn,
                ["fire_suppression_on"] = FireSuppressionOn,
                ["buzzer_on"] = BuzzerOn,
                ["max_charge_current_a"] = MaxChargeCurrentA,
                ["maintenance_mode"] = MaintenanceMode,
                ["wifi_connected"] = WifiConnected,
                ["edge_failsafe_active"] = EdgeFailSafeActive,
                ["bms_fault_switch"] = BmsFaultSwitch,
                ["manual_sensor_override"] = ManualSensorOverride,
                ["edge_max_temp_warn"] = EdgeMaxTempWarnC,
                ["edge_max_temp_crit"] = EdgeMaxTempCritC,
                ["edge_max_smoke_warn"] = EdgeMaxSmokeWarnPpm,
                ["edge_max_smoke_crit"] = EdgeMaxSmokeCritPpm,
                ["fault_mode"] = FaultMode,
                ["fault_slot_number"] = FaultSlotNumber,
                ["last_sync_ok"] = LastSyncOk,
                ["last_sync_error"] = LastSyncError,
                ["active_swap"] = ActiveSwap,
                ["gpio_pins"] = new Dictionary<string, object?>
                {
                    ["gpio_4_dht22"] = Math.Round(CabinetTempC, 1),
                    ["gpio_15_sw_bms"] = BmsFaultSwitch,
                    ["gpio_16_btn_reset"] = false,
                    ["gpio_17_btn_rfid2"] = false,
                    ["gpio_19_btn_rfid1"] = false,
                    ["gpio_25_fan"] = FanOn,
                    ["gpio_26_fire"] = FireSuppressionOn,
                    ["gpio_27_buzzer"] = BuzzerOn,
                    ["gpio_34_mq2"] = Math.Round(SmokePpm, 0),
                    ["gpio_39_sw_wifi"] = WifiConnected,
                    ["lcd_0x27_i2c"] = "GPIO21/22",
                    ["shift_reg_74hc595"] = "DS=23 SHCP=18 STCP=5",
                },
                ["slots"] = slots,
                ["serial_logs"] = _serialLogs.ToList(),
            };
        }
    }
}
