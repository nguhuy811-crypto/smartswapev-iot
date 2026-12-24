using SmartSwapEV.Core.Config;
using SmartSwapEV.Core.Database;
using SmartSwapEV.Core.Domain;
using SmartSwapEV.Core.Security;

namespace SmartSwapEV.Core.Repositories;

/// <summary>
/// Data access repository for users, rider wallets, and biometric device credentials.
/// </summary>
public sealed class UserRepository
{
    private readonly SqliteDatabase _db;

    public UserRepository(SqliteDatabase db) => _db = db;

    private static Dictionary<string, object?>? PublicUser(Dictionary<string, object?>? row)
    {
        if (row is null) return null;
        var d = new Dictionary<string, object?>(row, StringComparer.Ordinal);
        d.Remove("password_hash");
        return d;
    }

    public Dictionary<string, object?>? GetByUsername(string username) =>
        _db.QueryOne("SELECT * FROM users WHERE username = @p0", username);

    public Dictionary<string, object?>? GetByIdentifier(string identifier)
    {
        var ident = (identifier ?? "").Trim();
        if (ident.Length == 0) return null;
        var phone = CryptoHelper.NormalizePhone(ident);
        if (string.IsNullOrEmpty(phone)) phone = "\0";
        return _db.QueryOne(
            "SELECT * FROM users WHERE username = @p0 OR LOWER(email) = LOWER(@p0) OR phone = @p1 LIMIT 1",
            ident, phone);
    }

    public Dictionary<string, object?>? GetById(long userId) =>
        PublicUser(_db.QueryOne("SELECT * FROM users WHERE id = @p0", userId));

    public Dictionary<string, object?>? GetByRfid(string rfidUid) =>
        PublicUser(_db.QueryOne("SELECT * FROM users WHERE UPPER(rfid_uid) = UPPER(@p0)", rfidUid.Trim()));

    public bool PhoneTaken(string phone, long? excludeUserId = null) =>
        _db.QueryOne("SELECT id FROM users WHERE phone = @p0 AND id != @p1", phone, excludeUserId ?? -1) is not null;

    public bool EmailTaken(string email, long? excludeUserId = null) =>
        _db.QueryOne("SELECT id FROM users WHERE LOWER(email) = LOWER(@p0) AND id != @p1", email, excludeUserId ?? -1) is not null;

    public void UpdateWalletBalance(long userId, long newBalanceVnd) =>
        _db.Execute("UPDATE users SET wallet_balance_vnd = @p0 WHERE id = @p1", newBalanceVnd, userId);

    public void UpdateBalances(long userId, long walletBalanceVnd, long bonusBalanceVnd) =>
        _db.Execute(
            "UPDATE users SET wallet_balance_vnd = @p0, bonus_balance_vnd = @p1 WHERE id = @p2",
            walletBalanceVnd, bonusBalanceVnd, userId);

    public void UpdatePasswordHash(long userId, string passwordHash) =>
        _db.Execute("UPDATE users SET password_hash = @p0 WHERE id = @p1", passwordHash, userId);

    public Dictionary<string, object?>? UpdateProfile(long userId, string fullName, string phone, string email, string vehiclePlate)
    {
        lock (_db.SyncRoot)
        {
            _db.Execute(
                "UPDATE users SET full_name = @p0, phone = @p1, email = @p2, vehicle_plate = @p3 WHERE id = @p4",
                fullName, phone, email, vehiclePlate, userId);
            return GetById(userId);
        }
    }

