using SmartSwapEV.Core.Database;
using SmartSwapEV.Core.Domain;
using SmartSwapEV.Core.Security;

namespace SmartSwapEV.Core.Repositories;

/// <summary>
/// Data access repository for swap stations, cabinet slots, and safety rules.
/// </summary>
public sealed class StationSlotRepository
{
    private static readonly HashSet<string> AllowedRuleKeys = new(StringComparer.Ordinal)
    {
        "max_temp_warn", "max_temp_crit", "max_smoke_warn", "max_smoke_crit",
        "min_soh_healthy", "max_cell_delta_mv", "min_soc_ready",
        "swap_base_fee_vnd", "price_per_kwh_vnd",
    };

    private static readonly HashSet<string> AllowedSlotKeys = new(StringComparer.Ordinal)
    {
        "status", "lock_engaged", "door_closed", "charger_on",
        "slot_temp_c", "battery_id", "reserved_for_session_id",
    };

    private readonly SqliteDatabase _db;

    public StationSlotRepository(SqliteDatabase db) => _db = db;

    public List<Dictionary<string, object?>> ListStations()
    {
        lock (_db.SyncRoot)
        {
            var rows = _db.QueryList("SELECT * FROM stations ORDER BY id ASC");
            foreach (var st in rows)
            {
                st.Remove("api_key");
                var id = st.AsLong("id");
                st["slots"] = ListSlotsForStation(id);
                st["safety_rule"] = GetSafetyRule(id);
            }
            return rows;
        }
    }

    public Dictionary<string, object?>? GetStationByCode(string stationCode, bool includeSecret = false)
    {
        lock (_db.SyncRoot)
        {
            var st = _db.QueryOne("SELECT * FROM stations WHERE station_code = @p0", stationCode);
            if (st is null) return null;
            if (!includeSecret) st.Remove("api_key");
            var id = st.AsLong("id");
            st["slots"] = ListSlotsForStation(id);
            st["safety_rule"] = GetSafetyRule(id);
            return st;
        }
    }

    public Dictionary<string, object?>? GetStationById(long stationId, bool includeSecret = false)
    {
        var st = _db.QueryOne("SELECT * FROM stations WHERE id = @p0", stationId);
        if (!includeSecret) st?.Remove("api_key");
        return st;
    }

    public List<Dictionary<string, object?>> ListSlotsForStation(long stationId)
    {
        var rows = _db.QueryList(
            """
            SELECT s.*,
                   b.battery_uid, b.model_code, b.capacity_wh, b.soc, b.soh,
                   b.voltage_v, b.current_a, b.temp_c AS battery_temp_c,
                   b.cell_delta_mv, b.cycle_count, b.bms_status
            FROM slots s
            LEFT JOIN batteries b ON s.battery_id = b.id
            WHERE s.station_id = @p0
            ORDER BY s.slot_number ASC
            """,
            stationId);

        foreach (var d in rows)
        {
            d["lock_engaged"] = d.AsBool("lock_engaged");
            d["door_closed"] = d.AsBool("door_closed");
            d["charger_on"] = d.AsBool("charger_on");
        }
        return rows;
    }

    public Dictionary<string, object?>? GetSlot(long stationId, int slotNumber) =>
        _db.QueryOne("SELECT * FROM slots WHERE station_id = @p0 AND slot_number = @p1", stationId, slotNumber);

    public Dictionary<string, object?>? GetSlotById(long slotId) =>
        _db.QueryOne("SELECT * FROM slots WHERE id = @p0", slotId);

