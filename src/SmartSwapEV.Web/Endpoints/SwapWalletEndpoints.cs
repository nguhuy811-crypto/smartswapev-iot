using SmartSwapEV.Core;
using SmartSwapEV.Core.Domain;

namespace SmartSwapEV.Web.Endpoints;

internal static class SwapWalletEndpoints
{
    public static void Map(WebApplication app)
    {
        app.MapGet("/api/swaps", (HttpContext ctx, SmartSwapContainer c) =>
        {
            var user = EndpointHelpers.RequireAuth(ctx, c);
            long? uid = user.AsString("role") == UserRoles.Admin ? null : user.AsLong("id");
            return EndpointHelpers.Json(200, new Dictionary<string, object?>
            {
                ["swaps"] = c.SwapRepo.ListSwaps(uid, 50),
            });
        });

        app.MapGet("/api/wallet", (HttpContext ctx, SmartSwapContainer c) =>
        {
            var user = EndpointHelpers.RequireAuth(ctx, c);
            var allFlag = ctx.Request.Query["all"].FirstOrDefault() == "1";
            long? uid = user.AsString("role") == UserRoles.Admin && allFlag ? null : user.AsLong("id");
            var wal = user.AsLong("wallet_balance_vnd");
            var bonus = user.AsLong("bonus_balance_vnd");
            return EndpointHelpers.Json(200, new Dictionary<string, object?>
            {
                ["wallet_balance_vnd"] = wal,
                ["bonus_balance_vnd"] = bonus,
                ["total_balance_vnd"] = wal + bonus,
                ["transactions"] = c.SwapRepo.ListTransactions(uid, 50),
            });
        });

        app.MapGet("/api/stats/me", (HttpContext ctx, SmartSwapContainer c) =>
        {
            var user = EndpointHelpers.RequireAuth(ctx, c);
            return EndpointHelpers.Json(200, EndpointHelpers.BuildUserStats(c, user));
        });

        app.MapPost("/api/swaps/initiate", async (HttpContext ctx, SmartSwapContainer c) =>
        {
            var user = EndpointHelpers.RequireAuth(ctx, c);
            var body = await EndpointHelpers.ReadBodyAsync(ctx);
            var swap = c.SwapService.InitiateSwap(
                user.AsLong("id"),
                body.AsString("station_code"),
                body.AsString("auth_method", "QR"),
                body.TryGetValue("qr_token", out var q) ? q?.ToString() : null);
            return EndpointHelpers.Json(201, new Dictionary<string, object?> { ["swap"] = swap });
        });

        app.MapPost("/api/swaps/{sessionId}/return", async (string sessionId, HttpContext ctx, SmartSwapContainer c) =>
        {
            var user = EndpointHelpers.RequireAuth(ctx, c);
            var swap = c.SwapRepo.GetSwapByCodeOrId(sessionId)
                ?? throw new AppException("Không tìm thấy phiên đổi pin", 404, "SWAP_NOT_FOUND");
            if (user.AsString("role") != UserRoles.Admin && swap.AsLong("user_id") != user.AsLong("id"))
                throw new AppException("Không có quyền thao tác phiên này", 403, "FORBIDDEN");

            var body = await EndpointHelpers.ReadBodyAsync(ctx);
            IDictionary<string, object?>? bms = null;
            if (body.TryGetValue("measured_bms", out var bObj) && bObj is IDictionary<string, object?> bd)
                bms = bd;
            else if (bObj is System.Text.Json.JsonElement je && je.ValueKind == System.Text.Json.JsonValueKind.Object)
                bms = System.Text.Json.JsonSerializer.Deserialize<Dictionary<string, object?>>(je.GetRawText());

            var updated = c.SwapService.ConfirmBatteryReturned(sessionId, bms, user.AsString("username"));
            return EndpointHelpers.Json(200, new Dictionary<string, object?> { ["swap"] = updated });
        });

        app.MapPost("/api/swaps/{sessionId}/dispense", async (string sessionId, HttpContext ctx, SmartSwapContainer c) =>
        {
            var user = EndpointHelpers.RequireAuth(ctx, c);
            var swap = c.SwapRepo.GetSwapByCodeOrId(sessionId)
                ?? throw new AppException("Không tìm thấy phiên đổi pin", 404, "SWAP_NOT_FOUND");
            if (user.AsString("role") != UserRoles.Admin && swap.AsLong("user_id") != user.AsLong("id"))
                throw new AppException("Không có quyền thao tác phiên này", 403, "FORBIDDEN");

            var body = await EndpointHelpers.ReadBodyAsync(ctx);
            var disc = body.AsLong("discount_vnd", 0);
            var vCode = body.AsString("voucher_code").Trim();
            if (vCode.Length > 32) vCode = vCode[..32];
            var result = c.SwapService.ConfirmBatteryDispensed(
                sessionId, user.AsString("username"), disc, string.IsNullOrEmpty(vCode) ? null : vCode);
            return EndpointHelpers.Json(200, result);
        });

        app.MapPost("/api/swaps/{sessionId}/cancel", (string sessionId, HttpContext ctx, SmartSwapContainer c) =>
        {
            var user = EndpointHelpers.RequireAuth(ctx, c);
            var cancelled = c.SwapService.CancelSwap(sessionId, user);
            return EndpointHelpers.Json(200, new Dictionary<string, object?> { ["swap"] = cancelled });
        });

        app.MapPost("/api/wallet/topup", async (HttpContext ctx, SmartSwapContainer c) =>
        {
            var user = EndpointHelpers.RequireAuth(ctx, c);
            var body = await EndpointHelpers.ReadBodyAsync(ctx);
            var amount = body.AsLong("amount_vnd", 0);
            var method = body.ContainsKey("payment_method") ? body.AsString("payment_method", "MOMO_QR") : "MOMO_QR";
            return EndpointHelpers.Json(200, c.SwapService.TopupWallet(user.AsLong("id"), amount, method));
        });

        app.MapPost("/api/wallet/withdraw", async (HttpContext ctx, SmartSwapContainer c) =>
        {
            var user = EndpointHelpers.RequireAuth(ctx, c);
            var body = await EndpointHelpers.ReadBodyAsync(ctx);
            return EndpointHelpers.Json(200, c.SwapService.WithdrawWallet(
                user.AsLong("id"),
                body.AsLong("amount_vnd", 0),
                body.AsString("bank_name"),
                body.AsString("account_number"),
                body.AsString("account_holder")));
        });

        app.MapGet("/api/admin/overview", (HttpContext ctx, SmartSwapContainer c) =>
        {
            EndpointHelpers.RequireAuth(ctx, c, UserRoles.Admin);
            var allSwaps = c.SwapRepo.ListSwaps(null, 200);
            var done = allSwaps.Where(s => s.AsString("state") == SwapStates.Completed).ToList();
            return EndpointHelpers.Json(200, new Dictionary<string, object?>
            {
                ["total_revenue_vnd"] = done.Sum(s => s.AsLong("fee_vnd")),
                ["completed_swaps"] = done.Count,
                ["total_kwh"] = Math.Round(done.Sum(s => s.AsDouble("energy_delta_wh")) / 1000.0, 2),
                ["riders"] = c.UserRepo.ListRidersWithStats(),
                ["recent_swaps"] = allSwaps.Take(20).ToList(),
            });
        });

        app.MapPost("/api/admin/users/{id:long}/credit", async (long id, HttpContext ctx, SmartSwapContainer c) =>
        {
            var user = EndpointHelpers.RequireAuth(ctx, c, UserRoles.Admin);
            var body = await EndpointHelpers.ReadBodyAsync(ctx);
            var kind = body.ContainsKey("balance_kind") ? body.AsString("balance_kind", "BONUS") : "BONUS";
            return EndpointHelpers.Json(200, c.SwapService.AdminCreditWallet(
                id, body.AsLong("amount_vnd", 0), body.AsString("reason"), user, kind));
        });

        app.MapPost("/api/admin/users/delete", async (HttpContext ctx, SmartSwapContainer c) =>
        {
            var user = EndpointHelpers.RequireAuth(ctx, c, UserRoles.Admin);
            var body = await EndpointHelpers.ReadBodyAsync(ctx);
            var ids = new List<long>();
            if (body.TryGetValue("user_ids", out var raw) && raw is not null)
            {
                if (raw is System.Text.Json.JsonElement je && je.ValueKind == System.Text.Json.JsonValueKind.Array)
                {
                    foreach (var el in je.EnumerateArray())
                    {
                        if (el.ValueKind == System.Text.Json.JsonValueKind.Number && el.TryGetInt64(out var n))
                            ids.Add(n);
                        else if (el.ValueKind == System.Text.Json.JsonValueKind.String && long.TryParse(el.GetString(), out var ns))
                            ids.Add(ns);
                    }
                }
                else if (raw is System.Collections.IEnumerable seq && raw is not string)
                {
                    foreach (var item in seq)
                    {
                        if (item is not null && long.TryParse(item.ToString(), out var n))
                            ids.Add(n);
                    }
                }
            }
            var result = c.UserRepo.DeleteRiders(ids, user);
            c.SseBroker.Publish("users", result);
            return EndpointHelpers.Json(200, result);
        });

        app.MapDelete("/api/admin/users/{id:long}", (long id, HttpContext ctx, SmartSwapContainer c) =>
        {
            var user = EndpointHelpers.RequireAuth(ctx, c, UserRoles.Admin);
            var result = c.UserRepo.DeleteRiders([id], user);
            c.SseBroker.Publish("users", result);
            return EndpointHelpers.Json(200, result);
        });
    }
}
