using SmartSwapEV.Core;
using SmartSwapEV.Core.Domain;

namespace SmartSwapEV.Web.Endpoints;

internal static class StationSafetyEndpoints
{
    public static void Map(WebApplication app)
    {
        app.MapGet("/api/stations", (SmartSwapContainer c) =>
            EndpointHelpers.Json(200, new Dictionary<string, object?> { ["stations"] = c.StationRepo.ListStations() }));

        app.MapGet("/api/stations/{code}", (string code, SmartSwapContainer c) =>
        {
            var st = c.StationRepo.GetStationByCode(code)
                ?? throw new AppException($"Không tìm thấy trạm {code}", 404, "STATION_NOT_FOUND");
            return EndpointHelpers.Json(200, new Dictionary<string, object?> { ["station"] = st });
        });

        app.MapGet("/api/batteries", (SmartSwapContainer c) =>
            EndpointHelpers.Json(200, new Dictionary<string, object?> { ["batteries"] = c.BatteryRepo.ListBatteries() }));

        app.MapGet("/api/batteries/{uid}/history", (string uid, HttpContext ctx, SmartSwapContainer c) =>
        {
            var user = EndpointHelpers.RequireAuth(ctx, c);
            var bat = c.BatteryRepo.GetByUid(uid)
                ?? throw new AppException($"Không tìm thấy pin {uid}", 404, "BATTERY_NOT_FOUND");
            var hist = c.BatteryRepo.ListBatteryHistory(bat.AsString("battery_uid"), 50);
            if (user.AsString("role") != UserRoles.Admin)
            {
                var userId = user.AsLong("id");
                var owns = bat.AsNullableLong("holder_user_id") == userId
                           || hist.Any(h => h.AsNullableLong("user_id") == userId);
                if (!owns)
                    throw new AppException("Bạn không có quyền xem lịch sử viên pin này", 403, "FORBIDDEN");
            }
            return EndpointHelpers.Json(200, new Dictionary<string, object?>
            {
                ["battery"] = bat,
                ["history"] = hist,
            });
        });

        app.MapGet("/api/telemetry/history", (HttpContext ctx, SmartSwapContainer c) =>
        {
            var stationCode = ctx.Request.Query["station_code"].FirstOrDefault() ?? "STN-HUST-01";
            var limit = int.TryParse(ctx.Request.Query["limit"].FirstOrDefault(), out var l) ? l : 40;
            var st = c.StationRepo.GetStationByCode(stationCode)
                ?? throw new AppException($"Không tìm thấy trạm {stationCode}", 404, "STATION_NOT_FOUND");
            var hist = c.BatteryRepo.GetStationTelemetryHistory(st.AsLong("id"), limit);
            return EndpointHelpers.Json(200, new Dictionary<string, object?>
            {
                ["station_code"] = stationCode,
                ["history"] = hist,
            });
        });

        app.MapGet("/api/alerts", (HttpContext ctx, SmartSwapContainer c) =>
        {
            var statusFilter = ctx.Request.Query["status"].FirstOrDefault();
            return EndpointHelpers.Json(200, new Dictionary<string, object?>
            {
                ["alerts"] = c.AlertCmdRepo.ListAlerts(statusFilter, 80),
            });
        });

        app.MapGet("/api/rules", (SmartSwapContainer c) =>
            EndpointHelpers.Json(200, new Dictionary<string, object?> { ["rules"] = c.StationRepo.ListSafetyRules() }));

        app.MapPut("/api/rules/{code}", async (string code, HttpContext ctx, SmartSwapContainer c) =>
        {
            var user = EndpointHelpers.RequireAuth(ctx, c, UserRoles.Admin);
            var body = await EndpointHelpers.ReadBodyAsync(ctx);
            var st = c.StationRepo.GetStationByCode(code)
                ?? throw new AppException($"Không tìm thấy trạm {code}", 404, "STATION_NOT_FOUND");
            var updated = c.StationRepo.UpdateSafetyRule(st.AsLong("id"), body);
            c.SseBroker.Publish("telemetry", c.StationRepo.GetStationByCode(code));
            c.AlertCmdRepo.AddAuditLog("UPDATE_SAFETY_RULE", "STATION", code, body, user.AsLong("id"), user.AsString("username"));
            return EndpointHelpers.Json(200, new Dictionary<string, object?> { ["rule"] = updated });
        });

        app.MapPost("/api/alerts/{id:long}/ack", (long id, HttpContext ctx, SmartSwapContainer c) =>
        {
            var user = EndpointHelpers.RequireAuth(ctx, c, UserRoles.Admin);
            var alert = c.AlertCmdRepo.AcknowledgeAlert(id, user.AsLong("id"))
                ?? throw new AppException("Không tìm thấy cảnh báo", 404, "ALERT_NOT_FOUND");
            c.SseBroker.Publish("alert", alert);
            return EndpointHelpers.Json(200, new Dictionary<string, object?> { ["alert"] = alert });
        });

        app.MapPost("/api/alerts/{id:long}/resolve", (long id, HttpContext ctx, SmartSwapContainer c) =>
        {
            var user = EndpointHelpers.RequireAuth(ctx, c, UserRoles.Admin);
            var alert = c.AlertCmdRepo.ResolveAlert(id, user.AsLong("id"))
                ?? throw new AppException("Không tìm thấy cảnh báo", 404, "ALERT_NOT_FOUND");
            c.SseBroker.Publish("alert", alert);
            return EndpointHelpers.Json(200, new Dictionary<string, object?> { ["alert"] = alert });
        });

        app.MapPost("/api/stations/{code}/control", async (string code, HttpContext ctx, SmartSwapContainer c) =>
        {
            var user = EndpointHelpers.RequireAuth(ctx, c, UserRoles.Admin);
            var body = await EndpointHelpers.ReadBodyAsync(ctx);
            var res = c.IoTService.AdminControlStation(code, user, body);
            if (body.AsString("action").Trim().ToUpperInvariant() == CommandTypes.ResetAlarm)
            {
                if (c.IncidentRepo.EndNoticesForStation(code) > 0)
                    c.SseBroker.Publish("notices", new Dictionary<string, object?> { ["station_code"] = code });
            }
            return EndpointHelpers.Json(200, res);
        });

        app.MapPost("/api/stations/{code}/playbook", async (string code, HttpContext ctx, SmartSwapContainer c) =>
        {
            var user = EndpointHelpers.RequireAuth(ctx, c, UserRoles.Admin);
            var body = await EndpointHelpers.ReadBodyAsync(ctx);
            var slotNo = body.AsNullableLong("slot_number") is { } s ? (int?)s : null;
            bool? auto = body.ContainsKey("auto") && body["auto"] is not null ? body.AsBool("auto") : null;
            return EndpointHelpers.Json(200, c.IncidentService.Activate(code, user, body.AsString("playbook"), slotNo, auto));
        });

        app.MapGet("/api/incidents", (HttpContext ctx, SmartSwapContainer c) =>
        {
            EndpointHelpers.RequireAuth(ctx, c, UserRoles.Admin);
            return EndpointHelpers.Json(200, c.IncidentService.Overview());
        });

        app.MapPost("/api/incidents/{id:long}/steps/{idx:int}/run", (long id, int idx, HttpContext ctx, SmartSwapContainer c) =>
        {
            var user = EndpointHelpers.RequireAuth(ctx, c, UserRoles.Admin);
            var inc = c.IncidentService.RunStep(id, idx, user);
            return EndpointHelpers.Json(200, new Dictionary<string, object?> { ["incident"] = inc });
        });

        app.MapPost("/api/incidents/{id:long}/auto", async (long id, HttpContext ctx, SmartSwapContainer c) =>
        {
            var user = EndpointHelpers.RequireAuth(ctx, c, UserRoles.Admin);
            var body = await EndpointHelpers.ReadBodyAsync(ctx);
            var inc = c.IncidentService.SetAuto(id, body.AsBool("enabled"), user);
            return EndpointHelpers.Json(200, new Dictionary<string, object?> { ["incident"] = inc });
        });

        app.MapPost("/api/incidents/{id:long}/close", (long id, HttpContext ctx, SmartSwapContainer c) =>
        {
            var user = EndpointHelpers.RequireAuth(ctx, c, UserRoles.Admin);
            var inc = c.IncidentService.Close(id, user);
            return EndpointHelpers.Json(200, new Dictionary<string, object?> { ["incident"] = inc });
        });

        app.MapPut("/api/settings", async (HttpContext ctx, SmartSwapContainer c) =>
        {
            var user = EndpointHelpers.RequireAuth(ctx, c, UserRoles.Admin);
            var body = await EndpointHelpers.ReadBodyAsync(ctx);
            var val = c.IncidentService.SetAutoDefault(body.AsBool("auto_resolve_default"), user);
            return EndpointHelpers.Json(200, new Dictionary<string, object?> { ["auto_resolve_default"] = val });
        });

        app.MapGet("/api/audit-logs", (HttpContext ctx, SmartSwapContainer c) =>
        {
            EndpointHelpers.RequireAuth(ctx, c, UserRoles.Admin);
            return EndpointHelpers.Json(200, new Dictionary<string, object?>
            {
                ["audit_logs"] = c.AlertCmdRepo.ListAuditLogs(80),
            });
        });
    }
}
