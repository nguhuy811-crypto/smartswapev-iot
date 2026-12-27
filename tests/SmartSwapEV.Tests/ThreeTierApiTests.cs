using System.Net;
using System.Net.Http.Headers;
using System.Text;
using System.Text.Json;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.Extensions.DependencyInjection;
using SmartSwapEV.Core;
using SmartSwapEV.Core.Config;
using SmartSwapEV.Core.Domain;
using SmartSwapEV.HardwareSim;
using Xunit;

namespace SmartSwapEV.Tests;

public sealed class SmartSwapWebFactory : WebApplicationFactory<Program>, IDisposable
{
    public string TempDir { get; } = Path.Combine(Path.GetTempPath(), "smartswap_api_" + Guid.NewGuid().ToString("N"));

    protected override void ConfigureWebHost(IWebHostBuilder builder)
    {
        Directory.CreateDirectory(TempDir);
        builder.ConfigureServices(services =>
        {
            var existing = services.FirstOrDefault(s => s.ServiceType == typeof(AppSettings));
            if (existing is not null) services.Remove(existing);
            services.AddSingleton(new AppSettings(
                dbPath: Path.Combine(TempDir, "e2e.db"),
                dataDir: TempDir,
                hmacSecret: "e2e-api-secret-key",
                disableBackgroundWorkers: true));
        });
    }

    protected override void Dispose(bool disposing)
    {
        base.Dispose(disposing);
        if (disposing)
        {
            try { Directory.Delete(TempDir, recursive: true); } catch { /* ignore */ }
        }
    }
}

public sealed class ThreeTierApiTests
{
    private static async Task<(HttpStatusCode Status, JsonElement Body)> HttpJsonAsync(
        HttpClient client, HttpMethod method, string path, object? payload = null, string? token = null, string? stationKey = null)
    {
        using var req = new HttpRequestMessage(method, path);
        if (payload is not null)
            req.Content = new StringContent(JsonSerializer.Serialize(payload), Encoding.UTF8, "application/json");
        if (!string.IsNullOrEmpty(token))
            req.Headers.Authorization = new AuthenticationHeaderValue("Bearer", token);
        if (!string.IsNullOrEmpty(stationKey))
            req.Headers.Add("X-Station-Key", stationKey);

        using var resp = await client.SendAsync(req);
        var text = await resp.Content.ReadAsStringAsync();
        using var doc = string.IsNullOrWhiteSpace(text) ? JsonDocument.Parse("{}") : JsonDocument.Parse(text);
        return (resp.StatusCode, doc.RootElement.Clone());
    }

    private static async Task<string> LoginTokenAsync(HttpClient client, string identifier, string password)
    {
        var (st, body) = await HttpJsonAsync(client, HttpMethod.Post, "/api/auth/login", new { identifier, password });
        Assert.Equal(HttpStatusCode.OK, st);
        return body.GetProperty("token").GetString()!;
    }

