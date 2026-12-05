using System.Globalization;
using System.Text.RegularExpressions;
using SmartSwapEV.Core.Database;
using SmartSwapEV.Core.Domain;
using SmartSwapEV.Core.Repositories;
using SmartSwapEV.Core.Security;

namespace SmartSwapEV.Core.Services;

/// <summary>
/// Orchestrates QR/RFID battery swap sessions, slot locking, BMS checks, and dual-balance wallet payment.
/// </summary>
public sealed partial class SwapPaymentService
{
    public static readonly HashSet<string> RealTopupPaymentMethods = new(StringComparer.OrdinalIgnoreCase)
    {
        "MOMO_QR", "ZALOPAY", "BANK_TRANSFER", "VISA_CARD", "VNPAY", "VNPAY_QR", "CARD", "NAPAS",
    };

    [GeneratedRegex(@"^[A-Za-z0-9\s\-]{6,24}$")]
    private static partial Regex BankAccountRegex();

    private readonly SqliteDatabase _db;
    private readonly UserRepository _userRepo;
    private readonly StationSlotRepository _stationRepo;
    private readonly BatteryTelemetryRepository _batteryRepo;
    private readonly SwapPaymentRepository _swapRepo;
    private readonly AlertCommandRepository _alertCmdRepo;
    private readonly IncidentRepository _incidentRepo;
    private readonly AuthService _authService;
    private readonly SseBroker _sseBroker;

    public SwapPaymentService(
        SqliteDatabase db,
        UserRepository userRepo,
        StationSlotRepository stationRepo,
        BatteryTelemetryRepository batteryRepo,
        SwapPaymentRepository swapRepo,
        AlertCommandRepository alertCmdRepo,
        IncidentRepository incidentRepo,
        AuthService authService,
        SseBroker sseBroker)
    {
        _db = db;
        _userRepo = userRepo;
        _stationRepo = stationRepo;
        _batteryRepo = batteryRepo;
        _swapRepo = swapRepo;
        _alertCmdRepo = alertCmdRepo;
        _incidentRepo = incidentRepo;
        _authService = authService;
        _sseBroker = sseBroker;
    }

    private static (long BonusUsed, long WalletUsed, long NewBonus, long NewWallet) DeductCombined(
        long walletBal, long bonusBal, long amount)
    {
        var bonusUsed = Math.Min(bonusBal, amount);
        var walletUsed = amount - bonusUsed;
        return (bonusUsed, walletUsed, bonusBal - bonusUsed, walletBal - walletUsed);
    }

    private static string BalanceKindOf(long bonusAmt, long walletAmt) =>
        bonusAmt > 0 && walletAmt > 0 ? "MIXED" : bonusAmt > 0 ? "BONUS" : "WALLET";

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
        Dictionary<string, object?>? depositTx = null;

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
            var walletBal = user.AsLong("wallet_balance_vnd");
            var bonusBal = user.AsLong("bonus_balance_vnd");
            var totalBal = walletBal + bonusBal;
            var baseFee = rule.AsLong("swap_base_fee_vnd", 10000);
            if (totalBal < baseFee)
                throw new AppException($"Tổng số dư ({CryptoHelper.FormatVnd(totalBal)}đ) thấp hơn phí tạm giữ mở tủ ({CryptoHelper.FormatVnd(baseFee)}đ). Vui lòng nạp thêm tiền!", 400, "INSUFFICIENT_BALANCE");

            var userBattery = _batteryRepo.GetUserActiveBattery(userId)
                ?? throw new AppException("Tài khoản hiện không gắn viên pin nào trên xe để trả lại tủ", 400, "NO_USER_BATTERY");

            var stationId = station.AsLong("id");
            var returnSlot = _stationRepo.FindEmptySlot(stationId)
                ?? throw new AppException($"Trạm {stationCode} không còn ngăn trống để nhận pin cũ", 409, "NO_EMPTY_SLOT");

            var dispenseSlot = _stationRepo.FindBestReadySlot(stationId, rule.AsDouble("min_soc_ready", 80.0), rule.AsDouble("min_soh_healthy", 75.0))
                ?? throw new AppException($"Trạm {stationCode} hiện không có pin đầy đạt chuẩn BMS sẵn sàng", 409, "NO_READY_BATTERY");

            var dispensedBattery = _batteryRepo.GetById(dispenseSlot.AsLong("battery_id"))!;
            var sessionCode = $"SWP-{CryptoHelper.RandomHex(3).ToUpperInvariant()}";
            var (depBonus, depWallet, newBonus, newWallet) = DeductCombined(walletBal, bonusBal, baseFee);

