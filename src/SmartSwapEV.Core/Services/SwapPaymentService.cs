using System.Globalization;
using SmartSwapEV.Core.Database;
using SmartSwapEV.Core.Domain;
using SmartSwapEV.Core.Repositories;
using SmartSwapEV.Core.Security;

namespace SmartSwapEV.Core.Services;

/// <summary>
/// Orchestrates QR/RFID battery swap sessions, slot locking, BMS checks, and wallet payment.
/// </summary>
public sealed class SwapPaymentService
{
    private readonly SqliteDatabase _db;
    private readonly UserRepository _userRepo;
    private readonly StationSlotRepository _stationRepo;
    private readonly BatteryTelemetryRepository _batteryRepo;
    private readonly SwapPaymentRepository _swapRepo;
    private readonly AlertCommandRepository _alertCmdRepo;
    private readonly AuthService _authService;
    private readonly SseBroker _sseBroker;

    public SwapPaymentService(
        SqliteDatabase db,
        UserRepository userRepo,
        StationSlotRepository stationRepo,
        BatteryTelemetryRepository batteryRepo,
        SwapPaymentRepository swapRepo,
        AlertCommandRepository alertCmdRepo,
        AuthService authService,
        SseBroker sseBroker)
    {
        _db = db;
        _userRepo = userRepo;
        _stationRepo = stationRepo;
        _batteryRepo = batteryRepo;
        _swapRepo = swapRepo;
        _alertCmdRepo = alertCmdRepo;
        _authService = authService;
        _sseBroker = sseBroker;
    }

