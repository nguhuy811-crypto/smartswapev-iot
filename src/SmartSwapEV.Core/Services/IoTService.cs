using System.Collections.Concurrent;
using SmartSwapEV.Core.Config;
using SmartSwapEV.Core.Database;
using SmartSwapEV.Core.Domain;
using SmartSwapEV.Core.Repositories;
using SmartSwapEV.Core.Security;

namespace SmartSwapEV.Core.Services;

/// <summary>
/// IoT hardware telemetry ingestion, RFID/swap event bridge, admin station controls, playbook execution, and watchdog.
/// </summary>
public sealed class IoTService
{
    public static readonly IReadOnlyDictionary<string, PlaybookSpec> Playbooks = new Dictionary<string, PlaybookSpec>
    {
        ["heat"] = new(
            "heat", "Pin nóng dần khi sạc", AlertSeverities.Warning, false, null,
            new (string, Dictionary<string, object?>, string)[]
            {
                (CommandTypes.SetChargeCurrent, new() { ["current_a"] = 6.0 }, "Giảm dòng sạc xuống 6A (Smart Throttle)"),
                (CommandTypes.SetFan, new() { ["fan_on"] = true }, "Bật quạt tản nhiệt"),
                (CommandTypes.SetBuzzer, new() { ["buzzer_on"] = true }, "Bật còi cấp 1 báo nhân viên trực"),
            },
            new[]
            {
                "Theo dõi nhiệt ngăn mỗi phút trong 5 phút đầu.",
                "Nếu nhiệt < 45°C: tăng dòng sạc lại dần 10A → 14A.",
                "Nếu nhiệt vẫn tăng hoặc ≥ ngưỡng nguy hiểm: kích hoạt kịch bản Khói hoặc Thermal runaway.",
                "Kiểm tra quạt, lọc gió và vị trí đặt tủ (có bị nắng chiếu trực tiếp không?).",
            }),
        ["cell"] = new(
            "cell", "Pin lệch cell / SoH thấp", AlertSeverities.Warning, false, null,
            new (string, Dictionary<string, object?>, string)[]
            {
                (CommandTypes.SetCharger, new() { ["charger_on"] = false }, "Ngắt sạc ngăn lỗi"),
                (CommandTypes.QuarantineSlot, new(), "Cách ly ngăn (Safety Interlock) — không cấp cho khách"),
            },
            new[]
            {
                "Gửi kỹ thuật viên kiểm tra pin tại chỗ (đo áp từng cell).",
                "Cân bằng cell; nếu ΔV < ngưỡng thì bấm 'Sửa & khôi phục ngăn'.",
                "Nếu không phục hồi: thay pin dự phòng từ kho, gửi pin lỗi về nhà cung cấp.",
            }),
        ["offline"] = new(
            "offline", "Trạm mất kết nối mạng", AlertSeverities.Warning, true,
            ("warn", "Trạm tạm ngưng nhận đổi pin", "Trạm đang bảo trì kết nối. Vui lòng chọn trạm gần nhất khác."),
            new (string, Dictionary<string, object?>, string)[]
            {
                (CommandTypes.SetMaintenance, new() { ["active"] = true }, "Chuyển trạm sang Bảo trì — chặn khách đổi pin"),
            },
            new[]
            {
                "Kiểm tra nguồn điện, WiFi/4G và khởi động lại ESP32.",
                "Edge Fail-safe vẫn tự ngắt sạc nếu quá nhiệt/khói trong lúc mất mạng.",
                "Khi kết nối lại: kiểm tra log, mở lại hoạt động trạm.",
            }),
        ["customer"] = new(
            "customer", "Khách gặp lỗi giữa phiên đổi pin", AlertSeverities.Warning, false, null,
            new (string, Dictionary<string, object?>, string)[]
            {
                (CommandTypes.UnlockSlot, new(), "Mở chốt an toàn ngăn (Safety Latch) để khách lấy pin"),
            },
            new[]
            {
                "Xác nhận ngăn đã nguội trước khi khách lấy pin.",
                "Cách ly ngăn lỗi sau khi khách lấy pin.",
                "Vào 'Khách hàng & Doanh thu' → Cộng/Hoàn tiền kèm lý do để ghi nhật ký.",
            }),
        ["smoke"] = new(
            "smoke", "Phát hiện khói trong tủ", AlertSeverities.Critical, true,
            ("danger", "Trạm tạm dừng — phát hiện khói", "Vui lòng giữ khoảng cách an toàn với tủ và dùng trạm khác."),
            new (string, Dictionary<string, object?>, string)[]
            {
                (CommandTypes.SetFan, new() { ["fan_on"] = true }, "Bật quạt hút tối đa"),
                (CommandTypes.SetBuzzer, new() { ["buzzer_on"] = true }, "Bật còi cấp 2"),
                ("CUT_ALL", new(), "Master Cut-off: ngắt dòng sạc toàn tủ"),
                (CommandTypes.SetMaintenance, new() { ["active"] = true }, "Chuyển bảo trì — chặn khách"),
            },
            new[]
            {
                "Cử người ra hiện trường, giữ khoảng cách ≥ 5 m, KHÔNG mở cửa tủ.",
                "Xác định ngăn nguồn khói (xem nhiệt ngăn) và cách ly ngăn đó.",
                "Nếu khói tăng hoặc nhiệt ≥ ngưỡng nguy hiểm: kích hoạt Thermal runaway.",
                "Khi khói < ngưỡng cảnh báo: kiểm tra điện/pin, mở lại trạm.",
            }),
        ["runaway"] = new(
            "runaway", "Thermal runaway — cháy lan", AlertSeverities.Critical, true,
            ("danger", "KHẨN CẤP — sự cố cháy pin tại trạm", "Tránh xa trạm ≥ 10 m. Trạm đã tự ngắt điện và xả dập cháy. Không tự ý mở tủ."),
            new (string, Dictionary<string, object?>, string)[]
            {
                ("CUT_ALL", new(), "Master Cut-off: ngắt dòng sạc toàn tủ"),
                (CommandTypes.QuarantineSlot, new(), "Khóa liên động: cách ly ngăn đang nóng"),
                (CommandTypes.TriggerFireSuppression, new() { ["active"] = true }, "Xả dập cháy + bật quạt + còi; trạm chuyển KHẨN CẤP"),
            },
            new[]
            {
                "Sơ tán người xung quanh ≥ 10 m và gọi 114 ngay.",
                "TUYỆT ĐỐI KHÔNG mở ngăn đang cháy; giữ trạm ở trạng thái KHẨN CẤP.",
                "Chỉ mở chốt an toàn khi nhiệt ngăn < 45°C để đưa pin ra khu cách ly.",
                "Kiểm tra các ngăn kế bên, lập biên bản sự cố.",
                "Sau khi an toàn: nhấn Reset báo động để đưa trạm về hoạt động.",
            }),
    };

