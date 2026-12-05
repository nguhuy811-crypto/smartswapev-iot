using SmartSwapEV.Core.Database;
using SmartSwapEV.Core.Domain;
using SmartSwapEV.Core.Security;

namespace SmartSwapEV.Core.Repositories;

/// <summary>
/// Data access repository for battery swap sessions and wallet transactions.
/// </summary>
public sealed class SwapPaymentRepository
{
    private const string BaseSwapSelect = """
        SELECT sw.*,
               u.username, u.full_name, u.vehicle_plate,
               st.station_code, st.name AS station_name,
               rs.slot_number AS return_slot_number,
               ds.slot_number AS dispense_slot_number,
               rb.battery_uid AS returned_battery_uid,
               dbat.battery_uid AS dispensed_battery_uid
        FROM swap_sessions sw
        JOIN users u ON sw.user_id = u.id
        JOIN stations st ON sw.station_id = st.id
        LEFT JOIN slots rs ON sw.return_slot_id = rs.id
        LEFT JOIN slots ds ON sw.dispense_slot_id = ds.id
        LEFT JOIN batteries rb ON sw.returned_battery_id = rb.id
        LEFT JOIN batteries dbat ON sw.dispensed_battery_id = dbat.id
        """;

    private static readonly HashSet<string> AllowedSwapKeys = new(StringComparer.Ordinal)
    {
        "state", "return_soc", "dispense_soc", "energy_delta_wh", "fee_vnd",
        "deposit_vnd", "deposit_bonus_vnd", "deposit_wallet_vnd", "rejection_reason", "completed_at",
    };

    private readonly SqliteDatabase _db;

    public SwapPaymentRepository(SqliteDatabase db) => _db = db;

    public Dictionary<string, object?> CreateSwapSession(
        string sessionCode, long userId, long stationId, string authMethod, string? qrToken,
        string state, long returnSlotId, long dispenseSlotId, long returnedBatteryId,
        long dispensedBatteryId, double returnSoc, double dispenseSoc,
        long depositVnd = 0, long depositBonusVnd = 0, long depositWalletVnd = 0)
    {
        var now = CryptoHelper.UtcNowIso();
        lock (_db.SyncRoot)
        {
            var id = _db.ExecuteInsert(
                """
                INSERT INTO swap_sessions (
                    session_code, user_id, station_id, auth_method, qr_token, state,
                    return_slot_id, dispense_slot_id, returned_battery_id, dispensed_battery_id,
                    return_soc, dispense_soc, energy_delta_wh, fee_vnd,
                    deposit_vnd, deposit_bonus_vnd, deposit_wallet_vnd, rejection_reason,
                    created_at, updated_at
                ) VALUES (@p0, @p1, @p2, @p3, @p4, @p5, @p6, @p7, @p8, @p9, @p10, @p11, 0.0, 0, @p12, @p13, @p14, '', @p15, @p15)
                """,
                sessionCode, userId, stationId, authMethod, qrToken, state,
                returnSlotId, dispenseSlotId, returnedBatteryId, dispensedBatteryId,
                returnSoc, dispenseSoc, depositVnd, depositBonusVnd, depositWalletVnd, now);
            return GetSwapById(id)!;
        }
    }

    public Dictionary<string, object?>? GetSwapById(long swapId) =>
        _db.QueryOne(BaseSwapSelect + " WHERE sw.id = @p0", swapId);

    public Dictionary<string, object?>? GetSwapByCodeOrId(string identifier) =>
        long.TryParse(identifier, out var id)
            ? _db.QueryOne(BaseSwapSelect + " WHERE sw.id = @p0", id)
            : _db.QueryOne(BaseSwapSelect + " WHERE sw.session_code = @p0", identifier);

    public Dictionary<string, object?>? GetActiveSwapForUser(long userId) =>
        _db.QueryOne(
            BaseSwapSelect + " WHERE sw.user_id = @p0 AND sw.state IN ('INITIATED','AWAITING_RETURN','BMS_CHECKING','DISPENSING') ORDER BY sw.id DESC LIMIT 1",
            userId);

    public Dictionary<string, object?>? GetActiveSwapForStation(long stationId) =>
        _db.QueryOne(
            BaseSwapSelect + " WHERE sw.station_id = @p0 AND sw.state IN ('INITIATED','AWAITING_RETURN','BMS_CHECKING','DISPENSING') ORDER BY sw.id DESC LIMIT 1",
            stationId);

