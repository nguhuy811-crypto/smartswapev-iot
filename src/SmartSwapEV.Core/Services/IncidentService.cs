using System.Globalization;
using SmartSwapEV.Core.Database;
using SmartSwapEV.Core.Domain;
using SmartSwapEV.Core.Repositories;
using SmartSwapEV.Core.Security;

namespace SmartSwapEV.Core.Services;

/// <summary>
/// Incident management: resolution checklists, step execution, notices, and auto-resolver loop.
/// </summary>
public sealed class IncidentService
{
    private static readonly Dictionary<string, object?> AutoActor = new()
    {
        ["id"] = null,
        ["username"] = "AUTO-RESOLVER",
        ["role"] = UserRoles.Admin,
    };

    private static Dictionary<string, object?> Step(
        string label, string kind = "manual", string? action = null,
        Dictionary<string, object?>? extra = null, string? cond = null) => new()
    {
        ["label"] = label,
        ["kind"] = kind,
        ["action"] = action,
        ["extra"] = extra ?? new Dictionary<string, object?>(),
        ["cond"] = cond,
        ["done"] = false,
        ["done_at"] = null,
        ["done_by"] = null,
        ["note"] = "",
        ["waiting"] = null,
    };

    private static readonly Dictionary<string, Func<List<Dictionary<string, object?>>>> ResolutionPlans = new()
    {
        ["heat"] = () => new()
        {
            Step("Chờ nhiệt ngăn/tủ hạ xuống dưới 45°C", "wait", cond: "cool45"),
            Step("Tăng dòng sạc lại 10A", "system", CommandTypes.SetChargeCurrent, new() { ["current_a"] = 10.0 }, "cool45"),
            Step("Khôi phục dòng sạc mặc định 14A", "system", CommandTypes.SetChargeCurrent, new() { ["current_a"] = 14.0 }, "cool45"),
            Step("Tắt còi báo", "system", CommandTypes.SetBuzzer, new() { ["buzzer_on"] = false }),
            Step("Kiểm tra quạt, lọc gió, vị trí đặt tủ (nắng trực tiếp?)"),
        },
        ["cell"] = () => new()
        {
            Step("Kỹ thuật viên kiểm tra & cân bằng cell tại chỗ"),
            Step("Sửa & khôi phục ngăn", "system", CommandTypes.RepairSlot),
            Step("Thay pin dự phòng từ kho nếu pin không phục hồi"),
        },
        ["offline"] = () => new()
        {
            Step("Kiểm tra nguồn điện, WiFi/4G, khởi động lại ESP32"),
            Step("Chờ trạm kết nối lại", "wait", cond: "online"),
            Step("Mở lại hoạt động trạm", "system", CommandTypes.SetMaintenance, new() { ["active"] = false }, "online"),
        },
        ["customer"] = () => new()
        {
            Step("Xác nhận ngăn đã nguội và khách đã lấy được pin"),
            Step("Cách ly ngăn lỗi", "system", CommandTypes.QuarantineSlot),
            Step("Hoàn tiền cho khách (Khách hàng & Doanh thu → Cộng/Hoàn tiền)"),
        },
        ["smoke"] = () => new()
        {
            Step("Chờ khói xuống dưới ngưỡng cảnh báo", "wait", cond: "smoke_ok"),
            Step("Kiểm tra hiện trường, xác định ngăn nguồn khói"),
            Step("Cách ly ngăn nguồn khói", "system", CommandTypes.QuarantineSlot),
            Step("Tắt còi báo", "system", CommandTypes.SetBuzzer, new() { ["buzzer_on"] = false }),
            Step("Mở lại hoạt động trạm", "system", CommandTypes.SetMaintenance, new() { ["active"] = false }, "smoke_ok"),
        },
        ["runaway"] = () => new()
        {
            Step("Sơ tán người xung quanh ≥ 10 m và gọi 114"),
            Step("Chờ nhiệt ngăn nguội dưới 45°C", "wait", cond: "cool45"),
            Step("Mở chốt an toàn để đưa pin ra khu cách ly (Safety Latch)", "system", CommandTypes.UnlockSlot, null, "cool45"),
            Step("Kiểm tra các ngăn kế bên và lập biên bản sự cố"),
            Step("Reset báo động & đưa trạm về hoạt động", "system", CommandTypes.ResetAlarm, null, "cool45"),
        },
    };

