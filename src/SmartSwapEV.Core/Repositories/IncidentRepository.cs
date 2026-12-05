using System.Text.Json;
using SmartSwapEV.Core.Database;
using SmartSwapEV.Core.Domain;
using SmartSwapEV.Core.Security;

namespace SmartSwapEV.Core.Repositories;

/// <summary>
/// Data access repository for incidents, notices, promos, user loyalty, 1-time feedback, and settings.
/// </summary>
public sealed class IncidentRepository
{
    private const string BaseIncidentSelect = "SELECT i.*, s.station_code FROM incidents i JOIN stations s ON i.station_id = s.id";

    private readonly SqliteDatabase _db;

    public IncidentRepository(SqliteDatabase db) => _db = db;

    private static Dictionary<string, object?> DecodeIncident(Dictionary<string, object?> row)
    {
        var stepsJson = row.AsString("steps_json", "[]");
        var logJson = row.AsString("log_json", "[]");
        row.Remove("steps_json");
        row.Remove("log_json");
        row["steps"] = JsonSerializer.Deserialize<List<Dictionary<string, object?>>>(stepsJson) ?? new();
        row["log"] = JsonSerializer.Deserialize<List<Dictionary<string, object?>>>(logJson) ?? new();
        row["auto_mode"] = row.AsBool("auto_mode");
        return row;
    }

    public Dictionary<string, object?> Create(
        long stationId, string playbookId, string title, string severity,
        int? slotNumber, long? alertId, List<Dictionary<string, object?>> steps, bool autoMode)
    {
        lock (_db.SyncRoot)
        {
            var id = _db.ExecuteInsert(
                """
                INSERT INTO incidents (station_id, playbook_id, title, severity, slot_number,
                                       alert_id, status, auto_mode, steps_json, log_json, created_at)
                VALUES (@p0, @p1, @p2, @p3, @p4, @p5, 'OPEN', @p6, @p7, '[]', @p8)
                """,
                stationId, playbookId, title, severity, slotNumber, alertId,
                autoMode ? 1L : 0L, CryptoHelper.JsonSerialize(steps), CryptoHelper.UtcNowIso());
            return Get(id)!;
        }
    }

    public Dictionary<string, object?>? Get(long incidentId)
    {
        var row = _db.QueryOne(BaseIncidentSelect + " WHERE i.id = @p0", incidentId);
        return row is null ? null : DecodeIncident(row);
    }

    public Dictionary<string, object?>? FindOpen(long stationId, string playbookId, int? slotNumber)
    {
        var row = _db.QueryOne(
            BaseIncidentSelect +
            " WHERE i.station_id = @p0 AND i.playbook_id = @p1 AND i.status = 'OPEN' AND COALESCE(i.slot_number, -1) = COALESCE(@p2, -1) ORDER BY i.id DESC LIMIT 1",
            stationId, playbookId, slotNumber);
        return row is null ? null : DecodeIncident(row);
    }

    public List<Dictionary<string, object?>> List(int limit = 20) =>
        _db.QueryList(BaseIncidentSelect + " ORDER BY (i.status = 'OPEN') DESC, i.id DESC LIMIT @p0", limit)
           .Select(DecodeIncident).ToList();

    public List<Dictionary<string, object?>> ListOpenAuto() =>
        _db.QueryList(BaseIncidentSelect + " WHERE i.status = 'OPEN' AND i.auto_mode = 1 ORDER BY i.id ASC")
           .Select(DecodeIncident).ToList();

    public Dictionary<string, object?> Save(Dictionary<string, object?> inc)
    {
        lock (_db.SyncRoot)
        {
            var logList = (inc["log"] as List<Dictionary<string, object?>>) ?? new();
            if (logList.Count > 40)
                logList = logList.Skip(logList.Count - 40).ToList();

            inc.TryGetValue("resolved_at", out var resolvedAt);
            _db.Execute(
                "UPDATE incidents SET steps_json = @p0, log_json = @p1, status = @p2, auto_mode = @p3, resolved_at = @p4 WHERE id = @p5",
                CryptoHelper.JsonSerialize(inc["steps"]),
                CryptoHelper.JsonSerialize(logList),
                inc.AsString("status"),
                inc.AsBool("auto_mode") ? 1L : 0L,
                resolvedAt,
                inc.AsLong("id"));
            return Get(inc.AsLong("id"))!;
        }
    }

    // ---- Notices ----
    private static Dictionary<string, object?> DecodeNotice(Dictionary<string, object?> row)
    {
        row["active"] = row.AsBool("active");
        return row;
    }

