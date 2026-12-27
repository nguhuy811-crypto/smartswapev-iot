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
        app.MapPost("/api/iot/telemetry", async (HttpContext ctx, SmartSwapContainer c, HardwareSimCluster cluster) =>
        {
            EnsureIotAllowed(c);
            var body = await EndpointHelpers.ReadBodyAsync(ctx);
            var stationCode = body.AsString("station_code");
            var apiKey = ctx.Request.Headers["X-Station-Key"].FirstOrDefault() ?? body.AsString("api_key");
            var res = c.IoTService.IngestTelemetry(stationCode, apiKey, body, isExternalHardware: true);
            if (cluster.Stations.TryGetValue(stationCode, out var simStation))
                simStation.MirrorExternalTelemetry(body, res);
            return EndpointHelpers.Json(200, res);
        });

        app.MapPost("/api/iot/commands/{cmdId:long}/ack", async (long cmdId, HttpContext ctx, SmartSwapContainer c) =>
        {
            EnsureIotAllowed(c);
            var body = await EndpointHelpers.ReadBodyAsync(ctx);
            var apiKey = ctx.Request.Headers["X-Station-Key"].FirstOrDefault() ?? body.AsString("api_key");
            var stationCode = body.TryGetValue("station_code", out var sc) ? sc?.ToString() : null;
            var cmd = c.IoTService.AckCommandForStation(
                cmdId, stationCode, apiKey, body.AsString("status", "ACKED"), body.AsString("detail"));
            return EndpointHelpers.Json(200, new Dictionary<string, object?> { ["command"] = cmd });
        });

        app.MapPost("/api/iot/local-reset", async (HttpContext ctx, SmartSwapContainer c, HardwareSimCluster cluster) =>
        {
            EnsureIotAllowed(c);
            var body = await EndpointHelpers.ReadBodyAsync(ctx);
            var stationCode = body.AsString("station_code");
            var apiKey = ctx.Request.Headers["X-Station-Key"].FirstOrDefault() ?? body.AsString("api_key");
            var res = c.IoTService.HandleLocalHardwareReset(stationCode, apiKey, "ESP32_LOCAL_RESET");
            if (c.IncidentRepo.EndNoticesForStation(stationCode) > 0)
                c.SseBroker.Publish("notices", new Dictionary<string, object?> { ["station_code"] = stationCode });
            if (cluster.Stations.TryGetValue(stationCode, out var simStation))
                Scenarios.Apply(simStation, "normal");
            return EndpointHelpers.Json(200, res);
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
        app.MapGet("/sim/state", (HardwareSimCluster cluster, SmartSwapContainer c) =>
        {
            var snap = cluster.Snapshot();
            if (snap["stations"] is List<Dictionary<string, object?>> list)
            {
                foreach (var st in list)
                {
                    var code = st.AsString("station_code");
                    st["external_hardware_active"] = c.IoTService.IsExternalHardwareActive(code);
                    st["external_hardware_last_seen"] = c.IoTService.GetExternalHardwareLastSeenIso(code);
                }
            }
            snap["scenarios"] = Scenarios.Descriptions;
            return EndpointHelpers.Json(200, snap);
        });

        app.MapPost("/sim/scenario", async (HttpContext ctx, HardwareSimCluster cluster, SmartSwapContainer c) =>
        {
            var body = await EndpointHelpers.ReadBodyAsync(ctx);
            var stCode = body.ContainsKey("station_code") ? body.AsString("station_code", "STN-HUST-01") : "STN-HUST-01";
            var st = cluster.GetStationOrThrow(stCode);
            var scenario = body.AsString("scenario", "normal").Trim().ToLowerInvariant();
            if (scenario == "normal")
            {
                c.IoTService.HandleLocalHardwareReset(stCode, st.ApiKey, "HARDWARE_WORKBENCH");
                if (c.IncidentRepo.EndNoticesForStation(stCode) > 0)
                    c.SseBroker.Publish("notices", new Dictionary<string, object?> { ["station_code"] = stCode });
            }
            Dictionary<string, object?> updated;
            try
            {
                updated = Scenarios.Apply(st, scenario, (int)body.AsLong("slot_number", 4));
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

        app.MapPost("/sim/sensors", async (HttpContext ctx, HardwareSimCluster cluster) =>
        {
            var body = await EndpointHelpers.ReadBodyAsync(ctx);
            var stCode = body.ContainsKey("station_code") ? body.AsString("station_code", "STN-HUST-01") : "STN-HUST-01";
            var st = cluster.GetStationOrThrow(stCode);
            double? TryDouble(string key) =>
                body.ContainsKey(key) && body[key] is not null ? body.AsDouble(key) : null;
            int? slotNo = body.AsNullableLong("slot_number") is { } s ? (int)s : null;

            st.ApplySensorOverride(
                TryDouble("cabinet_temp_c"),
                TryDouble("smoke_ppm"),
                slotNo,
                TryDouble("slot_temp_c"),
                TryDouble("cell_delta_mv"),
                TryDouble("soh"));
            st.StepPhysics();
            st.SyncWithBackend(cluster.Gateway);
            return EndpointHelpers.Json(200, new Dictionary<string, object?>
            {
                ["station"] = st.ToDictionary(),
            });
        });

        app.MapPost("/sim/switch", async (HttpContext ctx, HardwareSimCluster cluster, SmartSwapContainer c) =>
        {
            var body = await EndpointHelpers.ReadBodyAsync(ctx);
            var stCode = body.ContainsKey("station_code") ? body.AsString("station_code", "STN-HUST-01") : "STN-HUST-01";
            var st = cluster.GetStationOrThrow(stCode);
            var switchType = body.AsString("switch_type");
            if (string.Equals(switchType, "local_reset", StringComparison.OrdinalIgnoreCase))
            {
                c.IoTService.HandleLocalHardwareReset(stCode, st.ApiKey, "HARDWARE_WORKBENCH");
                if (c.IncidentRepo.EndNoticesForStation(stCode) > 0)
                    c.SseBroker.Publish("notices", new Dictionary<string, object?> { ["station_code"] = stCode });
                Scenarios.Apply(st, "normal");
                st.StepPhysics();
                st.SyncWithBackend(cluster.Gateway);
                return EndpointHelpers.Json(200, new Dictionary<string, object?>
                {
                    ["station"] = st.ToDictionary(),
                });
            }

            int? slotNo = body.AsNullableLong("slot_number") is { } s ? (int)s : null;
            bool? explicitVal = body.ContainsKey("value") && body["value"] is not null ? body.AsBool("value") : null;
            IDictionary<string, object?>? bms = null;
            if (body.TryGetValue("measured_bms", out var bObj) && bObj is JsonElement je && je.ValueKind == JsonValueKind.Object)
                bms = JsonSerializer.Deserialize<Dictionary<string, object?>>(je.GetRawText());
            else if (bObj is IDictionary<string, object?> bd)
                bms = bd;

            Dictionary<string, object?>? swapRes;
            try
            {
                swapRes = st.ToggleHardwareSwitch(cluster.Gateway, switchType, slotNo, explicitVal, bms);
            }
            catch (InvalidOperationException ex)
            {
                throw new AppException(ex.Message, 409, "SAFETY_INTERLOCK");
            }
            catch (ArgumentException ex)
            {
                throw new AppException(ex.Message, 400, "INVALID_SWITCH");
            }

            st.StepPhysics();
            st.SyncWithBackend(cluster.Gateway);
            return EndpointHelpers.Json(200, new Dictionary<string, object?>
            {
                ["station"] = st.ToDictionary(),
                ["swap_result"] = swapRes,
            });
        });

        app.MapPost("/sim/clear-logs", async (HttpContext ctx, HardwareSimCluster cluster) =>
        {
            var body = await EndpointHelpers.ReadBodyAsync(ctx);
            var stCode = body.ContainsKey("station_code") ? body.AsString("station_code", "STN-HUST-01") : "STN-HUST-01";
            var st = cluster.GetStationOrThrow(stCode);
            st.ClearSerialLogs();
            return EndpointHelpers.Json(200, new Dictionary<string, object?> { ["ok"] = true, ["station"] = st.ToDictionary() });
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