    public Dictionary<string, object?> InitiateSwap(long userId, string stationCode, string authMethod, string? qrToken = null)
    {
        var method = (authMethod ?? "").Trim().ToUpperInvariant();
        if (method is not ("QR" or "RFID"))
            throw new AppException("Phương thức xác thực phải là QR hoặc RFID", 400, "INVALID_AUTH_METHOD");

        if (method == "QR")
            _authService.VerifyQrToken(qrToken, userId, stationCode);

        ExpireStaleSwaps();

        Dictionary<string, object?> swap = null!;
        Dictionary<string, object?> cmd = null!;

        lock (_db.SyncRoot)
        {
            var user = _userRepo.GetById(userId)
                ?? throw new AppException("Không tìm thấy tài khoản người dùng", 404, "USER_NOT_FOUND");

            var existing = _swapRepo.GetActiveSwapForUser(userId);
            if (existing is not null)
                throw new AppException($"Bạn đang có phiên đổi pin chưa hoàn tất ({existing.AsString("session_code")})", 409, "ACTIVE_SWAP_EXISTS");

            var station = _stationRepo.GetStationByCode(stationCode)
                ?? throw new AppException($"Không tìm thấy trạm {stationCode}", 404, "STATION_NOT_FOUND");

            var stStatus = station.AsString("status");
            if (stStatus == StationStatuses.Emergency)
                throw new AppException($"Trạm {stationCode} đang ở chế độ KHẨN CẤP chống cháy nổ", 409, "STATION_EMERGENCY");
            if (stStatus == StationStatuses.Maintenance)
                throw new AppException($"Trạm {stationCode} đang tạm dừng để bảo trì kỹ thuật", 409, "STATION_MAINTENANCE");
            if (stStatus == StationStatuses.Offline)
                throw new AppException($"Trạm {stationCode} đang mất kết nối (OFFLINE)", 409, "STATION_OFFLINE");

            var rule = (IDictionary<string, object?>)station["safety_rule"]!;
            var balance = user.AsLong("wallet_balance_vnd");
            var baseFee = rule.AsLong("swap_base_fee_vnd", 10000);
            if (balance < baseFee)
                throw new AppException($"Số dư ví ({CryptoHelper.FormatVnd(balance)}đ) thấp hơn phí mở tủ tối thiểu ({CryptoHelper.FormatVnd(baseFee)}đ). Vui lòng nạp thêm tiền!", 400, "INSUFFICIENT_BALANCE");

            var userBattery = _batteryRepo.GetUserActiveBattery(userId)
                ?? throw new AppException("Tài khoản hiện không gắn viên pin nào trên xe để trả lại tủ", 400, "NO_USER_BATTERY");

            var stationId = station.AsLong("id");
            var returnSlot = _stationRepo.FindEmptySlot(stationId)
                ?? throw new AppException($"Trạm {stationCode} không còn ngăn trống để nhận pin cũ", 409, "NO_EMPTY_SLOT");

            var dispenseSlot = _stationRepo.FindBestReadySlot(stationId, rule.AsDouble("min_soc_ready", 80.0), rule.AsDouble("min_soh_healthy", 75.0))
                ?? throw new AppException($"Trạm {stationCode} hiện không có pin đầy đạt chuẩn BMS sẵn sàng", 409, "NO_READY_BATTERY");

            var dispensedBattery = _batteryRepo.GetById(dispenseSlot.AsLong("battery_id"))!;
            var sessionCode = $"SWP-{CryptoHelper.RandomHex(3).ToUpperInvariant()}";

            _db.RunInTransaction(() =>
            {
                swap = _swapRepo.CreateSwapSession(
                    sessionCode, userId, stationId, method, method == "QR" ? qrToken : null,
                    SwapStates.AwaitingReturn, returnSlot.AsLong("id"), dispenseSlot.AsLong("id"),
                    userBattery.AsLong("id"), dispensedBattery.AsLong("id"),
                    userBattery.AsDouble("soc"), dispensedBattery.AsDouble("soc"));

                var swapId = swap.AsLong("id");
                _stationRepo.UpdateSlot(returnSlot.AsLong("id"), new Dictionary<string, object?>
                {
                    ["status"] = SlotStatuses.Reserved,
                    ["reserved_for_session_id"] = swapId,
                    ["lock_engaged"] = false,
                    ["charger_on"] = false,
                });
                _stationRepo.UpdateSlot(dispenseSlot.AsLong("id"), new Dictionary<string, object?>
                {
                    ["status"] = SlotStatuses.Reserved,
                    ["reserved_for_session_id"] = swapId,
                    ["charger_on"] = false,
                });

                cmd = _alertCmdRepo.CreateCommand(
                    stationId, CommandTypes.UnlockSlot, (int)returnSlot.AsLong("slot_number"),
                    new Dictionary<string, object?> { ["session_code"] = sessionCode, ["purpose"] = "RETURN_OLD_BATTERY" },
                    user.AsString("username"));

                _alertCmdRepo.AddAuditLog(
                    "SWAP_INITIATED", "SWAP_SESSION", sessionCode,
                    new Dictionary<string, object?>
                    {
                        ["station_code"] = stationCode,
                        ["auth_method"] = method,
                        ["return_slot"] = returnSlot.AsLong("slot_number"),
                        ["dispense_slot"] = dispenseSlot.AsLong("slot_number"),
                    },
                    userId, user.AsString("username"));
            });
            swap = _swapRepo.GetSwapById(swap.AsLong("id"))!;
        }

        _sseBroker.Publish("swap_update", swap);
        _sseBroker.Publish("command", cmd);
        return swap;
    }