    public Dictionary<string, object?> CreateNotice(
        string title, string message, string level = "info", string? stationCode = null,
        string source = "ADMIN", long? incidentId = null, string createdBy = "SYSTEM")
    {
        lock (_db.SyncRoot)
        {
            var id = _db.ExecuteInsert(
                """
                INSERT INTO notices (station_code, level, title, message, source, incident_id, active, created_by, created_at)
                VALUES (@p0, @p1, @p2, @p3, @p4, @p5, 1, @p6, @p7)
                """,
                stationCode, level, title, message, source, incidentId, createdBy, CryptoHelper.UtcNowIso());
            return GetNotice(id)!;
        }
    }

    public Dictionary<string, object?>? GetNotice(long noticeId)
    {
        var r = _db.QueryOne("SELECT * FROM notices WHERE id = @p0", noticeId);
        return r is null ? null : DecodeNotice(r);
    }

    public List<Dictionary<string, object?>> ListNotices(bool activeOnly = true, int limit = 30)
    {
        var sql = "SELECT * FROM notices" + (activeOnly ? " WHERE active = 1" : "") + " ORDER BY id DESC LIMIT @p0";
        return _db.QueryList(sql, limit).Select(DecodeNotice).ToList();
    }

    public Dictionary<string, object?>? EndNotice(long noticeId)
    {
        lock (_db.SyncRoot)
        {
            _db.Execute("UPDATE notices SET active = 0, ended_at = @p0 WHERE id = @p1 AND active = 1", CryptoHelper.UtcNowIso(), noticeId);
            return GetNotice(noticeId);
        }
    }

    public int EndNoticesForIncident(long incidentId) =>
        _db.Execute("UPDATE notices SET active = 0, ended_at = @p0 WHERE incident_id = @p1 AND active = 1", CryptoHelper.UtcNowIso(), incidentId);

    public int EndNoticesForStation(string stationCode) =>
        _db.Execute(
            "UPDATE notices SET active = 0, ended_at = @p0 WHERE station_code = @p1 AND source IN ('INCIDENT', 'SCENARIO') AND active = 1",
            CryptoHelper.UtcNowIso(), stationCode);

    // ---- Promos ----
    private static Dictionary<string, object?> DecodePromo(Dictionary<string, object?> r) => new()
    {
        ["code"] = r.AsString("code"),
        ["title"] = r.AsString("title"),
        ["desc"] = r.AsString("description"),
        ["type"] = r.AsString("promo_type"),
        ["value"] = r.AsLong("value"),
        ["max"] = r.AsLong("max_discount_vnd"),
        ["tag"] = r.AsString("tag"),
        ["builtin"] = r.AsBool("builtin"),
        ["created_at"] = r.AsString("created_at"),
    };

    public List<Dictionary<string, object?>> ListPromos() =>
        _db.QueryList("SELECT * FROM promos ORDER BY builtin ASC, created_at DESC").Select(DecodePromo).ToList();

    public Dictionary<string, object?>? GetPromo(string? code)
    {
        var clean = (code ?? "").Trim().ToUpperInvariant();
        if (clean.Length == 0) return null;
        var r = _db.QueryOne("SELECT * FROM promos WHERE code = @p0", clean);
        return r is null ? null : DecodePromo(r);
    }

    public Dictionary<string, object?> UpsertPromo(
        string code, string title, string desc, string promoType, long value, long maxVal,
        string tag = "Mới", bool builtin = false)
    {
        var clean = code.Trim().ToUpperInvariant();
        var now = CryptoHelper.UtcNowIso();
        lock (_db.SyncRoot)
        {
            _db.Execute(
                """
                INSERT INTO promos (code, title, description, promo_type, value, max_discount_vnd, tag, builtin, created_at)
                VALUES (@p0, @p1, @p2, @p3, @p4, @p5, @p6, @p7, @p8)
                ON CONFLICT(code) DO UPDATE SET
                    title = excluded.title,
                    description = excluded.description,
                    promo_type = excluded.promo_type,
                    value = excluded.value,
                    max_discount_vnd = excluded.max_discount_vnd,
                    tag = excluded.tag,
                    created_at = excluded.created_at
                """,
                clean, title, desc, promoType, value, maxVal, tag, builtin ? 1L : 0L, now);
            return GetPromo(clean)!;
        }
    }

    public bool DeletePromo(string? code)
    {
        var clean = (code ?? "").Trim().ToUpperInvariant();
        return _db.Execute("DELETE FROM promos WHERE code = @p0", clean) > 0;
    }

