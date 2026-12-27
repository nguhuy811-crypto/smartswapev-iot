using SmartSwapEV.Core;
using SmartSwapEV.Core.Config;
using SmartSwapEV.HardwareSim;

namespace SmartSwapEV.Web.Services;

public sealed class HeartbeatWatchdogService : BackgroundService
{
    private readonly SmartSwapContainer _container;

    public HeartbeatWatchdogService(SmartSwapContainer container) => _container = container;

    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        if (_container.Settings.DisableBackgroundWorkers)
            return;

        try
        {
            await Task.Delay(500, stoppingToken);
            _container.SwapService.ExpireStaleSwaps();
        }
        catch (OperationCanceledException) when (stoppingToken.IsCancellationRequested)
        {
            return;
        }
        catch { /* ignore startup sweep errors */ }

        while (!stoppingToken.IsCancellationRequested)
        {
            try
            {
                await Task.Delay(TimeSpan.FromSeconds(AppSettings.WatchdogIntervalSeconds), stoppingToken);
                _container.SwapService.ExpireStaleSwaps();
                _container.IoTService.CheckHeartbeatTimeouts();
            }
            catch (OperationCanceledException) when (stoppingToken.IsCancellationRequested)
            {
                break;
            }
            catch { /* keep watchdog resilient */ }
        }
    }
}

public sealed class IncidentAutoResolverService : BackgroundService
{
    private readonly SmartSwapContainer _container;

    public IncidentAutoResolverService(SmartSwapContainer container) => _container = container;

    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        if (_container.Settings.DisableBackgroundWorkers)
            return;

        while (!stoppingToken.IsCancellationRequested)
        {
            try
            {
                await Task.Delay(TimeSpan.FromSeconds(3), stoppingToken);
                _container.IncidentService.Tick();
            }
            catch (OperationCanceledException) when (stoppingToken.IsCancellationRequested)
            {
                break;
            }
            catch { /* keep auto-resolver resilient */ }
        }
    }
}

public sealed class HardwareSimHostedService : BackgroundService
{
    private readonly SmartSwapContainer _container;
    private readonly HardwareSimCluster _cluster;

    public HardwareSimHostedService(SmartSwapContainer container, HardwareSimCluster cluster)
    {
        _container = container;
        _cluster = cluster;
    }

    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        if (_container.Settings.DisableBackgroundWorkers)
            return;

        // Initial tick quickly after startup so stations report fresh ONLINE heartbeats right away
        try { await Task.Delay(250, stoppingToken); } catch (OperationCanceledException) { return; }

        while (!stoppingToken.IsCancellationRequested)
        {
            try
            {
                _cluster.TickOnce(_container.IoTService.IsExternalHardwareActive);
            }
            catch { /* keep sim loop resilient */ }

            try
            {
                await Task.Delay(TimeSpan.FromMilliseconds(1500), stoppingToken);
            }
            catch (OperationCanceledException) when (stoppingToken.IsCancellationRequested)
            {
                break;
            }
        }
    }
}