    public Dictionary<string, object?> CreateRider(
        string fullName, string phone, string email, string passwordHash, string vehiclePlate, string batteryUid)
    {
        var now = CryptoHelper.UtcNowIso();
        long userId = 0;
        _db.RunInTransaction(() =>
        {
            var rfidUid = CryptoHelper.RandomHex(4).ToUpperInvariant();
            userId = _db.ExecuteInsert(
                """
                INSERT INTO users (username, password_hash, full_name, role, rfid_uid, email, phone, vehicle_plate, wallet_balance_vnd, bonus_balance_vnd, battery_registered_once, created_at)
                VALUES (@p0, @p1, @p2, 'RIDER', @p3, @p4, @p0, @p5, 0, 0, 1, @p6)
                """,
                phone, passwordHash, fullName, rfidUid, email, vehiclePlate, now);

            var batId = _db.ExecuteInsert(
                """
                INSERT INTO batteries (
                    battery_uid, model_code, capacity_wh, nominal_voltage_v, soc, soh,
                    voltage_v, current_a, temp_c, cell_delta_mv, cycle_count, bms_status,
                    holder_type, holder_user_id, last_user_id, updated_at
                ) VALUES (@p0, 'LFP-60V30Ah', @p1, 60.0, 35.0, 97.0, 61.5, 0.0, 30.0, 15.0, 12, 'OK', 'USER', @p2, @p2, @p3)
                """,
                batteryUid, AppSettings.DefaultBatteryCapacityWh, userId, now);

            _db.Execute(
                """
                INSERT INTO battery_history (
                    battery_id, battery_uid, user_id, action, soc, soh, temp_c, cell_delta_mv, bms_status, note, created_at
                ) VALUES (@p0, @p1, @p2, 'REGISTERED', 35.0, 97.0, 30.0, 15.0, 'OK', 'Đăng ký mã pin lần đầu khi tạo tài khoản', @p3)
                """,
                batId, batteryUid, userId, now);

            _db.Execute(
                """
                INSERT INTO audit_logs (actor_user_id, actor_username, action, target_type, target_id, detail_json, created_at)
                VALUES (@p0, @p1, 'USER_REGISTERED', 'USER', @p1, @p2, @p3)
                """,
                userId, phone, CryptoHelper.JsonSerialize(new Dictionary<string, object?> { ["email"] = email, ["plate"] = vehiclePlate, ["battery_uid"] = batteryUid }), now);
        });
        return GetById(userId)!;
    }

    public Dictionary<string, object?> RegisterBatteryOnce(long userId, string batteryUid)
    {
        var now = CryptoHelper.UtcNowIso();
        lock (_db.SyncRoot)
        {
            var user = GetById(userId)
                ?? throw new AppException("Không tìm thấy tài khoản", 404, "USER_NOT_FOUND");
            if (user.AsBool("battery_registered_once"))
                throw new AppException("Tài khoản đã thực hiện đăng ký mã pin ban đầu (chỉ được nhập 1 lần)", 409, "BATTERY_ALREADY_REGISTERED");
            if (_db.QueryOne("SELECT 1 AS x FROM batteries WHERE UPPER(battery_uid) = UPPER(@p0)", batteryUid) is not null)
                throw new AppException("Mã số pin này đã tồn tại trong hệ thống", 409, "BATTERY_UID_EXISTS");

            long batId = 0;
            _db.RunInTransaction(() =>
            {
                batId = _db.ExecuteInsert(
                    """
                    INSERT INTO batteries (
                        battery_uid, model_code, capacity_wh, nominal_voltage_v, soc, soh,
                        voltage_v, current_a, temp_c, cell_delta_mv, cycle_count, bms_status,
                        holder_type, holder_user_id, last_user_id, updated_at
                    ) VALUES (@p0, 'LFP-60V30Ah', @p1, 60.0, 35.0, 97.0, 61.5, 0.0, 30.0, 15.0, 12, 'OK', 'USER', @p2, @p2, @p3)
                    """,
                    batteryUid, AppSettings.DefaultBatteryCapacityWh, userId, now);

                _db.Execute("UPDATE users SET battery_registered_once = 1 WHERE id = @p0", userId);

                _db.Execute(
                    """
                    INSERT INTO battery_history (
                        battery_id, battery_uid, user_id, action, soc, soh, temp_c, cell_delta_mv, bms_status, note, created_at
                    ) VALUES (@p0, @p1, @p2, 'REGISTERED', 35.0, 97.0, 30.0, 15.0, 'OK', 'Đăng ký mã pin lần đầu', @p3)
                    """,
                    batId, batteryUid, userId, now);

                _db.Execute(
                    """
                    INSERT INTO audit_logs (actor_user_id, actor_username, action, target_type, target_id, detail_json, created_at)
                    VALUES (@p0, @p1, 'REGISTER_BATTERY_ONCE', 'BATTERY', @p2, @p3, @p4)
                    """,
                    userId, user.AsString("username"), batteryUid, CryptoHelper.JsonSerialize(new Dictionary<string, object?> { ["battery_uid"] = batteryUid }), now);
            });
            return _db.QueryOne("SELECT * FROM batteries WHERE id = @p0", batId)!;
        }
    }

