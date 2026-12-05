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
        string fullName, string phone, string email, string passwordHash, string vehiclePlate, long welcomeBonusVnd)
    {
        var now = CryptoHelper.UtcNowIso();
        long userId = 0;
        _db.RunInTransaction(() =>
        {
            var rfidUid = CryptoHelper.RandomHex(4).ToUpperInvariant();
            userId = _db.ExecuteInsert(
                """
                INSERT INTO users (username, password_hash, full_name, role, rfid_uid, email, phone, vehicle_plate, wallet_balance_vnd, created_at)
                VALUES (@p0, @p1, @p2, 'RIDER', @p3, @p4, @p0, @p5, @p6, @p7)
                """,
                phone, passwordHash, fullName, rfidUid, email, vehiclePlate, welcomeBonusVnd, now);

            var seq = _db.QueryScalar<long>("SELECT COUNT(*) FROM batteries") + 1;
            while (_db.QueryOne("SELECT 1 AS x FROM batteries WHERE battery_uid = @p0", $"BAT-LFP-{seq:000}") is not null)
                seq++;

            _db.Execute(
                """
                INSERT INTO batteries (
                    battery_uid, model_code, capacity_wh, nominal_voltage_v, soc, soh,
                    voltage_v, current_a, temp_c, cell_delta_mv, cycle_count, bms_status,
                    holder_type, holder_user_id, updated_at
                ) VALUES (@p0, 'LFP-60V30Ah', @p1, 60.0, 35.0, 97.0, 61.5, 0.0, 30.0, 15.0, 12, 'OK', 'USER', @p2, @p3)
                """,
                $"BAT-LFP-{seq:000}", AppSettings.DefaultBatteryCapacityWh, userId, now);

            if (welcomeBonusVnd > 0)
            {
                _db.Execute(
                    """
                    INSERT INTO transactions (tx_code, user_id, swap_session_id, tx_type, amount_vnd, balance_after_vnd, payment_method, description, created_at)
                    VALUES (@p0, @p1, NULL, 'TOPUP', @p2, @p2, 'WELCOME_BONUS', 'Quà tặng chào mừng thành viên mới SmartSwapEV', @p3)
                    """,
                    $"TX-{CryptoHelper.RandomHex(4).ToUpperInvariant()}", userId, welcomeBonusVnd, now);
            }

            _db.Execute(
                """
                INSERT INTO audit_logs (actor_user_id, actor_username, action, target_type, target_id, detail_json, created_at)
                VALUES (@p0, @p1, 'USER_REGISTERED', 'USER', @p1, @p2, @p3)
                """,
                userId, phone, CryptoHelper.JsonSerialize(new Dictionary<string, object?> { ["email"] = email, ["plate"] = vehiclePlate }), now);
        });
        return GetById(userId)!;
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
                   u.rfid_uid, u.wallet_balance_vnd, u.created_at,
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
}