    private readonly SqliteDatabase _db;
    private readonly IncidentRepository _repo;
    private readonly IoTService _iot;
    private readonly StationSlotRepository _stationRepo;
    private readonly AlertCommandRepository _alertRepo;
    private readonly SseBroker _sse;

    public IncidentService(
        SqliteDatabase db,
        IncidentRepository repo,
        IoTService iot,
        StationSlotRepository stationRepo,
        AlertCommandRepository alertRepo,
        SseBroker sse)
    {
        _db = db;
        _repo = repo;
        _iot = iot;
        _stationRepo = stationRepo;
        _alertRepo = alertRepo;
        _sse = sse;
    }

    public bool AutoDefault() => _repo.GetSetting("auto_resolve_default", "0") == "1";

    public bool SetAutoDefault(bool enabled, IDictionary<string, object?> actor)
    {
        _repo.SetSetting("auto_resolve_default", enabled ? "1" : "0");
        _alertRepo.AddAuditLog(
            "SET_AUTO_RESOLVE_DEFAULT", "SETTING", "auto_resolve_default",
            new Dictionary<string, object?> { ["enabled"] = enabled },
            actor.AsNullableLong("id"), actor.AsString("username", "ADMIN"));
        return enabled;
    }

    public Dictionary<string, object?> Overview() => new()
    {
        ["incidents"] = _repo.List(20),
        ["auto_default"] = AutoDefault(),
    };

    public Dictionary<string, object?> Activate(string stationCode, IDictionary<string, object?> actor, string playbookId, int? slotNumber = null, bool? auto = null)
    {
        var res = _iot.ActivatePlaybook(stationCode, actor, playbookId, slotNumber);
        var st = (IDictionary<string, object?>)res["station"]!;
        var slotNo = (int)res.AsLong("slot_number");
        var inc = _repo.FindOpen(st.AsLong("id"), playbookId, slotNo);

        if (inc is null)
        {
            var autoMode = auto ?? AutoDefault();
            var steps = ResolutionPlans.TryGetValue(playbookId, out var factory) ? factory() : new();
            var alertObj = res["alert"] as IDictionary<string, object?>;
            inc = _repo.Create(
                st.AsLong("id"),
                playbookId,
                ((IDictionary<string, object?>)res["playbook"]!).AsString("title"),
                ((IDictionary<string, object?>)res["playbook"]!).AsString("severity"),
                slotNo,
                alertObj?.AsNullableLong("id"),
                steps,
                autoMode);

            if (res["notice_sent"] is IDictionary<string, object?> nt)
            {
                _repo.CreateNotice(
                    nt.AsString("title"), nt.AsString("message"), nt.AsString("level", "info"),
                    stationCode, "INCIDENT", inc.AsLong("id"), actor.AsString("username", "ADMIN"));
                _sse.Publish("notices", new Dictionary<string, object?> { ["incident_id"] = inc.AsLong("id") });
            }

            AppendLog(inc, $"Kích hoạt kịch bản bởi {actor.AsString("username", "ADMIN")}" + (autoMode ? " · Tự động giải quyết: BẬT" : ""));
            inc = _repo.Save(inc);
        }

        _sse.Publish("incident", inc);
        if (inc.AsBool("auto_mode"))
        {
            Tick();
            inc = _repo.Get(inc.AsLong("id"))!;
        }
        res["incident"] = inc;
        return res;
    }

    public Dictionary<string, object?> Broadcast(IDictionary<string, object?> actor, string title, string message, string level = "info", string? stationCode = null)
    {
        var t = (title ?? "").Trim();
        var m = (message ?? "").Trim();
        if (t.Length == 0 || m.Length == 0)
            throw new AppException("Vui lòng nhập tiêu đề và nội dung thông báo", 400, "INVALID_NOTICE");
        var lvl = level is "info" or "warn" or "danger" ? level : "info";
        var sc = string.IsNullOrWhiteSpace(stationCode) ? null : stationCode.Trim();
        var actorName = actor.AsString("username", "ADMIN");
        var n = _repo.CreateNotice(t, m, lvl, sc, "ADMIN", null, actorName);
        var nid = n.AsLong("id");
        _alertRepo.AddAuditLog(
            "BROADCAST_NOTICE", "NOTICE", nid.ToString(CultureInfo.InvariantCulture),
            new Dictionary<string, object?> { ["title"] = t, ["level"] = lvl },
            actor.AsNullableLong("id"), actorName);
        _sse.Publish("station_notice", new Dictionary<string, object?>
        {
            ["station_code"] = sc ?? "Tất cả trạm",
            ["level"] = lvl,
            ["title"] = t,
            ["message"] = m,
        });
        _sse.Publish("notices", new Dictionary<string, object?> { ["id"] = nid });
        return n;
    }