            _db.RunInTransaction(() =>
            {
                if (baseFee > 0)
                    _userRepo.UpdateBalances(userId, newWallet, newBonus);

                swap = _swapRepo.CreateSwapSession(
                    sessionCode, userId, stationId, method, method == "QR" ? qrToken : null,
                    SwapStates.AwaitingReturn, returnSlot.AsLong("id"), dispenseSlot.AsLong("id"),
                    userBattery.AsLong("id"), dispensedBattery.AsLong("id"),
                    userBattery.AsDouble("soc"), dispensedBattery.AsDouble("soc"),
                    baseFee, depBonus, depWallet);

                var swapId = swap.AsLong("id");
                if (baseFee > 0)
                {
                    var txCode = $"TX-{CryptoHelper.RandomHex(4).ToUpperInvariant()}";
                    depositTx = _swapRepo.CreateTransaction(
                        txCode, userId, swapId, "SWAP_DEPOSIT", -baseFee, newWallet + newBonus,
                        $"HOLD_{method}", $"Tạm giữ mở tủ phiên {sessionCode} (sẽ hoàn lại 100% nếu pin không đạt BMS)",
                        BalanceKindOf(depBonus, depWallet));
                }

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
                        ["deposit_vnd"] = baseFee,
                    },
                    userId, user.AsString("username"));
            });
            swap = _swapRepo.GetSwapById(swap.AsLong("id"))!;
        }

        _sseBroker.Publish("swap_update", swap);
        _sseBroker.Publish("command", cmd);
        if (depositTx is not null) _sseBroker.Publish("payment", depositTx);
        return swap;
    }

    public Dictionary<string, object?> ConfirmBatteryReturned(
        string sessionIdentifier, IDictionary<string, object?>? measuredBms = null, string actorUsername = "HARDWARE")
    {
        Dictionary<string, object?> updatedSwap = null!;
        Dictionary<string, object?> cmdLock = null!;
        Dictionary<string, object?> cmdUnlock = null!;
        Dictionary<string, object?>? alertCreated = null;
        Dictionary<string, object?>? refundTx = null;
        long depVnd = 0;
        var rejected = false;

        lock (_db.SyncRoot)
        {
            var swap = _swapRepo.GetSwapByCodeOrId(sessionIdentifier)
                ?? throw new AppException("Không tìm thấy phiên đổi pin", 404, "SWAP_NOT_FOUND");
            var state = swap.AsString("state");
            if (state is not (SwapStates.Initiated or SwapStates.AwaitingReturn))
                throw new AppException($"Phiên {swap.AsString("session_code")} đang ở trạng thái {state}, không thể xác nhận trả pin", 409, "INVALID_SWAP_STATE");

            var userId = swap.AsLong("user_id");
            var user = _userRepo.GetById(userId)!;
            var stationId = swap.AsLong("station_id");
            var station = _stationRepo.GetStationById(stationId)!;
            var rule = _stationRepo.GetSafetyRule(stationId)!;
            var returnedBat = _batteryRepo.GetById(swap.AsLong("returned_battery_id"))!;
            var dispenseBat = _batteryRepo.GetById(swap.AsLong("dispensed_battery_id"));
            var returnSlot = _stationRepo.GetSlotById(swap.AsLong("return_slot_id"))!;
            var dispenseSlot = _stationRepo.GetSlotById(swap.AsLong("dispense_slot_id"))!;

            var bms = measuredBms ?? new Dictionary<string, object?>();
            var soc = bms.ContainsKey("soc") ? bms.AsDouble("soc") : returnedBat.AsDouble("soc");
            var soh = bms.ContainsKey("soh") ? bms.AsDouble("soh") : returnedBat.AsDouble("soh");
            var tempC = bms.ContainsKey("temp_c") ? bms.AsDouble("temp_c") : returnedBat.AsDouble("temp_c");
            var cellDeltaMv = bms.ContainsKey("cell_delta_mv") ? bms.AsDouble("cell_delta_mv") : returnedBat.AsDouble("cell_delta_mv");
            var voltageV = bms.ContainsKey("voltage_v") ? bms.AsDouble("voltage_v") : returnedBat.AsDouble("voltage_v");
            var explicitStatus = bms.ContainsKey("bms_status") ? bms.AsString("bms_status").Trim().ToUpperInvariant() : "";

            var maxTempCrit = rule.AsDouble("max_temp_crit", 60.0);
            var maxCellDelta = rule.AsDouble("max_cell_delta_mv", 120.0);
            var minSohHealthy = rule.AsDouble("min_soh_healthy", 75.0);

            var isOvertemp = tempC >= maxTempCrit || explicitStatus == BmsStatuses.Overtemp;
            var isImbalanced = cellDeltaMv > maxCellDelta || explicitStatus == BmsStatuses.CellImbalance;
            var isDegraded = soh < minSohHealthy || explicitStatus == BmsStatuses.Degraded;
            var hasExplicitFault = !string.IsNullOrEmpty(explicitStatus) && explicitStatus != BmsStatuses.Ok;

            string newBmsStatus;
            string reason = "";
            if (isOvertemp)
            {
                newBmsStatus = BmsStatuses.Overtemp;
                reason = $"Quá nhiệt ({tempC.ToString("F1", CultureInfo.InvariantCulture)}°C)";
            }
            else if (isImbalanced)
            {
                newBmsStatus = BmsStatuses.CellImbalance;
                reason = $"Lệch áp cell ({cellDeltaMv.ToString("F0", CultureInfo.InvariantCulture)} mV)";
            }
            else if (isDegraded)
            {
                newBmsStatus = BmsStatuses.Degraded;
                reason = $"Sức khỏe pin SoH thấp ({soh.ToString("F0", CultureInfo.InvariantCulture)}%)";
            }
            else if (hasExplicitFault)
            {
                newBmsStatus = explicitStatus;
                reason = $"BMS báo lỗi {explicitStatus}";
            }
            else
            {
                newBmsStatus = BmsStatuses.Ok;
            }

            var swapId = swap.AsLong("id");
            var sessionCode = swap.AsString("session_code");
            var stationCode = station.AsString("station_code");
            var batUid = returnedBat.AsString("battery_uid");
            var now = CryptoHelper.UtcNowIso();

            if (newBmsStatus != BmsStatuses.Ok)
            {
                rejected = true;
                depVnd = swap.AsLong("deposit_vnd");
                var depBonus = swap.AsLong("deposit_bonus_vnd");
                var depWallet = swap.AsLong("deposit_wallet_vnd");

                _db.RunInTransaction(() =>
                {
                    _batteryRepo.UpdateBattery(returnedBat.AsLong("id"), new Dictionary<string, object?>
                    {
                        ["soc"] = soc,
                        ["soh"] = soh,
                        ["temp_c"] = tempC,
                        ["cell_delta_mv"] = cellDeltaMv,
                        ["voltage_v"] = voltageV,
                        ["current_a"] = 0.0,
                        ["bms_status"] = newBmsStatus,
                        ["holder_type"] = "USER",
                        ["holder_user_id"] = userId,
                        ["last_user_id"] = userId,
                        ["last_swap_session_id"] = swapId,
                    });

                    _stationRepo.UpdateSlot(returnSlot.AsLong("id"), new Dictionary<string, object?>
                    {
                        ["status"] = SlotStatuses.Empty,
                        ["battery_id"] = null,
                        ["lock_engaged"] = false,
                        ["door_closed"] = false,
                        ["charger_on"] = false,
                        ["slot_temp_c"] = 28.0,
                        ["reserved_for_session_id"] = null,
                    });

                    var restoredDispStatus = dispenseBat is not null && dispenseBat.AsDouble("soc") >= 80 ? SlotStatuses.Ready : SlotStatuses.Charging;
                    _stationRepo.UpdateSlot(dispenseSlot.AsLong("id"), new Dictionary<string, object?>
                    {
                        ["status"] = restoredDispStatus,
                        ["lock_engaged"] = true,
                        ["door_closed"] = true,
                        ["reserved_for_session_id"] = null,
                    });

                    if (depVnd > 0)
                    {
                        var newWallet = user.AsLong("wallet_balance_vnd") + depWallet;
                        var newBonus = user.AsLong("bonus_balance_vnd") + depBonus;
                        _userRepo.UpdateBalances(userId, newWallet, newBonus);
                        refundTx = _swapRepo.CreateTransaction(
                            $"TX-{CryptoHelper.RandomHex(4).ToUpperInvariant()}",
                            userId, swapId, "REFUND", depVnd, newWallet + newBonus,
                            "BMS_REJECT_REFUND",
                            $"Hoàn tiền phiên {sessionCode} — trả lại pin {batUid} không đạt BMS ({reason})",
                            BalanceKindOf(depBonus, depWallet));
                    }

                    updatedSwap = _swapRepo.UpdateSwap(swapId, new Dictionary<string, object?>
                    {
                        ["state"] = SwapStates.Rejected,
                        ["return_soc"] = soc,
                        ["fee_vnd"] = 0L,
                        ["rejection_reason"] = reason,
                        ["completed_at"] = now,
                    })!;

                    _batteryRepo.AddBatteryHistory(
                        returnedBat.AsLong("id"), batUid, userId, swapId, stationId,
                        (int)returnSlot.AsLong("slot_number"), "REJECTED_RETURN",
                        soc, soh, tempC, cellDeltaMv, newBmsStatus,
                        $"Từ chối đổi pin ({reason}) — trả pin cho khách & hoàn {CryptoHelper.FormatVnd(depVnd)}đ");

                    cmdUnlock = _alertCmdRepo.CreateCommand(
                        stationId, CommandTypes.UnlockSlot, (int)returnSlot.AsLong("slot_number"),
                        new Dictionary<string, object?> { ["session_code"] = sessionCode, ["purpose"] = "RETURN_REJECTED_BATTERY", ["reason"] = reason },
                        actorUsername);

                    cmdLock = _alertCmdRepo.CreateCommand(
                        stationId, CommandTypes.LockSlot, (int)dispenseSlot.AsLong("slot_number"),
                        new Dictionary<string, object?> { ["session_code"] = sessionCode, ["cancelled"] = true },
                        actorUsername);

                    alertCreated = _alertCmdRepo.CreateAlert(
                        stationId,
                        $"RETURN_BMS_REJECTED",
                        AlertSeverities.Warning,
                        $"Từ chối pin trả lại {batUid} tại {stationCode} Ngăn #{returnSlot.AsLong("slot_number")} ({reason}) — Khách gần nhất: {user.AsString("full_name")} ({user.AsString("phone")}). Đã trả pin cho khách & hoàn tiền.",
                        returnSlot.AsLong("id"),
                        returnedBat.AsLong("id"),
                        isOvertemp ? tempC : (isImbalanced ? cellDeltaMv : soh),
                        isOvertemp ? maxTempCrit : (isImbalanced ? maxCellDelta : minSohHealthy));

                    _alertCmdRepo.AddAuditLog(
                        "SWAP_REJECTED_BMS", "SWAP_SESSION", sessionCode,
                        new Dictionary<string, object?>
                        {
                            ["battery_uid"] = batUid,
                            ["reason"] = reason,
                            ["refunded_vnd"] = depVnd,
                            ["user_phone"] = user.AsString("phone"),
                        },
                        userId, user.AsString("username"));
                });
            }
            else
            {
                var newSlotStatus = soc >= 95.0 ? SlotStatuses.Ready : SlotStatuses.Charging;
                var chargerOn = soc < 98.0;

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
                        ["bms_status"] = BmsStatuses.Ok,
                        ["holder_type"] = "SLOT",
                        ["holder_user_id"] = null,
                        ["last_user_id"] = userId,
                        ["last_swap_session_id"] = swapId,
                        ["last_returned_at"] = now,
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

                    updatedSwap = _swapRepo.UpdateSwap(swapId, new Dictionary<string, object?>
                    {
                        ["state"] = SwapStates.Dispensing,
                        ["return_soc"] = soc,
                    })!;

                    _batteryRepo.AddBatteryHistory(
                        returnedBat.AsLong("id"), batUid, userId, swapId, stationId,
                        (int)returnSlot.AsLong("slot_number"), "RETURNED",
                        soc, soh, tempC, cellDeltaMv, BmsStatuses.Ok,
                        $"Đạt BMS — cất vào {stationCode} Ngăn #{returnSlot.AsLong("slot_number")}");

                    cmdLock = _alertCmdRepo.CreateCommand(
                        stationId, CommandTypes.LockSlot, (int)returnSlot.AsLong("slot_number"),
                        new Dictionary<string, object?> { ["session_code"] = sessionCode, ["charger_on"] = chargerOn }, actorUsername);

                    cmdUnlock = _alertCmdRepo.CreateCommand(
                        stationId, CommandTypes.UnlockSlot, (int)dispenseSlot.AsLong("slot_number"),
                        new Dictionary<string, object?> { ["session_code"] = sessionCode, ["purpose"] = "DISPENSE_FULL_BATTERY" }, actorUsername);
                });
            }
        }

        if (rejected) updatedSwap["refunded_vnd"] = depVnd;
        _sseBroker.Publish("swap_update", updatedSwap);
        _sseBroker.Publish("command", cmdLock);
        _sseBroker.Publish("command", cmdUnlock);
        if (refundTx is not null) _sseBroker.Publish("payment", refundTx);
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

            var userId = swap.AsLong("user_id");
            var user = _userRepo.GetById(userId)!;
            var stationId = swap.AsLong("station_id");
            var rule = _stationRepo.GetSafetyRule(stationId)!;
            var dispenseSlot = _stationRepo.GetSlotById(swap.AsLong("dispense_slot_id"))!;
            var dispensedBat = _batteryRepo.GetById(swap.AsLong("dispensed_battery_id"))!;

            var codeClean = string.IsNullOrWhiteSpace(voucherCode) ? null : voucherCode.Trim()[..Math.Min(32, voucherCode.Trim().Length)];
            if (!string.IsNullOrEmpty(codeClean) && !codeClean.StartsWith("HẠNG ", StringComparison.OrdinalIgnoreCase))
            {
                var rawCode = codeClean.Split('+', 2)[0].Trim().ToUpperInvariant();
                if (!string.IsNullOrEmpty(rawCode) && _incidentRepo.IsVoucherExpired(userId, rawCode))
                    throw new AppException($"Voucher {rawCode} đã hết hạn sử dụng ({Config.AppSettings.VoucherExpiryDays} ngày)", 400, "VOUCHER_EXPIRED");
            }

            var capacityWh = dispensedBat.AsDouble("capacity_wh", 1800.0);
            var returnSoc = swap.AsDouble("return_soc");
            var dispenseSoc = dispensedBat.AsDouble("soc");
            var energyDeltaWh = Math.Max(0.0, (dispenseSoc - returnSoc) / 100.0 * capacityWh);
            var rawFee = rule.AsLong("swap_base_fee_vnd", 10000) + (energyDeltaWh / 1000.0) * rule.AsLong("price_per_kwh_vnd", 5000);
            var baseFee = (long)(Math.Round(rawFee / 100.0) * 100);
            var appliedDiscount = Math.Max(0L, Math.Min(discountVnd, baseFee));
            var feeVnd = Math.Max(0L, baseFee - appliedDiscount);

            var depVnd = swap.AsLong("deposit_vnd");
            var depWallet = swap.AsLong("deposit_wallet_vnd");
            var walletBal = user.AsLong("wallet_balance_vnd");
            var bonusBal = user.AsLong("bonus_balance_vnd");

            var diff = feeVnd - depVnd;
            long newWallet = walletBal;
            long newBonus = bonusBal;
            if (diff > 0)
            {
                if (walletBal + bonusBal < diff)
                    throw new AppException($"Số dư ({CryptoHelper.FormatVnd(walletBal + bonusBal)}đ) không đủ bù thêm {CryptoHelper.FormatVnd(diff)}đ (tổng phí {CryptoHelper.FormatVnd(feeVnd)}đ). Hãy nạp thêm tiền!", 400, "INSUFFICIENT_BALANCE");
                (_, _, newBonus, newWallet) = DeductCombined(walletBal, bonusBal, diff);
            }
            else if (diff < 0)
            {
                var overpaid = -diff;
                var refundWallet = Math.Min(depWallet, overpaid);
                var refundBonus = overpaid - refundWallet;
                newWallet = walletBal + refundWallet;
                newBonus = bonusBal + refundBonus;
            }

            var now = CryptoHelper.UtcNowIso();
            var txCode = $"TX-{CryptoHelper.RandomHex(4).ToUpperInvariant()}";
            var swapId = swap.AsLong("id");
            var sessionCode = swap.AsString("session_code");

            _db.RunInTransaction(() =>
            {
                if (diff != 0)
                    _userRepo.UpdateBalances(userId, newWallet, newBonus);

                _batteryRepo.UpdateBattery(dispensedBat.AsLong("id"), new Dictionary<string, object?>
                {
                    ["holder_type"] = "USER",
                    ["holder_user_id"] = userId,
                    ["last_user_id"] = userId,
                    ["last_swap_session_id"] = swapId,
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
                completedSwap = _swapRepo.UpdateSwap(swapId, new Dictionary<string, object?>
                {
                    ["state"] = SwapStates.Completed,
                    ["dispense_soc"] = dispenseSoc,
                    ["energy_delta_wh"] = Math.Round(energyDeltaWh, 2),
                    ["fee_vnd"] = feeVnd,
                    ["completed_at"] = now,
                })!;

                _batteryRepo.AddBatteryHistory(
                    dispensedBat.AsLong("id"), dispensedBat.AsString("battery_uid"), userId, swapId, stationId,
                    (int)dispenseSlot.AsLong("slot_number"), "DISPENSED",
                    dispenseSoc, dispensedBat.AsDouble("soh"), dispensedBat.AsDouble("temp_c"),
                    dispensedBat.AsDouble("cell_delta_mv"), dispensedBat.AsString("bms_status", BmsStatuses.Ok),
                    $"Giao pin đầy cho khách · phí {CryptoHelper.FormatVnd(feeVnd)}đ");

                var discNote = appliedDiscount > 0 ? $" · Giảm {CryptoHelper.FormatVnd(appliedDiscount)}đ{(codeClean is not null ? $" ({codeClean})" : "")}" : "";
                var kwhTxt = (energyDeltaWh / 1000.0).ToString("F2", CultureInfo.InvariantCulture);
                if (diff < 0)
                {
                    var overpaid = -diff;
                    var refundWallet = Math.Min(depWallet, overpaid);
                    var refundBonus = overpaid - refundWallet;
                    tx = _swapRepo.CreateTransaction(
                        txCode, userId, swapId, "REFUND", overpaid, newWallet + newBonus,
                        $"AUTO_WALLET_{swap.AsString("auth_method")}",
                        $"Hoàn dư tạm giữ {CryptoHelper.FormatVnd(overpaid)}đ (phí {CryptoHelper.FormatVnd(feeVnd)}đ · {kwhTxt} kWh{discNote})",
                        BalanceKindOf(refundBonus, refundWallet));
                }
                else
                {
                    var extraBonus = Math.Max(0L, bonusBal - newBonus);
                    var extraWallet = Math.Max(0L, walletBal - newWallet);
                    var desc = diff > 0
                        ? $"Đổi pin {kwhTxt} kWh (trả {returnSoc:F0}% → nhận {dispenseSoc:F0}%{discNote}) · đã cấn trừ tạm giữ {CryptoHelper.FormatVnd(depVnd)}đ"
                        : $"Đổi pin {kwhTxt} kWh (trả {returnSoc:F0}% → nhận {dispenseSoc:F0}%{discNote}) · khấu trừ từ tiền tạm giữ";
                    tx = _swapRepo.CreateTransaction(
                        txCode, userId, swapId, "SWAP_PAYMENT", -diff, newWallet + newBonus,
                        $"AUTO_WALLET_{swap.AsString("auth_method")}", desc,
                        diff > 0 ? BalanceKindOf(extraBonus, extraWallet) : BalanceKindOf(swap.AsLong("deposit_bonus_vnd"), depWallet));
                }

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
                        ["wallet_after_vnd"] = newWallet,
                        ["bonus_after_vnd"] = newBonus,
                    },
                    userId, user.AsString("username"));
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
        Dictionary<string, object?>? refundTx = null;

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
            var depVnd = swap.AsLong("deposit_vnd");
            var depBonus = swap.AsLong("deposit_bonus_vnd");
            var depWallet = swap.AsLong("deposit_wallet_vnd");
            var swapUser = depVnd > 0 ? _userRepo.GetById(swap.AsLong("user_id")) : null;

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
                if (depVnd > 0 && swapUser is not null)
                {
                    var newW = swapUser.AsLong("wallet_balance_vnd") + depWallet;
                    var newB = swapUser.AsLong("bonus_balance_vnd") + depBonus;
                    _userRepo.UpdateBalances(swapUser.AsLong("id"), newW, newB);
                    refundTx = _swapRepo.CreateTransaction(
                        $"TX-{CryptoHelper.RandomHex(4).ToUpperInvariant()}",
                        swapUser.AsLong("id"), swap.AsLong("id"), "REFUND", depVnd, newW + newB,
                        "CANCEL_REFUND", $"Hoàn tạm giữ khi hủy phiên {swap.AsString("session_code")}",
                        BalanceKindOf(depBonus, depWallet));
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
        if (refundTx is not null) _sseBroker.Publish("payment", refundTx);
        return cancelled;
    }

    public int ExpireStaleSwaps(int timeoutMinutes = 10)
    {
        var cutoffIso = DateTime.UtcNow.AddMinutes(-timeoutMinutes).ToString("yyyy-MM-ddTHH:mm:ssZ", CultureInfo.InvariantCulture);
        var expiredSwaps = new List<Dictionary<string, object?>>();
        var commands = new List<Dictionary<string, object?>>();
        var refundTxs = new List<Dictionary<string, object?>>();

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

                    var depVnd = sw.AsLong("deposit_vnd");
                    if (depVnd > 0)
                    {
                        var depBonus = sw.AsLong("deposit_bonus_vnd");
                        var depWallet = sw.AsLong("deposit_wallet_vnd");
                        var u = _userRepo.GetById(sw.AsLong("user_id"));
                        if (u is not null)
                        {
                            var newW = u.AsLong("wallet_balance_vnd") + depWallet;
                            var newB = u.AsLong("bonus_balance_vnd") + depBonus;
                            _userRepo.UpdateBalances(u.AsLong("id"), newW, newB);
                            refundTxs.Add(_swapRepo.CreateTransaction(
                                $"TX-{CryptoHelper.RandomHex(4).ToUpperInvariant()}",
                                u.AsLong("id"), sw.AsLong("id"), "REFUND", depVnd, newW + newB,
                                "EXPIRE_REFUND", $"Hoàn tạm giữ phiên quá hạn {sw.AsString("session_code")}",
                                BalanceKindOf(depBonus, depWallet)));
                        }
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
        foreach (var tx in refundTxs) _sseBroker.Publish("payment", tx);
        return expiredSwaps.Count;
    }

    private Dictionary<string, object?> CreditWalletTx(
        long userId, long amountVnd, string txType, string paymentMethod,
        string description, string auditAction, bool toBonus = false, IDictionary<string, object?>? actor = null)
    {
        if (amountVnd is <= 0 or > 50_000_000)
            throw new AppException("Số tiền không hợp lệ (1đ - 50,000,000đ)", 400, "INVALID_AMOUNT");

        long newWallet = 0;
        long newBonus = 0;
        Dictionary<string, object?> tx = null!;
        lock (_db.SyncRoot)
        {
            var user = _userRepo.GetById(userId)
                ?? throw new AppException("Không tìm thấy tài khoản", 404, "USER_NOT_FOUND");
            var curWallet = user.AsLong("wallet_balance_vnd");
            var curBonus = user.AsLong("bonus_balance_vnd");
            newWallet = toBonus ? curWallet : curWallet + amountVnd;
            newBonus = toBonus ? curBonus + amountVnd : curBonus;

            var txCode = $"TX-{CryptoHelper.RandomHex(4).ToUpperInvariant()}";
            var actorId = actor is not null ? actor.AsNullableLong("id") : user.AsNullableLong("id");
            var actorName = actor is not null ? actor.AsString("username", "SYSTEM") : user.AsString("username");
            var kind = toBonus ? "BONUS" : "WALLET";

            _db.RunInTransaction(() =>
            {
                _userRepo.UpdateBalances(userId, newWallet, newBonus);
                tx = _swapRepo.CreateTransaction(txCode, userId, null, txType, amountVnd, newWallet + newBonus, paymentMethod, description, kind);
                _alertCmdRepo.AddAuditLog(
                    auditAction, "USER", user.AsString("username"),
                    new Dictionary<string, object?>
                    {
                        ["amount_vnd"] = amountVnd,
                        ["balance_kind"] = kind,
                        ["wallet_after_vnd"] = newWallet,
                        ["bonus_after_vnd"] = newBonus,
                        ["reason"] = description,
                    },
                    actorId, actorName);
            });
        }

        _sseBroker.Publish("payment", tx);
        return new Dictionary<string, object?>
        {
            ["wallet_balance_vnd"] = newWallet,
            ["bonus_balance_vnd"] = newBonus,
            ["total_balance_vnd"] = newWallet + newBonus,
            ["transaction"] = tx,
        };
    }

    public Dictionary<string, object?> TopupWallet(long userId, long amountVnd, string paymentMethod = "MOMO_QR")
    {
        var cleanMethod = string.IsNullOrWhiteSpace(paymentMethod) ? "MOMO_QR" : paymentMethod.Trim().ToUpperInvariant();
        if (RealTopupPaymentMethods.Contains(cleanMethod))
            return CreditWalletTx(userId, amountVnd, "TOPUP", cleanMethod, $"Nạp tiền ví SmartSwapEV qua {cleanMethod}", "WALLET_TOPUP", toBonus: false);

        var reason = cleanMethod switch
        {
            "FEEDBACK_REWARD" => "Tiền thưởng đánh giá ứng dụng",
            "DAILY_GIFT" => "Tiền thưởng Hộp quà Tri ân",
            "LOYALTY_REWARD" => "Quy đổi điểm Tri ân thành tiền thưởng",
            "REFERRAL_BONUS" => "Tiền thưởng giới thiệu bạn bè",
            "INIT_BONUS" or "WELCOME_BONUS" => "Tiền thưởng khởi tạo tài khoản SmartSwapEV",
            _ => "Cộng tiền thưởng SmartSwapEV",
        };
        return CreditWalletTx(userId, amountVnd, "BONUS", cleanMethod, reason, "BONUS_CREDIT", toBonus: true);
    }

    public Dictionary<string, object?> WithdrawWallet(
        long userId, long amountVnd, string bankName, string accountNumber, string accountHolder)
    {
        if (amountVnd is < 10_000 or > 50_000_000)
            throw new AppException("Số tiền rút phải từ 10.000đ đến 50.000.000đ", 400, "INVALID_WITHDRAW_AMOUNT");

        var cleanBank = (bankName ?? "").Trim();
        var cleanAcct = (accountNumber ?? "").Trim();
        var cleanHolder = (accountHolder ?? "").Trim().ToUpperInvariant();
        if (cleanBank.Length < 2 || cleanBank.Length > 60)
            throw new AppException("Vui lòng chọn hoặc nhập tên ngân hàng", 400, "INVALID_BANK_NAME");
        if (!BankAccountRegex().IsMatch(cleanAcct))
            throw new AppException("Số tài khoản ngân hàng không hợp lệ (6–24 ký tự)", 400, "INVALID_ACCOUNT_NUMBER");
        if (cleanHolder.Length < 2 || cleanHolder.Length > 80)
            throw new AppException("Vui lòng nhập tên chủ tài khoản", 400, "INVALID_ACCOUNT_HOLDER");

        long newWallet = 0;
        long bonusBal = 0;
        Dictionary<string, object?> tx = null!;
        lock (_db.SyncRoot)
        {
            var user = _userRepo.GetById(userId)
                ?? throw new AppException("Không tìm thấy tài khoản", 404, "USER_NOT_FOUND");
            var curWallet = user.AsLong("wallet_balance_vnd");
            bonusBal = user.AsLong("bonus_balance_vnd");
            if (curWallet < amountVnd)
                throw new AppException("Tiền ví không đủ để rút (Tiền thưởng chỉ dùng đổi pin, không thể rút về ngân hàng)", 400, "INSUFFICIENT_WALLET_BALANCE");

            newWallet = curWallet - amountVnd;
            var txCode = $"TX-{CryptoHelper.RandomHex(4).ToUpperInvariant()}";
            var desc = $"Rút tiền về {cleanBank} · STK {cleanAcct} ({cleanHolder})";

            _db.RunInTransaction(() =>
            {
                _userRepo.UpdateBalances(userId, newWallet, bonusBal);
                tx = _swapRepo.CreateTransaction(txCode, userId, null, "WITHDRAW", -amountVnd, newWallet + bonusBal, "BANK_WITHDRAW", desc, "WALLET");
                _alertCmdRepo.AddAuditLog(
                    "WALLET_WITHDRAW", "USER", user.AsString("username"),
                    new Dictionary<string, object?>
                    {
                        ["amount_vnd"] = amountVnd,
                        ["bank_name"] = cleanBank,
                        ["account_number"] = cleanAcct,
                        ["wallet_after_vnd"] = newWallet,
                    },
                    userId, user.AsString("username"));
            });
        }

        _sseBroker.Publish("payment", tx);
        return new Dictionary<string, object?>
        {
            ["wallet_balance_vnd"] = newWallet,
            ["bonus_balance_vnd"] = bonusBal,
            ["total_balance_vnd"] = newWallet + bonusBal,
            ["transaction"] = tx,
        };
    }

    public Dictionary<string, object?> AdminCreditWallet(
        long userId, long amountVnd, string? reason, IDictionary<string, object?> actor, string balanceKind = "BONUS")
    {
        var toBonus = !string.Equals(balanceKind?.Trim(), "WALLET", StringComparison.OrdinalIgnoreCase);
        var defaultDesc = toBonus
            ? $"Cộng tiền thưởng từ quản trị viên ({actor.AsString("username")})"
            : $"Hoàn tiền ví từ quản trị viên ({actor.AsString("username")})";
        var desc = string.IsNullOrWhiteSpace(reason) ? defaultDesc : reason.Trim();
        return toBonus
            ? CreditWalletTx(userId, amountVnd, "BONUS", "ADMIN_BONUS", desc, "ADMIN_BONUS_CREDIT", toBonus: true, actor)
            : CreditWalletTx(userId, amountVnd, "REFUND", "ADMIN_REFUND", desc, "ADMIN_WALLET_REFUND", toBonus: false, actor);
    }
}
