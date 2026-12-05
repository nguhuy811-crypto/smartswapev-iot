using System.Text.Json;
using SmartSwapEV.Core;
using SmartSwapEV.Core.Domain;
using SmartSwapEV.HardwareSim;

namespace SmartSwapEV.Web.Endpoints;

internal static class IoTEndpoints
{
    private static void EnsureIotAllowed(SmartSwapContainer c)
    {
        if (c.Settings.BlockIotProxy)
            throw new AppException("Endpoint phần cứng IoT không mở công khai", 403, "FORBIDDEN");
    }

    public static void Map(WebApplication app)
    {
        // ---- Tier 2 Hardware IoT Endpoints ----
        app.MapPost("/api/iot/telemetry", async (HttpContext ctx, SmartSwapContainer c) =>
        {
            EnsureIotAllowed(c);
            var body = await EndpointHelpers.ReadBodyAsync(ctx);
            var stationCode = body.AsString("station_code");
            var apiKey = ctx.Request.Headers["X-Station-Key"].FirstOrDefault() ?? body.AsString("api_key");
            return EndpointHelpers.Json(200, c.IoTService.IngestTelemetry(stationCode, apiKey, body));
        });

        app.MapPost("/api/iot/commands/{cmdId:long}/ack", async (long cmdId, HttpContext ctx, SmartSwapContainer c) =>
        {
            EnsureIotAllowed(c);
            var body = await EndpointHelpers.ReadBodyAsync(ctx);
            var cmd = c.IoTService.AckCommand(cmdId, body.AsString("status", "ACKED"), body.AsString("detail"));
            return EndpointHelpers.Json(200, new Dictionary<string, object?> { ["command"] = cmd });
        });

        app.MapPost("/api/iot/rfid-tap", async (HttpContext ctx, SmartSwapContainer c) =>
        {
            EnsureIotAllowed(c);
            var body = await EndpointHelpers.ReadBodyAsync(ctx);
            var stationCode = body.AsString("station_code");
            var apiKey = ctx.Request.Headers["X-Station-Key"].FirstOrDefault() ?? body.AsString("api_key");
            var swap = c.IoTService.HandleRfidTap(stationCode, apiKey, body.AsString("rfid_uid"));
            return EndpointHelpers.Json(201, new Dictionary<string, object?> { ["swap"] = swap });
        });

        app.MapPost("/api/iot/swap-event", async (HttpContext ctx, SmartSwapContainer c) =>
        {
            EnsureIotAllowed(c);
            var body = await EndpointHelpers.ReadBodyAsync(ctx);
            var stationCode = body.AsString("station_code");
            var apiKey = ctx.Request.Headers["X-Station-Key"].FirstOrDefault() ?? body.AsString("api_key");
            var sessionCode = body.TryGetValue("session_code", out var sc) ? sc?.ToString() : null;
            IDictionary<string, object?>? bms = null;
            if (body.TryGetValue("measured_bms", out var bObj) && bObj is JsonElement je && je.ValueKind == JsonValueKind.Object)
                bms = JsonSerializer.Deserialize<Dictionary<string, object?>>(je.GetRawText());
            else if (bObj is IDictionary<string, object?> bd)
                bms = bd;

            return EndpointHelpers.Json(200, c.IoTService.HandleHardwareSwapEvent(
                stationCode, apiKey, body.AsString("action"), sessionCode, bms));
        });

        // ---- Admin Simulator Bridge (runs Tier 2 RESET_ALARM BEFORE normal scenario) ----
        app.MapPost("/api/admin/sim", async (HttpContext ctx, SmartSwapContainer c, HardwareSimCluster cluster) =>
        {
            var user = EndpointHelpers.RequireAuth(ctx, c, UserRoles.Admin);
            var body = await EndpointHelpers.ReadBodyAsync(ctx);
            var stationCode = body.ContainsKey("station_code") ? body.AsString("station_code", "STN-HUST-01") : "STN-HUST-01";
            var scenario = body.AsString("scenario", "normal").Trim().ToLowerInvariant();
            var slotNumber = (int)body.AsLong("slot_number", 4);

            if (scenario == "normal")
            {
                c.IoTService.AdminControlStation(stationCode, user, new Dictionary<string, object?>
                {
                    ["action"] = CommandTypes.ResetAlarm,
                });
                if (c.IncidentRepo.EndNoticesForStation(stationCode) > 0)
                    c.SseBroker.Publish("notices", new Dictionary<string, object?> { ["station_code"] = stationCode });
            }

            var station = cluster.GetStationOrThrow(stationCode);
            Dictionary<string, object?> updated;
            try
            {
                updated = Scenarios.Apply(station, scenario, slotNumber);
            }
            catch (ArgumentException ex)
            {
                throw new AppException(ex.Message, 400, "INVALID_SCENARIO");
            }
            station.StepPhysics();
            station.SyncWithBackend(cluster.Gateway);

            return EndpointHelpers.Json(200, new Dictionary<string, object?>
            {
                ["station"] = station.ToDictionary(),
                ["applied"] = updated.AsString("fault_mode"),
            });
        });

        // ---- Hardware Workbench Endpoints (/sim/*) ----
        app.MapGet("/sim/state", (HardwareSimCluster cluster) =>
        {
            var snap = cluster.Snapshot();
            snap["scenarios"] = Scenarios.Descriptions;
            return EndpointHelpers.Json(200, snap);
        });

        app.MapPost("/sim/scenario", async (HttpContext ctx, HardwareSimCluster cluster) =>
        {
            var body = await EndpointHelpers.ReadBodyAsync(ctx);
            var stCode = body.ContainsKey("station_code") ? body.AsString("station_code", "STN-HUST-01") : "STN-HUST-01";
            var st = cluster.GetStationOrThrow(stCode);
            Dictionary<string, object?> updated;
            try
            {
                updated = Scenarios.Apply(st, body.AsString("scenario", "normal"), (int)body.AsLong("slot_number", 4));
            }
            catch (ArgumentException ex)
            {
                throw new AppException(ex.Message, 400, "INVALID_SCENARIO");
            }
            st.StepPhysics();
            st.SyncWithBackend(cluster.Gateway);
            return EndpointHelpers.Json(200, new Dictionary<string, object?>
            {
                ["station"] = st.ToDictionary(),
                ["applied"] = updated.AsString("fault_mode"),
            });
        });

        app.MapPost("/sim/rfid-tap", async (HttpContext ctx, HardwareSimCluster cluster) =>
        {
            var body = await EndpointHelpers.ReadBodyAsync(ctx);
            var stCode = body.ContainsKey("station_code") ? body.AsString("station_code", "STN-HUST-01") : "STN-HUST-01";
            var st = cluster.GetStationOrThrow(stCode);
            try
            {
                return EndpointHelpers.Json(200, st.TapRfid(cluster.Gateway, body.AsString("rfid_uid").Trim()));
            }
            catch (InvalidOperationException ex)
            {
                throw new AppException(ex.Message, 409, "OFFLINE");
            }
        });

        app.MapPost("/sim/swap-event", async (HttpContext ctx, HardwareSimCluster cluster) =>
        {
            var body = await EndpointHelpers.ReadBodyAsync(ctx);
            var stCode = body.ContainsKey("station_code") ? body.AsString("station_code", "STN-HUST-01") : "STN-HUST-01";
            var st = cluster.GetStationOrThrow(stCode);
            IDictionary<string, object?>? bms = null;
            if (body.TryGetValue("measured_bms", out var bObj) && bObj is JsonElement je && je.ValueKind == JsonValueKind.Object)
                bms = JsonSerializer.Deserialize<Dictionary<string, object?>>(je.GetRawText());
            else if (bObj is IDictionary<string, object?> bd)
                bms = bd;
            try
            {
                return EndpointHelpers.Json(200, st.TriggerSwapAction(cluster.Gateway, body.AsString("action").Trim(), bms));
            }
            catch (InvalidOperationException ex)
            {
                throw new AppException(ex.Message, 409, "OFFLINE");
            }
        });
    }
}