    [Fact]
    public async Task HealthStaticCorsAndFeedbackOneTimeWork()
    {
        using var factory = new SmartSwapWebFactory();
        using var client = factory.CreateClient();

        // 1. Health & static frontend
        var (hSt, hBody) = await HttpJsonAsync(client, HttpMethod.Get, "/api/health");
        Assert.Equal(HttpStatusCode.OK, hSt);
        Assert.Equal("OK", hBody.GetProperty("status").GetString());
        Assert.Equal("C# / .NET 10", hBody.GetProperty("runtime").GetString());

        using var homeResp = await client.GetAsync("/");
        Assert.Equal(HttpStatusCode.OK, homeResp.StatusCode);
        Assert.Contains("SmartSwapEV", await homeResp.Content.ReadAsStringAsync());

        using var noRedirectClient = factory.CreateClient(new WebApplicationFactoryClientOptions { AllowAutoRedirect = false });
        using var simRedirect = await noRedirectClient.GetAsync("/sim");
        Assert.Equal(HttpStatusCode.Redirect, simRedirect.StatusCode);
        Assert.Equal("/sim/", simRedirect.Headers.Location?.ToString());

        using var simResp = await noRedirectClient.GetAsync("/sim/");
        Assert.Equal(HttpStatusCode.OK, simResp.StatusCode);
        Assert.Contains("STN-HUST-01", await simResp.Content.ReadAsStringAsync());

        // 2. CORS headers on API + SSE headers
        using var corsResp = await client.GetAsync("/api/promos");
        Assert.Equal(HttpStatusCode.OK, corsResp.StatusCode);
        Assert.Equal("*", corsResp.Headers.GetValues("Access-Control-Allow-Origin").First());

        // 3. Guest mode removed & real registration requires 1-time battery_uid + 1-time feedback enforcement
        var (gRemovedSt, _) = await HttpJsonAsync(client, HttpMethod.Post, "/api/auth/guest", new { });
        Assert.Equal(HttpStatusCode.NotFound, gRemovedSt);

        var (regSt, regBody) = await HttpJsonAsync(client, HttpMethod.Post, "/api/auth/register", new
        {
            full_name = "Khách Đăng Ký Thật",
            phone = "0955667788",
            email = "that.dangky@gmail.com",
            password = "password1",
            vehicle_plate = "29K1-55555",
            battery_uid = "BAT-API-888",
        });
        Assert.Equal(HttpStatusCode.Created, regSt);
        var gtok = regBody.GetProperty("token").GetString()!;
        Assert.Equal(0, regBody.GetProperty("user").GetProperty("wallet_balance_vnd").GetInt64());
        Assert.Equal(0, regBody.GetProperty("user").GetProperty("bonus_balance_vnd").GetInt64());

        var (dupBatOnceSt, dupBatOnceBody) = await HttpJsonAsync(client, HttpMethod.Post, "/api/users/me/battery", new { battery_uid = "BAT-API-999" }, gtok);
        Assert.Equal(HttpStatusCode.Conflict, dupBatOnceSt);
        Assert.Equal("BATTERY_ALREADY_REGISTERED", dupBatOnceBody.GetProperty("code").GetString());

        var rtok = await LoginTokenAsync(client, "0912345678", "rider123");
        var atok = await LoginTokenAsync(client, "admin@gmail.com", "admin");

        var (m0St, m0Body) = await HttpJsonAsync(client, HttpMethod.Get, "/api/feedback/me", token: gtok);
        Assert.Equal(HttpStatusCode.OK, m0St);
        Assert.Equal(JsonValueKind.Null, m0Body.GetProperty("feedback").ValueKind);

        var (f1St, _) = await HttpJsonAsync(client, HttpMethod.Post, "/api/feedback", new { rating = 5, category = "ui", comment = "Giao diện C# rất đẹp" }, gtok);
        Assert.Equal(HttpStatusCode.Created, f1St);

        var (m1St, m1Body) = await HttpJsonAsync(client, HttpMethod.Get, "/api/feedback/me", token: gtok);
        Assert.Equal(HttpStatusCode.OK, m1St);
        Assert.Equal(5, m1Body.GetProperty("feedback").GetProperty("rating").GetInt32());

        var (dupSt, dupBody) = await HttpJsonAsync(client, HttpMethod.Post, "/api/feedback", new { rating = 4, category = "swap", comment = "Gửi lần 2" }, gtok);
        Assert.Equal(HttpStatusCode.Conflict, dupSt);
        Assert.Equal("FEEDBACK_ALREADY_SUBMITTED", dupBody.GetProperty("code").GetString());

        var (f2St, _) = await HttpJsonAsync(client, HttpMethod.Post, "/api/feedback", new { rating = 5, category = "swap", comment = "Đổi pin rất mượt" }, rtok);
        Assert.Equal(HttpStatusCode.Created, f2St);

        var (admSt, admBody) = await HttpJsonAsync(client, HttpMethod.Get, "/api/feedback", token: atok);
        Assert.Equal(HttpStatusCode.OK, admSt);
        Assert.Equal(2, admBody.GetProperty("summary").GetProperty("count").GetInt32());
    }

