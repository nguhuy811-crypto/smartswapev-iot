using SmartSwapEV.Core;
using SmartSwapEV.Core.Config;
using SmartSwapEV.Core.Domain;
using SmartSwapEV.Core.Security;
using SmartSwapEV.HardwareSim;
using SmartSwapEV.Web.Endpoints;
using SmartSwapEV.Web.Services;

var builder = WebApplication.CreateBuilder(args);

// Honor Railway/cloud PORT variable when ASPNETCORE_URLS is not explicitly set
var aspUrls = Environment.GetEnvironmentVariable("ASPNETCORE_URLS");
if (string.IsNullOrWhiteSpace(aspUrls))
{
    var port = Environment.GetEnvironmentVariable("PORT") ?? "3000";
    builder.WebHost.UseUrls($"http://*:{port}");
}

builder.Services.AddSingleton(_ => new AppSettings());
builder.Services.AddSingleton(sp => new SmartSwapContainer(sp.GetRequiredService<AppSettings>()));
builder.Services.AddSingleton<IStationGateway>(sp => new DirectStationGateway(sp.GetRequiredService<SmartSwapContainer>().IoTService));
builder.Services.AddSingleton(sp => new HardwareSimCluster(sp.GetRequiredService<IStationGateway>()));

builder.Services.AddHostedService<HeartbeatWatchdogService>();
builder.Services.AddHostedService<IncidentAutoResolverService>();
builder.Services.AddHostedService<HardwareSimHostedService>();

var app = builder.Build();

// Ensure SQLite DB + seed exist cleanly on boot and hydrate simulator with persisted slot states
var bootContainer = app.Services.GetRequiredService<SmartSwapContainer>();
app.Services.GetRequiredService<HardwareSimCluster>().HydrateFromStations(bootContainer.StationRepo.ListStations());

// Unified CORS headers, OPTIONS preflight, and domain AppException -> JSON error handling
app.Use(async (ctx, next) =>
{
    ctx.Response.Headers["Access-Control-Allow-Origin"] = "*";
    ctx.Response.Headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS";
    ctx.Response.Headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization, X-Station-Key";

    if (HttpMethods.IsOptions(ctx.Request.Method))
    {
        ctx.Response.StatusCode = 204;
        return;
    }

    try
    {
        await next();
    }
    catch (AppException ex) when (!ctx.Response.HasStarted)
    {
        ctx.Response.StatusCode = ex.StatusCode;
        ctx.Response.ContentType = "application/json; charset=utf-8";
        await ctx.Response.WriteAsync(CryptoHelper.JsonSerialize(new Dictionary<string, object?>
        {
            ["error"] = ex.Message,
            ["code"] = ex.Code,
        }));
    }
    catch (Exception ex) when (!ctx.Response.HasStarted)
    {
        ctx.Response.StatusCode = 500;
        ctx.Response.ContentType = "application/json; charset=utf-8";
        await ctx.Response.WriteAsync(CryptoHelper.JsonSerialize(new Dictionary<string, object?>
        {
            ["error"] = $"Lỗi máy chủ nội bộ: {ex.Message}",
            ["code"] = "INTERNAL_ERROR",
        }));
    }
});

// Serve static SPA assets with no-cache on html/js/css (matching Tier 3 Python behavior)
app.Use(async (ctx, next) =>
{
    if (string.Equals(ctx.Request.Path.Value, "/sim", StringComparison.Ordinal))
    {
        ctx.Response.Redirect("/sim/");
        return;
    }
    await next();
});
app.UseDefaultFiles();
app.UseStaticFiles(new StaticFileOptions
{
    OnPrepareResponse = ctx =>
    {
        var ext = Path.GetExtension(ctx.File.Name).ToLowerInvariant();
        if (ext is ".html" or ".js" or ".css")
            ctx.Context.Response.Headers["Cache-Control"] = "no-cache";
    },
});

// Map all 3-tier REST & SSE endpoints
StreamHealthEndpoints.Map(app);
AuthEndpoints.Map(app);
StationSafetyEndpoints.Map(app);
SwapWalletEndpoints.Map(app);
EngagementEndpoints.Map(app);
IoTEndpoints.Map(app);

// JSON 404 fallback for unknown /api/* paths
app.Map("/api/{**rest}", (HttpContext ctx) => EndpointHelpers.Json(404, new Dictionary<string, object?>
{
    ["error"] = $"Endpoint {ctx.Request.Method} {ctx.Request.Path} không tồn tại",
    ["code"] = "NOT_FOUND",
}));

app.Run();

/// <summary>
/// Exposed for WebApplicationFactory integration tests.
/// </summary>
public partial class Program { }
