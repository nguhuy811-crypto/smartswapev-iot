using System.Globalization;
using SmartSwapEV.Core.Domain;
using SmartSwapEV.Core.Repositories;

namespace SmartSwapEV.Core.Services;

/// <summary>
/// BMS health verification and anti-fire / thermal-runaway safety rule engine.
/// </summary>
public sealed class BmsSafetyEngine
{
    private readonly StationSlotRepository _stationRepo;
    private readonly BatteryTelemetryRepository _batteryRepo;
    private readonly AlertCommandRepository _alertCmdRepo;
    private readonly SseBroker _sseBroker;

    public BmsSafetyEngine(
        StationSlotRepository stationRepo,
        BatteryTelemetryRepository batteryRepo,
        AlertCommandRepository alertCmdRepo,
        SseBroker sseBroker)
    {
        _stationRepo = stationRepo;
        _batteryRepo = batteryRepo;
        _alertCmdRepo = alertCmdRepo;
        _sseBroker = sseBroker;
    }

    private Dictionary<string, object?>? RaiseDedupAlert(
        long stationId,
        string alertType,
        string severity,
        string message,
        long? slotId = null,
        long? batteryId = null,
        double? metricValue = null,
        double? thresholdValue = null)
    {
        var existing = _alertCmdRepo.FindOpenAlert(stationId, alertType, slotId);
        if (existing is not null)
            return null;
        var alert = _alertCmdRepo.CreateAlert(stationId, alertType, severity, message, slotId, batteryId, metricValue, thresholdValue);
        _sseBroker.Publish("alert", alert);
        return alert;
    }

    private Dictionary<string, object?>? IssueDedupCommand(
        long stationId,
        string commandType,
        int? slotNumber,
        IDictionary<string, object?> payload)
    {
        if (_alertCmdRepo.HasPendingCommand(stationId, commandType, slotNumber))
            return null;
        return _alertCmdRepo.CreateCommand(stationId, commandType, slotNumber, payload, "BMS_SAFETY_ENGINE");
    }