    public Dictionary<string, object?> ConfirmBatteryReturned(
        string sessionIdentifier, IDictionary<string, object?>? measuredBms = null, string actorUsername = "HARDWARE")
    {
        Dictionary<string, object?> updatedSwap = null!;
        Dictionary<string, object?> cmdLock = null!;
        Dictionary<string, object?> cmdUnlock = null!;
        Dictionary<string, object?>? alertCreated = null;

        lock (_db.SyncRoot)
        {
            var swap = _swapRepo.GetSwapByCodeOrId(sessionIdentifier)
                ?? throw new AppException("Không tìm thấy phiên đổi pin", 404, "SWAP_NOT_FOUND");
            var state = swap.AsString("state");
            if (state is not (SwapStates.Initiated or SwapStates.AwaitingReturn))
                throw new AppException($"Phiên {swap.AsString("session_code")} đang ở trạng thái {state}, không thể xác nhận trả pin", 409, "INVALID_SWAP_STATE");

            var stationId = swap.AsLong("station_id");
            var station = _stationRepo.GetStationById(stationId)!;
            var rule = _stationRepo.GetSafetyRule(stationId)!;
            var returnedBat = _batteryRepo.GetById(swap.AsLong("returned_battery_id"))!;
            var returnSlot = _stationRepo.GetSlotById(swap.AsLong("return_slot_id"))!;
            var dispenseSlot = _stationRepo.GetSlotById(swap.AsLong("dispense_slot_id"))!;

            var bms = measuredBms ?? new Dictionary<string, object?>();
            var soc = bms.ContainsKey("soc") ? bms.AsDouble("soc") : returnedBat.AsDouble("soc");
            var soh = bms.ContainsKey("soh") ? bms.AsDouble("soh") : returnedBat.AsDouble("soh");
            var tempC = bms.ContainsKey("temp_c") ? bms.AsDouble("temp_c") : returnedBat.AsDouble("temp_c");
            var cellDeltaMv = bms.ContainsKey("cell_delta_mv") ? bms.AsDouble("cell_delta_mv") : returnedBat.AsDouble("cell_delta_mv");
            var voltageV = bms.ContainsKey("voltage_v") ? bms.AsDouble("voltage_v") : returnedBat.AsDouble("voltage_v");

            var maxTempCrit = rule.AsDouble("max_temp_crit", 60.0);
            var maxCellDelta = rule.AsDouble("max_cell_delta_mv", 120.0);
            var minSohHealthy = rule.AsDouble("min_soh_healthy", 75.0);

            var isOvertemp = tempC >= maxTempCrit;
            var isImbalanced = cellDeltaMv > maxCellDelta;
            var isDegraded = soh < minSohHealthy;

            string newBmsStatus;
            string newSlotStatus;
            bool chargerOn;
            if (isOvertemp)
            {
                newBmsStatus = BmsStatuses.Overtemp;
                newSlotStatus = SlotStatuses.Quarantine;
                chargerOn = false;
            }
            else if (isImbalanced)
            {
                newBmsStatus = BmsStatuses.CellImbalance;
                newSlotStatus = SlotStatuses.Fault;
                chargerOn = false;
            }
            else if (isDegraded)
            {
                newBmsStatus = BmsStatuses.Degraded;
                newSlotStatus = SlotStatuses.Fault;
                chargerOn = false;
            }
            else
            {
                newBmsStatus = BmsStatuses.Ok;
                newSlotStatus = soc >= 95.0 ? SlotStatuses.Ready : SlotStatuses.Charging;
                chargerOn = soc < 98.0;
            }

            _db.RunInTransaction(() =>
            {
                _batteryRepo.UpdateBattery(returnedBat.AsLong("id"), new Dictionary<string, object?>
                {
                    ["soc"] = soc,
                    ["soh"] = soh,
                    ["temp_c"] = tempC,
                    ["cell_delta_mv"] = cellDeltaMv,
                    ["voltage_v"] = voltageV,
                    ["current_a"] = chargerOn ? 14.0 : 0.0,
                    ["bms_status"] = newBmsStatus,
                    ["holder_type"] = "SLOT",
                    ["holder_user_id"] = null,
                    ["cycle_count"] = returnedBat.AsLong("cycle_count") + 1,
                });

                _stationRepo.UpdateSlot(returnSlot.AsLong("id"), new Dictionary<string, object?>
                {
                    ["status"] = newSlotStatus,
                    ["battery_id"] = returnedBat.AsLong("id"),
                    ["lock_engaged"] = true,
                    ["door_closed"] = true,
                    ["charger_on"] = chargerOn,
                    ["slot_temp_c"] = tempC,
                    ["reserved_for_session_id"] = null,
                });

                _stationRepo.UpdateSlot(dispenseSlot.AsLong("id"), new Dictionary<string, object?>
                {
                    ["lock_engaged"] = false,
                    ["charger_on"] = false,
                });

                updatedSwap = _swapRepo.UpdateSwap(swap.AsLong("id"), new Dictionary<string, object?>
                {
                    ["state"] = SwapStates.Dispensing,
                    ["return_soc"] = soc,
                })!;

                var sessionCode = swap.AsString("session_code");
                cmdLock = _alertCmdRepo.CreateCommand(
                    stationId, CommandTypes.LockSlot, (int)returnSlot.AsLong("slot_number"),
                    new Dictionary<string, object?> { ["session_code"] = sessionCode, ["charger_on"] = chargerOn }, actorUsername);

                cmdUnlock = _alertCmdRepo.CreateCommand(
                    stationId, CommandTypes.UnlockSlot, (int)dispenseSlot.AsLong("slot_number"),
                    new Dictionary<string, object?> { ["session_code"] = sessionCode, ["purpose"] = "DISPENSE_FULL_BATTERY" }, actorUsername);

                if (newBmsStatus != BmsStatuses.Ok)
                {
                    var severity = isOvertemp ? AlertSeverities.Critical : AlertSeverities.Warning;
                    alertCreated = _alertCmdRepo.CreateAlert(
                        stationId,
                        $"RETURN_BMS_{newBmsStatus}",
                        severity,
                        $"Pin trả lại {returnedBat.AsString("battery_uid")} tại {station.AsString("station_code")} Ngăn #{returnSlot.AsLong("slot_number")} có lỗi BMS ({newBmsStatus}). Đã ngắt sạc cách ly.",
                        returnSlot.AsLong("id"),
                        returnedBat.AsLong("id"),
                        isOvertemp ? tempC : (isImbalanced ? cellDeltaMv : soh),
                        isOvertemp ? maxTempCrit : (isImbalanced ? maxCellDelta : minSohHealthy));
                }
            });
        }

        _sseBroker.Publish("swap_update", updatedSwap);
        _sseBroker.Publish("command", cmdLock);
        _sseBroker.Publish("command", cmdUnlock);
        if (alertCreated is not null) _sseBroker.Publish("alert", alertCreated);
        return updatedSwap;
    }

