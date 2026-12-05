using System.Text.Json;
using SmartSwapEV.Core;
using SmartSwapEV.Core.Config;
using SmartSwapEV.Core.Domain;
using SmartSwapEV.Core.Security;

namespace SmartSwapEV.Web.Endpoints;

internal static class EndpointHelpers
{
    public static IResult Json(int statusCode, object? payload) =>
        Results.Json(payload, CryptoHelper.JsonOptions, statusCode: statusCode);

    public static async Task<Dictionary<string, object?>> ReadBodyAsync(HttpContext ctx)
    {
        if (ctx.Request.ContentLength is 0)
            return new Dictionary<string, object?>(StringComparer.Ordinal);

        using var reader = new StreamReader(ctx.Request.Body);
        var raw = await reader.ReadToEndAsync();
        if (string.IsNullOrWhiteSpace(raw))
            return new Dictionary<string, object?>(StringComparer.Ordinal);

        try
        {
            var data = JsonSerializer.Deserialize<Dictionary<string, object?>>(raw);
            return data ?? new Dictionary<string, object?>(StringComparer.Ordinal);
        }
        catch
        {
            throw new AppException("Dữ liệu JSON không hợp lệ", 400, "INVALID_JSON");
        }
    }

    public static Dictionary<string, object?> RequireAuth(HttpContext ctx, SmartSwapContainer container, params string[] roles)
    {
        var authHeader = ctx.Request.Headers.Authorization.FirstOrDefault();
        var user = container.AuthService.AuthenticateBearer(authHeader);
        if (roles.Length > 0 && !roles.Contains(user.AsString("role"), StringComparer.Ordinal))
            throw new AppException("Tài khoản không có quyền thực hiện thao tác này", 403, "FORBIDDEN");
        return user;
    }

    public static Dictionary<string, object?> BuildUserStats(SmartSwapContainer container, IDictionary<string, object?> user)
    {
        var today = DateOnly.FromDateTime(DateTime.UtcNow);
        var since = today.AddDays(-6);
        var (swaps, energyWh, spentVnd, dailyMap) = container.SwapRepo.GetUserStats(
            user.AsLong("id"), since.ToString("yyyy-MM-dd"));

        var kwh = energyWh / 1000.0;
        var points = swaps * 10 + spentVnd / 1000;
        var tier = points >= 600 ? "Kim cương" : points >= 300 ? "Vàng" : points >= 100 ? "Bạc" : "Đồng";
        long? nextAt = points < 100 ? 100 : points < 300 ? 300 : points < 600 ? 600 : null;

        var daily = new List<Dictionary<string, object?>>(7);
        for (var i = 0; i < 7; i++)
        {
            var key = since.AddDays(i).ToString("yyyy-MM-dd");
            daily.Add(new Dictionary<string, object?>
            {
                ["date"] = key,
                ["spent_vnd"] = dailyMap.TryGetValue(key, out var val) ? val : 0L,
            });
        }

        return new Dictionary<string, object?>
        {
            ["total_swaps"] = swaps,
            ["total_kwh"] = Math.Round(kwh, 2),
            ["total_spent_vnd"] = spentVnd,
            ["green_km"] = Math.Round(kwh * AppSettings.KmPerKwh, 1),
            ["co2_saved_kg"] = Math.Round(kwh * AppSettings.Co2SavedKgPerKwh, 2),
            ["points"] = points,
            ["tier"] = tier,
            ["next_tier_points"] = nextAt,
            ["daily_spending"] = daily,
        };
    }
}