    // ---- Loyalty (per-user points, check-in streak, claimed/used vouchers) ----
    private static Dictionary<string, string> MakeVoucherClaim(DateTime claimedUtc)
    {
        var c = claimedUtc.ToUniversalTime();
        var e = c.AddDays(Config.AppSettings.VoucherExpiryDays);
        return new Dictionary<string, string>
        {
            ["claimedAt"] = c.ToString("yyyy-MM-ddTHH:mm:ssZ"),
            ["expiresAt"] = e.ToString("yyyy-MM-ddTHH:mm:ssZ"),
        };
    }

    public static Dictionary<string, object?> DefaultLoyalty() => new()
    {
        ["bonusPoints"] = 0L,
        ["spentPoints"] = 0L,
        ["checkinDates"] = new List<string>(),
        ["claimedVouchers"] = new List<string> { "CHAOBAN" },
        ["usedVouchers"] = new List<string>(),
        ["voucherClaims"] = new Dictionary<string, Dictionary<string, string>>
        {
            ["CHAOBAN"] = MakeVoucherClaim(DateTime.UtcNow),
        },
        ["giftDate"] = "",
        ["refUsed"] = false,
        ["feedbackSent"] = false,
        ["feedbackRewarded"] = false,
        ["selectedVoucher"] = "",
    };

    private static List<string> ExtractStringList(object? raw, List<string> fallback, int maxLen, int maxItems, bool upper)
    {
        IEnumerable<string?>? seq = raw switch
        {
            JsonElement je when je.ValueKind == JsonValueKind.Array => je.EnumerateArray()
                .Select(x => x.ValueKind == JsonValueKind.String ? x.GetString() : null),
            string => null,
            IEnumerable<string?> strs => strs,
            IEnumerable<object?> objs => objs.Select(x => x?.ToString()),
            _ => null,
        };
        if (seq is null) return fallback;

        var list = new List<string>();
        foreach (var item in seq)
        {
            var s = (item ?? "").Trim();
            if (s.Length == 0) continue;
            if (upper) s = s.ToUpperInvariant();
            if (s.Length > maxLen) s = s[..maxLen];
            list.Add(s);
            if (list.Count >= maxItems) break;
        }
        return list;
    }

    public Dictionary<string, object?> GetLoyalty(long userId)
    {
        var clean = DefaultLoyalty();
        var r = _db.QueryOne("SELECT state_json FROM user_loyalty WHERE user_id = @p0", userId);
        if (r is not null)
        {
            try
            {
                var loaded = JsonSerializer.Deserialize<Dictionary<string, object?>>(r.AsString("state_json", "{}"));
                if (loaded is not null)
                    clean = SanitizeLoyalty(loaded);
            }
            catch { /* keep default */ }
        }
        return clean;
    }

    private static Dictionary<string, Dictionary<string, string>> ExtractVoucherClaims(object? raw, IReadOnlyList<string> claimedVouchers)
    {
        var result = new Dictionary<string, Dictionary<string, string>>(StringComparer.Ordinal);
        if (raw is JsonElement je && je.ValueKind == JsonValueKind.Object)
        {
            foreach (var prop in je.EnumerateObject())
            {
                var code = prop.Name.Trim().ToUpperInvariant();
                if (code.Length == 0 || code.Length > 24 || prop.Value.ValueKind != JsonValueKind.Object) continue;
                var claimedRaw = prop.Value.TryGetProperty("claimedAt", out var cEl) && cEl.ValueKind == JsonValueKind.String ? cEl.GetString() : null;
                var dt = CryptoHelper.ParseUtcIso(claimedRaw);
                if (dt == DateTime.MinValue) dt = DateTime.UtcNow;
                result[code] = MakeVoucherClaim(dt);
            }
        }
        else if (raw is IDictionary<string, object?> dict)
        {
            foreach (var (k, v) in dict)
            {
                var code = (k ?? "").Trim().ToUpperInvariant();
                if (code.Length == 0 || code.Length > 24) continue;
                string? claimedRaw = null;
                if (v is IDictionary<string, object?> vd) claimedRaw = vd.AsString("claimedAt");
                else if (v is IDictionary<string, string> vs && vs.TryGetValue("claimedAt", out var cr)) claimedRaw = cr;
                else if (v is JsonElement ve && ve.ValueKind == JsonValueKind.Object && ve.TryGetProperty("claimedAt", out var cEl) && cEl.ValueKind == JsonValueKind.String)
                    claimedRaw = cEl.GetString();
                var dt = CryptoHelper.ParseUtcIso(claimedRaw);
                if (dt == DateTime.MinValue) dt = DateTime.UtcNow;
                result[code] = MakeVoucherClaim(dt);
            }
        }

        foreach (var c in claimedVouchers)
        {
            if (!result.ContainsKey(c))
                result[c] = MakeVoucherClaim(DateTime.UtcNow);
        }
        return result;
    }

