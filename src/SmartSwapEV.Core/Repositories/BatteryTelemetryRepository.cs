using SmartSwapEV.Core.Database;
using SmartSwapEV.Core.Security;

namespace SmartSwapEV.Core.Repositories;

/// <summary>
/// Data access repository for battery packs and BMS telemetry time-series (with periodic pruning).
/// </summary>
public sealed class BatteryTelemetryRepository
{
    private static readonly HashSet<string> AllowedBatteryKeys = new(StringComparer.Ordinal)
    {
        "soc", "soh", "voltage_v", "current_a", "temp_c", "cell_delta_mv",
        "cycle_count", "bms_status", "holder_type", "holder_user_id",
    };

    private readonly SqliteDatabase _db;
    private long _insertCount;

    public BatteryTelemetryRepository(SqliteDatabase db) => _db = db;

    public List<Dictionary<string, object?>> ListBatteries() =>
        _db.QueryList(
            """
            SELECT b.*,
                   u.username AS holder_username,
                   u.full_name AS holder_full_name,
                   s.slot_number,
                   st.station_code
            FROM batteries b
            LEFT JOIN users u ON b.holder_user_id = u.id
            LEFT JOIN slots s ON s.battery_id = b.id
            LEFT JOIN stations st ON s.station_id = st.id
            ORDER BY b.battery_uid ASC
            """);

    public Dictionary<string, object?>? GetById(long batteryId) =>
        _db.QueryOne("SELECT * FROM batteries WHERE id = @p0", batteryId);

    public Dictionary<string, object?>? GetByUid(string batteryUid) =>
        _db.QueryOne("SELECT * FROM batteries WHERE battery_uid = @p0", batteryUid);

    public Dictionary<string, object?>? GetUserActiveBattery(long userId) =>
        _db.QueryOne(
            "SELECT * FROM batteries WHERE holder_type = 'USER' AND holder_user_id = @p0 ORDER BY id ASC LIMIT 1",
            userId);

    public void UpdateBattery(long batteryId, IDictionary<string, object?> updates)
    {
        var fields = new List<string>();
        var args = new List<object?>();
        foreach (var (key, val) in updates)
        {
            if (!AllowedBatteryKeys.Contains(key)) continue;
            fields.Add($"{key} = @p{args.Count}");
            args.Add(val);
        }
        fields.Add($"updated_at = @p{args.Count}");
        args.Add(CryptoHelper.UtcNowIso());
        args.Add(batteryId);
        _db.Execute($"UPDATE batteries SET {string.Join(", ", fields)} WHERE id = @p{args.Count - 1}", args.ToArray());
    }

    public void ForceInsertCountForTest(long count)
    {
        lock (_db.SyncRoot) _insertCount = count;
    }

    public void InsertTelemetry(
        long stationId,
        double cabinetTempC,
        double smokePpm,
        long? slotId = null,
        long? batteryId = null,
        double? slotTempC = null,
        double? soc = null,
        double? soh = null,
        double? voltageV = null,
        double? currentA = null,
        double? cellDeltaMv = null)
    {
        lock (_db.SyncRoot)
        {
            _db.Execute(
                """
                INSERT INTO bms_telemetry (
                    station_id, slot_id, battery_id, cabinet_temp_c, smoke_ppm,
                    slot_temp_c, soc, soh, voltage_v, current_a, cell_delta_mv, recorded_at
                ) VALUES (@p0, @p1, @p2, @p3, @p4, @p5, @p6, @p7, @p8, @p9, @p10, @p11)
                """,
                stationId, slotId, batteryId, cabinetTempC, smokePpm,
                slotTempC, soc, soh, voltageV, currentA, cellDeltaMv, CryptoHelper.UtcNowIso());

            _insertCount++;
            if (_insertCount % 200 == 0)
            {
                _db.Execute(
                    """
                    DELETE FROM bms_telemetry
                    WHERE station_id = @p0
                      AND id NOT IN (
                          SELECT id FROM bms_telemetry WHERE station_id = @p0 ORDER BY id DESC LIMIT 1200
                      )
                    """,
                    stationId);
            }
        }
    }

    public List<Dictionary<string, object?>> GetStationTelemetryHistory(long stationId, int limit = 40)
    {
        var rows = _db.QueryList(
            """
            SELECT recorded_at,
                   MAX(cabinet_temp_c) AS cabinet_temp_c,
                   MAX(smoke_ppm) AS smoke_ppm,
                   AVG(soc) AS avg_soc,
                   MAX(slot_temp_c) AS max_slot_temp_c
            FROM bms_telemetry
            WHERE station_id = @p0
            GROUP BY recorded_at
            ORDER BY recorded_at DESC
            LIMIT @p1
            """,
            stationId, limit);
        rows.Reverse();
        return rows;
    }
}