    [Fact]
    public async Task EndToEndQrSwapPromosLoyaltyAndSimulatorResetWork()
    {
        using var factory = new SmartSwapWebFactory();
        using var client = factory.CreateClient();

        var rtok = await LoginTokenAsync(client, "0912345678", "rider123");
        var atok = await LoginTokenAsync(client, "admin@gmail.com", "admin");

        // 1. /api/auth/me must show BAT-LFP-011 even right after logging in
        var (meSt, meBody) = await HttpJsonAsync(client, HttpMethod.Get, "/api/auth/me", token: rtok);
        Assert.Equal(HttpStatusCode.OK, meSt);
        Assert.Equal("BAT-LFP-011", meBody.GetProperty("active_battery").GetProperty("battery_uid").GetString());

        // 2. Full QR Swap + Tier 1 Hardware events
        var (qrSt, qrBody) = await HttpJsonAsync(client, HttpMethod.Post, "/api/auth/qr-token", new { station_code = "STN-HUST-01" }, rtok);
        Assert.Equal(HttpStatusCode.OK, qrSt);

        var (initSt, initBody) = await HttpJsonAsync(client, HttpMethod.Post, "/api/swaps/initiate", new
        {
            station_code = "STN-HUST-01",
            auth_method = "QR",
            qr_token = qrBody.GetProperty("qr_token").GetString(),
        }, rtok);
        Assert.Equal(HttpStatusCode.Created, initSt);
        var sessionCode = initBody.GetProperty("swap").GetProperty("session_code").GetString()!;

        var (retSt, _) = await HttpJsonAsync(client, HttpMethod.Post, $"/api/swaps/{sessionCode}/return", new { }, rtok);
        Assert.Equal(HttpStatusCode.OK, retSt);
        var (dispSt, dispBody) = await HttpJsonAsync(client, HttpMethod.Post, $"/api/swaps/{sessionCode}/dispense", new
        {
            discount_vnd = 10000,
            voucher_code = "CHAOBAN",
        }, rtok);
        Assert.Equal(HttpStatusCode.OK, dispSt);
        Assert.Equal("COMPLETED", dispBody.GetProperty("swap").GetProperty("state").GetString());

        // Check battery custody history & wallet vs bonus withdrawal enforcement
        var (histSt, histBody) = await HttpJsonAsync(client, HttpMethod.Get, "/api/batteries/BAT-LFP-011/history", token: atok);
        Assert.Equal(HttpStatusCode.OK, histSt);
        Assert.True(histBody.GetProperty("history").GetArrayLength() >= 2);

        // rider01 starts with seeded Tiền thưởng only (0 Tiền ví) so bank withdrawal must fail until real top-up
        var (wdFailSt, wdFailBody) = await HttpJsonAsync(client, HttpMethod.Post, "/api/wallet/withdraw", new
        {
            bank_name = "Vietcombank",
            account_number = "1903686868",
            account_holder = "NGUYEN MINH KHOA",
            amount_vnd = 20000,
        }, rtok);
        Assert.Equal(HttpStatusCode.BadRequest, wdFailSt);
        Assert.Equal("INSUFFICIENT_WALLET_BALANCE", wdFailBody.GetProperty("code").GetString());

        var (topupSt, topupBody) = await HttpJsonAsync(client, HttpMethod.Post, "/api/wallet/topup", new
        {
            amount_vnd = 50000,
            payment_method = "MOMO_QR",
        }, rtok);
        Assert.Equal(HttpStatusCode.OK, topupSt);
        Assert.Equal(50000L, topupBody.GetProperty("wallet_balance_vnd").GetInt64());

        var (wdSt, wdBody) = await HttpJsonAsync(client, HttpMethod.Post, "/api/wallet/withdraw", new
        {
            bank_name = "Vietcombank",
            account_number = "1903686868",
            account_holder = "NGUYEN MINH KHOA",
            amount_vnd = 20000,
        }, rtok);
        Assert.Equal(HttpStatusCode.OK, wdSt);
        Assert.Equal("BANK_WITHDRAW", wdBody.GetProperty("transaction").GetProperty("payment_method").GetString());
        Assert.Equal(30000L, wdBody.GetProperty("wallet_balance_vnd").GetInt64());

        // Bulk delete endpoint RBAC + cleanup verification
        var (delRegSt, delRegBody) = await HttpJsonAsync(client, HttpMethod.Post, "/api/auth/register", new
        {
            full_name = "Khách Clone API",
            phone = "0955112233",
            email = "clone.api@demo.local",
            password = "password1",
            vehicle_plate = "29TEST-1122",
            battery_uid = "BAT-DELAPI-01",
        });
        Assert.Equal(HttpStatusCode.Created, delRegSt);
        var cloneUserId = delRegBody.GetProperty("user").GetProperty("id").GetInt64();

        var (delDenySt, _) = await HttpJsonAsync(client, HttpMethod.Post, "/api/admin/users/delete", new { user_ids = new[] { cloneUserId } }, rtok);
        Assert.Equal(HttpStatusCode.Forbidden, delDenySt);

        var (delOkSt, delOkBody) = await HttpJsonAsync(client, HttpMethod.Post, "/api/admin/users/delete", new { user_ids = new[] { cloneUserId } }, atok);
        Assert.Equal(HttpStatusCode.OK, delOkSt);
        Assert.Equal(1, delOkBody.GetProperty("deleted_count").GetInt32());

        var (_, ovAfterDel) = await HttpJsonAsync(client, HttpMethod.Get, "/api/admin/overview", token: atok);
        foreach (var r in ovAfterDel.GetProperty("riders").EnumerateArray())
            Assert.NotEqual(cloneUserId, r.GetProperty("id").GetInt64());

        var (delLoginSt, _) = await HttpJsonAsync(client, HttpMethod.Post, "/api/auth/login", new { identifier = "0955112233", password = "password1" });
        Assert.Equal(HttpStatusCode.Unauthorized, delLoginSt);

        // 3. Promos CRUD + Loyalty PUT/GET
        var (pCreSt, _) = await HttpJsonAsync(client, HttpMethod.Post, "/api/promos", new
        {
            code = "CSHARP20",
            title = "Mừng bản C# — Giảm 20k",
            type = "fixed",
            value = 20000,
        }, atok);
        Assert.Equal(HttpStatusCode.Created, pCreSt);

        var (lPutSt, _) = await HttpJsonAsync(client, HttpMethod.Put, "/api/loyalty/me", new
        {
            bonusPoints = 25,
            claimedVouchers = new[] { "CHAOBAN", "CSHARP20" },
        }, rtok);
        Assert.Equal(HttpStatusCode.OK, lPutSt);
        var (_, lGetBody) = await HttpJsonAsync(client, HttpMethod.Get, "/api/loyalty/me", token: rtok);
        Assert.Equal(25, lGetBody.GetProperty("loyalty").GetProperty("bonusPoints").GetInt32());

        var (pDelSt, _) = await HttpJsonAsync(client, HttpMethod.Delete, "/api/promos/CSHARP20", token: atok);
        Assert.Equal(HttpStatusCode.OK, pDelSt);

        // 4. /api/admin/sim RBAC + Thermal Runaway spread + Clean Normal Recovery
        var (denySt, _) = await HttpJsonAsync(client, HttpMethod.Post, "/api/admin/sim", new { station_code = "STN-HUST-01", scenario = "thermal_runaway" }, rtok);
        Assert.Equal(HttpStatusCode.Forbidden, denySt);

        var (burnSt, _) = await HttpJsonAsync(client, HttpMethod.Post, "/api/admin/sim", new { station_code = "STN-HUST-01", scenario = "thermal_runaway", slot_number = 4 }, atok);
        Assert.Equal(HttpStatusCode.OK, burnSt);

        // Advance real Tier 1 physics ticks so neighboring slots warm > 48C and enter FAULT
        var cluster = factory.Services.GetRequiredService<HardwareSimCluster>();
        var hustSim = cluster.Stations["STN-HUST-01"];
        for (var i = 0; i < 12; i++)
        {
            hustSim.StepPhysics();
            hustSim.SyncWithBackend(cluster.Gateway);
        }

        var (normSt, _) = await HttpJsonAsync(client, HttpMethod.Post, "/api/admin/sim", new { station_code = "STN-HUST-01", scenario = "normal", slot_number = 4 }, atok);
        Assert.Equal(HttpStatusCode.OK, normSt);

        for (var i = 0; i < 5; i++)
        {
            hustSim.StepPhysics();
            hustSim.SyncWithBackend(cluster.Gateway);
        }

        var (_, stAfter) = await HttpJsonAsync(client, HttpMethod.Get, "/api/stations/STN-HUST-01");
        var hustAfter = stAfter.GetProperty("station");
        Assert.Equal("ONLINE", hustAfter.GetProperty("status").GetString());
        foreach (var sl in hustAfter.GetProperty("slots").EnumerateArray())
        {
            var slSt = sl.GetProperty("status").GetString();
            Assert.NotEqual("FAULT", slSt);
            Assert.NotEqual("QUARANTINE", slSt);
        }

        var (_, alAfter) = await HttpJsonAsync(client, HttpMethod.Get, "/api/alerts", token: atok);
        foreach (var al in alAfter.GetProperty("alerts").EnumerateArray())
        {
            if (al.GetProperty("station_code").GetString() == "STN-HUST-01")
                Assert.Equal("RESOLVED", al.GetProperty("status").GetString());
        }
    }

