using SmartSwapEV.Core.Domain;

namespace SmartSwapEV.HardwareSim;

/// <summary>
/// Manages the fleet of simulated Tier 1 swap stations (STN-HUST-01 &amp; STN-CG-02).
/// </summary>
public sealed class HardwareSimCluster
{
    public IStationGateway Gateway { get; }
    public IReadOnlyDictionary<string, VirtualStation> Stations { get; }

    public HardwareSimCluster(IStationGateway gateway)
    {
        Gateway = gateway;
        Stations = new Dictionary<string, VirtualStation>(StringComparer.Ordinal)
        {
            ["STN-HUST-01"] = new VirtualStation(
                "STN-HUST-01",
                "Trạm Đổi Pin Bách Khoa — Cổng Parabol",
                "KEY-HUST-01",
                new Dictionary<int, Dictionary<string, object?>>
                {
                    [1] = new() { ["status"] = SlotStatuses.Ready, ["battery_uid"] = "BAT-LFP-001", ["soc"] = 98.0, ["soh"] = 98.0, ["slot_temp_c"] = 29.0 },
                    [2] = new() { ["status"] = SlotStatuses.Ready, ["battery_uid"] = "BAT-LFP-002", ["soc"] = 95.0, ["soh"] = 97.0, ["slot_temp_c"] = 29.4 },
                    [3] = new() { ["status"] = SlotStatuses.Ready, ["battery_uid"] = "BAT-LFP-003", ["soc"] = 92.0, ["soh"] = 96.0, ["slot_temp_c"] = 30.1 },
                    [4] = new() { ["status"] = SlotStatuses.Charging, ["battery_uid"] = "BAT-LFP-004", ["soc"] = 74.0, ["soh"] = 95.0, ["slot_temp_c"] = 34.2, ["charger_on"] = true },
                    [5] = new() { ["status"] = SlotStatuses.Empty, ["battery_uid"] = null, ["soc"] = 0.0, ["slot_temp_c"] = 27.5 },
                    [6] = new() { ["status"] = SlotStatuses.Charging, ["battery_uid"] = "BAT-LFP-005", ["soc"] = 66.0, ["soh"] = 97.0, ["slot_temp_c"] = 35.0, ["charger_on"] = true },
                }),
            ["STN-CG-02"] = new VirtualStation(
                "STN-CG-02",
                "Trạm Đổi Pin Cầu Giấy — Xuân Thủy",
                "KEY-CG-02",
                new Dictionary<int, Dictionary<string, object?>>
                {
                    [1] = new() { ["status"] = SlotStatuses.Ready, ["battery_uid"] = "BAT-LFP-006", ["soc"] = 100.0, ["soh"] = 99.0, ["slot_temp_c"] = 28.4 },
                    [2] = new() { ["status"] = SlotStatuses.Ready, ["battery_uid"] = "BAT-LFP-007", ["soc"] = 94.0, ["soh"] = 96.0, ["slot_temp_c"] = 29.1 },
                    [3] = new() { ["status"] = SlotStatuses.Charging, ["battery_uid"] = "BAT-LFP-008", ["soc"] = 78.0, ["soh"] = 95.0, ["slot_temp_c"] = 33.8, ["charger_on"] = true },
                    [4] = new() { ["status"] = SlotStatuses.Charging, ["battery_uid"] = "BAT-LFP-009", ["soc"] = 68.0, ["soh"] = 94.0, ["slot_temp_c"] = 34.6, ["charger_on"] = true },
                    [5] = new() { ["status"] = SlotStatuses.Empty, ["battery_uid"] = null, ["soc"] = 0.0, ["slot_temp_c"] = 27.2 },
                    [6] = new() { ["status"] = SlotStatuses.Empty, ["battery_uid"] = null, ["soc"] = 0.0, ["slot_temp_c"] = 27.0 },
                }),
        };
    }

    public VirtualStation GetStationOrThrow(string stationCode)
    {
        if (!Stations.TryGetValue(stationCode, out var st))
            throw new AppException($"Unknown station {stationCode}", 404, "STATION_NOT_FOUND");
        return st;
    }

    public void HydrateFromStations(IEnumerable<Dictionary<string, object?>> dbStations)
    {
        foreach (var dbSt in dbStations)
        {
            var code = dbSt.AsString("station_code");
            if (Stations.TryGetValue(code, out var st))
                st.HydrateFromStation(dbSt);
        }
    }

    public void TickOnce(Func<string, bool>? isExternalHardwareActive = null)
    {
        foreach (var st in Stations.Values)
        {
            if (isExternalHardwareActive is not null && isExternalHardwareActive(st.StationCode))
                continue;
            st.StepPhysics();
            st.SyncWithBackend(Gateway);
        }
    }

    public Dictionary<string, object?> Snapshot() => new()
    {
        ["stations"] = Stations.Values.Select(s => s.ToDictionary()).ToList(),
    };
}
