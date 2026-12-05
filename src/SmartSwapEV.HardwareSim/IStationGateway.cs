namespace SmartSwapEV.HardwareSim;

/// <summary>
/// Abstraction through which simulated Tier 1 hardware communicates with Tier 2 Backend.
/// </summary>
public interface IStationGateway
{
    Dictionary<string, object?>? SyncTelemetry(string stationCode, string apiKey, Dictionary<string, object?> payload);
    void AckCommand(long commandId, string status, string detail);
    Dictionary<string, object?> TapRfid(string stationCode, string apiKey, string rfidUid);
    Dictionary<string, object?> SendSwapEvent(string stationCode, string apiKey, string action, string? sessionCode, IDictionary<string, object?>? measuredBms);
}