    [Fact]
    public async Task SseStreamEmitsConnectedEventAndHeaders()
    {
        using var factory = new SmartSwapWebFactory();
        using var client = factory.CreateClient();
        using var cts = new CancellationTokenSource(TimeSpan.FromSeconds(5));

        using var req = new HttpRequestMessage(HttpMethod.Get, "/api/stream");
        using var resp = await client.SendAsync(req, HttpCompletionOption.ResponseHeadersRead, cts.Token);
        Assert.Equal(HttpStatusCode.OK, resp.StatusCode);
        Assert.Equal("no", resp.Headers.GetValues("X-Accel-Buffering").First());

        await using var stream = await resp.Content.ReadAsStreamAsync(cts.Token);
        using var reader = new StreamReader(stream);
        var line1 = await reader.ReadLineAsync(cts.Token);
        Assert.Equal("event: connected", line1);
    }

    [Fact]
    public async Task HardwareWorkbenchSwitchesSensorsIotAuthAndRecoveryWork()
    {
        using var factory = new SmartSwapWebFactory();
        using var client = factory.CreateClient();

        var atok = await LoginTokenAsync(client, "admin@gmail.com", "admin");

        // 1. /api/iot/commands/{id}/ack requires valid X-Station-Key
        var (ctlSt, ctlBody) = await HttpJsonAsync(client, HttpMethod.Post, "/api/stations/STN-HUST-01/control", new
        {
            action = "SET_FAN",
            fan_on = true,
        }, atok);
        Assert.Equal(HttpStatusCode.OK, ctlSt);
        var cmdId = ctlBody.GetProperty("command").GetProperty("id").GetInt64();

        var (ackFailSt, _) = await HttpJsonAsync(client, HttpMethod.Post, $"/api/iot/commands/{cmdId}/ack", new { status = "ACKED" });
        Assert.Equal(HttpStatusCode.Unauthorized, ackFailSt);

        var (ackOkSt, ackOkBody) = await HttpJsonAsync(client, HttpMethod.Post, $"/api/iot/commands/{cmdId}/ack", new { status = "ACKED" }, stationKey: "KEY-HUST-01");
        Assert.Equal(HttpStatusCode.OK, ackOkSt);
        Assert.Equal("ACKED", ackOkBody.GetProperty("command").GetProperty("status").GetString());

        // 2. Offline WiFi switch + sensor override triggers local Edge Fail-Safe autonomously
        var (wifiOffSt, wifiOffBody) = await HttpJsonAsync(client, HttpMethod.Post, "/sim/switch", new
        {
            station_code = "STN-HUST-01",
            switch_type = "wifi",
            value = false,
        });
        Assert.Equal(HttpStatusCode.OK, wifiOffSt);
        Assert.False(wifiOffBody.GetProperty("station").GetProperty("wifi_connected").GetBoolean());

        var (sensSt, sensBody) = await HttpJsonAsync(client, HttpMethod.Post, "/sim/sensors", new
        {
            station_code = "STN-HUST-01",
            cabinet_temp_c = 66.0,
            smoke_ppm = 450.0,
            slot_number = 4,
            slot_temp_c = 68.0,
        });
        Assert.Equal(HttpStatusCode.OK, sensSt);
        var stOffline = sensBody.GetProperty("station");
        Assert.True(stOffline.GetProperty("edge_failsafe_active").GetBoolean());
        Assert.True(stOffline.GetProperty("fan_on").GetBoolean());
        Assert.True(stOffline.GetProperty("fire_suppression_on").GetBoolean());
        Assert.True(stOffline.GetProperty("buzzer_on").GetBoolean());
        foreach (var sl in stOffline.GetProperty("slots").EnumerateArray())
            Assert.False(sl.GetProperty("charger_on").GetBoolean());

        // 3. Reconnect WiFi syncs EMERGENCY to Tier 2, then /sim/scenario normal recovers both Tier 1 & Tier 2
        var (wifiOnSt, _) = await HttpJsonAsync(client, HttpMethod.Post, "/sim/switch", new
        {
            station_code = "STN-HUST-01",
            switch_type = "wifi",
            value = true,
        });
        Assert.Equal(HttpStatusCode.OK, wifiOnSt);

        var (_, apiEmg) = await HttpJsonAsync(client, HttpMethod.Get, "/api/stations/STN-HUST-01");
        Assert.Equal("EMERGENCY", apiEmg.GetProperty("station").GetProperty("status").GetString());

        var (normSt, _) = await HttpJsonAsync(client, HttpMethod.Post, "/sim/scenario", new
        {
            station_code = "STN-HUST-01",
            scenario = "normal",
        });
        Assert.Equal(HttpStatusCode.OK, normSt);

        var (_, apiNorm) = await HttpJsonAsync(client, HttpMethod.Get, "/api/stations/STN-HUST-01");
        Assert.Equal("ONLINE", apiNorm.GetProperty("station").GetProperty("status").GetString());
        foreach (var sl in apiNorm.GetProperty("station").GetProperty("slots").EnumerateArray())
        {
            var sst = sl.GetProperty("status").GetString();
            Assert.NotEqual("FAULT", sst);
            Assert.NotEqual("QUARANTINE", sst);
        }

        var (_, alResp) = await HttpJsonAsync(client, HttpMethod.Get, "/api/alerts", token: atok);
        foreach (var al in alResp.GetProperty("alerts").EnumerateArray())
        {
            if (al.GetProperty("station_code").GetString() == "STN-HUST-01")
                Assert.Equal("RESOLVED", al.GetProperty("status").GetString());
        }

        // 4. External hardware telemetry takeover & /api/iot/local-reset
        var (extSt, _) = await HttpJsonAsync(client, HttpMethod.Post, "/api/iot/telemetry", new
        {
            station_code = "STN-CG-02",
            cabinet_temp_c = 31.5,
            smoke_ppm = 18.0,
        }, stationKey: "KEY-CG-02");
        Assert.Equal(HttpStatusCode.OK, extSt);

        var (simSt, simBody) = await HttpJsonAsync(client, HttpMethod.Get, "/sim/state");
        Assert.Equal(HttpStatusCode.OK, simSt);
        var cgSim = simBody.GetProperty("stations").EnumerateArray().First(s => s.GetProperty("station_code").GetString() == "STN-CG-02");
        Assert.True(cgSim.GetProperty("external_hardware_active").GetBoolean());
        Assert.Equal(31.5, cgSim.GetProperty("cabinet_temp_c").GetDouble(), 1);

        var (locResSt, locResBody) = await HttpJsonAsync(client, HttpMethod.Post, "/api/iot/local-reset", new
        {
            station_code = "STN-CG-02",
        }, stationKey: "KEY-CG-02");
        Assert.Equal(HttpStatusCode.OK, locResSt);
        Assert.Equal("ONLINE", locResBody.GetProperty("station").GetProperty("status").GetString());

        // 5. HardwareSimCluster.HydrateFromStations preserves DB state cleanly
        var container = factory.Services.GetRequiredService<SmartSwapContainer>();
        var cluster = factory.Services.GetRequiredService<HardwareSimCluster>();
        container.StationRepo.UpdateSlot(
            container.StationRepo.GetSlot(1, 1)!.AsLong("id"),
            new Dictionary<string, object?> { ["status"] = SlotStatuses.Empty, ["battery_id"] = null, ["charger_on"] = false });
        cluster.HydrateFromStations(container.StationRepo.ListStations());
        Assert.Equal("EMPTY", cluster.Stations["STN-HUST-01"].Slots[1].AsString("status"));
        Assert.Null(cluster.Stations["STN-HUST-01"].Slots[1]["battery_uid"]);
    }
}