    public Dictionary<string, object?> EndNotice(long noticeId, IDictionary<string, object?> actor)
    {
        _ = actor;
        var n = _repo.EndNotice(noticeId)
            ?? throw new AppException("Không tìm thấy thông báo", 404, "NOTICE_NOT_FOUND");
        _sse.Publish("notices", new Dictionary<string, object?> { ["id"] = noticeId });
        return n;
    }

    private static void AppendLog(Dictionary<string, object?> inc, string msg)
    {
        var list = (List<Dictionary<string, object?>>)inc["log"]!;
        list.Add(new Dictionary<string, object?> { ["ts"] = CryptoHelper.UtcNowIso(), ["msg"] = msg });
    }

    private static (bool Ok, string Message) CheckCondition(string cond, Dictionary<string, object?> station)
    {
        var rule = (station["safety_rule"] as IDictionary<string, object?>) ?? new Dictionary<string, object?>();
        var slots = (List<Dictionary<string, object?>>)station["slots"]!;
        var hottest = slots.Where(s => s.AsNullableLong("battery_id").HasValue)
                           .Select(s => s.AsDouble("slot_temp_c"))
                           .Append(station.AsDouble("cabinet_temp_c"))
                           .Max();

        if (cond == "cool45")
            return (hottest < 45.0, $"Nhiệt ngăn/tủ còn {hottest.ToString("F1", CultureInfo.InvariantCulture)}°C — chờ xuống dưới 45°C");

        if (cond == "smoke_ok")
        {
            var lim = rule.AsDouble("max_smoke_warn", 200.0);
            var smoke = station.AsDouble("smoke_ppm");
            return (smoke < lim, $"Khói còn {smoke.ToString("F0", CultureInfo.InvariantCulture)} ppm — chờ xuống dưới {lim.ToString("F0", CultureInfo.InvariantCulture)} ppm");
        }

        if (cond == "online")
        {
            var last = CryptoHelper.ParseUtcIso(station.AsString("last_seen_at"));
            var age = last == DateTime.MinValue ? 9999.0 : (DateTime.UtcNow - last).TotalSeconds;
            return (age < 15, $"Trạm chưa gửi telemetry ({(int)age} giây trước) — chờ kết nối lại");
        }

        return (true, "");
    }

    public Dictionary<string, object?> RunStep(long incidentId, int idx, IDictionary<string, object?> actor, bool auto = false)
    {
        Dictionary<string, object?> inc;
        lock (_db.SyncRoot)
        {
            inc = _repo.Get(incidentId) ?? throw new AppException("Không tìm thấy sự cố", 404, "INCIDENT_NOT_FOUND");
            if (inc.AsString("status") != "OPEN")
                throw new AppException("Sự cố đã được đóng", 409, "INCIDENT_CLOSED");
            var steps = (List<Dictionary<string, object?>>)inc["steps"]!;
            if (idx < 0 || idx >= steps.Count)
                throw new AppException("Bước không hợp lệ", 400, "INVALID_STEP");
            var step = steps[idx];
            if (step.AsBool("done")) return inc;

            var stCode = inc.AsString("station_code");
            var station = _stationRepo.GetStationByCode(stCode)!;
            var cond = step.AsString("cond");
            if (!string.IsNullOrEmpty(cond))
            {
                var (ok, msg) = CheckCondition(cond, station);
                if (!ok)
                {
                    if (auto)
                    {
                        if (step.AsString("waiting") != msg)
                        {
                            step["waiting"] = msg;
                            inc = _repo.Save(inc);
                            _sse.Publish("incident", inc);
                        }
                        return inc;
                    }
                    throw new AppException(msg, 409, "CONDITION_NOT_MET");
                }
            }

            if (step.AsString("kind") == "system")
            {
                var extra = (step["extra"] as IDictionary<string, object?>) ?? new Dictionary<string, object?>();
                var p = new Dictionary<string, object?>(extra)
                {
                    ["action"] = step.AsString("action"),
                    ["slot_number"] = (int)(inc.AsNullableLong("slot_number") ?? 1),
                };
                _iot.AdminControlStation(stCode, actor, p);
            }

            step["done"] = true;
            step["done_at"] = CryptoHelper.UtcNowIso();
            step["done_by"] = actor.AsString("username", "ADMIN");
            step["waiting"] = null;
            if (auto && step.AsString("kind") == "manual")
                step["note"] = "Tự động ghi nhận (mô phỏng): đã gửi nhắc việc cho nhân viên trực";

            AppendLog(inc, $"{(auto ? "[Tự động] " : "")}Hoàn thành: {step.AsString("label")}");
            if (steps.All(s => s.AsBool("done")))
                FinishIncident(inc, actor);

            inc = _repo.Save(inc);
        }

        _sse.Publish("incident", inc);
        return inc;
    }