    public Dictionary<string, object?> EvaluateStationTelemetry(
        IDictionary<string, object?> station,
        IDictionary<string, object?> rule,
        double cabinetTempC,
        double smokePpm,
        IReadOnlyList<IDictionary<string, object?>> slotReports)
    {
        var stationId = station.AsLong("id");
        var stationCode = station.AsString("station_code");
        var newAlerts = new List<Dictionary<string, object?>>();
        var issuedCommands = new List<Dictionary<string, object?>>();

        Dictionary<string, object?>? hottestSlot = null;
        var hottestTemp = cabinetTempC;

        var maxTempWarn = rule.AsDouble("max_temp_warn", 48.0);
        var maxTempCrit = rule.AsDouble("max_temp_crit", 60.0);
        var maxSmokeWarn = rule.AsDouble("max_smoke_warn", 200.0);
        var maxSmokeCrit = rule.AsDouble("max_smoke_crit", 380.0);
        var minSohHealthy = rule.AsDouble("min_soh_healthy", 75.0);
        var maxCellDelta = rule.AsDouble("max_cell_delta_mv", 120.0);

        foreach (var sr in slotReports)
        {
            var slotNum = (int)sr.AsLong("slot_number");
            var slot = _stationRepo.GetSlot(stationId, slotNum);
            if (slot is null) continue;

            var slotTemp = sr.AsDouble("slot_temp_c", cabinetTempC);
            if (slotTemp > hottestTemp)
            {
                hottestTemp = slotTemp;
                hottestSlot = slot;
            }

            var batId = slot.AsNullableLong("battery_id");
            if (!batId.HasValue) continue;

            var soh = sr.AsDouble("soh", 95.0);
            var cellDeltaMv = sr.AsDouble("cell_delta_mv", 15.0);
            var bmsReported = sr.AsString("bms_status", BmsStatuses.Ok);
            var prevSlotStatus = slot.AsString("status");
            var chargerWasOn = slot.AsBool("charger_on") || (sr.ContainsKey("charger_on") && sr.AsBool("charger_on"));

            if (slotTemp >= maxTempCrit)
            {
                _batteryRepo.UpdateBattery(batId.Value, new Dictionary<string, object?> { ["bms_status"] = BmsStatuses.Overtemp });
                _stationRepo.UpdateSlot(slot.AsLong("id"), new Dictionary<string, object?>
                {
                    ["status"] = SlotStatuses.Quarantine,
                    ["charger_on"] = false,
                    ["lock_engaged"] = true,
                });
                var alert = RaiseDedupAlert(
                    stationId,
                    "SLOT_THERMAL_RUNAWAY",
                    AlertSeverities.Critical,
                    $"NGUY CƠ CHÁY NỔ tại {stationCode} Ngăn #{slotNum}: Nhiệt độ đạt {slotTemp.ToString("F1", CultureInfo.InvariantCulture)}°C (ngưỡng {maxTempCrit.ToString("F1", CultureInfo.InvariantCulture)}°C). Đã cách ly ngăn & kích hoạt chữa cháy.",
                    slot.AsLong("id"),
                    batId.Value,
                    slotTemp,
                    maxTempCrit);
                if (alert is not null) newAlerts.Add(alert);
                if (prevSlotStatus != SlotStatuses.Quarantine)
                {
                    var qCmd = IssueDedupCommand(
                        stationId, CommandTypes.QuarantineSlot, slotNum,
                        new Dictionary<string, object?> { ["reason"] = "OVERTEMP_CRITICAL" });
                    if (qCmd is not null) issuedCommands.Add(qCmd);
                }
                continue;
            }

            (string StatusVal, string Message, double MetricVal, double ThresholdVal)? bmsIssue = null;
            if (cellDeltaMv > maxCellDelta || bmsReported == BmsStatuses.CellImbalance)
            {
                bmsIssue = (
                    BmsStatuses.CellImbalance,
                    $"Lệch áp cell nghiêm trọng tại {stationCode} Ngăn #{slotNum}: ΔV = {cellDeltaMv.ToString("F0", CultureInfo.InvariantCulture)}mV (ngưỡng {maxCellDelta.ToString("F0", CultureInfo.InvariantCulture)}mV).",
                    cellDeltaMv,
                    maxCellDelta);
            }
            else if (soh < minSohHealthy || bmsReported == BmsStatuses.Degraded)
            {
                bmsIssue = (
                    BmsStatuses.Degraded,
                    $"Sức khỏe pin suy giảm (SoH thấp) tại {stationCode} Ngăn #{slotNum}: SoH = {soh.ToString("F1", CultureInfo.InvariantCulture)}% (yêu cầu ≥ {minSohHealthy.ToString("F1", CultureInfo.InvariantCulture)}%).",
                    soh,
                    minSohHealthy);
            }
            else if (slotTemp >= maxTempWarn)
            {
                bmsIssue = (
                    BmsStatuses.Overtemp,
                    $"Cảnh báo quá nhiệt pin tại {stationCode} Ngăn #{slotNum}: Nhiệt độ {slotTemp.ToString("F1", CultureInfo.InvariantCulture)}°C (ngưỡng cảnh báo {maxTempWarn.ToString("F1", CultureInfo.InvariantCulture)}°C).",
                    slotTemp,
                    maxTempWarn);
            }

            if (bmsIssue.HasValue)
            {
                var (statusVal, msg, mVal, tVal) = bmsIssue.Value;
                _batteryRepo.UpdateBattery(batId.Value, new Dictionary<string, object?> { ["bms_status"] = statusVal });
                if (prevSlotStatus is not (SlotStatuses.Quarantine or SlotStatuses.Reserved))
                {
                    _stationRepo.UpdateSlot(slot.AsLong("id"), new Dictionary<string, object?>
                    {
                        ["status"] = SlotStatuses.Fault,
                        ["charger_on"] = false,
                    });
                }
                var alert = RaiseDedupAlert(
                    stationId, $"BMS_{statusVal}", AlertSeverities.Warning, msg,
                    slot.AsLong("id"), batId.Value, mVal, tVal);
                if (alert is not null) newAlerts.Add(alert);
                if (chargerWasOn)
                {
                    var cCmd = IssueDedupCommand(
                        stationId, CommandTypes.SetCharger, slotNum,
                        new Dictionary<string, object?> { ["charger_on"] = false });
                    if (cCmd is not null) issuedCommands.Add(cCmd);
                }
            }
        }

        var isCritTemp = hottestTemp >= maxTempCrit;
        var isCritSmoke = smokePpm >= maxSmokeCrit;
        if (isCritTemp || isCritSmoke)
        {
            var wasFanOn = station.AsBool("fan_on");
            var wasFireOn = station.AsBool("fire_suppression_on");

            _stationRepo.UpdateStationState(
                stationId,
                status: StationStatuses.Emergency,
                fanOn: true,
                fireSuppressionOn: true,
                buzzerOn: true);

            if (isCritSmoke)
            {
                var alert = RaiseDedupAlert(
                    stationId,
                    "CABINET_SMOKE_CRITICAL",
                    AlertSeverities.Critical,
                    $"KHÓI NGUY HIỂM tại {stationCode}: Nồng độ khói {smokePpm.ToString("F0", CultureInfo.InvariantCulture)} ppm (ngưỡng {maxSmokeCrit.ToString("F0", CultureInfo.InvariantCulture)} ppm). Đã ngắt sạc toàn tủ & xả dập lửa!",
                    metricValue: smokePpm, thresholdValue: maxSmokeCrit);
                if (alert is not null) newAlerts.Add(alert);
            }
            if (cabinetTempC >= maxTempCrit)
            {
                var alert = RaiseDedupAlert(
                    stationId,
                    "CABINET_OVERTEMP_CRITICAL",
                    AlertSeverities.Critical,
                    $"QUÁ NHIỆT TỦ PIN tại {stationCode}: Nhiệt độ tủ {cabinetTempC.ToString("F1", CultureInfo.InvariantCulture)}°C (ngưỡng {maxTempCrit.ToString("F1", CultureInfo.InvariantCulture)}°C). Đã kích hoạt chế độ khẩn cấp!",
                    metricValue: cabinetTempC, thresholdValue: maxTempCrit);
                if (alert is not null) newAlerts.Add(alert);
            }

            var anyChargerOn = slotReports.Any(sr => sr.ContainsKey("charger_on") && sr.AsBool("charger_on"));
            foreach (var slot in _stationRepo.ListSlotsForStation(stationId))
            {
                var sid = slot.AsLong("id");
                if (slot.AsBool("charger_on"))
                {
                    anyChargerOn = true;
                    _stationRepo.UpdateSlot(sid, new Dictionary<string, object?> { ["charger_on"] = false });
                }
                if (hottestSlot is not null && sid == hottestSlot.AsLong("id"))
                {
                    _stationRepo.UpdateSlot(sid, new Dictionary<string, object?>
                    {
                        ["status"] = SlotStatuses.Quarantine,
                        ["charger_on"] = false,
                        ["lock_engaged"] = true,
                    });
                }
            }
            if (anyChargerOn)
            {
                var cutCmd = IssueDedupCommand(
                    stationId, CommandTypes.SetCharger, null,
                    new Dictionary<string, object?> { ["charger_on"] = false, ["all_slots"] = true });
                if (cutCmd is not null) issuedCommands.Add(cutCmd);
            }
            if (!wasFanOn)
            {
                var fanCmd = IssueDedupCommand(
                    stationId, CommandTypes.SetFan, null,
                    new Dictionary<string, object?> { ["fan_on"] = true });
                if (fanCmd is not null) issuedCommands.Add(fanCmd);
            }
            if (!wasFireOn)
            {
                var fireCmd = IssueDedupCommand(
                    stationId, CommandTypes.TriggerFireSuppression, null,
                    new Dictionary<string, object?> { ["active"] = true });
                if (fireCmd is not null) issuedCommands.Add(fireCmd);
            }
        }
        else if (cabinetTempC >= maxTempWarn || smokePpm >= maxSmokeWarn)
        {
            var wasFanOn = station.AsBool("fan_on");
            _stationRepo.UpdateStationState(stationId, fanOn: true);
            if (cabinetTempC >= maxTempWarn)
            {
                var alert = RaiseDedupAlert(
                    stationId,
                    "CABINET_TEMP_WARNING",
                    AlertSeverities.Warning,
                    $"Cảnh báo nhiệt độ tủ cao tại {stationCode}: {cabinetTempC.ToString("F1", CultureInfo.InvariantCulture)}°C (ngưỡng {maxTempWarn.ToString("F1", CultureInfo.InvariantCulture)}°C). Đã bật quạt tản nhiệt.",
                    metricValue: cabinetTempC, thresholdValue: maxTempWarn);
                if (alert is not null) newAlerts.Add(alert);
            }
            if (smokePpm >= maxSmokeWarn)
            {
                var alert = RaiseDedupAlert(
                    stationId,
                    "CABINET_SMOKE_WARNING",
                    AlertSeverities.Warning,
                    $"Phát hiện khói nhẹ tại {stationCode}: {smokePpm.ToString("F0", CultureInfo.InvariantCulture)} ppm (ngưỡng {maxSmokeWarn.ToString("F0", CultureInfo.InvariantCulture)} ppm).",
                    metricValue: smokePpm, thresholdValue: maxSmokeWarn);
                if (alert is not null) newAlerts.Add(alert);
            }
            if (!wasFanOn)
            {
                var fanCmd = IssueDedupCommand(
                    stationId, CommandTypes.SetFan, null,
                    new Dictionary<string, object?> { ["fan_on"] = true });
                if (fanCmd is not null) issuedCommands.Add(fanCmd);
            }
        }

        return new Dictionary<string, object?>
        {
            ["alerts"] = newAlerts,
            ["commands"] = issuedCommands,
        };
    }
}