    public Dictionary<string, object?> AddBiometric(long userId, string credentialId, string deviceName, string method, string secretHash)
    {
        lock (_db.SyncRoot)
        {
            _db.Execute("DELETE FROM biometric_credentials WHERE credential_id = @p0", credentialId);
            var id = _db.ExecuteInsert(
                """
                INSERT INTO biometric_credentials (user_id, credential_id, device_name, method, secret_hash, created_at)
                VALUES (@p0, @p1, @p2, @p3, @p4, @p5)
                """,
                userId, credentialId, deviceName, method, secretHash, CryptoHelper.UtcNowIso());
            return _db.QueryOne("SELECT * FROM biometric_credentials WHERE id = @p0", id)!;
        }
    }

    public Dictionary<string, object?>? GetBiometric(string credentialId) =>
        _db.QueryOne("SELECT * FROM biometric_credentials WHERE credential_id = @p0", credentialId);

    public void TouchBiometric(string credentialId) =>
        _db.Execute("UPDATE biometric_credentials SET last_used_at = @p0 WHERE credential_id = @p1", CryptoHelper.UtcNowIso(), credentialId);

    public List<Dictionary<string, object?>> ListBiometric(long userId) =>
        _db.QueryList(
            "SELECT id, credential_id, device_name, method, created_at, last_used_at FROM biometric_credentials WHERE user_id = @p0 ORDER BY id DESC",
            userId);

    public int DeleteBiometric(long userId, string? credentialId = null) =>
        !string.IsNullOrEmpty(credentialId)
            ? _db.Execute("DELETE FROM biometric_credentials WHERE user_id = @p0 AND credential_id = @p1", userId, credentialId)
            : _db.Execute("DELETE FROM biometric_credentials WHERE user_id = @p0", userId);

    public List<Dictionary<string, object?>> ListRidersWithStats() =>
        _db.QueryList(
            """
            SELECT u.id, u.username, u.full_name, u.phone, u.email, u.vehicle_plate,
                   u.rfid_uid, u.wallet_balance_vnd, u.bonus_balance_vnd, u.battery_registered_once, u.created_at,
                   b.battery_uid AS active_battery_uid,
                   b.soc AS active_battery_soc,
                   b.bms_status AS active_battery_bms,
                   COALESCE((
                       SELECT COUNT(*) FROM swap_sessions sw
                       WHERE sw.user_id = u.id AND sw.state = 'COMPLETED'
                   ), 0) AS completed_swaps,
                   COALESCE((
                       SELECT SUM(sw.fee_vnd) FROM swap_sessions sw
                       WHERE sw.user_id = u.id AND sw.state = 'COMPLETED'
                   ), 0) AS total_spent_vnd
            FROM users u
            LEFT JOIN batteries b ON b.holder_user_id = u.id AND b.holder_type = 'USER'
            WHERE u.role = 'RIDER'
            ORDER BY u.id ASC
            """);