    private void FinishIncident(Dictionary<string, object?> inc, IDictionary<string, object?> actor)
    {
        inc["status"] = "RESOLVED";
        inc["resolved_at"] = CryptoHelper.UtcNowIso();
        AppendLog(inc, "Sự cố đã được giải quyết xong");

        var alertId = inc.AsNullableLong("alert_id");
        if (alertId.HasValue)
        {
            var alert = _alertRepo.ResolveAlert(alertId.Value, actor.AsNullableLong("id"));
            if (alert is not null) _sse.Publish("alert", alert);
        }

        var stCode = inc.AsString("station_code");
        var pbId = inc.AsString("playbook_id");
        _alertRepo.AddAuditLog(
            "INCIDENT_RESOLVED", "STATION", stCode,
            new Dictionary<string, object?> { ["playbook"] = pbId, ["by"] = actor.AsString("username", "ADMIN") },
            actor.AsNullableLong("id"), actor.AsString("username", "ADMIN"));

        if (_repo.EndNoticesForIncident(inc.AsLong("id")) > 0)
            _sse.Publish("notices", new Dictionary<string, object?> { ["incident_id"] = inc.AsLong("id") });

        if (IoTService.Playbooks.TryGetValue(pbId, out var pb) && pb.NotifyRiders)
        {
            _sse.Publish("station_notice", new Dictionary<string, object?>
            {
                ["station_code"] = stCode,
                ["level"] = "info",
                ["title"] = "Trạm đã hoạt động trở lại",
                ["message"] = $"Sự cố \"{inc.AsString("title")}\" đã được xử lý xong.",
            });
        }
    }

    public Dictionary<string, object?> SetAuto(long incidentId, bool enabled, IDictionary<string, object?> actor)
    {
        Dictionary<string, object?> inc;
        lock (_db.SyncRoot)
        {
            inc = _repo.Get(incidentId) ?? throw new AppException("Không tìm thấy sự cố", 404, "INCIDENT_NOT_FOUND");
            if (inc.AsString("status") != "OPEN")
                throw new AppException("Sự cố đã được đóng", 409, "INCIDENT_CLOSED");
            inc["auto_mode"] = enabled;
            AppendLog(inc, $"{actor.AsString("username", "ADMIN")} {(enabled ? "BẬT" : "TẮT")} chế độ Tự động giải quyết");
            inc = _repo.Save(inc);
        }
        _sse.Publish("incident", inc);
        if (enabled)
        {
            Tick();
            inc = _repo.Get(incidentId)!;
        }
        return inc;
    }

    public Dictionary<string, object?> Close(long incidentId, IDictionary<string, object?> actor)
    {
        Dictionary<string, object?> inc;
        lock (_db.SyncRoot)
        {
            inc = _repo.Get(incidentId) ?? throw new AppException("Không tìm thấy sự cố", 404, "INCIDENT_NOT_FOUND");
            if (inc.AsString("status") == "OPEN")
            {
                inc["auto_mode"] = false;
                AppendLog(inc, $"{actor.AsString("username", "ADMIN")} đóng sự cố thủ công (bỏ qua các bước còn lại)");
                FinishIncident(inc, actor);
                inc = _repo.Save(inc);
            }
        }
        _sse.Publish("incident", inc);
        return inc;
    }

    public void Tick()
    {
        foreach (var inc in _repo.ListOpenAuto())
        {
            var steps = (List<Dictionary<string, object?>>)inc["steps"]!;
            var idx = steps.FindIndex(s => !s.AsBool("done"));
            if (idx < 0) continue;
            try
            {
                RunStep(inc.AsLong("id"), idx, AutoActor, auto: true);
            }
            catch { /* keep resolver loop resilient */ }
        }
    }
}