    private static Dictionary<string, object?> SanitizeLoyalty(IDictionary<string, object?> data)
    {
        var clean = DefaultLoyalty();
        clean["bonusPoints"] = Math.Max(0L, data.AsLong("bonusPoints", 0));
        clean["spentPoints"] = Math.Max(0L, data.AsLong("spentPoints", 0));
        clean["checkinDates"] = ExtractStringList(data.TryGetValue("checkinDates", out var ck) ? ck : null, new(), 20, 366, false);
        var claimed = ExtractStringList(data.TryGetValue("claimedVouchers", out var cv) ? cv : null, new List<string> { "CHAOBAN" }, 24, 60, true);
        clean["claimedVouchers"] = claimed;
        clean["usedVouchers"] = ExtractStringList(data.TryGetValue("usedVouchers", out var uv) ? uv : null, new(), 24, 60, true);
        clean["voucherClaims"] = ExtractVoucherClaims(data.TryGetValue("voucherClaims", out var vc) ? vc : null, claimed);
        var gd = data.AsString("giftDate");
        clean["giftDate"] = gd.Length > 20 ? gd[..20] : gd;
        clean["refUsed"] = data.AsBool("refUsed");
        clean["feedbackSent"] = data.AsBool("feedbackSent");
        clean["feedbackRewarded"] = data.AsBool("feedbackRewarded");
        var sv = data.AsString("selectedVoucher").Trim().ToUpperInvariant();
        clean["selectedVoucher"] = sv.Length > 24 ? sv[..24] : sv;
        return clean;
    }

    public bool IsVoucherExpired(long userId, string code)
    {
        var c = (code ?? "").Trim().ToUpperInvariant();
        if (c.Length == 0) return false;
        var loy = GetLoyalty(userId);
        if (loy.TryGetValue("voucherClaims", out var vcObj) && vcObj is IDictionary<string, Dictionary<string, string>> claims && claims.TryGetValue(c, out var entry))
        {
            var exp = CryptoHelper.ParseUtcIso(entry.GetValueOrDefault("expiresAt"));
            if (exp != DateTime.MinValue && exp <= DateTime.UtcNow)
                return true;
        }
        return false;
    }

    public Dictionary<string, object?> SaveLoyalty(long userId, IDictionary<string, object?> data)
    {
        var clean = SanitizeLoyalty(data);
        var now = CryptoHelper.UtcNowIso();
        _db.Execute(
            """
            INSERT INTO user_loyalty (user_id, state_json, updated_at)
            VALUES (@p0, @p1, @p2)
            ON CONFLICT(user_id) DO UPDATE SET
                state_json = excluded.state_json,
                updated_at = excluded.updated_at
            """,
            userId, CryptoHelper.JsonSerialize(clean), now);
        return clean;
    }

    // ---- 1-time Feedback ----
    public Dictionary<string, object?>? GetUserFeedback(long userId) =>
        _db.QueryOne("SELECT * FROM feedback WHERE user_id = @p0 ORDER BY id DESC LIMIT 1", userId);

    public Dictionary<string, object?>? CreateFeedback(long userId, int rating, string category, string comment)
    {
        var now = CryptoHelper.UtcNowIso();
        lock (_db.SyncRoot)
        {
            var existing = _db.QueryOne("SELECT id FROM feedback WHERE user_id = @p0 LIMIT 1", userId);
            if (existing is not null)
                return null;
            var id = _db.ExecuteInsert(
                "INSERT INTO feedback (user_id, rating, category, comment, created_at) VALUES (@p0, @p1, @p2, @p3, @p4)",
                userId, rating, category, comment, now);
            return new Dictionary<string, object?>
            {
                ["id"] = id,
                ["user_id"] = userId,
                ["rating"] = rating,
                ["category"] = category,
                ["comment"] = comment,
                ["created_at"] = now,
            };
        }
    }

    public List<Dictionary<string, object?>> ListFeedback(int limit = 200) =>
        _db.QueryList(
            """
            SELECT f.*, u.full_name, u.username, u.phone, u.email
            FROM feedback f JOIN users u ON f.user_id = u.id
            ORDER BY f.id DESC LIMIT @p0
            """,
            limit);

    // ---- App Settings ----
    public string GetSetting(string key, string def = "")
    {
        var r = _db.QueryOne("SELECT value FROM app_settings WHERE key = @p0", key);
        return r is null ? def : r.AsString("value", def);
    }

    public void SetSetting(string key, string value) =>
        _db.Execute(
            "INSERT INTO app_settings (key, value) VALUES (@p0, @p1) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            key, value);
}