    private readonly SqliteDatabase _db;
    private readonly StationSlotRepository _stationRepo;
    private readonly BatteryTelemetryRepository _batteryRepo;
    private readonly SwapPaymentRepository _swapRepo;
    private readonly AlertCommandRepository _alertCmdRepo;
    private readonly AuthService _authService;
    private readonly BmsSafetyEngine _bmsEngine;
    private readonly SwapPaymentService _swapService;
    private readonly SseBroker _sseBroker;
    private readonly ConcurrentDictionary<string, DateTime> _externalHardwareLastSeen = new(StringComparer.Ordinal);

    public const int ExternalHardwareLeaseSeconds = 12;

    public IoTService(
        SqliteDatabase db,
        StationSlotRepository stationRepo,
        BatteryTelemetryRepository batteryRepo,
        SwapPaymentRepository swapRepo,
        AlertCommandRepository alertCmdRepo,
        AuthService authService,
        BmsSafetyEngine bmsEngine,
        SwapPaymentService swapService,
        SseBroker sseBroker)
    {
        _db = db;
        _stationRepo = stationRepo;
        _batteryRepo = batteryRepo;
        _swapRepo = swapRepo;
        _alertCmdRepo = alertCmdRepo;
        _authService = authService;
        _bmsEngine = bmsEngine;
        _swapService = swapService;
        _sseBroker = sseBroker;
    }

    private Dictionary<string, object?> AuthenticateStation(string stationCode, string apiKey)
    {
        var station = _stationRepo.GetStationByCode(stationCode, includeSecret: true)
            ?? throw new AppException($"Trạm {stationCode} không tồn tại", 404, "STATION_NOT_FOUND");
        if (string.IsNullOrEmpty(apiKey) || apiKey != station.AsString("api_key"))
            throw new AppException("Xác thực API Key của tủ phần cứng thất bại", 401, "INVALID_STATION_KEY");
        return station;
    }

    public bool IsExternalHardwareActive(string stationCode) =>
        _externalHardwareLastSeen.TryGetValue(stationCode, out var ts)
        && (DateTime.UtcNow - ts).TotalSeconds <= ExternalHardwareLeaseSeconds;

    public string? GetExternalHardwareLastSeenIso(string stationCode) =>
        _externalHardwareLastSeen.TryGetValue(stationCode, out var ts)
            ? ts.ToString("yyyy-MM-ddTHH:mm:ssZ")
            : null;