    public List<Dictionary<string, object?>> ListSwaps(long? userId = null, int limit = 50) =>
        userId.HasValue
            ? _db.QueryList(BaseSwapSelect + " WHERE sw.user_id = @p0 ORDER BY sw.id DESC LIMIT @p1", userId.Value, limit)
            : _db.QueryList(BaseSwapSelect + " ORDER BY sw.id DESC LIMIT @p0", limit);

    public List<Dictionary<string, object?>> ListStalePendingSwaps(string cutoffIso) =>
        _db.QueryList(
            BaseSwapSelect + " WHERE sw.state IN ('INITIATED','AWAITING_RETURN') AND sw.updated_at < @p0 ORDER BY sw.id ASC",
            cutoffIso);

    public Dictionary<string, object?>? UpdateSwap(long swapId, IDictionary<string, object?> updates)
    {
        lock (_db.SyncRoot)
        {
            var fields = new List<string>();
            var args = new List<object?>();
            foreach (var (key, val) in updates)
            {
                if (!AllowedSwapKeys.Contains(key)) continue;
                fields.Add($"{key} = @p{args.Count}");
                args.Add(val);
            }
            fields.Add($"updated_at = @p{args.Count}");
            args.Add(CryptoHelper.UtcNowIso());
            args.Add(swapId);
            _db.Execute($"UPDATE swap_sessions SET {string.Join(", ", fields)} WHERE id = @p{args.Count - 1}", args.ToArray());
            return GetSwapById(swapId);
        }
    }

    public Dictionary<string, object?> CreateTransaction(
        string txCode, long userId, long? swapSessionId, string txType,
        long amountVnd, long balanceAfterVnd, string paymentMethod, string description, string balanceKind = "WALLET")
    {
        lock (_db.SyncRoot)
        {
            var id = _db.ExecuteInsert(
                """
                INSERT INTO transactions (tx_code, user_id, swap_session_id, tx_type, balance_kind, amount_vnd, balance_after_vnd, payment_method, description, created_at)
                VALUES (@p0, @p1, @p2, @p3, @p4, @p5, @p6, @p7, @p8, @p9)
                """,
                txCode, userId, swapSessionId, txType, balanceKind, amountVnd, balanceAfterVnd, paymentMethod, description, CryptoHelper.UtcNowIso());
            return _db.QueryOne("SELECT * FROM transactions WHERE id = @p0", id)!;
        }
    }

    public List<Dictionary<string, object?>> ListTransactions(long? userId = null, int limit = 50) =>
        userId.HasValue
            ? _db.QueryList(
                """
                SELECT t.*, u.username, sw.session_code
                FROM transactions t JOIN users u ON t.user_id = u.id LEFT JOIN swap_sessions sw ON t.swap_session_id = sw.id
                WHERE t.user_id = @p0 ORDER BY t.id DESC LIMIT @p1
                """,
                userId.Value, limit)
            : _db.QueryList(
                """
                SELECT t.*, u.username, sw.session_code
                FROM transactions t JOIN users u ON t.user_id = u.id LEFT JOIN swap_sessions sw ON t.swap_session_id = sw.id
                ORDER BY t.id DESC LIMIT @p0
                """,
                limit);

    public (long Swaps, double EnergyWh, long SpentVnd, Dictionary<string, long> Daily) GetUserStats(long userId, string sinceDate)
    {
        lock (_db.SyncRoot)
        {
            var row = _db.QueryOne(
                """
                SELECT COUNT(*) AS swaps,
                       COALESCE(SUM(energy_delta_wh), 0) AS energy_wh,
                       COALESCE(SUM(fee_vnd), 0) AS spent_vnd
                FROM swap_sessions WHERE user_id = @p0 AND state = 'COMPLETED'
                """,
                userId)!;

            var dailyRows = _db.QueryList(
                """
                SELECT substr(COALESCE(completed_at, updated_at), 1, 10) AS day, COALESCE(SUM(fee_vnd), 0) AS spent
                FROM swap_sessions
                WHERE user_id = @p0 AND state = 'COMPLETED' AND substr(COALESCE(completed_at, updated_at), 1, 10) >= @p1
                GROUP BY day
                """,
                userId, sinceDate);

            var daily = new Dictionary<string, long>(StringComparer.Ordinal);
            foreach (var r in dailyRows)
                daily[r.AsString("day")] = r.AsLong("spent");

            return (row.AsLong("swaps"), row.AsDouble("energy_wh"), row.AsLong("spent_vnd"), daily);
        }
    }
}
