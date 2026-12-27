using System.Text;
using SmartSwapEV.Core;
using SmartSwapEV.Core.Security;

namespace SmartSwapEV.Web.Endpoints;

internal static class StreamHealthEndpoints
{
    private const string ApiDocsHtml = """
        <!DOCTYPE html><html lang="vi"><head><meta charset="utf-8"><title>SmartSwapEV C# .NET 10 API</title>
        <style>body{font-family:system-ui,sans-serif;background:#0b1220;color:#e2e8f0;max-width:860px;margin:40px auto;padding:0 20px;line-height:1.6}
        h1{color:#34d399} code{background:#1e293b;padding:2px 6px;border-radius:4px;color:#38bdf8}
        li{margin:6px 0}</style></head><body>
        <h1>SmartSwapEV-IoT — Tier 2 REST &amp; SSE API (C# / ASP.NET Core .NET 10)</h1>
        <ul>
          <li><code>GET /api/health</code> — Trạng thái server, runtime &amp; số thuê bao SSE</li>
          <li><code>GET /api/stream</code> — Server-Sent Events thời gian thực</li>
          <li><code>POST /api/auth/login</code>, <code>/api/auth/register</code>, <code>GET /api/auth/me</code></li>
          <li><code>GET /api/stations</code>, <code>GET /api/batteries</code>, <code>GET /api/alerts</code>, <code>GET /api/rules</code></li>
          <li><code>POST /api/swaps/initiate</code>, <code>/return</code>, <code>/dispense</code>, <code>/cancel</code></li>
          <li><code>POST /api/wallet/topup</code>, <code>/api/wallet/withdraw</code>, <code>POST /api/admin/users/delete</code></li>
          <li><code>GET/POST/DELETE /api/promos</code>, <code>GET/PUT /api/loyalty/me</code>, <code>GET/POST /api/feedback</code>, <code>GET /api/feedback/me</code></li>
          <li><code>POST /api/iot/telemetry</code>, <code>/rfid-tap</code>, <code>/swap-event</code>, <code>/local-reset</code> (Wokwi: <a href="https://wokwi.com/projects/484569112219097089" target="_blank" rel="noopener">ESP32 #484569112219097089</a>)</li>
          <li><code>POST /api/admin/sim</code>, <code>GET /sim/</code> (Bàn phần cứng Tầng 1)</li>
        </ul></body></html>
        """;

    public static void Map(WebApplication app)
    {
        app.MapGet("/api/docs", () => Results.Content(ApiDocsHtml, "text/html; charset=utf-8"));

        app.MapGet("/api/health", (SmartSwapContainer c) =>
        {
            var stations = c.StationRepo.ListStations();
            return EndpointHelpers.Json(200, new Dictionary<string, object?>
            {
                ["status"] = "OK",
                ["service"] = "SmartSwapEV-IoT Tier 2 Backend (C# .NET 10)",
                ["runtime"] = "C# / .NET 10",
                ["time"] = CryptoHelper.UtcNowIso(),
                ["stations_count"] = stations.Count,
                ["sse_subscribers"] = c.SseBroker.SubscriberCount(),
            });
        });

        app.MapGet("/api/stream", async (HttpContext ctx, SmartSwapContainer c) =>
        {
            ctx.Response.StatusCode = 200;
            ctx.Response.Headers.ContentType = "text/event-stream; charset=utf-8";
            ctx.Response.Headers.CacheControl = "no-cache";
            ctx.Response.Headers["X-Accel-Buffering"] = "no";
            ctx.Response.Headers.Connection = "keep-alive";

            var (clientId, reader) = c.SseBroker.Subscribe();
            try
            {
                var hello = CryptoHelper.JsonSerialize(new Dictionary<string, object?>
                {
                    ["event"] = "connected",
                    ["data"] = new Dictionary<string, object?> { ["client_id"] = clientId },
                    ["ts"] = CryptoHelper.UtcNowIso(),
                });
                await ctx.Response.WriteAsync($"event: connected\ndata: {hello}\n\n", Encoding.UTF8, ctx.RequestAborted);
                await ctx.Response.Body.FlushAsync(ctx.RequestAborted);

                using var cts = CancellationTokenSource.CreateLinkedTokenSource(ctx.RequestAborted);
                while (!ctx.RequestAborted.IsCancellationRequested)
                {
                    using var delayCts = new CancellationTokenSource(TimeSpan.FromSeconds(15));
                    using var linked = CancellationTokenSource.CreateLinkedTokenSource(ctx.RequestAborted, delayCts.Token);
                    try
                    {
                        if (await reader.WaitToReadAsync(linked.Token))
                        {
                            while (reader.TryRead(out var evt))
                            {
                                await ctx.Response.WriteAsync($"event: {evt.EventType}\ndata: {evt.PayloadJson}\n\n", Encoding.UTF8, ctx.RequestAborted);
                                await ctx.Response.Body.FlushAsync(ctx.RequestAborted);
                            }
                        }
                        else
                        {
                            break;
                        }
                    }
                    catch (OperationCanceledException) when (delayCts.IsCancellationRequested && !ctx.RequestAborted.IsCancellationRequested)
                    {
                        await ctx.Response.WriteAsync(": keepalive\n\n", Encoding.UTF8, ctx.RequestAborted);
                        await ctx.Response.Body.FlushAsync(ctx.RequestAborted);
                    }
                }
            }
            catch (OperationCanceledException) { /* client closed SSE stream */ }
            catch (IOException) { /* broken pipe / abort */ }
            finally
            {
                c.SseBroker.Unsubscribe(clientId);
            }
        });
    }
}
