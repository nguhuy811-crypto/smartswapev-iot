namespace SmartSwapEV.Core.Config;

/// <summary>
/// Runtime configuration &amp; domain constants matching SmartSwapEV-IoT cloud and local deployments.
/// </summary>
public sealed class AppSettings
{
    public string DataDir { get; }
    public string DbPath { get; }
    public string HmacSecret { get; }
    public string? AdminPasswordOverride { get; }
    public int Pbkdf2Iterations { get; }
    public bool DisableWal { get; }
    public bool BlockIotProxy { get; }
    public bool DisableBackgroundWorkers { get; }

    public const int TokenTtlSeconds = 86400;
    public const int QrTokenTtlSeconds = 300;
    public const int OtpTtlSeconds = 300;
    public const int OtpResendCooldownSeconds = 30;
    public const int OtpMaxAttempts = 5;
    public const int WelcomeBonusVnd = 0;
    public const int VoucherExpiryDays = 30;

    public const int HeartbeatTimeoutSeconds = 18;
    public const int WatchdogIntervalSeconds = 4;

    public const double DefaultBatteryCapacityWh = 1800.0;
    public const int DefaultSwapBaseFeeVnd = 10000;
    public const int DefaultPricePerKwhVnd = 5000;
    public const double KmPerKwh = 35.0;
    public const double Co2SavedKgPerKwh = 0.8;

    public AppSettings(string? dbPath = null, string? dataDir = null, string? hmacSecret = null, bool? disableBackgroundWorkers = null)
    {
        var envDataDir = dataDir ?? Environment.GetEnvironmentVariable("SMARTSWAP_DATA_DIR");
        DataDir = string.IsNullOrWhiteSpace(envDataDir)
            ? Path.Combine(AppContext.BaseDirectory, "data")
            : envDataDir;
        DbPath = string.IsNullOrWhiteSpace(dbPath)
            ? Path.Combine(DataDir, "smartswapev.db")
            : dbPath;
        HmacSecret = string.IsNullOrWhiteSpace(hmacSecret)
            ? (Environment.GetEnvironmentVariable("SMARTSWAP_SECRET") is { Length: > 0 } s
                ? s
                : "smartswapev-hust-iot-2026-secret-key")
            : hmacSecret;
        AdminPasswordOverride = Environment.GetEnvironmentVariable("SMARTSWAP_ADMIN_PASSWORD");
        Pbkdf2Iterations = int.TryParse(Environment.GetEnvironmentVariable("SMARTSWAP_PBKDF2_ITER"), out var iters) && iters > 0
            ? iters
            : 120000;
        DisableWal = Environment.GetEnvironmentVariable("SMARTSWAP_NO_WAL") == "1";
        BlockIotProxy = Environment.GetEnvironmentVariable("BLOCK_IOT_PROXY") == "1";
        DisableBackgroundWorkers = disableBackgroundWorkers ?? (Environment.GetEnvironmentVariable("SMARTSWAP_DISABLE_BG_WORKERS") == "1");
    }
}