    public Dictionary<string, object?> IngestTelemetry(
        string stationCode,
        string apiKey,
        IDictionary<string, object?> payload,
        IReadOnlyList<IDictionary<string, object?>>? slotReportsInput = null,
        bool isExternalHardware = false)
    {
        var station = AuthenticateStation(stationCode, apiKey);
        if (isExternalHardware)
            _externalHardwareLastSeen[stationCode] = DateTime.UtcNow;

        var stationId = station.AsLong("id");
        var now = CryptoHelper.UtcNowIso();

        var cabinetTempC = payload.ContainsKey("cabinet_temp_c") ? payload.AsDouble("cabinet_temp_c") : station.AsDouble("cabinet_temp_c");
        var smokePpm = payload.ContainsKey("smoke_ppm") ? payload.AsDouble("smoke_ppm") : station.AsDouble("smoke_ppm");
        var fanOn = payload.ContainsKey("fan_on") ? payload.AsBool("fan_on") : station.AsBool("fan_on");
        var fireSuppressionOn = payload.ContainsKey("fire_suppression_on") ? payload.AsBool("fire_suppression_on") : station.AsBool("fire_suppression_on");
        var buzzerOn = payload.ContainsKey("buzzer_on") ? payload.AsBool("buzzer_on") : station.AsBool("buzzer_on");

        var slotReports = slotReportsInput ?? ExtractSlotReports(payload);

        Dictionary<string, object?> updatedStation;
        List<Dictionary<string, object?>> pendingCommands;
        Dictionary<string, object?>? activeSwap;

        lock (_db.SyncRoot)
        {
            var pendingBefore = _alertCmdRepo.ListPendingCommands(stationId);
            var pendingTypes = pendingBefore.Select(c => c.AsString("command_type")).ToHashSet(StringComparer.Ordinal);

            if (pendingTypes.Contains(CommandTypes.ResetAlarm))
            {
                // Keep freshly reset station/slots intact until Tier 1 ACKs RESET_ALARM
                _stationRepo.UpdateStationState(stationId, lastSeenAt: now);
                updatedStation = _stationRepo.GetStationByCode(stationCode)!;
                pendingCommands = pendingBefore;
                activeSwap = _swapRepo.GetActiveSwapForStation(stationId);
            }
            else
            {
                var pendingRepairSlots = pendingBefore
                    .Where(c => c.AsString("command_type") == CommandTypes.RepairSlot && c.AsNullableLong("slot_number").HasValue)
                    .Select(c => (int)c.AsLong("slot_number"))
                    .ToHashSet();
                var pendingLockSlots = pendingBefore
                    .Where(c => c.AsString("command_type") is CommandTypes.UnlockSlot or CommandTypes.LockSlot && c.AsNullableLong("slot_number").HasValue)
                    .Select(c => (int)c.AsLong("slot_number"))
                    .ToHashSet();
                var pendingChargerSlots = pendingBefore
                    .Where(c => c.AsString("command_type") == CommandTypes.SetCharger && c.AsNullableLong("slot_number").HasValue)
                    .Select(c => (int)c.AsLong("slot_number"))
                    .ToHashSet();
                var pendingCutAllChargers = pendingBefore
                    .Any(c => c.AsString("command_type") == CommandTypes.SetCharger
                        && c.TryGetValue("payload", out var pObj)
                        && pObj is IDictionary<string, object?> pd
                        && pd.AsBool("all_slots"));
                var pendingQuarantineSlots = pendingBefore
                    .Where(c => c.AsString("command_type") == CommandTypes.QuarantineSlot && c.AsNullableLong("slot_number").HasValue)
                    .Select(c => (int)c.AsLong("slot_number"))
                    .ToHashSet();

                var evalSlotReports = slotReports
                    .Where(sr => !pendingRepairSlots.Contains((int)sr.AsLong("slot_number")))
                    .ToList();

                var curStStatus = station.AsString("status");
                if (curStStatus == StationStatuses.Offline)
                    _alertCmdRepo.ResolveAlertsByType(stationId, "STATION_OFFLINE");

                string newStatus;
                if (curStStatus == StationStatuses.Emergency || fireSuppressionOn)
                    newStatus = StationStatuses.Emergency;
                else if (curStStatus == StationStatuses.Maintenance)
                    newStatus = StationStatuses.Maintenance;
                else
                    newStatus = StationStatuses.Online;

                _stationRepo.UpdateStationState(
                    stationId,
                    status: newStatus,
                    cabinetTempC: cabinetTempC,
                    smokePpm: smokePpm,
                    fanOn: pendingTypes.Contains(CommandTypes.SetFan) ? null : fanOn,
                    fireSuppressionOn: pendingTypes.Contains(CommandTypes.TriggerFireSuppression) ? null : fireSuppressionOn,
                    buzzerOn: pendingTypes.Contains(CommandTypes.SetBuzzer) ? null : buzzerOn,
                    lastSeenAt: now);

                var rule = _stationRepo.GetSafetyRule(stationId)!;
                var minSocReady = rule.AsDouble("min_soc_ready", 80.0);
                var maxSlotTemp = cabinetTempC;

                foreach (var sr in evalSlotReports)
                {
                    var slotNum = (int)sr.AsLong("slot_number");
                    var slot = _stationRepo.GetSlot(stationId, slotNum);
                    if (slot is null) continue;

                    var slotTemp = sr.ContainsKey("slot_temp_c") ? sr.AsDouble("slot_temp_c") : cabinetTempC;
                    if (slotTemp > maxSlotTemp) maxSlotTemp = slotTemp;
                    var lockEngaged = pendingLockSlots.Contains(slotNum)
                        ? slot.AsBool("lock_engaged")
                        : (sr.ContainsKey("lock_engaged") ? sr.AsBool("lock_engaged") : slot.AsBool("lock_engaged"));
                    var doorClosed = pendingLockSlots.Contains(slotNum)
                        ? slot.AsBool("door_closed")
                        : (sr.ContainsKey("door_closed") ? sr.AsBool("door_closed") : slot.AsBool("door_closed"));
                    var chargerOn = (pendingCutAllChargers || pendingChargerSlots.Contains(slotNum) || pendingQuarantineSlots.Contains(slotNum))
                        ? slot.AsBool("charger_on")
                        : (sr.ContainsKey("charger_on") ? sr.AsBool("charger_on") : slot.AsBool("charger_on"));

                    var batId = slot.AsNullableLong("battery_id");
                    var slotStatus = slot.AsString("status");
                    if (!pendingQuarantineSlots.Contains(slotNum)
                        && batId.HasValue
                        && slotStatus is not (SlotStatuses.Reserved or SlotStatuses.Fault or SlotStatuses.Quarantine))
                    {
                        var soc = sr.AsDouble("soc", 80.0);
                        slotStatus = soc >= minSocReady ? SlotStatuses.Ready : SlotStatuses.Charging;
                    }

                    _stationRepo.UpdateSlot(slot.AsLong("id"), new Dictionary<string, object?>
                    {
                        ["status"] = slotStatus,
                        ["lock_engaged"] = lockEngaged,
                        ["door_closed"] = doorClosed,
                        ["charger_on"] = chargerOn,
                        ["slot_temp_c"] = slotTemp,
                    });

                    if (batId.HasValue)
                    {
                        var soc = sr.AsDouble("soc", 80.0);
                        var soh = sr.AsDouble("soh", 96.0);
                        var voltageV = sr.AsDouble("voltage_v", 65.5);
                        var currentA = sr.ContainsKey("current_a") ? sr.AsDouble("current_a") : (chargerOn ? 12.0 : 0.0);
                        var cellDeltaMv = sr.AsDouble("cell_delta_mv", 14.0);

                        _batteryRepo.UpdateBattery(batId.Value, new Dictionary<string, object?>
                        {
                            ["soc"] = soc,
                            ["soh"] = soh,
                            ["voltage_v"] = voltageV,
                            ["current_a"] = currentA,
                            ["temp_c"] = slotTemp,
                            ["cell_delta_mv"] = cellDeltaMv,
                        });
                        _batteryRepo.InsertTelemetry(
                            stationId, cabinetTempC, smokePpm,
                            slot.AsLong("id"), batId.Value, slotTemp, soc, soh, voltageV, currentA, cellDeltaMv);
                    }
                }

                if (evalSlotReports.Count == 0)
                    _batteryRepo.InsertTelemetry(stationId, cabinetTempC, smokePpm, slotTempC: maxSlotTemp);

                _bmsEngine.EvaluateStationTelemetry(station, rule, cabinetTempC, smokePpm, evalSlotReports);

                updatedStation = _stationRepo.GetStationByCode(stationCode)!;
                pendingCommands = _alertCmdRepo.ListPendingCommands(stationId);
                activeSwap = _swapRepo.GetActiveSwapForStation(stationId);
            }
        }

        _sseBroker.Publish("telemetry", updatedStation);
        return new Dictionary<string, object?>
        {
            ["station"] = updatedStation,
            ["commands"] = pendingCommands,
            ["active_swap"] = activeSwap,
        };
    }

