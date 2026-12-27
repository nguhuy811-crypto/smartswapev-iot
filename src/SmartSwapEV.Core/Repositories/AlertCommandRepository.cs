using System.Text.Json;
using SmartSwapEV.Core.Database;
using SmartSwapEV.Core.Domain;
using SmartSwapEV.Core.Security;

namespace SmartSwapEV.Core.Repositories;

/// <summary>
/// Data access repository for safety alerts, hardware commands, and audit logs.
/// </summary>
public sealed class AlertCommandRepository
{
    private const string BaseAlertSelect = """
        SELECT a.*, st.station_code, st.name AS station_name,
               s.slot_number, b.battery_uid,
               lu.full_name AS last_user_full_name, lu.phone AS last_user_phone
        FROM alerts a
        JOIN stations st ON a.station_id = st.id
        LEFT JOIN slots s ON a.slot_id = s.id
        LEFT JOIN batteries b ON a.battery_id = b.id
        LEFT JOIN users lu ON b.last_user_id = lu.id
        """;

    private readonly SqliteDatabase _db;

    public AlertCommandRepository(SqliteDatabase db) => _db = db;

    public Dictionary<string, object?>? FindOpenAlert(long stationId, string alertType, long? slotId = null) =>
        slotId is null
            ? _db.QueryOne(
                "SELECT * FROM alerts WHERE station_id = @p0 AND alert_type = @p1 AND slot_id IS NULL AND status IN ('OPEN', 'ACKNOWLEDGED') ORDER BY id DESC LIMIT 1",
                stationId, alertType)
            : _db.QueryOne(
                "SELECT * FROM alerts WHERE station_id = @p0 AND alert_type = @p1 AND slot_id = @p2 AND status IN ('OPEN', 'ACKNOWLEDGED') ORDER BY id DESC LIMIT 1",
                stationId, alertType, slotId.Value);

    public Dictionary<string, object?> CreateAlert(
        long stationId, string alertType, string severity, string message,
        long? slotId = null, long? batteryId = null, double? metricValue = null, double? thresholdValue = null)
    {
        lock (_db.SyncRoot)
        {
            var id = _db.ExecuteInsert(
                """
                INSERT INTO alerts (
                    station_id, slot_id, battery_id, alert_type, severity, status,
                    message, metric_value, threshold_value, created_at
                ) VALUES (@p0, @p1, @p2, @p3, @p4, 'OPEN', @p5, @p6, @p7, @p8)
                """,
                stationId, slotId, batteryId, alertType, severity, message, metricValue, thresholdValue, CryptoHelper.UtcNowIso());
            return GetAlertById(id)!;
        }
    }

    public Dictionary<string, object?>? GetAlertById(long alertId) =>
        _db.QueryOne(BaseAlertSelect + " WHERE a.id = @p0", alertId);

    public List<Dictionary<string, object?>> ListAlerts(string? status = null, int limit = 80) =>
        !string.IsNullOrEmpty(status)
            ? _db.QueryList(BaseAlertSelect + " WHERE a.status = @p0 ORDER BY a.id DESC LIMIT @p1", status, limit)
            : _db.QueryList(BaseAlertSelect + " ORDER BY a.id DESC LIMIT @p0", limit);

    public Dictionary<string, object?>? AcknowledgeAlert(long alertId, long userId)
    {
        lock (_db.SyncRoot)
        {
            _db.Execute(
                "UPDATE alerts SET status = 'ACKNOWLEDGED', acknowledged_by = @p0, acknowledged_at = @p1 WHERE id = @p2 AND status = 'OPEN'",
                userId, CryptoHelper.UtcNowIso(), alertId);
            return GetAlertById(alertId);
        }
    }

    public Dictionary<string, object?>? ResolveAlert(long alertId, long? userId)
    {
        lock (_db.SyncRoot)
        {
            _db.Execute(
                "UPDATE alerts SET status = 'RESOLVED', resolved_by = @p0, resolved_at = @p1 WHERE id = @p2",
                userId, CryptoHelper.UtcNowIso(), alertId);
            return GetAlertById(alertId);
        }
    }

    public int ResolveAlertsForSlot(long stationId, long slotId, long? userId) =>
        _db.Execute(
            "UPDATE alerts SET status = 'RESOLVED', resolved_by = @p0, resolved_at = @p1 WHERE station_id = @p2 AND slot_id = @p3 AND status IN ('OPEN', 'ACKNOWLEDGED')",
            userId, CryptoHelper.UtcNowIso(), stationId, slotId);