    public Dictionary<string, object?> DeleteRiders(IReadOnlyList<long> userIds, IDictionary<string, object?> actor)
    {
        var ids = userIds.Where(id => id > 0).Distinct().ToList();
        if (ids.Count == 0)
            throw new AppException("Vui lòng chọn ít nhất 1 tài khoản để xóa", 400, "NO_USERS_SELECTED");

        var now = CryptoHelper.UtcNowIso();
        var deletedIds = new List<long>();
        var deletedUsernames = new List<string>();
        var returnedToStock = new List<string>();
        var removedBatteries = new List<string>();

        lock (_db.SyncRoot)
        {
            var targets = new List<Dictionary<string, object?>>();
            foreach (var uid in ids)
            {
                var u = _db.QueryOne("SELECT id, username, full_name, role, phone FROM users WHERE id = @p0", uid);
                if (u is null) continue;
                if (u.AsString("role") != UserRoles.Rider || uid == actor.AsLong("id"))
                    throw new AppException("Không thể xóa tài khoản quản trị viên", 400, "CANNOT_DELETE_ADMIN");
                targets.Add(u);
            }

            if (targets.Count == 0)
                throw new AppException("Không tìm thấy tài khoản khách hàng cần xóa", 404, "USER_NOT_FOUND");

            _db.RunInTransaction(() =>
            {
                foreach (var u in targets)
                {
                    var uid = u.AsLong("id");

                    // 1. Giải phóng các ngăn tủ đang được giữ chỗ bởi phiên đổi pin chưa hoàn tất của tài khoản này
                    var activeSwaps = _db.QueryList(
                        "SELECT id FROM swap_sessions WHERE user_id = @p0 AND state IN ('AWAITING_RETURN', 'DISPENSING')",
                        uid);
                    foreach (var sw in activeSwaps)
                    {
                        var swId = sw.AsLong("id");
                        _db.Execute(
                            """
                            UPDATE slots
                            SET status = CASE WHEN battery_id IS NOT NULL THEN 'READY' ELSE 'EMPTY' END,
                                reserved_for_session_id = NULL,
                                lock_engaged = 1,
                                door_closed = 1,
                                updated_at = @p0
                            WHERE reserved_for_session_id = @p1
                            """,
                            now, swId);
                    }

                    // 2. Xử lý pin đang nằm trên xe của tài khoản bị xóa
                    var heldBats = _db.QueryList(
                        "SELECT id, battery_uid FROM batteries WHERE holder_user_id = @p0 AND holder_type = 'USER'",
                        uid);
                    foreach (var bat in heldBats)
                    {
                        var bid = bat.AsLong("id");
                        var buid = bat.AsString("battery_uid");
                        var inSlot = _db.QueryOne("SELECT 1 AS x FROM slots WHERE battery_id = @p0", bid) is not null;
                        var inSwaps = _db.QueryOne(
                            "SELECT 1 AS x FROM swap_sessions WHERE (dispensed_battery_id = @p0 OR returned_battery_id = @p0) AND (user_id != @p1 OR state = 'COMPLETED')",
                            bid, uid) is not null;
                        var isCoreSeed = buid.StartsWith("BAT-LFP-0", StringComparison.OrdinalIgnoreCase)
                            && int.TryParse(buid["BAT-LFP-".Length..], out var num)
                            && num is >= 1 and <= 12;

                        if (inSlot || inSwaps || isCoreSeed)
                        {
                            _db.Execute(
                                "UPDATE batteries SET holder_type = 'STOCK', holder_user_id = NULL, updated_at = @p0 WHERE id = @p1",
                                now, bid);
                            returnedToStock.Add(buid);
                        }
                        else
                        {
                            _db.Execute("DELETE FROM batteries WHERE id = @p0", bid);
                            removedBatteries.Add(buid);
                        }
                    }

                    // 3. Xóa tài khoản khách (CASCADE phiên đổi, giao dịch, đánh giá, vân tay, điểm thưởng; giữ lịch sử pin)
                    _db.Execute("DELETE FROM users WHERE id = @p0 AND role = 'RIDER'", uid);
                    deletedIds.Add(uid);
                    deletedUsernames.Add(u.AsString("username"));
                }

                _db.Execute(
                    """
                    INSERT INTO audit_logs (actor_user_id, actor_username, action, target_type, target_id, detail_json, created_at)
                    VALUES (@p0, @p1, 'ADMIN_DELETE_USERS', 'USER', @p2, @p3, @p4)
                    """,
                    actor.AsNullableLong("id"),
                    actor.AsString("username", "ADMIN"),
                    $"{deletedIds.Count} accounts",
                    CryptoHelper.JsonSerialize(new Dictionary<string, object?>
                    {
                        ["deleted_count"] = deletedIds.Count,
                        ["usernames"] = string.Join(", ", deletedUsernames.Take(5)),
                        ["returned_to_stock"] = returnedToStock,
                        ["removed_batteries"] = removedBatteries,
                    }),
                    now);
            });
        }

        return new Dictionary<string, object?>
        {
            ["deleted_count"] = deletedIds.Count,
            ["deleted_ids"] = deletedIds,
            ["deleted_usernames"] = deletedUsernames,
            ["returned_to_stock"] = returnedToStock,
            ["removed_batteries"] = removedBatteries,
        };
    }
}
