using SmartSwapEV.Core;
using SmartSwapEV.Core.Domain;

namespace SmartSwapEV.Web.Endpoints;

internal static class AuthEndpoints
{
    public static void Map(WebApplication app)
    {
        app.MapGet("/api/auth/me", (HttpContext ctx, SmartSwapContainer c) =>
        {
            var user = EndpointHelpers.RequireAuth(ctx, c);
            var uid = user.AsLong("id");
            return EndpointHelpers.Json(200, new Dictionary<string, object?>
            {
                ["user"] = user,
                ["active_battery"] = c.BatteryRepo.GetUserActiveBattery(uid),
                ["active_swap"] = c.SwapRepo.GetActiveSwapForUser(uid),
            });
        });

        app.MapGet("/api/auth/biometric", (HttpContext ctx, SmartSwapContainer c) =>
        {
            var user = EndpointHelpers.RequireAuth(ctx, c);
            return EndpointHelpers.Json(200, new Dictionary<string, object?>
            {
                ["devices"] = c.AuthService.ListBiometric(user),
            });
        });

        app.MapPut("/api/users/me", async (HttpContext ctx, SmartSwapContainer c) =>
        {
            var user = EndpointHelpers.RequireAuth(ctx, c);
            var body = await EndpointHelpers.ReadBodyAsync(ctx);
            var updated = c.AuthService.UpdateProfile(user, body);
            return EndpointHelpers.Json(200, new Dictionary<string, object?> { ["user"] = updated });
        });

        app.MapPost("/api/auth/login", async (HttpContext ctx, SmartSwapContainer c) =>
        {
            var body = await EndpointHelpers.ReadBodyAsync(ctx);
            var identifier = body.ContainsKey("identifier") ? body.AsString("identifier") : body.AsString("username");
            var password = body.AsString("password");
            return EndpointHelpers.Json(200, c.AuthService.Login(identifier, password));
        });

        app.MapPost("/api/auth/register", async (HttpContext ctx, SmartSwapContainer c) =>
        {
            var body = await EndpointHelpers.ReadBodyAsync(ctx);
            var res = c.AuthService.Register(
                body.AsString("full_name"),
                body.AsString("phone"),
                body.AsString("email"),
                body.AsString("password"),
                body.AsString("vehicle_plate"),
                body.AsString("battery_uid"));
            return EndpointHelpers.Json(201, res);
        });

        app.MapPost("/api/users/me/battery", async (HttpContext ctx, SmartSwapContainer c) =>
        {
            var user = EndpointHelpers.RequireAuth(ctx, c);
            var body = await EndpointHelpers.ReadBodyAsync(ctx);
            var bat = c.AuthService.RegisterBatteryOnce(user, body.AsString("battery_uid"));
            return EndpointHelpers.Json(201, new Dictionary<string, object?> { ["battery"] = bat });
        });

        app.MapPost("/api/auth/otp/request", async (HttpContext ctx, SmartSwapContainer c) =>
        {
            var body = await EndpointHelpers.ReadBodyAsync(ctx);
            return EndpointHelpers.Json(200, c.AuthService.RequestOtp(body.AsString("phone")));
        });

        app.MapPost("/api/auth/otp/verify", async (HttpContext ctx, SmartSwapContainer c) =>
        {
            var body = await EndpointHelpers.ReadBodyAsync(ctx);
            return EndpointHelpers.Json(200, c.AuthService.VerifyOtp(body.AsString("phone"), body.AsString("otp")));
        });

        app.MapPost("/api/auth/biometric/enroll", async (HttpContext ctx, SmartSwapContainer c) =>
        {
            var user = EndpointHelpers.RequireAuth(ctx, c);
            var body = await EndpointHelpers.ReadBodyAsync(ctx);
            var res = c.AuthService.EnrollBiometric(
                user,
                body.AsString("credential_id"),
                body.AsString("device_name"),
                body.AsString("method", "WEBAUTHN"));
            var cred = (IDictionary<string, object?>)res["credential"]!;
            c.AlertCmdRepo.AddAuditLog(
                "BIOMETRIC_ENABLED", "USER", user.AsString("username"),
                new Dictionary<string, object?> { ["device"] = cred.AsString("device_name"), ["method"] = cred.AsString("method") },
                user.AsLong("id"), user.AsString("username"));
            return EndpointHelpers.Json(201, res);
        });

        app.MapPost("/api/auth/biometric/login", async (HttpContext ctx, SmartSwapContainer c) =>
        {
            var body = await EndpointHelpers.ReadBodyAsync(ctx);
            return EndpointHelpers.Json(200, c.AuthService.BiometricLogin(body.AsString("credential_id"), body.AsString("device_secret")));
        });

        app.MapPost("/api/auth/biometric/disable", async (HttpContext ctx, SmartSwapContainer c) =>
        {
            var user = EndpointHelpers.RequireAuth(ctx, c);
            var body = await EndpointHelpers.ReadBodyAsync(ctx);
            var cid = body.TryGetValue("credential_id", out var val) ? val?.ToString() : null;
            var removed = c.AuthService.DisableBiometric(user, cid);
            c.AlertCmdRepo.AddAuditLog(
                "BIOMETRIC_DISABLED", "USER", user.AsString("username"),
                new Dictionary<string, object?> { ["removed"] = removed },
                user.AsLong("id"), user.AsString("username"));
            return EndpointHelpers.Json(200, new Dictionary<string, object?> { ["removed"] = removed });
        });

        app.MapPost("/api/auth/change-password", async (HttpContext ctx, SmartSwapContainer c) =>
        {
            var user = EndpointHelpers.RequireAuth(ctx, c);
            var body = await EndpointHelpers.ReadBodyAsync(ctx);
            c.AuthService.ChangePassword(user, body.AsString("old_password"), body.AsString("new_password"));
            return EndpointHelpers.Json(200, new Dictionary<string, object?> { ["ok"] = true });
        });

        app.MapPost("/api/auth/qr-token", async (HttpContext ctx, SmartSwapContainer c) =>
        {
            var user = EndpointHelpers.RequireAuth(ctx, c);
            var body = await EndpointHelpers.ReadBodyAsync(ctx);
            var stationCode = body.ContainsKey("station_code") ? body.AsString("station_code", "STN-HUST-01") : "STN-HUST-01";
            var st = c.StationRepo.GetStationByCode(stationCode)
                ?? throw new AppException($"Không tìm thấy trạm {stationCode}", 404, "STATION_NOT_FOUND");
            _ = st;
            return EndpointHelpers.Json(200, c.AuthService.IssueQrToken(user.AsLong("id"), stationCode));
        });
    }
}