    private static IReadOnlyList<IDictionary<string, object?>> ExtractSlotReports(IDictionary<string, object?> payload)
    {
        if (!payload.TryGetValue("slots", out var raw) || raw is null)
            return Array.Empty<IDictionary<string, object?>>();
        if (raw is IEnumerable<IDictionary<string, object?>> typed)
            return typed.ToList();
        if (raw is System.Text.Json.JsonElement je && je.ValueKind == System.Text.Json.JsonValueKind.Array)
        {
            var list = new List<IDictionary<string, object?>>();
            foreach (var item in je.EnumerateArray())
            {
                var d = System.Text.Json.JsonSerializer.Deserialize<Dictionary<string, object?>>(item.GetRawText());
                if (d is not null) list.Add(d);
            }
            return list;
        }
        return Array.Empty<IDictionary<string, object?>>();
    }

    public Dictionary<string, object?> AckCommand(long commandId, string status = "ACKED", string detail = "")
    {
        var cmd = _alertCmdRepo.AckCommand(commandId, status, detail)
            ?? throw new AppException($"Không tìm thấy lệnh #{commandId}", 404, "COMMAND_NOT_FOUND");
        _sseBroker.Publish("command", cmd);
        return cmd;
    }

    public Dictionary<string, object?> AckCommandForStation(
        long commandId, string? stationCode, string apiKey, string status = "ACKED", string detail = "")
    {
        var existing = _alertCmdRepo.GetCommandById(commandId)
            ?? throw new AppException($"Không tìm thấy lệnh #{commandId}", 404, "COMMAND_NOT_FOUND");
        var station = _stationRepo.GetStationById(existing.AsLong("station_id"), includeSecret: true)
            ?? throw new AppException("Trạm điều khiển lệnh không tồn tại", 404, "STATION_NOT_FOUND");
        if (string.IsNullOrEmpty(apiKey) || apiKey != station.AsString("api_key"))
            throw new AppException("Xác thực API Key của tủ phần cứng thất bại", 401, "INVALID_STATION_KEY");
        if (!string.IsNullOrWhiteSpace(stationCode)
            && !string.Equals(stationCode.Trim(), station.AsString("station_code"), StringComparison.Ordinal))
            throw new AppException("Mã trạm không khớp với lệnh điều khiển", 401, "INVALID_STATION_KEY");

        return AckCommand(commandId, status, detail);
    }