    public void UpdateStationState(
        long stationId,
        string? status = null,
        double? cabinetTempC = null,
        double? smokePpm = null,
        bool? fanOn = null,
        bool? fireSuppressionOn = null,
        bool? buzzerOn = null,
        double? maxChargeCurrentA = null,
        string? lastSeenAt = null)
    {
        var fields = new List<string>();
        var args = new List<object?>();
        void AddField(string col, object? val)
        {
            fields.Add($"{col} = @p{args.Count}");
            args.Add(val);
        }

        if (status is not null) AddField("status", status);
        if (cabinetTempC.HasValue) AddField("cabinet_temp_c", cabinetTempC.Value);
        if (smokePpm.HasValue) AddField("smoke_ppm", smokePpm.Value);
        if (fanOn.HasValue) AddField("fan_on", fanOn.Value ? 1L : 0L);
        if (fireSuppressionOn.HasValue) AddField("fire_suppression_on", fireSuppressionOn.Value ? 1L : 0L);
        if (buzzerOn.HasValue) AddField("buzzer_on", buzzerOn.Value ? 1L : 0L);
        if (maxChargeCurrentA.HasValue) AddField("max_charge_current_a", maxChargeCurrentA.Value);
        if (lastSeenAt is not null) AddField("last_seen_at", lastSeenAt);

        if (fields.Count == 0) return;
        args.Add(stationId);
        _db.Execute($"UPDATE stations SET {string.Join(", ", fields)} WHERE id = @p{args.Count - 1}", args.ToArray());
    }

    public void UpdateSlot(long slotId, IDictionary<string, object?> updates)
    {
        var fields = new List<string>();
        var args = new List<object?>();
        foreach (var (key, rawVal) in updates)
        {
            if (!AllowedSlotKeys.Contains(key)) continue;
            var val = rawVal;
            if (key is "lock_engaged" or "door_closed" or "charger_on" && val is bool b)
                val = b ? 1L : 0L;
            fields.Add($"{key} = @p{args.Count}");
            args.Add(val);
        }
        fields.Add($"updated_at = @p{args.Count}");
        args.Add(CryptoHelper.UtcNowIso());
        args.Add(slotId);
        _db.Execute($"UPDATE slots SET {string.Join(", ", fields)} WHERE id = @p{args.Count - 1}", args.ToArray());
    }

    public Dictionary<string, object?>? FindEmptySlot(long stationId) =>
        _db.QueryOne(
            """
            SELECT * FROM slots
            WHERE station_id = @p0 AND status = 'EMPTY' AND battery_id IS NULL
              AND reserved_for_session_id IS NULL
            ORDER BY slot_number ASC LIMIT 1
            """,
            stationId);

    public Dictionary<string, object?>? FindBestReadySlot(long stationId, double minSoc, double minSoh) =>
        _db.QueryOne(
            """
            SELECT s.*, b.soc, b.soh, b.bms_status, b.battery_uid
            FROM slots s
            JOIN batteries b ON s.battery_id = b.id
            WHERE s.station_id = @p0
              AND s.status = 'READY'
              AND s.reserved_for_session_id IS NULL
              AND b.soc >= @p1
              AND b.soh >= @p2
              AND b.bms_status = 'OK'
            ORDER BY b.soc DESC, b.soh DESC, s.slot_number ASC LIMIT 1
            """,
            stationId, minSoc, minSoh);

    public Dictionary<string, object?>? GetSafetyRule(long stationId) =>
        _db.QueryOne("SELECT * FROM safety_rules WHERE station_id = @p0", stationId);

    public List<Dictionary<string, object?>> ListSafetyRules() =>
        _db.QueryList(
            """
            SELECT r.*, s.station_code, s.name AS station_name
            FROM safety_rules r JOIN stations s ON r.station_id = s.id
            ORDER BY s.id ASC
            """);

    public Dictionary<string, object?>? UpdateSafetyRule(long stationId, IDictionary<string, object?> updates)
    {
        lock (_db.SyncRoot)
        {
            var fields = new List<string>();
            var args = new List<object?>();
            foreach (var (k, v) in updates)
            {
                if (!AllowedRuleKeys.Contains(k)) continue;
                object? converted = k is "swap_base_fee_vnd" or "price_per_kwh_vnd"
                    ? updates.AsLong(k)
                    : updates.AsDouble(k);
                fields.Add($"{k} = @p{args.Count}");
                args.Add(converted);
            }
            if (fields.Count == 0)
                return GetSafetyRule(stationId);

            fields.Add($"updated_at = @p{args.Count}");
            args.Add(CryptoHelper.UtcNowIso());
            args.Add(stationId);
            _db.Execute($"UPDATE safety_rules SET {string.Join(", ", fields)} WHERE station_id = @p{args.Count - 1}", args.ToArray());
            return GetSafetyRule(stationId);
        }
    }
}