    public int ResolveAlertsForStation(long stationId, long? userId) =>
        _db.Execute(
            "UPDATE alerts SET status = 'RESOLVED', resolved_by = @p0, resolved_at = @p1 WHERE station_id = @p2 AND status IN ('OPEN', 'ACKNOWLEDGED')",
            userId, CryptoHelper.UtcNowIso(), stationId);

    public int ResolveAlertsByType(long stationId, string alertType, long? userId = null) =>
        _db.Execute(
            "UPDATE alerts SET status = 'RESOLVED', resolved_by = @p0, resolved_at = @p1 WHERE station_id = @p2 AND alert_type = @p3 AND status IN ('OPEN', 'ACKNOWLEDGED')",
            userId, CryptoHelper.UtcNowIso(), stationId, alertType);

    public bool HasPendingCommand(long stationId, string commandType, int? slotNumber = null) =>
        slotNumber is null
            ? _db.QueryOne(
                "SELECT 1 AS x FROM commands WHERE station_id = @p0 AND command_type = @p1 AND slot_number IS NULL AND status = 'PENDING' LIMIT 1",
                stationId, commandType) is not null
            : _db.QueryOne(
                "SELECT 1 AS x FROM commands WHERE station_id = @p0 AND command_type = @p1 AND slot_number = @p2 AND status = 'PENDING' LIMIT 1",
                stationId, commandType, slotNumber.Value) is not null;

    public Dictionary<string, object?> CreateCommand(
        long stationId, string commandType, int? slotNumber = null,
        IDictionary<string, object?>? payload = null, string issuedBy = "SYSTEM")
    {
        var payloadJson = CryptoHelper.JsonSerialize(payload ?? new Dictionary<string, object?>());
        lock (_db.SyncRoot)
        {
            var id = _db.ExecuteInsert(
                """
                INSERT INTO commands (station_id, slot_number, command_type, payload_json, status, issued_by, created_at)
                VALUES (@p0, @p1, @p2, @p3, 'PENDING', @p4, @p5)
                """,
                stationId, slotNumber, commandType, payloadJson, issuedBy, CryptoHelper.UtcNowIso());
            return GetCommandById(id)!;
        }
    }

    private static Dictionary<string, object?> DecodeCommand(Dictionary<string, object?> row)
    {
        var raw = row.AsString("payload_json", "{}");
        Dictionary<string, object?> parsed;
        try
        {
            parsed = JsonSerializer.Deserialize<Dictionary<string, object?>>(raw) ?? new();
        }
        catch
        {
            parsed = new();
        }
        row["payload"] = parsed;
        return row;
    }

    public Dictionary<string, object?>? GetCommandById(long commandId)
    {
        var row = _db.QueryOne("SELECT * FROM commands WHERE id = @p0", commandId);
        return row is null ? null : DecodeCommand(row);
    }

    public List<Dictionary<string, object?>> ListPendingCommands(long stationId)
    {
        var rows = _db.QueryList("SELECT * FROM commands WHERE station_id = @p0 AND status = 'PENDING' ORDER BY id ASC", stationId);
        return rows.Select(DecodeCommand).ToList();
    }

    public Dictionary<string, object?>? AckCommand(long commandId, string status = "ACKED", string detail = "")
    {
        lock (_db.SyncRoot)
        {
            _db.Execute(
                "UPDATE commands SET status = @p0, ack_detail = @p1, acked_at = @p2 WHERE id = @p3",
                status, detail, CryptoHelper.UtcNowIso(), commandId);
            return GetCommandById(commandId);
        }
    }

    public void AddAuditLog(
        string action, string targetType, string targetId,
        object? detail = null, long? actorUserId = null, string actorUsername = "SYSTEM")
    {
        var json = CryptoHelper.JsonSerialize(detail ?? new Dictionary<string, object?>());
        _db.Execute(
            """
            INSERT INTO audit_logs (actor_user_id, actor_username, action, target_type, target_id, detail_json, created_at)
            VALUES (@p0, @p1, @p2, @p3, @p4, @p5, @p6)
            """,
            actorUserId, actorUsername, action, targetType, targetId, json, CryptoHelper.UtcNowIso());
    }

    public List<Dictionary<string, object?>> ListAuditLogs(int limit = 80)
    {
        var rows = _db.QueryList("SELECT * FROM audit_logs ORDER BY id DESC LIMIT @p0", limit);
        foreach (var d in rows)
        {
            try
            {
                d["detail"] = JsonSerializer.Deserialize<Dictionary<string, object?>>(d.AsString("detail_json", "{}"));
            }
            catch
            {
                d["detail"] = new Dictionary<string, object?>();
            }
        }
        return rows;
    }
}