    public Dictionary<string, object?> HandleLocalHardwareReset(
        string stationCode, string apiKey, string actorName = "ESP32_LOCAL_RESET")
    {
        AuthenticateStation(stationCode, apiKey);
        var res = AdminControlStation(
            stationCode,
            new Dictionary<string, object?> { ["id"] = null, ["username"] = actorName, ["role"] = UserRoles.Admin },
            new Dictionary<string, object?> { ["action"] = CommandTypes.ResetAlarm });
        _alertCmdRepo.AddAuditLog("HW_LOCAL_RESET", "STATION", stationCode, new Dictionary<string, object?> { ["source"] = actorName }, null, actorName);
        return res;
    }

    public Dictionary<string, object?> HandleRfidTap(string stationCode, string apiKey, string rfidUid)
    {
        AuthenticateStation(stationCode, apiKey);
        var user = _authService.LookupRfid(rfidUid);
        return _swapService.InitiateSwap(user.AsLong("id"), stationCode, "RFID");
    }

    public Dictionary<string, object?> HandleHardwareSwapEvent(
        string stationCode, string apiKey, string action, string? sessionCode = null, IDictionary<string, object?>? measuredBms = null)
    {
        var station = AuthenticateStation(stationCode, apiKey);
        if (string.IsNullOrWhiteSpace(sessionCode))
        {
            var active = _swapRepo.GetActiveSwapForStation(station.AsLong("id"))
                ?? throw new AppException("Không có phiên đổi pin đang hoạt động tại trạm này", 404, "NO_ACTIVE_SWAP");
            sessionCode = active.AsString("session_code");
        }

        var act = (action ?? "").Trim().ToUpperInvariant();
        return act switch
        {
            "BATTERY_INSERTED" => _swapService.ConfirmBatteryReturned(sessionCode, measuredBms, $"HW:{stationCode}"),
            "BATTERY_TAKEN" => _swapService.ConfirmBatteryDispensed(sessionCode, $"HW:{stationCode}"),
            _ => throw new AppException($"Sự kiện phần cứng '{action}' không hợp lệ", 400, "INVALID_HW_ACTION"),
        };
    }