    public Dictionary<string, object?> ConfirmBatteryDispensed(
        string sessionIdentifier, string actorUsername = "HARDWARE", long discountVnd = 0, string? voucherCode = null)
    {
        Dictionary<string, object?> completedSwap = null!;
        Dictionary<string, object?> tx = null!;
        Dictionary<string, object?> cmdLock = null!;

        lock (_db.SyncRoot)
        {
            var swap = _swapRepo.GetSwapByCodeOrId(sessionIdentifier)
                ?? throw new AppException("Không tìm thấy phiên đổi pin", 404, "SWAP_NOT_FOUND");
            if (swap.AsString("state") != SwapStates.Dispensing)
                throw new AppException($"Phiên {swap.AsString("session_code")} đang ở trạng thái {swap.AsString("state")}, chưa sẵn sàng lấy pin", 409, "INVALID_SWAP_STATE");

            var user = _userRepo.GetById(swap.AsLong("user_id"))!;
            var stationId = swap.AsLong("station_id");
            var rule = _stationRepo.GetSafetyRule(stationId)!;
            var dispenseSlot = _stationRepo.GetSlotById(swap.AsLong("dispense_slot_id"))!;
            var dispensedBat = _batteryRepo.GetById(swap.AsLong("dispensed_battery_id"))!;

            var capacityWh = dispensedBat.AsDouble("capacity_wh", 1800.0);
            var returnSoc = swap.AsDouble("return_soc");
            var dispenseSoc = dispensedBat.AsDouble("soc");
            var energyDeltaWh = Math.Max(0.0, (dispenseSoc - returnSoc) / 100.0 * capacityWh);
            var rawFee = rule.AsLong("swap_base_fee_vnd", 10000) + (energyDeltaWh / 1000.0) * rule.AsLong("price_per_kwh_vnd", 5000);
            var baseFee = (long)(Math.Round(rawFee / 100.0) * 100);
            var appliedDiscount = Math.Max(0L, Math.Min(discountVnd, baseFee));
            var feeVnd = Math.Max(0L, baseFee - appliedDiscount);
            var codeClean = string.IsNullOrWhiteSpace(voucherCode) ? null : voucherCode.Trim()[..Math.Min(32, voucherCode.Trim().Length)];

            var walletBal = user.AsLong("wallet_balance_vnd");
            if (walletBal < feeVnd)
                throw new AppException($"Số dư ví ({CryptoHelper.FormatVnd(walletBal)}đ) không đủ thanh toán hóa đơn {CryptoHelper.FormatVnd(feeVnd)}đ. Hãy nạp thêm tiền rồi xác nhận lại!", 400, "INSUFFICIENT_BALANCE");

            var newBalance = walletBal - feeVnd;
            var now = CryptoHelper.UtcNowIso();
            var txCode = $"TX-{CryptoHelper.RandomHex(4).ToUpperInvariant()}";

            _db.RunInTransaction(() =>
            {
                _userRepo.UpdateWalletBalance(user.AsLong("id"), newBalance);
                _batteryRepo.UpdateBattery(dispensedBat.AsLong("id"), new Dictionary<string, object?>
                {
                    ["holder_type"] = "USER",
                    ["holder_user_id"] = user.AsLong("id"),
                    ["current_a"] = 0.0,
                });
                _stationRepo.UpdateSlot(dispenseSlot.AsLong("id"), new Dictionary<string, object?>
                {
                    ["status"] = SlotStatuses.Empty,
                    ["battery_id"] = null,
                    ["lock_engaged"] = true,
                    ["door_closed"] = true,
                    ["charger_on"] = false,
                    ["reserved_for_session_id"] = null,
                });
                completedSwap = _swapRepo.UpdateSwap(swap.AsLong("id"), new Dictionary<string, object?>
                {
                    ["state"] = SwapStates.Completed,
                    ["dispense_soc"] = dispenseSoc,
                    ["energy_delta_wh"] = Math.Round(energyDeltaWh, 2),
                    ["fee_vnd"] = feeVnd,
                    ["completed_at"] = now,
                })!;
                var desc = $"Đổi pin {(energyDeltaWh / 1000.0).ToString("F2", CultureInfo.InvariantCulture)} kWh (trả {returnSoc.ToString("F0", CultureInfo.InvariantCulture)}% → nhận {dispenseSoc.ToString("F0", CultureInfo.InvariantCulture)}%)"
                    + (appliedDiscount > 0 ? $" · Giảm {CryptoHelper.FormatVnd(appliedDiscount)}đ{(codeClean is not null ? $" ({codeClean})" : "")}" : "");
                tx = _swapRepo.CreateTransaction(
                    txCode, user.AsLong("id"), swap.AsLong("id"), "SWAP_PAYMENT", -feeVnd, newBalance,
                    $"AUTO_WALLET_{swap.AsString("auth_method")}", desc);

                var sessionCode = swap.AsString("session_code");
                cmdLock = _alertCmdRepo.CreateCommand(
                    stationId, CommandTypes.LockSlot, (int)dispenseSlot.AsLong("slot_number"),
                    new Dictionary<string, object?> { ["session_code"] = sessionCode, ["completed"] = true }, actorUsername);

                _alertCmdRepo.AddAuditLog(
                    "SWAP_COMPLETED", "SWAP_SESSION", sessionCode,
                    new Dictionary<string, object?>
                    {
                        ["fee_vnd"] = feeVnd,
                        ["base_fee_vnd"] = baseFee,
                        ["discount_vnd"] = appliedDiscount,
                        ["voucher_code"] = codeClean,
                        ["energy_delta_wh"] = Math.Round(energyDeltaWh, 2),
                        ["balance_after_vnd"] = newBalance,
                    },
                    user.AsLong("id"), user.AsString("username"));
            });
        }

        _sseBroker.Publish("swap_update", completedSwap);
        _sseBroker.Publish("payment", tx);
        _sseBroker.Publish("command", cmdLock);
        return new Dictionary<string, object?>
        {
            ["swap"] = completedSwap,
            ["transaction"] = tx,
        };
    }

