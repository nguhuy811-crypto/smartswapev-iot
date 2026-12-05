using SmartSwapEV.Core.Config;
using SmartSwapEV.Core.Database;
using SmartSwapEV.Core.Repositories;
using SmartSwapEV.Core.Services;

namespace SmartSwapEV.Core;

/// <summary>
/// Composes configuration, SQLite database, repositories, and application services cleanly without runtime hacks.
/// </summary>
public sealed class SmartSwapContainer : IDisposable
{
    public AppSettings Settings { get; }
    public SqliteDatabase Db { get; }
    public UserRepository UserRepo { get; }
    public StationSlotRepository StationRepo { get; }
    public BatteryTelemetryRepository BatteryRepo { get; }
    public SwapPaymentRepository SwapRepo { get; }
    public AlertCommandRepository AlertCmdRepo { get; }
    public IncidentRepository IncidentRepo { get; }

    public SseBroker SseBroker { get; }
    public AuthService AuthService { get; }
    public BmsSafetyEngine BmsEngine { get; }
    public SwapPaymentService SwapService { get; }
    public IoTService IoTService { get; }
    public IncidentService IncidentService { get; }

    public SmartSwapContainer(AppSettings? settings = null)
    {
        Settings = settings ?? new AppSettings();
        Db = new SqliteDatabase(Settings);

        UserRepo = new UserRepository(Db);
        StationRepo = new StationSlotRepository(Db);
        BatteryRepo = new BatteryTelemetryRepository(Db);
        SwapRepo = new SwapPaymentRepository(Db);
        AlertCmdRepo = new AlertCommandRepository(Db);
        IncidentRepo = new IncidentRepository(Db);

        SseBroker = new SseBroker();
        AuthService = new AuthService(UserRepo, BatteryRepo, Settings);
        BmsEngine = new BmsSafetyEngine(StationRepo, BatteryRepo, AlertCmdRepo, SseBroker);
        SwapService = new SwapPaymentService(Db, UserRepo, StationRepo, BatteryRepo, SwapRepo, AlertCmdRepo, IncidentRepo, AuthService, SseBroker);
        IoTService = new IoTService(Db, StationRepo, BatteryRepo, SwapRepo, AlertCmdRepo, AuthService, BmsEngine, SwapService, SseBroker);
        IncidentService = new IncidentService(Db, IncidentRepo, IoTService, StationRepo, AlertCmdRepo, SseBroker);
    }

    public void Dispose() => Db.Dispose();
}