    public Dictionary<string, object?> AdminControlStation(
        string stationCode, IDictionary<string, object?> actor, IDictionary<string, object?> payload)
    {
        var station = _stationRepo.GetStationByCode(stationCode)
            ?? throw new AppException($"Không tìm thấy trạm {stationCode}", 404, "STATION_NOT_FOUND");

        var action = payload.AsString("action").Trim().ToUpperInvariant();
        var slotNumber = payload.AsNullableLong("slot_number");
        var stationId = station.AsLong("id");
        var actorName = actor.AsString("username", "ADMIN");
        var actorId = actor.AsNullableLong("id");

        Dictionary<string, object?> cmd = null!;
        Dictionary<string, object?> updatedStation = null!;

        lock (_db.SyncRoot)
        {
            if (action == CommandTypes.UnlockSlot)
            {
                var slotNum = (int)(slotNumber ?? throw new AppException("Ngăn tủ không hợp lệ", 400, "INVALID_SLOT"));
                var slot = _stationRepo.GetSlot(stationId, slotNum) ?? throw new AppException("Ngăn tủ không hợp lệ", 400, "INVALID_SLOT");
                _stationRepo.UpdateSlot(slot.AsLong("id"), new Dictionary<string, object?> { ["lock_engaged"] = false });
                cmd = _alertCmdRepo.CreateCommand(stationId, CommandTypes.UnlockSlot, slotNum, new Dictionary<string, object?> { ["manual"] = true }, actorName);
            }
            else if (action == CommandTypes.LockSlot)
            {
                var slotNum = (int)(slotNumber ?? throw new AppException("Ngăn tủ không hợp lệ", 400, "INVALID_SLOT"));
                var slot = _stationRepo.GetSlot(stationId, slotNum) ?? throw new AppException("Ngăn tủ không hợp lệ", 400, "INVALID_SLOT");
                _stationRepo.UpdateSlot(slot.AsLong("id"), new Dictionary<string, object?> { ["lock_engaged"] = true, ["door_closed"] = true });
                cmd = _alertCmdRepo.CreateCommand(stationId, CommandTypes.LockSlot, slotNum, new Dictionary<string, object?> { ["manual"] = true }, actorName);
            }
            else if (action == CommandTypes.SetCharger)
            {
                var slotNum = (int)(slotNumber ?? throw new AppException("Ngăn tủ không hợp lệ", 400, "INVALID_SLOT"));
                var slot = _stationRepo.GetSlot(stationId, slotNum) ?? throw new AppException("Ngăn tủ không hợp lệ", 400, "INVALID_SLOT");
                var chargerOn = payload.ContainsKey("charger_on") ? payload.AsBool("charger_on") : true;
                var slotStatus = slot.AsString("status");
                if (chargerOn && (station.AsString("status") == StationStatuses.Emergency || slotStatus is SlotStatuses.Quarantine or SlotStatuses.Fault or SlotStatuses.Empty))
                    throw new AppException("Khóa liên động an toàn: không thể bật sạc khi ngăn trống, lỗi BMS hoặc tủ đang khẩn cấp", 409, "SAFETY_INTERLOCK");
                _stationRepo.UpdateSlot(slot.AsLong("id"), new Dictionary<string, object?> { ["charger_on"] = chargerOn });
                cmd = _alertCmdRepo.CreateCommand(stationId, CommandTypes.SetCharger, slotNum, new Dictionary<string, object?> { ["charger_on"] = chargerOn }, actorName);
            }
            else if (action == CommandTypes.SetFan)
            {
                var fanOn = payload.ContainsKey("fan_on") ? payload.AsBool("fan_on") : true;
                _stationRepo.UpdateStationState(stationId, fanOn: fanOn);
                cmd = _alertCmdRepo.CreateCommand(stationId, CommandTypes.SetFan, null, new Dictionary<string, object?> { ["fan_on"] = fanOn }, actorName);
            }
            else if (action == CommandTypes.SetBuzzer)
            {
                var buzzerOn = payload.ContainsKey("buzzer_on") ? payload.AsBool("buzzer_on") : true;
                _stationRepo.UpdateStationState(stationId, buzzerOn: buzzerOn);
                cmd = _alertCmdRepo.CreateCommand(stationId, CommandTypes.SetBuzzer, null, new Dictionary<string, object?> { ["buzzer_on"] = buzzerOn }, actorName);
            }
            else if (action == CommandTypes.SetChargeCurrent)
            {
                if (!payload.ContainsKey("current_a"))
                    throw new AppException("Dòng điện sạc không hợp lệ", 400, "INVALID_CURRENT");
                double currentA;
                try
                {
                    currentA = Math.Round(payload.AsDouble("current_a", 14.0), 1);
                }
                catch
                {
                    throw new AppException("Dòng điện sạc không hợp lệ", 400, "INVALID_CURRENT");
                }
                if (currentA < 2.0 || currentA > 25.0)
                    throw new AppException("Dòng điện sạc phải nằm trong khoảng 2.0A – 25.0A", 400, "INVALID_CURRENT");
                _stationRepo.UpdateStationState(stationId, maxChargeCurrentA: currentA);
                foreach (var s in _stationRepo.ListSlotsForStation(stationId))
                {
                    var bid = s.AsNullableLong("battery_id");
                    if (s.AsBool("charger_on") && bid.HasValue)
                        _batteryRepo.UpdateBattery(bid.Value, new Dictionary<string, object?> { ["current_a"] = currentA });
                }
                cmd = _alertCmdRepo.CreateCommand(stationId, CommandTypes.SetChargeCurrent, null, new Dictionary<string, object?> { ["current_a"] = currentA }, actorName);
            }
            else if (action == CommandTypes.QuarantineSlot)
            {
                var slotNum = (int)(slotNumber ?? throw new AppException("Ngăn tủ không hợp lệ", 400, "INVALID_SLOT"));
                var slot = _stationRepo.GetSlot(stationId, slotNum) ?? throw new AppException("Ngăn tủ không hợp lệ", 400, "INVALID_SLOT");
                _stationRepo.UpdateSlot(slot.AsLong("id"), new Dictionary<string, object?>
                {
                    ["status"] = SlotStatuses.Quarantine,
                    ["charger_on"] = false,
                    ["lock_engaged"] = true,
                });
                cmd = _alertCmdRepo.CreateCommand(stationId, CommandTypes.QuarantineSlot, slotNum, new Dictionary<string, object?> { ["manual"] = true }, actorName);
            }
            else if (action == CommandTypes.RepairSlot)
            {
                var slotNum = (int)(slotNumber ?? throw new AppException("Ngăn tủ không hợp lệ", 400, "INVALID_SLOT"));
                var slot = _stationRepo.GetSlot(stationId, slotNum) ?? throw new AppException("Ngăn tủ không hợp lệ", 400, "INVALID_SLOT");
                var batId = slot.AsNullableLong("battery_id");
                if (batId.HasValue)
                {
                    var bat = _batteryRepo.GetById(batId.Value);
                    var restoredSoh = bat is not null ? Math.Max(bat.AsDouble("soh"), 92.0) : 95.0;
                    _batteryRepo.UpdateBattery(batId.Value, new Dictionary<string, object?>
                    {
                        ["bms_status"] = BmsStatuses.Ok,
                        ["cell_delta_mv"] = 14.0,
                        ["soh"] = restoredSoh,
                        ["temp_c"] = 29.0,
                    });
                    var restoredStatus = bat is not null && bat.AsDouble("soc") >= 90 ? SlotStatuses.Ready : SlotStatuses.Charging;
                    _stationRepo.UpdateSlot(slot.AsLong("id"), new Dictionary<string, object?>
                    {
                        ["status"] = restoredStatus,
                        ["slot_temp_c"] = 29.0,
                        ["lock_engaged"] = true,
                    });
                }
                else
                {
                    _stationRepo.UpdateSlot(slot.AsLong("id"), new Dictionary<string, object?>
                    {
                        ["status"] = SlotStatuses.Empty,
                        ["slot_temp_c"] = 29.0,
                        ["charger_on"] = false,
                        ["lock_engaged"] = true,
                    });
                }
                _alertCmdRepo.ResolveAlertsForSlot(stationId, slot.AsLong("id"), actorId);
                cmd = _alertCmdRepo.CreateCommand(stationId, CommandTypes.RepairSlot, slotNum, new Dictionary<string, object?> { ["repaired"] = true }, actorName);
            }
            else if (action == CommandTypes.SetMaintenance)
            {
                var active = payload.ContainsKey("active") ? payload.AsBool("active") : true;
                var newSt = active ? StationStatuses.Maintenance : StationStatuses.Online;
                _stationRepo.UpdateStationState(stationId, status: newSt);
                if (active)
                {
                    foreach (var s in _stationRepo.ListSlotsForStation(stationId))
                    {
                        if (s.AsBool("charger_on"))
                            _stationRepo.UpdateSlot(s.AsLong("id"), new Dictionary<string, object?> { ["charger_on"] = false });
                    }
                }
                cmd = _alertCmdRepo.CreateCommand(stationId, CommandTypes.SetMaintenance, null, new Dictionary<string, object?> { ["active"] = active }, actorName);
            }
            else if (action == CommandTypes.TriggerFireSuppression)
            {
                var active = payload.ContainsKey("active") ? payload.AsBool("active") : true;
                _stationRepo.UpdateStationState(
                    stationId,
                    status: active ? StationStatuses.Emergency : StationStatuses.Online,
                    fanOn: active,
                    fireSuppressionOn: active,
                    buzzerOn: active);
                if (active)
                {
                    foreach (var s in _stationRepo.ListSlotsForStation(stationId))
                    {
                        if (s.AsBool("charger_on"))
                            _stationRepo.UpdateSlot(s.AsLong("id"), new Dictionary<string, object?> { ["charger_on"] = false });
                    }
                }
                cmd = _alertCmdRepo.CreateCommand(stationId, CommandTypes.TriggerFireSuppression, null, new Dictionary<string, object?> { ["active"] = active }, actorName);
            }
            else if (action == CommandTypes.ResetAlarm)
            {
                _stationRepo.UpdateStationState(
                    stationId,
                    status: StationStatuses.Online,
                    cabinetTempC: 29.0,
                    smokePpm: 16.0,
                    fanOn: false,
                    fireSuppressionOn: false,
                    buzzerOn: false,
                    maxChargeCurrentA: 14.0);

                var rule = _stationRepo.GetSafetyRule(stationId);
                var minSocReady = rule?.AsDouble("min_soc_ready", 80.0) ?? 80.0;
                var hasActiveSwap = _swapRepo.GetActiveSwapForStation(stationId) is not null;
                foreach (var s in _stationRepo.ListSlotsForStation(stationId))
                {
                    var sid = s.AsLong("id");
                    var bid = s.AsNullableLong("battery_id");
                    var curStatus = s.AsString("status");
                    if (bid.HasValue)
                    {
                        var bat = _batteryRepo.GetById(bid.Value);
                        var restoredSoh = bat is not null ? Math.Max(bat.AsDouble("soh"), 92.0) : 95.0;
                        _batteryRepo.UpdateBattery(bid.Value, new Dictionary<string, object?>
                        {
                            ["bms_status"] = BmsStatuses.Ok,
                            ["cell_delta_mv"] = 14.0,
                            ["soh"] = restoredSoh,
                            ["temp_c"] = 29.0,
                        });
                        if (curStatus is SlotStatuses.Quarantine or SlotStatuses.Fault || (curStatus == SlotStatuses.Reserved && !hasActiveSwap))
                        {
                            var restored = bat is not null && bat.AsDouble("soc") >= minSocReady ? SlotStatuses.Ready : SlotStatuses.Charging;
                            _stationRepo.UpdateSlot(sid, new Dictionary<string, object?> { ["status"] = restored, ["slot_temp_c"] = 29.0, ["lock_engaged"] = true, ["door_closed"] = true, ["reserved_for_session_id"] = null });
                        }
                        else
                        {
                            _stationRepo.UpdateSlot(sid, new Dictionary<string, object?> { ["slot_temp_c"] = 29.0 });
                        }
                    }
                    else if (curStatus is SlotStatuses.Quarantine or SlotStatuses.Fault || (curStatus == SlotStatuses.Reserved && !hasActiveSwap))
                    {
                        _stationRepo.UpdateSlot(sid, new Dictionary<string, object?>
                        {
                            ["status"] = SlotStatuses.Empty,
                            ["slot_temp_c"] = 29.0,
                            ["charger_on"] = false,
                            ["lock_engaged"] = true,
                            ["door_closed"] = true,
                            ["reserved_for_session_id"] = null,
                        });
                    }
                }
                _alertCmdRepo.ResolveAlertsForStation(stationId, actorId);
                cmd = _alertCmdRepo.CreateCommand(stationId, CommandTypes.ResetAlarm, null, new Dictionary<string, object?>(), actorName);
            }
            else
            {
                throw new AppException($"Lệnh điều khiển '{action}' không được hỗ trợ", 400, "INVALID_CONTROL_ACTION");
            }

            _alertCmdRepo.AddAuditLog($"ADMIN_CONTROL_{action}", "STATION", stationCode, payload, actorId, actorName);
            updatedStation = _stationRepo.GetStationByCode(stationCode)!;
        }

        _sseBroker.Publish("command", cmd);
        _sseBroker.Publish("telemetry", updatedStation);
        return new Dictionary<string, object?>
        {
            ["station"] = updatedStation,
            ["command"] = cmd,
        };
    }