    public Dictionary<string, object?> CancelSwap(string sessionIdentifier, IDictionary<string, object?> actor)
    {
        Dictionary<string, object?> cancelled = null!;
        Dictionary<string, object?> cmdLock = null!;

        lock (_db.SyncRoot)
        {
            var swap = _swapRepo.GetSwapByCodeOrId(sessionIdentifier)
                ?? throw new AppException("Không tìm thấy phiên đổi pin", 404, "SWAP_NOT_FOUND");
            if (actor.AsString("role") != UserRoles.Admin && swap.AsLong("user_id") != actor.AsLong("id"))
                throw new AppException("Bạn không có quyền hủy phiên đổi pin này", 403, "FORBIDDEN");
            var state = swap.AsString("state");
            if (state is not (SwapStates.Initiated or SwapStates.AwaitingReturn))
                throw new AppException("Chỉ có thể hủy phiên khi chưa đưa pin cũ vào tủ", 409, "CANNOT_CANCEL_SWAP");

            var returnSlot = _stationRepo.GetSlotById(swap.AsLong("return_slot_id"));
            var dispenseSlot = _stationRepo.GetSlotById(swap.AsLong("dispense_slot_id"));

            _db.RunInTransaction(() =>
            {
                if (returnSlot is not null)
                {
                    _stationRepo.UpdateSlot(returnSlot.AsLong("id"), new Dictionary<string, object?>
                    {
                        ["status"] = SlotStatuses.Empty,
                        ["lock_engaged"] = true,
                        ["door_closed"] = true,
                        ["reserved_for_session_id"] = null,
                    });
                }
                if (dispenseSlot is not null)
                {
                    var dBatId = dispenseSlot.AsNullableLong("battery_id");
                    var bat = dBatId.HasValue ? _batteryRepo.GetById(dBatId.Value) : null;
                    var restoredStatus = bat is not null && bat.AsDouble("soc") >= 80 ? SlotStatuses.Ready : SlotStatuses.Charging;
                    _stationRepo.UpdateSlot(dispenseSlot.AsLong("id"), new Dictionary<string, object?>
                    {
                        ["status"] = restoredStatus,
                        ["lock_engaged"] = true,
                        ["door_closed"] = true,
                        ["reserved_for_session_id"] = null,
                    });
                }
                cancelled = _swapRepo.UpdateSwap(swap.AsLong("id"), new Dictionary<string, object?>
                {
                    ["state"] = SwapStates.Cancelled,
                })!;
                cmdLock = _alertCmdRepo.CreateCommand(
                    swap.AsLong("station_id"), CommandTypes.LockSlot,
                    returnSlot is not null ? (int)returnSlot.AsLong("slot_number") : null,
                    new Dictionary<string, object?> { ["session_code"] = swap.AsString("session_code"), ["cancelled"] = true },
                    actor.AsString("username"));
            });
        }

        _sseBroker.Publish("swap_update", cancelled);
        _sseBroker.Publish("command", cmdLock);
        return cancelled;
    }

