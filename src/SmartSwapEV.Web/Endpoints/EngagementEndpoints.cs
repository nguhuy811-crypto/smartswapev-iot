using System.Text.RegularExpressions;
using SmartSwapEV.Core;
using SmartSwapEV.Core.Domain;
using SmartSwapEV.Core.Security;

namespace SmartSwapEV.Web.Endpoints;

internal static partial class EngagementEndpoints
{
    [GeneratedRegex(@"[^A-Z0-9_-]")]
    private static partial Regex PromoSanitizeRegex();

    public static void Map(WebApplication app)
    {
        // ---- Notices ----
        app.MapGet("/api/notices", (HttpContext ctx, SmartSwapContainer c) =>
        {
            var user = EndpointHelpers.RequireAuth(ctx, c);
            var showAll = user.AsString("role") == UserRoles.Admin && ctx.Request.Query["all"].FirstOrDefault() == "1";
            return EndpointHelpers.Json(200, new Dictionary<string, object?>
            {
                ["notices"] = c.IncidentRepo.ListNotices(activeOnly: !showAll),
            });
        });

        app.MapPost("/api/notices", async (HttpContext ctx, SmartSwapContainer c) =>
        {
            var user = EndpointHelpers.RequireAuth(ctx, c, UserRoles.Admin);
            var body = await EndpointHelpers.ReadBodyAsync(ctx);
            var stCode = body.TryGetValue("station_code", out var sc) && sc is not null && !string.IsNullOrWhiteSpace(sc.ToString())
                ? sc.ToString()
                : null;
            var n = c.IncidentService.Broadcast(
                user, body.AsString("title"), body.AsString("message"),
                body.AsString("level", "info"), stCode);
            return EndpointHelpers.Json(201, new Dictionary<string, object?> { ["notice"] = n });
        });

        app.MapPost("/api/notices/{id:long}/end", (long id, HttpContext ctx, SmartSwapContainer c) =>
        {
            var user = EndpointHelpers.RequireAuth(ctx, c, UserRoles.Admin);
            var n = c.IncidentService.EndNotice(id, user);
            return EndpointHelpers.Json(200, new Dictionary<string, object?> { ["notice"] = n });
        });

        // ---- Promos ----
        app.MapGet("/api/promos", (SmartSwapContainer c) =>
            EndpointHelpers.Json(200, new Dictionary<string, object?> { ["promos"] = c.IncidentRepo.ListPromos() }));

        app.MapPost("/api/promos", async (HttpContext ctx, SmartSwapContainer c) =>
        {
            var user = EndpointHelpers.RequireAuth(ctx, c, UserRoles.Admin);
            var body = await EndpointHelpers.ReadBodyAsync(ctx);
            var code = PromoSanitizeRegex().Replace(body.AsString("code").Trim().ToUpperInvariant(), "");
            var title = body.AsString("title").Trim();
            var ptype = body.ContainsKey("type") ? body.AsString("type", "fixed").Trim().ToLowerInvariant() : "fixed";
            var val = body.AsLong("value", 0);
            var maxVal = body.ContainsKey("max") && body["max"] is not null ? body.AsLong("max", val) : val;

            if (code.Length < 3 || code.Length > 24 || title.Length == 0 || val <= 0 || ptype is not ("fixed" or "pct"))
                throw new AppException("Vui lòng nhập mã (>=3 ký tự), tiêu đề và mức giảm hợp lệ", 400, "INVALID_PROMO");

            maxVal = ptype == "fixed" ? val : Math.Max(1, maxVal);
            var descRaw = body.AsString("desc").Trim();
            var desc = !string.IsNullOrEmpty(descRaw)
                ? descRaw
                : ptype == "pct"
                    ? $"Giảm {val}% tối đa {CryptoHelper.FormatVnd(maxVal)} đ khi đổi pin"
                    : $"Giảm trực tiếp {CryptoHelper.FormatVnd(val)} đ cho mọi lượt đổi pin";

            var tag = body.ContainsKey("tag") ? body.AsString("tag", "Mới").Trim() : "Mới";
            if (string.IsNullOrEmpty(tag)) tag = "Mới";
            if (tag.Length > 20) tag = tag[..20];

            var existing = c.IncidentRepo.GetPromo(code);
            var promo = c.IncidentRepo.UpsertPromo(
                code, title, desc, ptype, val, maxVal, tag,
                builtin: existing is not null && existing.AsBool("builtin"));

            c.AlertCmdRepo.AddAuditLog(
                "CREATE_PROMO", "PROMO", code,
                new Dictionary<string, object?> { ["title"] = title, ["type"] = ptype, ["value"] = val },
                user.AsLong("id"), user.AsString("username"));
            c.SseBroker.Publish("promos", new Dictionary<string, object?> { ["code"] = code });
            return EndpointHelpers.Json(201, new Dictionary<string, object?> { ["promo"] = promo });
        });

        app.MapDelete("/api/promos/{code}", (string code, HttpContext ctx, SmartSwapContainer c) =>
        {
            var user = EndpointHelpers.RequireAuth(ctx, c, UserRoles.Admin);
            var clean = code.Trim().ToUpperInvariant();
            var promo = c.IncidentRepo.GetPromo(clean)
                ?? throw new AppException($"Không tìm thấy mã ưu đãi {clean}", 404, "PROMO_NOT_FOUND");
            if (promo.AsBool("builtin"))
                throw new AppException("Không thể xóa mã mặc định của hệ thống", 400, "CANNOT_DELETE_BUILTIN_PROMO");

            c.IncidentRepo.DeletePromo(clean);
            c.AlertCmdRepo.AddAuditLog("DELETE_PROMO", "PROMO", clean, new(), user.AsLong("id"), user.AsString("username"));
            c.SseBroker.Publish("promos", new Dictionary<string, object?> { ["code"] = clean, ["deleted"] = true });
            return EndpointHelpers.Json(200, new Dictionary<string, object?> { ["deleted"] = true, ["code"] = clean });
        });

        // ---- Loyalty ----
        app.MapGet("/api/loyalty/me", (HttpContext ctx, SmartSwapContainer c) =>
        {
            var user = EndpointHelpers.RequireAuth(ctx, c);
            return EndpointHelpers.Json(200, new Dictionary<string, object?>
            {
                ["loyalty"] = c.IncidentRepo.GetLoyalty(user.AsLong("id")),
            });
        });

        app.MapPut("/api/loyalty/me", async (HttpContext ctx, SmartSwapContainer c) =>
        {
            var user = EndpointHelpers.RequireAuth(ctx, c);
            var body = await EndpointHelpers.ReadBodyAsync(ctx);
            return EndpointHelpers.Json(200, new Dictionary<string, object?>
            {
                ["loyalty"] = c.IncidentRepo.SaveLoyalty(user.AsLong("id"), body),
            });
        });

        // ---- Feedback (1-time per account) ----
        app.MapGet("/api/feedback/me", (HttpContext ctx, SmartSwapContainer c) =>
        {
            var user = EndpointHelpers.RequireAuth(ctx, c);
            return EndpointHelpers.Json(200, new Dictionary<string, object?>
            {
                ["feedback"] = c.IncidentRepo.GetUserFeedback(user.AsLong("id")),
            });
        });

        app.MapGet("/api/feedback", (HttpContext ctx, SmartSwapContainer c) =>
        {
            EndpointHelpers.RequireAuth(ctx, c, UserRoles.Admin);
            var items = c.IncidentRepo.ListFeedback();
            var avg = items.Count > 0 ? Math.Round(items.Average(i => i.AsDouble("rating")), 2) : 0.0;
            return EndpointHelpers.Json(200, new Dictionary<string, object?>
            {
                ["feedback"] = items,
                ["summary"] = new Dictionary<string, object?> { ["count"] = items.Count, ["avg"] = avg },
            });
        });

        app.MapPost("/api/feedback", async (HttpContext ctx, SmartSwapContainer c) =>
        {
            var user = EndpointHelpers.RequireAuth(ctx, c);
            var body = await EndpointHelpers.ReadBodyAsync(ctx);
            var rating = (int)body.AsLong("rating", 0);
            if (rating < 1 || rating > 5)
                throw new AppException("Vui lòng chọn số sao từ 1 đến 5", 400, "INVALID_RATING");

            var cat = body.ContainsKey("category") ? body.AsString("category", "general") : "general";
            if (cat.Length > 30) cat = cat[..30];
            var comment = body.AsString("comment").Trim();
            if (comment.Length > 1000) comment = comment[..1000];

            var fb = c.IncidentRepo.CreateFeedback(user.AsLong("id"), rating, cat, comment)
                ?? throw new AppException("Mỗi tài khoản chỉ được gửi đánh giá 1 lần duy nhất", 409, "FEEDBACK_ALREADY_SUBMITTED");

            c.AlertCmdRepo.AddAuditLog(
                "FEEDBACK_SUBMITTED", "USER", user.AsString("username"),
                new Dictionary<string, object?> { ["rating"] = rating },
                user.AsLong("id"), user.AsString("username"));
            c.SseBroker.Publish("feedback", new Dictionary<string, object?> { ["id"] = fb.AsLong("id"), ["rating"] = rating });
            return EndpointHelpers.Json(201, new Dictionary<string, object?> { ["feedback"] = fb });
        });
    }
}