    public Dictionary<string, object?> ActivatePlaybook(
        string stationCode, IDictionary<string, object?> actor, string playbookId, int? slotNumber = null)
    {
        if (!Playbooks.TryGetValue(playbookId ?? "", out var pb))
            throw new AppException($"Kịch bản '{playbookId}' không tồn tại", 404, "PLAYBOOK_NOT_FOUND");
        var station = _stationRepo.GetStationByCode(stationCode)
            ?? throw new AppException($"Không tìm thấy trạm {stationCode}", 404, "STATION_NOT_FOUND");

        var slots = (List<Dictionary<string, object?>>)station["slots"]!;
        int targetSlot;
        if (slotNumber.HasValue)
        {
            targetSlot = slotNumber.Value;
        }
        else
        {
            var occ = slots.Where(s => s.AsNullableLong("battery_id").HasValue).ToList();
            targetSlot = occ.Count > 0
                ? (int)occ.OrderByDescending(s => s.AsDouble("slot_temp_c")).First().AsLong("slot_number")
                : 1;
        }

        var done = new List<string>();
        foreach (var (action, extra, label) in pb.Steps)
        {
            if (action == "CUT_ALL")
            {
                foreach (var s in _stationRepo.ListSlotsForStation(station.AsLong("id")))
                {
                    if (s.AsBool("charger_on"))
                    {
                        AdminControlStation(stationCode, actor, new Dictionary<string, object?>
                        {
                            ["action"] = CommandTypes.SetCharger,
                            ["slot_number"] = s.AsLong("slot_number"),
                            ["charger_on"] = false,
                        });
                    }
                }
            }
            else
            {
                var p = new Dictionary<string, object?>(extra)
                {
                    ["action"] = action,
                    ["slot_number"] = targetSlot,
                };
                AdminControlStation(stationCode, actor, p);
            }
            done.Add(label);
        }

        var slot = _stationRepo.GetSlot(station.AsLong("id"), targetSlot);
        var alertType = $"PLAYBOOK_{playbookId!.ToUpperInvariant()}";
        var alert = _alertCmdRepo.FindOpenAlert(station.AsLong("id"), alertType, slot?.AsNullableLong("id"));
        if (alert is null)
        {
            alert = _alertCmdRepo.CreateAlert(
                station.AsLong("id"),
                alertType,
                pb.Severity,
                $"[Kịch bản] {pb.Title} tại {stationCode} Ngăn #{targetSlot} — đã tự động thực hiện {done.Count} bước xử lý.",
                slot?.AsNullableLong("id"),
                slot?.AsNullableLong("battery_id"));
            _sseBroker.Publish("alert", alert);
        }

        Dictionary<string, object?>? notice = null;
        if (pb.NotifyRiders && pb.Notice.HasValue)
        {
            var (lvl, title, msg) = pb.Notice.Value;
            notice = new Dictionary<string, object?>
            {
                ["station_code"] = stationCode,
                ["level"] = lvl,
                ["title"] = title,
                ["message"] = msg,
            };
            _sseBroker.Publish("station_notice", notice);
        }

        _alertCmdRepo.AddAuditLog(
            "PLAYBOOK_ACTIVATED", "STATION", stationCode,
            new Dictionary<string, object?> { ["playbook"] = playbookId, ["slot"] = targetSlot, ["steps"] = done },
            actor.AsNullableLong("id"), actor.AsString("username", "ADMIN"));

        return new Dictionary<string, object?>
        {
            ["playbook"] = new Dictionary<string, object?> { ["id"] = playbookId, ["title"] = pb.Title, ["severity"] = pb.Severity },
            ["slot_number"] = targetSlot,
            ["steps_done"] = done,
            ["alert"] = alert,
            ["notice_sent"] = notice,
            ["resolution"] = pb.Resolution,
            ["station"] = _stationRepo.GetStationByCode(stationCode),
        };
    }