    public int ExpireStaleSwaps(int timeoutMinutes = 10)
    {
        var cutoffIso = DateTime.UtcNow.AddMinutes(-timeoutMinutes).ToString("yyyy-MM-ddTHH:mm:ssZ", CultureInfo.InvariantCulture);
        var expiredSwaps = new List<Dictionary<string, object?>>();
        var commands = new List<Dictionary<string, object?>>();

        lock (_db.SyncRoot)
        {
            var stale = _swapRepo.ListStalePendingSwaps(cutoffIso);
            if (stale.Count == 0) return 0;

            _db.RunInTransaction(() =>
            {
                foreach (var sw in stale)
                {
                    var returnSlot = _stationRepo.GetSlotById(sw.AsLong("return_slot_id"));
                    var dispenseSlot = _stationRepo.GetSlotById(sw.AsLong("dispense_slot_id"));
                    if (returnSlot is not null)
                    {
                        _stationRepo.UpdateSlot(returnSlot.AsLong("id"), new Dictionary<string, object?>
                        {
                            ["status"] = SlotStatuses.Empty,
                            ["lock_engaged"] = true,
                            ["door_closed"] = true,
                            ["reserved_for_session_id"] = null,
                        });
                    }
                    if (dispenseSlot is not null)
                    {
                        var dBatId = dispenseSlot.AsNullableLong("battery_id");
                        var bat = dBatId.HasValue ? _batteryRepo.GetById(dBatId.Value) : null;
                        var restoredStatus = bat is not null && bat.AsDouble("soc") >= 80 ? SlotStatuses.Ready : SlotStatuses.Charging;
                        _stationRepo.UpdateSlot(dispenseSlot.AsLong("id"), new Dictionary<string, object?>
                        {
                            ["status"] = restoredStatus,
                            ["lock_engaged"] = true,
                            ["door_closed"] = true,
                            ["reserved_for_session_id"] = null,
                        });
                    }
                    var updated = _swapRepo.UpdateSwap(sw.AsLong("id"), new Dictionary<string, object?>
                    {
                        ["state"] = SwapStates.Cancelled,
                    });
                    if (updated is not null) expiredSwaps.Add(updated);

                    var cmd = _alertCmdRepo.CreateCommand(
                        sw.AsLong("station_id"), CommandTypes.LockSlot,
                        returnSlot is not null ? (int)returnSlot.AsLong("slot_number") : null,
                        new Dictionary<string, object?> { ["session_code"] = sw.AsString("session_code"), ["expired"] = true },
                        "SYSTEM_WATCHDOG");
                    commands.Add(cmd);

                    _alertCmdRepo.AddAuditLog(
                        "SWAP_AUTO_EXPIRED", "SWAP_SESSION", sw.AsString("session_code"),
                        new Dictionary<string, object?> { ["station_code"] = sw.AsString("station_code"), ["timeout_minutes"] = timeoutMinutes },
                        sw.AsNullableLong("user_id"), "SYSTEM_WATCHDOG");
                }
            });
        }

        foreach (var sw in expiredSwaps) _sseBroker.Publish("swap_update", sw);
        foreach (var cmd in commands) _sseBroker.Publish("command", cmd);
        return expiredSwaps.Count;
    }

