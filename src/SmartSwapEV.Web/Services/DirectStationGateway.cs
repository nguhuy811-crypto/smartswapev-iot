using SmartSwapEV.Core.Services;
using SmartSwapEV.HardwareSim;

namespace SmartSwapEV.Web.Services;

/// <summary>
/// Connects Tier 1 Hardware Simulator directly to Tier 2 IoTService inside the ASP.NET Core host.
/// </summary>
public sealed class DirectStationGateway : IStationGateway
{
    private readonly IoTService _iotService;

    public DirectStationGateway(IoTService iotService) => _iotService = iotService;

    public Dictionary<string, object?>? SyncTelemetry(string stationCode, string apiKey, Dictionary<string, object?> payload) =>
        _iotService.IngestTelemetry(stationCode, apiKey, payload);

    public void AckCommand(long commandId, string status, string detail) =>
        _iotService.AckCommand(commandId, status, detail);

    public Dictionary<string, object?> TapRfid(string stationCode, string apiKey, string rfidUid) =>
        _iotService.HandleRfidTap(stationCode, apiKey, rfidUid);

    public Dictionary<string, object?> SendSwapEvent(
        string stationCode, string apiKey, string action, string? sessionCode, IDictionary<string, object?>? measuredBms) =>
        _iotService.HandleHardwareSwapEvent(stationCode, apiKey, action, sessionCode, measuredBms);
}