    public void CheckHeartbeatTimeouts()
    {
        var nowDt = DateTime.UtcNow;
        foreach (var st in _stationRepo.ListStations())
        {
            if (st.AsString("status") == StationStatuses.Offline)
                continue;
            var lastSeen = CryptoHelper.ParseUtcIso(st.AsString("last_seen_at"));
            if (lastSeen == DateTime.MinValue)
                continue;
            var delta = (nowDt - lastSeen).TotalSeconds;
            if (delta > AppSettings.HeartbeatTimeoutSeconds)
            {
                var stnId = st.AsLong("id");
                var stnCode = st.AsString("station_code");
                _stationRepo.UpdateStationState(stnId, status: StationStatuses.Offline);
                if (_alertCmdRepo.FindOpenAlert(stnId, "STATION_OFFLINE") is null)
                {
                    var alert = _alertCmdRepo.CreateAlert(
                        stnId,
                        "STATION_OFFLINE",
                        AlertSeverities.Warning,
                        $"Mất kết nối tới trạm {stnCode} quá {(int)delta} giây (Edge Fail-safe vẫn hoạt động độc lập tại tủ).",
                        metricValue: Math.Round(delta, 1),
                        thresholdValue: AppSettings.HeartbeatTimeoutSeconds);
                    _sseBroker.Publish("alert", alert);
                }
                var updated = _stationRepo.GetStationByCode(stnCode);
                if (updated is not null) _sseBroker.Publish("telemetry", updated);
            }
        }
    }
}