    private Dictionary<string, object?> CreditWalletTx(
        long userId, long amountVnd, string txType, string paymentMethod,
        string description, string auditAction, IDictionary<string, object?>? actor = null)
    {
        if (amountVnd is <= 0 or > 50_000_000)
            throw new AppException("Số tiền không hợp lệ (1đ - 50,000,000đ)", 400, "INVALID_AMOUNT");

        long newBalance = 0;
        Dictionary<string, object?> tx = null!;
        lock (_db.SyncRoot)
        {
            var user = _userRepo.GetById(userId)
                ?? throw new AppException("Không tìm thấy tài khoản", 404, "USER_NOT_FOUND");
            newBalance = user.AsLong("wallet_balance_vnd") + amountVnd;
            var txCode = $"TX-{CryptoHelper.RandomHex(4).ToUpperInvariant()}";
            var actorId = actor is not null ? actor.AsNullableLong("id") : user.AsNullableLong("id");
            var actorName = actor is not null ? actor.AsString("username", "SYSTEM") : user.AsString("username");

            _db.RunInTransaction(() =>
            {
                _userRepo.UpdateWalletBalance(userId, newBalance);
                tx = _swapRepo.CreateTransaction(txCode, userId, null, txType, amountVnd, newBalance, paymentMethod, description);
                _alertCmdRepo.AddAuditLog(
                    auditAction, "USER", user.AsString("username"),
                    new Dictionary<string, object?>
                    {
                        ["amount_vnd"] = amountVnd,
                        ["balance_after_vnd"] = newBalance,
                        ["reason"] = description,
                    },
                    actorId, actorName);
            });
        }

        _sseBroker.Publish("payment", tx);
        return new Dictionary<string, object?>
        {
            ["wallet_balance_vnd"] = newBalance,
            ["transaction"] = tx,
        };
    }

    public Dictionary<string, object?> TopupWallet(long userId, long amountVnd, string paymentMethod = "MOMO_QR") =>
        CreditWalletTx(userId, amountVnd, "TOPUP", paymentMethod, $"Nạp tiền vào ví SmartSwapEV qua {paymentMethod}", "WALLET_TOPUP");

    public Dictionary<string, object?> AdminCreditWallet(long userId, long amountVnd, string? reason, IDictionary<string, object?> actor)
    {
        var desc = string.IsNullOrWhiteSpace(reason)
            ? $"Hoàn/cộng tiền từ quản trị viên ({actor.AsString("username")})"
            : reason.Trim();
        return CreditWalletTx(userId, amountVnd, "REFUND", "ADMIN_CREDIT", desc, "ADMIN_WALLET_CREDIT", actor);
    }
}
