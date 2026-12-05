/* SmartSwapEV — Engine Demo thuần JavaScript (mở là chạy tức thì, không cần tải WASM/CDN).
 * Giả lập đầy đủ Tầng 2 (Backend REST + SSE + BMS Safety + Auto-Resolver) & Tầng 1 (Tủ phần cứng ESP32)
 * ngay trong trình duyệt, lưu trạng thái vào localStorage để dùng thử mọi tính năng Khách hàng & Admin.
 */
(function () {
  "use strict";

  try {
    var sp = new URLSearchParams(location.search);
    var qApi = sp.get("api");
    if (qApi !== null) {
      var cleanedQ = qApi.trim().replace(/\/+$/, "");
      if (!cleanedQ || /^(off|local|demo|none)$/i.test(cleanedQ)) {
        localStorage.removeItem("ssev_api_base");
      } else if (/^https?:\/\//i.test(cleanedQ)) {
        localStorage.setItem("ssev_api_base", cleanedQ);
      }
    }
  } catch (_) {}

  var extApi = "";
  try { extApi = window.__API_BASE__ || localStorage.getItem("ssev_api_base") || ""; } catch (_) {}
  extApi = String(extApi || "").trim().replace(/\/+$/, "");
  if (extApi && /^https?:\/\//i.test(extApi)) {
    window.__API_BASE__ = extApi;
    window.__DEMO__ = false;
    return;
  }

  window.__DEMO__ = true;

  var STORE_KEY = "ssev_demo_v3";
  var KM_PER_KWH = 33.0;
  var CO2_KG_PER_KWH = 0.8;
  var WELCOME_BONUS = 50000;
  var QR_TTL = 300;
  var OTP_TTL = 180;
  var OTP_COOLDOWN = 30;
  var HEARTBEAT_TIMEOUT = 15;
  var PLAYBOOK_AUTO_LABEL = {
    heat: ["Giảm dòng sạc xuống 6A (Smart Throttle)", "Bật quạt tản nhiệt", "Bật còi cấp 1 báo nhân viên trực"],
    cell: ["Ngắt sạc ngăn lỗi", "Cách ly ngăn (Safety Interlock) — không cấp cho khách"],
    offline: ["Chuyển trạm sang Bảo trì — chặn khách đổi pin"],
    customer: ["Mở chốt an toàn ngăn (Safety Latch) để khách lấy pin"],
    smoke: ["Bật quạt hút tối đa", "Bật còi cấp 2", "Master Cut-off: ngắt dòng sạc toàn tủ", "Chuyển bảo trì — chặn khách"],
    runaway: ["Master Cut-off: ngắt dòng sạc toàn tủ", "Khóa liên động: cách ly ngăn đang nóng", "Xả dập cháy + bật quạt + còi; trạm chuyển KHẨN CẤP"],
  };

  var PLAYBOOKS = {
    heat: {
      title: "Pin nóng dần khi sạc", severity: "WARNING", notify_riders: false,
      steps: [["SET_CHARGE_CURRENT", { current_a: 6.0 }, "Giảm dòng sạc xuống 6A (Smart Throttle)"], ["SET_FAN", { fan_on: true }, "Bật quạt tản nhiệt"], ["SET_BUZZER", { buzzer_on: true }, "Bật còi cấp 1 báo nhân viên trực"]],
      resolution: ["Theo dõi nhiệt ngăn mỗi phút trong 5 phút đầu.", "Nếu nhiệt < 45°C: tăng dòng sạc lại dần 10A → 14A.", "Nếu nhiệt vẫn tăng hoặc ≥ ngưỡng nguy hiểm: kích hoạt kịch bản Khói hoặc Thermal runaway.", "Kiểm tra quạt, lọc gió và vị trí đặt tủ (có bị nắng chiếu trực tiếp không?)."],
    },
    cell: {
      title: "Pin lệch cell / SoH thấp", severity: "WARNING", notify_riders: false,
      steps: [["SET_CHARGER", { charger_on: false }, "Ngắt sạc ngăn lỗi"], ["QUARANTINE_SLOT", {}, "Cách ly ngăn (Safety Interlock) — không cấp cho khách"]],
      resolution: ["Gửi kỹ thuật viên kiểm tra pin tại chỗ (đo áp từng cell).", "Cân bằng cell; nếu ΔV < ngưỡng thì bấm 'Sửa & khôi phục ngăn'.", "Nếu không phục hồi: thay pin dự phòng từ kho, gửi pin lỗi về nhà cung cấp."],
    },
    offline: {
      title: "Trạm mất kết nối mạng", severity: "WARNING", notify_riders: true,
      notice: ["warn", "Trạm tạm ngưng nhận đổi pin", "Trạm đang bảo trì kết nối. Vui lòng chọn trạm gần nhất khác."],
      steps: [["SET_MAINTENANCE", { active: true }, "Chuyển trạm sang Bảo trì — chặn khách đổi pin"]],
      resolution: ["Kiểm tra nguồn điện, WiFi/4G và khởi động lại ESP32.", "Edge Fail-safe vẫn tự ngắt sạc nếu quá nhiệt/khói trong lúc mất mạng.", "Khi kết nối lại: kiểm tra log, mở lại hoạt động trạm."],
    },
    customer: {
      title: "Khách gặp lỗi giữa phiên đổi pin", severity: "WARNING", notify_riders: false,
      steps: [["UNLOCK_SLOT", {}, "Mở chốt an toàn ngăn (Safety Latch) để khách lấy pin"]],
      resolution: ["Xác nhận ngăn đã nguội trước khi khách lấy pin.", "Cách ly ngăn lỗi sau khi khách lấy pin.", "Vào 'Khách hàng & Doanh thu' → Cộng/Hoàn tiền kèm lý do để ghi nhật ký."],
    },
    smoke: {
      title: "Phát hiện khói trong tủ", severity: "CRITICAL", notify_riders: true,
      notice: ["danger", "Trạm tạm dừng — phát hiện khói", "Vui lòng giữ khoảng cách an toàn với tủ và dùng trạm khác."],
      steps: [["SET_FAN", { fan_on: true }, "Bật quạt hút tối đa"], ["SET_BUZZER", { buzzer_on: true }, "Bật còi cấp 2"], ["CUT_ALL", {}, "Master Cut-off: ngắt dòng sạc toàn tủ"], ["SET_MAINTENANCE", { active: true }, "Chuyển bảo trì — chặn khách"]],
      resolution: ["Cử người ra hiện trường, giữ khoảng cách ≥ 5 m, KHÔNG mở cửa tủ.", "Xác định ngăn nguồn khói (xem nhiệt ngăn) và cách ly ngăn đó.", "Nếu khói tăng hoặc nhiệt ≥ ngưỡng nguy hiểm: kích hoạt Thermal runaway.", "Khi khói < ngưỡng cảnh báo: kiểm tra điện/pin, mở lại trạm."],
    },
    runaway: {
      title: "Thermal runaway — cháy lan", severity: "CRITICAL", notify_riders: true,
      notice: ["danger", "KHẨN CẤP — sự cố cháy pin tại trạm", "Tránh xa trạm ≥ 10 m. Trạm đã tự ngắt điện và xả dập cháy. Không tự ý mở tủ."],
      steps: [["CUT_ALL", {}, "Master Cut-off: ngắt dòng sạc toàn tủ"], ["QUARANTINE_SLOT", {}, "Khóa liên động: cách ly ngăn đang nóng"], ["TRIGGER_FIRE_SUPPRESSION", { active: true }, "Xả dập cháy + bật quạt + còi; trạm chuyển KHẨN CẤP"]],
      resolution: ["Sơ tán người xung quanh ≥ 10 m và gọi 114 ngay.", "TUYỆT ĐỐI KHÔNG mở ngăn đang cháy; giữ trạm ở trạng thái KHẨN CẤP.", "Chỉ mở chốt an toàn khi nhiệt ngăn < 45°C để đưa pin ra khu cách ly.", "Kiểm tra các ngăn kế bên, lập biên bản sự cố.", "Sau khi an toàn: nhấn Reset báo động để đưa trạm về hoạt động."],
    },
  };

  function S(label, kind, action, extra, cond) {
    return { label: label, kind: kind || "manual", action: action || null, extra: extra || {}, cond: cond || null, done: false, done_at: null, done_by: null, note: "", waiting: null };
  }

  function buildResolutionPlan(playbookId) {
    var plans = {
      heat: [S("Chờ nhiệt ngăn/tủ hạ xuống dưới 45°C", "wait", null, null, "cool45"), S("Tăng dòng sạc lại 10A", "system", "SET_CHARGE_CURRENT", { current_a: 10.0 }, "cool45"), S("Khôi phục dòng sạc mặc định 14A", "system", "SET_CHARGE_CURRENT", { current_a: 14.0 }, "cool45"), S("Tắt còi báo", "system", "SET_BUZZER", { buzzer_on: false }), S("Kiểm tra quạt, lọc gió, vị trí đặt tủ (nắng trực tiếp?)")],
      cell: [S("Kỹ thuật viên kiểm tra & cân bằng cell tại chỗ"), S("Sửa & khôi phục ngăn", "system", "REPAIR_SLOT"), S("Thay pin dự phòng từ kho nếu pin không phục hồi")],
      offline: [S("Kiểm tra nguồn điện, WiFi/4G, khởi động lại ESP32"), S("Chờ trạm kết nối lại", "wait", null, null, "online"), S("Mở lại hoạt động trạm", "system", "SET_MAINTENANCE", { active: false }, "online")],
      customer: [S("Xác nhận ngăn đã nguội và khách đã lấy được pin"), S("Cách ly ngăn lỗi", "system", "QUARANTINE_SLOT"), S("Hoàn tiền cho khách (Khách hàng & Doanh thu → Cộng/Hoàn tiền)")],
      smoke: [S("Chờ khói xuống dưới ngưỡng cảnh báo", "wait", null, null, "smoke_ok"), S("Kiểm tra hiện trường, xác định ngăn nguồn khói"), S("Cách ly ngăn nguồn khói", "system", "QUARANTINE_SLOT"), S("Tắt còi báo", "system", "SET_BUZZER", { buzzer_on: false }), S("Mở lại hoạt động trạm", "system", "SET_MAINTENANCE", { active: false }, "smoke_ok")],
      runaway: [S("Sơ tán người xung quanh ≥ 10 m và gọi 114"), S("Chờ nhiệt ngăn nguội dưới 45°C", "wait", null, null, "cool45"), S("Mở chốt an toàn để đưa pin ra khu cách ly (Safety Latch)", "system", "UNLOCK_SLOT", {}, "cool45"), S("Kiểm tra các ngăn kế bên và lập biên bản sự cố"), S("Reset báo động & đưa trạm về hoạt động", "system", "RESET_ALARM", {}, "cool45")],
    };
    return plans[playbookId] || [];
  }

  /* ---------------- Tiện ích chung ---------------- */
  function nowIso() { return new Date().toISOString().replace(/\.\d{3}Z$/, "Z"); }
  function nowEpoch() { return Math.floor(Date.now() / 1000); }
  function clone(v) { return JSON.parse(JSON.stringify(v)); }
  function randHex(bytes) {
    var out = "";
    if (window.crypto && crypto.getRandomValues) {
      var arr = new Uint8Array(bytes);
      crypto.getRandomValues(arr);
      for (var i = 0; i < arr.length; i++) out += arr[i].toString(16).padStart(2, "0");
      return out;
    }
    for (var j = 0; j < bytes * 2; j++) out += Math.floor(Math.random() * 16).toString(16);
    return out;
  }
  function normalizePhone(raw) {
    var s = String(raw || "").replace(/[\s.\-()]/g, "");
    if (s.indexOf("+84") === 0) s = "0" + s.slice(3);
    else if (s.indexOf("84") === 0 && s.length === 11) s = "0" + s.slice(2);
    return s;
  }
  var PHONE_RE = /^0\d{9}$/;
  var EMAIL_RE = /^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$/;

  function AppError(message, status, code) {
    var e = new Error(message);
    e.status = status || 400;
    e.code = code || "ERROR";
    return e;
  }

  /* ---------------- Dữ liệu khởi tạo ---------------- */
  function createInitialState() {
    var ts = nowIso();
    var baseMs = Date.now() - 12 * 3000;
    var hist = [];
    for (var k = 0; k < 12; k++) {
      var tStr = new Date(baseMs + k * 3000).toISOString().replace(/\.\d{3}Z$/, "Z");
      hist.push({ id: k + 1, station_id: 1, recorded_at: tStr, cabinet_temp_c: +(28.6 + (k % 3) * 0.2).toFixed(1), smoke_ppm: 17 + (k % 2), avg_soc: 85.0, max_slot_temp_c: 34.8 });
      hist.push({ id: 100 + k + 1, station_id: 2, recorded_at: tStr, cabinet_temp_c: +(28.1 + (k % 3) * 0.2).toFixed(1), smoke_ppm: 15 + (k % 2), avg_soc: 84.0, max_slot_temp_c: 34.4 });
    }
    return {
      v: 3,
      seq: { users: 3, stations: 2, slots: 12, batteries: 12, swaps: 0, txs: 2, alerts: 0, incidents: 0, notices: 0, feedback: 0, audit: 1, bio: 0 },
      settings: { auto_resolve_default: false },
      users: [
        { id: 1, username: "admin", _pw: "admin", full_name: "Quản trị viên Hệ thống", role: "ADMIN", rfid_uid: "RFID-ADM-0001", email: "admin@gmail.com", phone: "0901000001", vehicle_plate: "29A-000.01", wallet_balance_vnd: 500000, created_at: ts },
        { id: 2, username: "rider01", _pw: "rider123", full_name: "Nguyễn Minh Khoa", role: "RIDER", rfid_uid: "A1B2C3D4", email: "khoa.nguyen@gmail.com", phone: "0912345678", vehicle_plate: "29MD1-568.79", wallet_balance_vnd: 250000, created_at: ts },
        { id: 3, username: "rider02", _pw: "rider123", full_name: "Trần Thu Hà", role: "RIDER", rfid_uid: "E5F60718", email: "ha.tran@gmail.com", phone: "0987654321", vehicle_plate: "29MD2-123.45", wallet_balance_vnd: 120000, created_at: ts },
      ],
      stations: [
        { id: 1, station_code: "STN-HUST-01", name: "Trạm Đổi Pin Bách Khoa — Cổng Parabol", address: "Số 1 Đại Cồ Việt, Hai Bà Trưng, Hà Nội", lat: 21.0070, lng: 105.8431, status: "ONLINE", cabinet_temp_c: 29.2, smoke_ppm: 18.0, fan_on: false, fire_suppression_on: false, buzzer_on: false, max_charge_current_a: 14.0, wifi_connected: true, maintenance_mode: false, edge_failsafe_active: false, fault_mode: "normal", fault_slot_number: null, last_seen_at: ts, created_at: ts },
        { id: 2, station_code: "STN-CG-02", name: "Trạm Đổi Pin Cầu Giấy — Xuân Thủy", address: "144 Xuân Thủy, Cầu Giấy, Hà Nội", lat: 21.0368, lng: 105.7826, status: "ONLINE", cabinet_temp_c: 28.5, smoke_ppm: 16.0, fan_on: false, fire_suppression_on: false, buzzer_on: false, max_charge_current_a: 14.0, wifi_connected: true, maintenance_mode: false, edge_failsafe_active: false, fault_mode: "normal", fault_slot_number: null, last_seen_at: ts, created_at: ts },
      ],
      rules: [
        { id: 1, station_id: 1, max_temp_warn: 48.0, max_temp_crit: 60.0, max_smoke_warn: 200.0, max_smoke_crit: 380.0, min_soh_healthy: 75.0, max_cell_delta_mv: 120.0, min_soc_ready: 80.0, swap_base_fee_vnd: 10000, price_per_kwh_vnd: 5000, updated_at: ts },
        { id: 2, station_id: 2, max_temp_warn: 48.0, max_temp_crit: 60.0, max_smoke_warn: 200.0, max_smoke_crit: 380.0, min_soh_healthy: 75.0, max_cell_delta_mv: 120.0, min_soc_ready: 80.0, swap_base_fee_vnd: 10000, price_per_kwh_vnd: 5000, updated_at: ts },
      ],
      batteries: [
        { id: 1, battery_uid: "BAT-LFP-001", model_code: "LFP-60V30Ah", capacity_wh: 1800.0, nominal_voltage_v: 60.0, soc: 98.0, soh: 98.0, voltage_v: 67.1, current_a: 0.0, temp_c: 29.0, cell_delta_mv: 10.0, cycle_count: 34, bms_status: "OK", holder_type: "SLOT", holder_user_id: null, updated_at: ts },
        { id: 2, battery_uid: "BAT-LFP-002", model_code: "LFP-60V30Ah", capacity_wh: 1800.0, nominal_voltage_v: 60.0, soc: 95.0, soh: 97.0, voltage_v: 66.8, current_a: 0.0, temp_c: 29.4, cell_delta_mv: 12.0, cycle_count: 41, bms_status: "OK", holder_type: "SLOT", holder_user_id: null, updated_at: ts },
        { id: 3, battery_uid: "BAT-LFP-003", model_code: "LFP-60V30Ah", capacity_wh: 1800.0, nominal_voltage_v: 60.0, soc: 92.0, soh: 96.0, voltage_v: 66.5, current_a: 0.0, temp_c: 30.1, cell_delta_mv: 14.0, cycle_count: 56, bms_status: "OK", holder_type: "SLOT", holder_user_id: null, updated_at: ts },
        { id: 4, battery_uid: "BAT-LFP-004", model_code: "LFP-60V30Ah", capacity_wh: 1800.0, nominal_voltage_v: 60.0, soc: 74.0, soh: 95.0, voltage_v: 64.9, current_a: 12.5, temp_c: 34.2, cell_delta_mv: 16.0, cycle_count: 62, bms_status: "OK", holder_type: "SLOT", holder_user_id: null, updated_at: ts },
        { id: 5, battery_uid: "BAT-LFP-005", model_code: "LFP-60V30Ah", capacity_wh: 1800.0, nominal_voltage_v: 60.0, soc: 66.0, soh: 97.0, voltage_v: 64.2, current_a: 14.0, temp_c: 35.0, cell_delta_mv: 15.0, cycle_count: 29, bms_status: "OK", holder_type: "SLOT", holder_user_id: null, updated_at: ts },
        { id: 6, battery_uid: "BAT-LFP-006", model_code: "LFP-60V30Ah", capacity_wh: 1800.0, nominal_voltage_v: 60.0, soc: 100.0, soh: 99.0, voltage_v: 67.3, current_a: 0.0, temp_c: 28.4, cell_delta_mv: 9.0, cycle_count: 19, bms_status: "OK", holder_type: "SLOT", holder_user_id: null, updated_at: ts },
        { id: 7, battery_uid: "BAT-LFP-007", model_code: "LFP-60V30Ah", capacity_wh: 1800.0, nominal_voltage_v: 60.0, soc: 94.0, soh: 96.0, voltage_v: 66.7, current_a: 0.0, temp_c: 29.1, cell_delta_mv: 13.0, cycle_count: 48, bms_status: "OK", holder_type: "SLOT", holder_user_id: null, updated_at: ts },
        { id: 8, battery_uid: "BAT-LFP-008", model_code: "LFP-60V30Ah", capacity_wh: 1800.0, nominal_voltage_v: 60.0, soc: 78.0, soh: 95.0, voltage_v: 65.1, current_a: 11.8, temp_c: 33.8, cell_delta_mv: 17.0, cycle_count: 70, bms_status: "OK", holder_type: "SLOT", holder_user_id: null, updated_at: ts },
        { id: 9, battery_uid: "BAT-LFP-009", model_code: "LFP-60V30Ah", capacity_wh: 1800.0, nominal_voltage_v: 60.0, soc: 68.0, soh: 94.0, voltage_v: 64.4, current_a: 13.5, temp_c: 34.6, cell_delta_mv: 18.0, cycle_count: 81, bms_status: "OK", holder_type: "SLOT", holder_user_id: null, updated_at: ts },
        { id: 10, battery_uid: "BAT-LFP-010", model_code: "LFP-60V30Ah", capacity_wh: 1800.0, nominal_voltage_v: 60.0, soc: 96.0, soh: 98.0, voltage_v: 66.9, current_a: 0.0, temp_c: 27.5, cell_delta_mv: 11.0, cycle_count: 25, bms_status: "OK", holder_type: "STOCK", holder_user_id: null, updated_at: ts },
        { id: 11, battery_uid: "BAT-LFP-011", model_code: "LFP-60V30Ah", capacity_wh: 1800.0, nominal_voltage_v: 60.0, soc: 18.0, soh: 96.0, voltage_v: 59.8, current_a: 0.0, temp_c: 31.0, cell_delta_mv: 19.0, cycle_count: 65, bms_status: "OK", holder_type: "USER", holder_user_id: 2, updated_at: ts },
        { id: 12, battery_uid: "BAT-LFP-012", model_code: "LFP-60V30Ah", capacity_wh: 1800.0, nominal_voltage_v: 60.0, soc: 24.0, soh: 94.0, voltage_v: 60.4, current_a: 0.0, temp_c: 30.5, cell_delta_mv: 21.0, cycle_count: 74, bms_status: "OK", holder_type: "USER", holder_user_id: 3, updated_at: ts },
      ],
      slots: [
        { id: 1, station_id: 1, slot_number: 1, status: "READY", lock_engaged: true, door_closed: true, charger_on: false, slot_temp_c: 29.0, battery_id: 1, reserved_for_session_id: null, updated_at: ts },
        { id: 2, station_id: 1, slot_number: 2, status: "READY", lock_engaged: true, door_closed: true, charger_on: false, slot_temp_c: 29.4, battery_id: 2, reserved_for_session_id: null, updated_at: ts },
        { id: 3, station_id: 1, slot_number: 3, status: "READY", lock_engaged: true, door_closed: true, charger_on: false, slot_temp_c: 30.1, battery_id: 3, reserved_for_session_id: null, updated_at: ts },
        { id: 4, station_id: 1, slot_number: 4, status: "CHARGING", lock_engaged: true, door_closed: true, charger_on: true, slot_temp_c: 34.2, battery_id: 4, reserved_for_session_id: null, updated_at: ts },
        { id: 5, station_id: 1, slot_number: 5, status: "EMPTY", lock_engaged: true, door_closed: true, charger_on: false, slot_temp_c: 27.5, battery_id: null, reserved_for_session_id: null, updated_at: ts },
        { id: 6, station_id: 1, slot_number: 6, status: "CHARGING", lock_engaged: true, door_closed: true, charger_on: true, slot_temp_c: 35.0, battery_id: 5, reserved_for_session_id: null, updated_at: ts },
        { id: 7, station_id: 2, slot_number: 1, status: "READY", lock_engaged: true, door_closed: true, charger_on: false, slot_temp_c: 28.4, battery_id: 6, reserved_for_session_id: null, updated_at: ts },
        { id: 8, station_id: 2, slot_number: 2, status: "READY", lock_engaged: true, door_closed: true, charger_on: false, slot_temp_c: 29.1, battery_id: 7, reserved_for_session_id: null, updated_at: ts },
        { id: 9, station_id: 2, slot_number: 3, status: "CHARGING", lock_engaged: true, door_closed: true, charger_on: true, slot_temp_c: 33.8, battery_id: 8, reserved_for_session_id: null, updated_at: ts },
        { id: 10, station_id: 2, slot_number: 4, status: "CHARGING", lock_engaged: true, door_closed: true, charger_on: true, slot_temp_c: 34.6, battery_id: 9, reserved_for_session_id: null, updated_at: ts },
        { id: 11, station_id: 2, slot_number: 5, status: "EMPTY", lock_engaged: true, door_closed: true, charger_on: false, slot_temp_c: 27.2, battery_id: null, reserved_for_session_id: null, updated_at: ts },
        { id: 12, station_id: 2, slot_number: 6, status: "EMPTY", lock_engaged: true, door_closed: true, charger_on: false, slot_temp_c: 27.0, battery_id: null, reserved_for_session_id: null, updated_at: ts },
      ],
      swaps: [],
      transactions: [
        { id: 1, tx_code: "TX-SEED-001", user_id: 2, swap_session_id: null, tx_type: "TOPUP", amount_vnd: 250000, balance_after_vnd: 250000, payment_method: "MOMO_QR", description: "Nạp ví khởi tạo tài khoản SmartSwapEV", created_at: ts },
        { id: 2, tx_code: "TX-SEED-002", user_id: 3, swap_session_id: null, tx_type: "TOPUP", amount_vnd: 120000, balance_after_vnd: 120000, payment_method: "BANK_TRANSFER", description: "Nạp ví khởi tạo tài khoản SmartSwapEV", created_at: ts },
      ],
      alerts: [],
      incidents: [],
      notices: [],
      feedback: [],
      biometrics: [],
      audit_logs: [
        { id: 1, actor_user_id: null, actor_username: "SYSTEM", action: "SEED_DATABASE", target_type: "SYSTEM", target_id: "INIT", detail: { stations: 2, slots: 12, batteries: 12 }, created_at: ts },
      ],
      promos: defaultPromos(ts),
      loyalty: {},
      telemetry_history: hist,
    };
  }

  function defaultPromos(ts) {
    var now = ts || nowIso();
    return [
      { code: "CHAOBAN", title: "Chào bạn mới — Giảm 10.000đ", desc: "Áp dụng cho mọi lượt đổi pin tại tất cả trạm SmartSwapEV", type: "fixed", value: 10000, max: 10000, tag: "Mới", builtin: true, created_at: now },
      { code: "XANH2026", title: "Sống xanh 2026 — Giảm 20%", desc: "Giảm 20% (tối đa 15.000đ) · Tri ân khách hàng sử dụng năng lượng sạch", type: "pct", value: 20, max: 15000, tag: "Hot", builtin: true, created_at: now },
      { code: "TRIAN50", title: "Tri ân đặc biệt — Giảm 50%", desc: "Giảm 50% (tối đa 20.000đ) cho lần đổi pin tiếp theo", type: "pct", value: 50, max: 20000, tag: "VIP", builtin: true, created_at: now },
      { code: "GIOCAO", title: "Khung giờ vàng — Giảm 8.000đ", desc: "Ưu đãi cố định 8.000đ khi đổi pin giờ trưa hoặc tối", type: "fixed", value: 8000, max: 8000, tag: "Ngày", builtin: true, created_at: now },
    ];
  }
  function defaultLoyalty() {
    return { bonusPoints: 0, spentPoints: 0, checkinDates: [], claimedVouchers: ["CHAOBAN"], usedVouchers: [], giftDate: "", refUsed: false, feedbackSent: false, feedbackRewarded: false, selectedVoucher: "" };
  }
  function sanitizeLoyalty(data) {
    var clean = defaultLoyalty();
    if (data && typeof data === "object") {
      clean.bonusPoints = Math.max(0, parseInt(data.bonusPoints, 10) || 0);
      clean.spentPoints = Math.max(0, parseInt(data.spentPoints, 10) || 0);
      clean.checkinDates = Array.isArray(data.checkinDates) ? data.checkinDates.slice(0, 366).map(function (x) { return String(x).slice(0, 20); }) : [];
      clean.claimedVouchers = Array.isArray(data.claimedVouchers) ? data.claimedVouchers.slice(0, 60).map(function (x) { return String(x).trim().toUpperCase().slice(0, 24); }).filter(Boolean) : ["CHAOBAN"];
      clean.usedVouchers = Array.isArray(data.usedVouchers) ? data.usedVouchers.slice(0, 60).map(function (x) { return String(x).trim().toUpperCase().slice(0, 24); }).filter(Boolean) : [];
      clean.giftDate = String(data.giftDate || "").slice(0, 20);
      clean.refUsed = Boolean(data.refUsed);
      clean.feedbackSent = Boolean(data.feedbackSent);
      clean.feedbackRewarded = Boolean(data.feedbackRewarded);
      clean.selectedVoucher = String(data.selectedVoucher || "").trim().toUpperCase().slice(0, 24);
    }
    return clean;
  }
  function ensureDbBackfill(obj) {
    if (!obj) return obj;
    if (!Array.isArray(obj.promos) || !obj.promos.length) obj.promos = defaultPromos();
    if (!obj.loyalty || typeof obj.loyalty !== "object") obj.loyalty = {};
    return obj;
  }

  var memFallback = null;
  function loadDb() {
    try {
      var raw = localStorage.getItem(STORE_KEY);
      if (raw) {
        var parsed = JSON.parse(raw);
        if (parsed && parsed.v === 3 && Array.isArray(parsed.users) && Array.isArray(parsed.stations)) {
          return ensureDbBackfill(parsed);
        }
      }
    } catch (_) {
      if (memFallback) return ensureDbBackfill(memFallback);
    }
    var init = createInitialState();
    saveDb(init, false);
    return init;
  }

  var bc = null;
  try {
    if (typeof BroadcastChannel !== "undefined") bc = new BroadcastChannel(STORE_KEY);
  } catch (_) {}

  function saveDb(stateObj, notifyTabs) {
    memFallback = stateObj;
    try {
      localStorage.setItem(STORE_KEY, JSON.stringify(stateObj));
    } catch (_) {}
    if (notifyTabs !== false && bc) {
      try { bc.postMessage({ kind: "sync" }); } catch (_) {}
    }
  }

  try {
    if (localStorage.getItem("ssev_demo_v2") !== null) {
      localStorage.removeItem("ssev_demo_v2");
      localStorage.removeItem("ssev_promos");
    }
  } catch (_) {}

  var db = loadDb();
  var otpStore = {};

  function reloadFromStorage() {
    try {
      var raw = localStorage.getItem(STORE_KEY);
      if (raw) {
        var parsed = JSON.parse(raw);
        if (parsed && parsed.v === 3) {
          db = ensureDbBackfill(parsed);
          memFallback = db;
        }
      }
    } catch (_) {}
  }

  /* ---------------- SSE giả lập + đồng bộ nhiều tab ---------------- */
  var sseClients = [];
  function FakeEventSource() {
    this.listeners = {};
    this.onerror = null;
    this.closed = false;
    this.cid = randHex(4);
    sseClients.push(this);
    var self = this;
    setTimeout(function () {
      if (!self.closed) self._emit("connected", JSON.stringify({ event: "connected", data: { client_id: self.cid }, ts: nowIso() }));
    }, 30);
  }
  FakeEventSource.prototype.addEventListener = function (type, fn) {
    (this.listeners[type] = this.listeners[type] || []).push(fn);
  };
  FakeEventSource.prototype._emit = function (type, data) {
    var list = this.listeners[type] || [];
    for (var i = 0; i < list.length; i++) {
      try { list[i]({ data: data }); } catch (e) { console.warn(e); }
    }
  };
  FakeEventSource.prototype.close = function () {
    this.closed = true;
    var idx = sseClients.indexOf(this);
    if (idx >= 0) sseClients.splice(idx, 1);
  };
  window.EventSource = FakeEventSource;

  function emitLocalSse(type, data, ts) {
    var payload = JSON.stringify({ event: type, data: data, ts: ts || nowIso() });
    for (var i = 0; i < sseClients.length; i++) {
      if (!sseClients[i].closed) sseClients[i]._emit(type, payload);
    }
  }
  function publishSse(type, data) {
    var ts = nowIso();
    // Giao nhận SSE bất đồng bộ sau khi saveDb() hoàn tất để listener không reloadFromStorage() đè state đang ghi
    setTimeout(function () {
      emitLocalSse(type, data, ts);
      if (bc) {
        try { bc.postMessage({ kind: "sse", event: type, data: data, ts: ts }); } catch (_) {}
      }
    }, 0);
  }

  if (bc) {
    bc.onmessage = function (ev) {
      if (!ev || !ev.data) return;
      if (ev.data.kind === "sync") reloadFromStorage();
      else if (ev.data.kind === "sse") {
        reloadFromStorage();
        emitLocalSse(ev.data.event, ev.data.data, ev.data.ts);
      } else if (ev.data.kind === "reset") {
        localStorage.removeItem("smartswapev_token");
        location.reload();
      }
    };
  }
  window.addEventListener("storage", function (ev) {
    if (ev.key === STORE_KEY) reloadFromStorage();
  });

  /* ---------------- Token & Formatters ---------------- */
  function b64uEncode(str) {
    var bytes = new TextEncoder().encode(str);
    var bin = "";
    for (var i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
    return btoa(bin).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  }
  function b64uDecode(b64) {
    var s = b64.replace(/-/g, "+").replace(/_/g, "/");
    while (s.length % 4) s += "=";
    var bin = atob(s);
    var bytes = new Uint8Array(bin.length);
    for (var i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    return new TextDecoder().decode(bytes);
  }
  function signPayload(obj) {
    return b64uEncode(JSON.stringify(obj)) + "." + randHex(8);
  }
  function verifyPayload(token) {
    var parts = String(token || "").split(".");
    if (parts.length !== 2) throw AppError("Token không đúng định dạng", 401, "INVALID_TOKEN");
    var payload;
    try {
      payload = JSON.parse(b64uDecode(parts[0]));
    } catch (_) {
      throw AppError("Không giải mã được token", 401, "INVALID_TOKEN");
    }
    if ((payload.exp || 0) < nowEpoch()) throw AppError("Token đã hết hạn", 401, "TOKEN_EXPIRED");
    return payload;
  }

  function publicUser(u) {
    if (!u) return null;
    var c = clone(u);
    delete c._pw;
    return c;
  }

  function issueSession(user, channel) {
    var now = nowEpoch();
    var token = signPayload({
      typ: "ACCESS",
      sub: user.id,
      username: user.username,
      role: user.role,
      amr: channel,
      iat: now,
      exp: now + 86400 * 7,
    });
    return { token: token, user: publicUser(user), login_method: channel };
  }

  function requireAuth(headers, roles) {
    var auth = headers.authorization || headers.Authorization || "";
    if (auth.indexOf("Bearer ") !== 0) throw AppError("Thiếu header Authorization Bearer", 401, "UNAUTHORIZED");
    var payload = verifyPayload(auth.slice(7).trim());
    if (payload.typ !== "ACCESS") throw AppError("Loại token không hợp lệ", 401, "INVALID_TOKEN");
    var user = db.users.find(function (u) { return u.id === Number(payload.sub); });
    if (!user) throw AppError("Tài khoản không tồn tại", 401, "UNAUTHORIZED");
    if (roles && roles.indexOf(user.role) === -1) throw AppError("Tài khoản không có quyền thực hiện thao tác này", 403, "FORBIDDEN");
    return user;
  }

  function findByIdentifier(identifier) {
    var ident = String(identifier || "").trim();
    if (!ident) return null;
    var phone = normalizePhone(ident);
    return db.users.find(function (u) {
      return u.username === ident || (u.email && u.email.toLowerCase() === ident.toLowerCase()) || (phone && u.phone === phone);
    }) || null;
  }

  function findBattery(id) { return db.batteries.find(function (b) { return b.id === id; }) || null; }
  function findStation(code) { return db.stations.find(function (s) { return s.station_code === code; }) || null; }
  function findStationById(id) { return db.stations.find(function (s) { return s.id === id; }) || null; }
  function findRule(stationId) { return db.rules.find(function (r) { return r.station_id === stationId; }) || db.rules[0]; }

  function hydrateSlot(slot) {
    var bat = slot.battery_id ? findBattery(slot.battery_id) : null;
    return {
      id: slot.id,
      station_id: slot.station_id,
      slot_number: slot.slot_number,
      status: slot.status,
      lock_engaged: Boolean(slot.lock_engaged),
      door_closed: Boolean(slot.door_closed),
      charger_on: Boolean(slot.charger_on),
      slot_temp_c: Number(slot.slot_temp_c || 28.0),
      battery_id: slot.battery_id || null,
      reserved_for_session_id: slot.reserved_for_session_id || null,
      updated_at: slot.updated_at,
      battery_uid: bat ? bat.battery_uid : null,
      model_code: bat ? bat.model_code : null,
      capacity_wh: bat ? Number(bat.capacity_wh) : null,
      soc: bat ? Number(bat.soc) : 0,
      soh: bat ? Number(bat.soh) : 0,
      voltage_v: bat ? Number(bat.voltage_v) : 0,
      current_a: bat ? Number(bat.current_a) : 0,
      battery_temp_c: bat ? Number(bat.temp_c) : 0,
      cell_delta_mv: bat ? Number(bat.cell_delta_mv) : 0,
      cycle_count: bat ? Number(bat.cycle_count) : 0,
      bms_status: bat ? bat.bms_status : "OK",
    };
  }

  function hydrateStation(st) {
    var slots = db.slots.filter(function (x) { return x.station_id === st.id; })
      .sort(function (a, b) { return a.slot_number - b.slot_number; })
      .map(hydrateSlot);
    return {
      id: st.id,
      station_code: st.station_code,
      name: st.name,
      address: st.address,
      lat: Number(st.lat),
      lng: Number(st.lng),
      status: st.status,
      cabinet_temp_c: Number(st.cabinet_temp_c),
      smoke_ppm: Number(st.smoke_ppm),
      fan_on: Boolean(st.fan_on),
      fire_suppression_on: Boolean(st.fire_suppression_on),
      buzzer_on: Boolean(st.buzzer_on),
      max_charge_current_a: Number(st.max_charge_current_a || 14.0),
      last_seen_at: st.last_seen_at,
      created_at: st.created_at,
      slots: slots,
      safety_rule: clone(findRule(st.id)),
    };
  }

  function formatSwap(sw) {
    if (!sw) return null;
    var u = db.users.find(function (x) { return x.id === sw.user_id; }) || {};
    var st = findStationById(sw.station_id) || {};
    var rs = db.slots.find(function (x) { return x.id === sw.return_slot_id; });
    var ds = db.slots.find(function (x) { return x.id === sw.dispense_slot_id; });
    var rb = findBattery(sw.returned_battery_id);
    var dbat = findBattery(sw.dispensed_battery_id);
    return Object.assign(clone(sw), {
      username: u.username || "",
      full_name: u.full_name || "",
      vehicle_plate: u.vehicle_plate || "",
      station_code: st.station_code || "",
      station_name: st.name || "",
      return_slot_number: rs ? rs.slot_number : null,
      dispense_slot_number: ds ? ds.slot_number : null,
      returned_battery_uid: rb ? rb.battery_uid : null,
      dispensed_battery_uid: dbat ? dbat.battery_uid : null,
    });
  }

  function formatAlert(a) {
    if (!a) return null;
    var st = findStationById(a.station_id) || {};
    var sl = a.slot_id ? db.slots.find(function (x) { return x.id === a.slot_id; }) : null;
    var b = a.battery_id ? findBattery(a.battery_id) : null;
    return Object.assign(clone(a), {
      station_code: st.station_code || "",
      station_name: st.name || "",
      slot_number: sl ? sl.slot_number : null,
      battery_uid: b ? b.battery_uid : null,
    });
  }

  function formatIncident(inc) {
    if (!inc) return null;
    var st = findStationById(inc.station_id) || {};
    return Object.assign(clone(inc), { station_code: st.station_code || "" });
  }

  function addAudit(action, targetType, targetId, detail, actorUserId, actorUsername) {
    db.seq.audit += 1;
    db.audit_logs.unshift({
      id: db.seq.audit,
      actor_user_id: actorUserId || null,
      actor_username: actorUsername || "SYSTEM",
      action: action,
      target_type: targetType,
      target_id: String(targetId),
      detail: detail || {},
      created_at: nowIso(),
    });
    if (db.audit_logs.length > 150) db.audit_logs.length = 150;
  }

  function raiseDedupAlert(opts) {
    var existing = db.alerts.find(function (a) {
      return a.station_id === opts.station_id &&
        a.alert_type === opts.alert_type &&
        (opts.slot_id == null ? a.slot_id == null : a.slot_id === opts.slot_id) &&
        (a.status === "OPEN" || a.status === "ACKNOWLEDGED");
    });
    if (existing) return null;
    db.seq.alerts += 1;
    var alert = {
      id: db.seq.alerts,
      station_id: opts.station_id,
      slot_id: opts.slot_id != null ? opts.slot_id : null,
      battery_id: opts.battery_id != null ? opts.battery_id : null,
      alert_type: opts.alert_type,
      severity: opts.severity,
      status: "OPEN",
      message: opts.message,
      metric_value: opts.metric_value != null ? opts.metric_value : null,
      threshold_value: opts.threshold_value != null ? opts.threshold_value : null,
      acknowledged_by: null, acknowledged_at: null,
      resolved_by: null, resolved_at: null,
      created_at: nowIso(),
    };
    db.alerts.unshift(alert);
    var formatted = formatAlert(alert);
    publishSse("alert", formatted);
    return formatted;
  }

  function createRiderRecord(fullName, phone, email, password, vehiclePlate) {
    var ts = nowIso();
    db.seq.users += 1;
    var uid = db.seq.users;
    var rfid = randHex(4).toUpperCase();
    var user = {
      id: uid, username: phone, _pw: password, full_name: fullName, role: "RIDER",
      rfid_uid: rfid, email: email, phone: phone, vehicle_plate: vehiclePlate,
      wallet_balance_vnd: WELCOME_BONUS, created_at: ts,
    };
    db.users.push(user);

    var seq = db.batteries.length + 1;
    while (db.batteries.some(function (b) { return b.battery_uid === "BAT-LFP-" + String(seq).padStart(3, "0"); })) seq += 1;
    db.seq.batteries += 1;
    db.batteries.push({
      id: db.seq.batteries,
      battery_uid: "BAT-LFP-" + String(seq).padStart(3, "0"),
      model_code: "LFP-60V30Ah", capacity_wh: 1800.0, nominal_voltage_v: 60.0,
      soc: 35.0, soh: 97.0, voltage_v: 61.5, current_a: 0.0, temp_c: 30.0, cell_delta_mv: 15.0,
      cycle_count: 12, bms_status: "OK", holder_type: "USER", holder_user_id: uid, updated_at: ts,
    });

    db.seq.txs += 1;
    db.transactions.unshift({
      id: db.seq.txs, tx_code: "TX-" + randHex(4).toUpperCase(), user_id: uid, swap_session_id: null,
      tx_type: "TOPUP", amount_vnd: WELCOME_BONUS, balance_after_vnd: WELCOME_BONUS,
      payment_method: "WELCOME_BONUS", description: "Quà tặng chào mừng thành viên mới SmartSwapEV", created_at: ts,
    });
    addAudit("USER_REGISTERED", "USER", phone, { email: email, plate: vehiclePlate }, uid, phone);
    return user;
  }

  function activeSwapForUser(userId) {
    var states = { INITIATED: 1, AWAITING_RETURN: 1, BMS_CHECKING: 1, DISPENSING: 1 };
    var sw = db.swaps.find(function (s) { return s.user_id === userId && states[s.state]; });
    return sw ? formatSwap(sw) : null;
  }

  function userStats(userId) {
    var today = new Date();
    today.setUTCHours(0, 0, 0, 0);
    var since = new Date(today.getTime() - 6 * 86400 * 1000);
    var sinceStr = since.toISOString().slice(0, 10);
    var doneSwaps = db.swaps.filter(function (s) { return s.user_id === userId && s.state === "COMPLETED"; });
    var energyWh = doneSwaps.reduce(function (acc, s) { return acc + Number(s.energy_delta_wh || 0); }, 0);
    var spentVnd = doneSwaps.reduce(function (acc, s) { return acc + Number(s.fee_vnd || 0); }, 0);
    var kwh = energyWh / 1000.0;
    var points = doneSwaps.length * 10 + Math.floor(spentVnd / 1000);
    var tier = points >= 600 ? "Kim cương" : points >= 300 ? "Vàng" : points >= 100 ? "Bạc" : "Đồng";
    var nextAt = points < 100 ? 100 : points < 300 ? 300 : points < 600 ? 600 : null;
    var dailyMap = {};
    db.transactions.forEach(function (t) {
      var d = String(t.created_at || "").slice(0, 10);
      if (t.user_id === userId && t.tx_type === "SWAP_PAYMENT" && d >= sinceStr) {
        dailyMap[d] = (dailyMap[d] || 0) + Math.max(0, -Number(t.amount_vnd || 0));
      }
    });
    var daily = [];
    for (var i = 0; i < 7; i++) {
      var day = new Date(since.getTime() + i * 86400 * 1000).toISOString().slice(0, 10);
      daily.push({ date: day, spent_vnd: dailyMap[day] || 0 });
    }
    return {
      total_swaps: doneSwaps.length,
      total_kwh: Math.round(kwh * 100) / 100,
      total_spent_vnd: spentVnd,
      green_km: Math.round(kwh * KM_PER_KWH * 10) / 10,
      co2_saved_kg: Math.round(kwh * CO2_KG_PER_KWH * 100) / 100,
      points: points,
      tier: tier,
      next_tier_points: nextAt,
      daily_spending: daily,
    };
  }

  /* ---------------- BMS Safety & Hardware Simulation Engine ---------------- */
  function evaluateStationSafety(st) {
    var rule = findRule(st.id);
    var slots = db.slots.filter(function (s) { return s.station_id === st.id; });
    var hottestSlot = null;
    var hottestTemp = st.cabinet_temp_c;

    slots.forEach(function (slot) {
      if (slot.slot_temp_c > hottestTemp) {
        hottestTemp = slot.slot_temp_c;
        hottestSlot = slot;
      }
      if (!slot.battery_id) return;
      var bat = findBattery(slot.battery_id);
      if (!bat) return;

      if (slot.slot_temp_c >= rule.max_temp_crit) {
        bat.bms_status = "OVERTEMP";
        bat.updated_at = nowIso();
        slot.status = "QUARANTINE";
        slot.charger_on = false;
        slot.lock_engaged = true;
        slot.updated_at = nowIso();
        raiseDedupAlert({
          station_id: st.id, slot_id: slot.id, battery_id: bat.id,
          alert_type: "SLOT_THERMAL_RUNAWAY", severity: "CRITICAL",
          message: "NGUY CƠ CHÁY NỔ tại " + st.station_code + " Ngăn #" + slot.slot_number + ": Nhiệt độ đạt " + slot.slot_temp_c.toFixed(1) + "°C (ngưỡng " + rule.max_temp_crit.toFixed(1) + "°C). Đã cách ly ngăn & kích hoạt chữa cháy.",
          metric_value: slot.slot_temp_c, threshold_value: rule.max_temp_crit,
        });
        return;
      }

      var issue = null;
      if (bat.cell_delta_mv > rule.max_cell_delta_mv || bat.bms_status === "CELL_IMBALANCE") {
        issue = ["CELL_IMBALANCE", "Lệch áp cell nghiêm trọng tại " + st.station_code + " Ngăn #" + slot.slot_number + ": ΔV = " + bat.cell_delta_mv.toFixed(0) + "mV (ngưỡng " + rule.max_cell_delta_mv.toFixed(0) + "mV).", bat.cell_delta_mv, rule.max_cell_delta_mv];
      } else if (bat.soh < rule.min_soh_healthy || bat.bms_status === "DEGRADED") {
        issue = ["DEGRADED", "Sức khỏe pin suy giảm (SoH thấp) tại " + st.station_code + " Ngăn #" + slot.slot_number + ": SoH = " + bat.soh.toFixed(1) + "% (yêu cầu ≥ " + rule.min_soh_healthy.toFixed(1) + "%).", bat.soh, rule.min_soh_healthy];
      } else if (slot.slot_temp_c >= rule.max_temp_warn || bat.bms_status === "OVERTEMP") {
        issue = ["OVERTEMP", "Cảnh báo quá nhiệt pin tại " + st.station_code + " Ngăn #" + slot.slot_number + ": Nhiệt độ " + slot.slot_temp_c.toFixed(1) + "°C (ngưỡng cảnh báo " + rule.max_temp_warn.toFixed(1) + "°C).", slot.slot_temp_c, rule.max_temp_warn];
      }

      if (issue) {
        bat.bms_status = issue[0];
        bat.updated_at = nowIso();
        if (slot.status !== "QUARANTINE" && slot.status !== "RESERVED") {
          slot.status = "FAULT";
          slot.charger_on = false;
          slot.updated_at = nowIso();
        }
        raiseDedupAlert({
          station_id: st.id, slot_id: slot.id, battery_id: bat.id,
          alert_type: "BMS_" + issue[0], severity: "WARNING",
          message: issue[1], metric_value: issue[2], threshold_value: issue[3],
        });
      }
    });

    var critTemp = hottestTemp >= rule.max_temp_crit;
    var critSmoke = st.smoke_ppm >= rule.max_smoke_crit;
    if (critTemp || critSmoke) {
      st.status = "EMERGENCY";
      st.fan_on = true;
      st.fire_suppression_on = true;
      st.buzzer_on = true;
      if (critSmoke) {
        raiseDedupAlert({
          station_id: st.id, alert_type: "CABINET_SMOKE_CRITICAL", severity: "CRITICAL",
          message: "KHÓI NGUY HIỂM tại " + st.station_code + ": Nồng độ khói " + st.smoke_ppm.toFixed(0) + " ppm (ngưỡng " + rule.max_smoke_crit.toFixed(0) + " ppm). Đã ngắt sạc toàn tủ & xả dập lửa!",
          metric_value: st.smoke_ppm, threshold_value: rule.max_smoke_crit,
        });
      }
      if (st.cabinet_temp_c >= rule.max_temp_crit) {
        raiseDedupAlert({
          station_id: st.id, alert_type: "CABINET_OVERTEMP_CRITICAL", severity: "CRITICAL",
          message: "QUÁ NHIỆT TỦ PIN tại " + st.station_code + ": Nhiệt độ tủ " + st.cabinet_temp_c.toFixed(1) + "°C (ngưỡng " + rule.max_temp_crit.toFixed(1) + "°C). Đã kích hoạt chế độ khẩn cấp!",
          metric_value: st.cabinet_temp_c, threshold_value: rule.max_temp_crit,
        });
      }
      slots.forEach(function (s) {
        s.charger_on = false;
        if (hottestSlot && s.id === hottestSlot.id) {
          s.status = "QUARANTINE";
          s.lock_engaged = true;
        }
      });
    } else if (st.cabinet_temp_c >= rule.max_temp_warn || st.smoke_ppm >= rule.max_smoke_warn) {
      st.fan_on = true;
      if (st.cabinet_temp_c >= rule.max_temp_warn) {
        raiseDedupAlert({
          station_id: st.id, alert_type: "CABINET_TEMP_WARNING", severity: "WARNING",
          message: "Cảnh báo nhiệt độ tủ cao tại " + st.station_code + ": " + st.cabinet_temp_c.toFixed(1) + "°C (ngưỡng " + rule.max_temp_warn.toFixed(1) + "°C). Đã bật quạt tản nhiệt.",
          metric_value: st.cabinet_temp_c, threshold_value: rule.max_temp_warn,
        });
      }
      if (st.smoke_ppm >= rule.max_smoke_warn) {
        raiseDedupAlert({
          station_id: st.id, alert_type: "CABINET_SMOKE_WARNING", severity: "WARNING",
          message: "Phát hiện khói nhẹ tại " + st.station_code + ": " + st.smoke_ppm.toFixed(0) + " ppm (ngưỡng " + rule.max_smoke_warn.toFixed(0) + " ppm).",
          metric_value: st.smoke_ppm, threshold_value: rule.max_smoke_warn,
        });
      }
    }
  }

  function stepStationPhysics(st) {
    var slots = db.slots.filter(function (s) { return s.station_id === st.id; });
    if (st.fault_mode === "thermal_runaway" && st.fault_slot_number) {
      var fslot = slots.find(function (s) { return s.slot_number === st.fault_slot_number; });
      if (fslot) fslot.slot_temp_c = Math.min(82.0, +(fslot.slot_temp_c + 2.5).toFixed(2));
      st.cabinet_temp_c = Math.min(74.0, +(st.cabinet_temp_c + 1.8).toFixed(2));
      st.smoke_ppm = Math.min(560.0, +(st.smoke_ppm + 20.0).toFixed(1));
    } else {
      var targetCab = st.fan_on ? 27.5 : 29.0;
      st.cabinet_temp_c = +((st.cabinet_temp_c + (targetCab - st.cabinet_temp_c) * 0.25).toFixed(2));
      st.smoke_ppm = +(Math.max(14.0, st.smoke_ppm - 25.0).toFixed(1));
    }

    var maxTemp = st.cabinet_temp_c;
    slots.forEach(function (slot) {
      var bat = slot.battery_id ? findBattery(slot.battery_id) : null;
      if (bat) {
        if (slot.charger_on && !st.edge_failsafe_active && !st.maintenance_mode && st.fault_mode !== "thermal_runaway") {
          var maxA = Number(st.max_charge_current_a || 14.0);
          var chargeA = bat.soc < 95.0 ? maxA : Math.min(4.0, maxA * 0.3);
          bat.soc = Math.min(100.0, +(bat.soc + 0.35 * (chargeA / 14.0)).toFixed(2));
          bat.current_a = +chargeA.toFixed(1);
          bat.voltage_v = +(60.0 + (bat.soc / 100.0) * 7.2).toFixed(2);
          slot.slot_temp_c = Math.min(37.5, +(slot.slot_temp_c + 0.15).toFixed(2));
          bat.temp_c = slot.slot_temp_c;
          if (bat.soc >= 98.0) {
            slot.charger_on = false;
            bat.current_a = 0.0;
            if (slot.status === "CHARGING") slot.status = "READY";
          } else if (slot.status !== "RESERVED" && slot.status !== "FAULT" && slot.status !== "QUARANTINE") {
            slot.status = bat.soc >= 90.0 ? "READY" : "CHARGING";
          }
        } else {
          bat.current_a = 0.0;
          if (!(st.fault_mode === "thermal_runaway" && slot.slot_number === st.fault_slot_number)) {
            var coolTarget = st.cabinet_temp_c + 0.5;
            slot.slot_temp_c = +(slot.slot_temp_c + (coolTarget - slot.slot_temp_c) * 0.2).toFixed(2);
            bat.temp_c = slot.slot_temp_c;
          }
        }
        bat.updated_at = nowIso();
      }
      if (slot.slot_temp_c > maxTemp) maxTemp = slot.slot_temp_c;
    });

    if (maxTemp >= 60.0 || st.cabinet_temp_c >= 60.0 || st.smoke_ppm >= 380.0) {
      st.edge_failsafe_active = true;
      st.fan_on = true;
      st.fire_suppression_on = true;
      st.buzzer_on = true;
      slots.forEach(function (s) {
        s.charger_on = false;
        if (st.fault_slot_number === s.slot_number || s.slot_temp_c >= 60.0) {
          s.status = "QUARANTINE";
          s.lock_engaged = true;
        }
      });
    }

    if (st.wifi_connected) {
      st.last_seen_at = nowIso();
      if (st.fire_suppression_on || st.status === "EMERGENCY") st.status = "EMERGENCY";
      else if (st.maintenance_mode || st.status === "MAINTENANCE") st.status = "MAINTENANCE";
      else st.status = "ONLINE";

      var socs = [];
      slots.forEach(function (s) {
        var b = s.battery_id ? findBattery(s.battery_id) : null;
        if (b) socs.push(b.soc);
      });
      var avgSoc = socs.length ? socs.reduce(function (a, b) { return a + b; }, 0) / socs.length : 0;
      db.telemetry_history.push({
        id: Date.now() + st.id,
        station_id: st.id,
        recorded_at: nowIso(),
        cabinet_temp_c: +st.cabinet_temp_c.toFixed(2),
        smoke_ppm: +st.smoke_ppm.toFixed(1),
        avg_soc: +avgSoc.toFixed(1),
        max_slot_temp_c: +maxTemp.toFixed(2),
      });
      var stHist = db.telemetry_history.filter(function (h) { return h.station_id === st.id; });
      if (stHist.length > 40) {
        var keep = stHist.slice(-40);
        db.telemetry_history = db.telemetry_history.filter(function (h) { return h.station_id !== st.id; }).concat(keep);
      }
      evaluateStationSafety(st);
    } else {
      var age = (Date.now() - new Date(st.last_seen_at).getTime()) / 1000;
      if (age > HEARTBEAT_TIMEOUT && st.status !== "OFFLINE") {
        st.status = "OFFLINE";
        raiseDedupAlert({
          station_id: st.id, alert_type: "STATION_OFFLINE", severity: "WARNING",
          message: "Mất kết nối tới trạm " + st.station_code + " quá " + Math.round(age) + " giây (Edge Fail-safe vẫn hoạt động độc lập tại tủ).",
          metric_value: Math.round(age * 10) / 10, threshold_value: HEARTBEAT_TIMEOUT,
        });
      }
    }
  }

  function simTick() {
    if (document.hidden) return;
    reloadFromStorage();
    db.stations.forEach(function (st) {
      stepStationPhysics(st);
      publishSse("telemetry", hydrateStation(st));
    });
    saveDb(db, false);
  }

  /* ---------------- Điều khiển trạm & Kịch bản & Sự cố ---------------- */
  function adminControlStation(stationCode, actor, payload) {
    var st = findStation(stationCode);
    if (!st) throw AppError("Không tìm thấy trạm " + stationCode, 404, "STATION_NOT_FOUND");
    var action = String(payload.action || "").toUpperCase().trim();
    var slotNumber = payload.slot_number != null ? Number(payload.slot_number) : 1;
    var slots = db.slots.filter(function (s) { return s.station_id === st.id; });
    var getSlot = function (n) {
      var s = slots.find(function (x) { return x.slot_number === Number(n); });
      if (!s) throw AppError("Ngăn tủ không hợp lệ", 400, "INVALID_SLOT");
      return s;
    };

    if (action === "UNLOCK_SLOT") {
      var sl = getSlot(slotNumber);
      sl.lock_engaged = false;
      sl.door_closed = false;
      sl.updated_at = nowIso();
    } else if (action === "LOCK_SLOT") {
      var sl2 = getSlot(slotNumber);
      sl2.lock_engaged = true;
      sl2.door_closed = true;
      sl2.updated_at = nowIso();
    } else if (action === "SET_CHARGER") {
      var sl3 = getSlot(slotNumber);
      var on = payload.charger_on !== undefined ? Boolean(payload.charger_on) : true;
      if (on && (st.status === "EMERGENCY" || sl3.status === "QUARANTINE" || sl3.status === "FAULT" || sl3.status === "EMPTY")) {
        throw AppError("Khóa liên động an toàn: không thể bật sạc khi ngăn trống, lỗi BMS hoặc tủ đang khẩn cấp", 409, "SAFETY_INTERLOCK");
      }
      sl3.charger_on = on;
      sl3.updated_at = nowIso();
    } else if (action === "SET_FAN") {
      st.fan_on = payload.fan_on !== undefined ? Boolean(payload.fan_on) : true;
    } else if (action === "SET_BUZZER") {
      st.buzzer_on = payload.buzzer_on !== undefined ? Boolean(payload.buzzer_on) : true;
    } else if (action === "SET_CHARGE_CURRENT") {
      var curA = Math.round(Number(payload.current_a !== undefined ? payload.current_a : 14.0) * 10) / 10;
      if (isNaN(curA) || curA < 2.0 || curA > 25.0) throw AppError("Dòng điện sạc phải nằm trong khoảng 2.0A – 25.0A", 400, "INVALID_CURRENT");
      st.max_charge_current_a = curA;
      slots.forEach(function (s) {
        if (s.charger_on && s.battery_id) {
          var b = findBattery(s.battery_id);
          if (b) { b.current_a = curA; b.updated_at = nowIso(); }
        }
      });
    } else if (action === "QUARANTINE_SLOT") {
      var sl4 = getSlot(slotNumber);
      sl4.status = "QUARANTINE";
      sl4.charger_on = false;
      sl4.lock_engaged = true;
      sl4.updated_at = nowIso();
    } else if (action === "REPAIR_SLOT") {
      var sl5 = getSlot(slotNumber);
      if (st.fault_slot_number === Number(slotNumber)) {
        st.fault_mode = "normal";
        st.fault_slot_number = null;
      }
      if (sl5.battery_id) {
        var bat = findBattery(sl5.battery_id);
        if (bat) {
          bat.bms_status = "OK";
          bat.cell_delta_mv = 14.0;
          bat.soh = Math.max(Number(bat.soh || 95.0), 92.0);
          bat.temp_c = 29.0;
          bat.updated_at = nowIso();
          sl5.status = bat.soc >= 90.0 ? "READY" : "CHARGING";
        }
        sl5.slot_temp_c = 29.0;
        sl5.lock_engaged = true;
        sl5.updated_at = nowIso();
      } else {
        sl5.status = "EMPTY";
        sl5.slot_temp_c = 29.0;
        sl5.charger_on = false;
        sl5.lock_engaged = true;
        sl5.updated_at = nowIso();
      }
      db.alerts.forEach(function (a) {
        if (a.station_id === st.id && a.slot_id === sl5.id && a.status !== "RESOLVED") {
          a.status = "RESOLVED";
          a.resolved_by = actor.id;
          a.resolved_at = nowIso();
        }
      });
    } else if (action === "SET_MAINTENANCE") {
      var active = payload.active !== undefined ? Boolean(payload.active) : true;
      st.maintenance_mode = active;
      st.status = active ? "MAINTENANCE" : "ONLINE";
      if (active) slots.forEach(function (s) { s.charger_on = false; });
    } else if (action === "TRIGGER_FIRE_SUPPRESSION") {
      var fActive = payload.active !== undefined ? Boolean(payload.active) : true;
      st.fire_suppression_on = fActive;
      st.buzzer_on = fActive;
      st.fan_on = fActive;
      st.status = fActive ? "EMERGENCY" : "ONLINE";
      if (fActive) st.edge_failsafe_active = true;
    } else if (action === "RESET_ALARM") {
      st.fault_mode = "normal";
      st.fault_slot_number = null;
      st.edge_failsafe_active = false;
      st.maintenance_mode = false;
      st.status = "ONLINE";
      st.fire_suppression_on = false;
      st.buzzer_on = false;
      st.fan_on = false;
      st.cabinet_temp_c = 29.0;
      st.smoke_ppm = 16.0;
      slots.forEach(function (s) {
        s.slot_temp_c = 29.0;
        if (s.battery_id) {
          var b = findBattery(s.battery_id);
          if (b) {
            b.bms_status = "OK";
            b.cell_delta_mv = 14.0;
            b.temp_c = 29.0;
            b.soh = Math.max(Number(b.soh || 95.0), 92.0);
            b.updated_at = nowIso();
            if (s.status === "QUARANTINE" || s.status === "FAULT") s.status = b.soc >= 90 ? "READY" : "CHARGING";
          }
        } else if (s.status === "QUARANTINE" || s.status === "FAULT") {
          s.status = "EMPTY";
        }
        s.updated_at = nowIso();
      });
      db.alerts.forEach(function (a) {
        if (a.station_id === st.id && a.status !== "RESOLVED") {
          a.status = "RESOLVED";
          a.resolved_by = actor.id;
          a.resolved_at = nowIso();
        }
      });
      endStationSystemNotices(st.station_code);
    } else {
      throw AppError("Lệnh điều khiển '" + action + "' không được hỗ trợ", 400, "INVALID_CONTROL_ACTION");
    }

    addAudit("ADMIN_CONTROL_" + action, "STATION", stationCode, payload, actor.id, actor.username);
    var hydrated = hydrateStation(st);
    publishSse("telemetry", hydrated);
    return { station: hydrated, command: { id: Date.now(), command_type: action, status: "ACKED" } };
  }

  function checkCondition(cond, st) {
    var rule = findRule(st.id);
    var slots = db.slots.filter(function (s) { return s.station_id === st.id; });
    var temps = [st.cabinet_temp_c];
    slots.forEach(function (s) { if (s.battery_id) temps.push(s.slot_temp_c); });
    var hottest = Math.max.apply(null, temps);
    if (cond === "cool45") return [hottest < 45.0, "Nhiệt ngăn/tủ còn " + hottest.toFixed(1) + "°C — chờ xuống dưới 45°C"];
    if (cond === "smoke_ok") return [st.smoke_ppm < rule.max_smoke_warn, "Khói còn " + st.smoke_ppm.toFixed(0) + " ppm — chờ xuống dưới " + rule.max_smoke_warn.toFixed(0) + " ppm"];
    if (cond === "online") {
      var age = (Date.now() - new Date(st.last_seen_at).getTime()) / 1000;
      return [st.wifi_connected && age < 15, "Trạm chưa gửi telemetry (" + Math.round(age) + " giây trước) — chờ kết nối lại"];
    }
    return [true, ""];
  }

  function finishIncident(inc, actor) {
    inc.status = "RESOLVED";
    inc.resolved_at = nowIso();
    inc.log.push({ ts: nowIso(), msg: "Sự cố đã được giải quyết xong" });
    if (inc.alert_id) {
      var al = db.alerts.find(function (a) { return a.id === inc.alert_id; });
      if (al) {
        al.status = "RESOLVED";
        al.resolved_by = actor.id;
        al.resolved_at = nowIso();
        publishSse("alert", formatAlert(al));
      }
    }
    var st = findStationById(inc.station_id) || {};
    addAudit("INCIDENT_RESOLVED", "STATION", st.station_code || "", { playbook: inc.playbook_id, by: actor.username }, actor.id, actor.username);
    var endedAny = false;
    db.notices.forEach(function (n) {
      if (n.incident_id === inc.id && n.active) { n.active = false; n.ended_at = nowIso(); endedAny = true; }
    });
    if (endedAny) publishSse("notices", { incident_id: inc.id });
    var pb = PLAYBOOKS[inc.playbook_id];
    if (pb && pb.notify_riders) {
      publishSse("station_notice", { station_code: st.station_code || "", level: "info", title: "Trạm đã hoạt động trở lại", message: 'Sự cố "' + inc.title + '" đã được xử lý xong.' });
    }
  }

  function runIncidentStep(incId, idx, actor, isAuto) {
    var inc = db.incidents.find(function (x) { return x.id === Number(incId); });
    if (!inc) throw AppError("Không tìm thấy sự cố", 404, "INCIDENT_NOT_FOUND");
    if (inc.status !== "OPEN") throw AppError("Sự cố đã được đóng", 409, "INCIDENT_CLOSED");
    if (idx < 0 || idx >= inc.steps.length) throw AppError("Bước không hợp lệ", 400, "INVALID_STEP");
    var step = inc.steps[idx];
    if (step.done) return formatIncident(inc);
    var st = findStationById(inc.station_id);
    if (step.cond) {
      var res = checkCondition(step.cond, st);
      if (!res[0]) {
        if (isAuto) {
          if (step.waiting !== res[1]) {
            step.waiting = res[1];
            publishSse("incident", formatIncident(inc));
          }
          return formatIncident(inc);
        }
        throw AppError(res[1], 409, "CONDITION_NOT_MET");
      }
    }
    if (step.kind === "system" && step.action) {
      adminControlStation(st.station_code, actor, Object.assign({ action: step.action, slot_number: inc.slot_number || 1 }, step.extra || {}));
    }
    step.done = true;
    step.done_at = nowIso();
    step.done_by = actor.username;
    step.waiting = null;
    if (isAuto && step.kind === "manual") step.note = "Tự động ghi nhận (mô phỏng): đã gửi nhắc việc cho nhân viên trực";
    inc.log.push({ ts: nowIso(), msg: (isAuto ? "[Tự động] " : "") + "Hoàn thành: " + step.label });
    if (inc.log.length > 40) inc.log = inc.log.slice(-40);
    if (inc.steps.every(function (s) { return s.done; })) finishIncident(inc, actor);
    var formatted = formatIncident(inc);
    publishSse("incident", formatted);
    return formatted;
  }

  function resolverTick() {
    if (document.hidden) return;
    reloadFromStorage();
    var actor = { id: null, username: "AUTO-RESOLVER", role: "ADMIN" };
    var changed = false;
    db.incidents.forEach(function (inc) {
      if (inc.status !== "OPEN" || !inc.auto_mode) return;
      var idx = -1;
      for (var i = 0; i < inc.steps.length; i++) {
        if (!inc.steps[i].done) { idx = i; break; }
      }
      if (idx === -1) return;
      try {
        runIncidentStep(inc.id, idx, actor, true);
        changed = true;
      } catch (_) {}
    });
    if (changed) saveDb(db, true);
  }

  function activatePlaybook(stationCode, actor, playbookId, slotNumber, autoOverride) {
    var pb = PLAYBOOKS[String(playbookId)];
    if (!pb) throw AppError("Kịch bản '" + playbookId + "' không tồn tại", 404, "PLAYBOOK_NOT_FOUND");
    var st = findStation(stationCode);
    if (!st) throw AppError("Không tìm thấy trạm " + stationCode, 404, "STATION_NOT_FOUND");
    var slots = db.slots.filter(function (s) { return s.station_id === st.id; });

    if (slotNumber == null) {
      var occ = slots.filter(function (s) { return s.battery_id; });
      occ.sort(function (a, b) { return b.slot_temp_c - a.slot_temp_c; });
      slotNumber = occ.length ? occ[0].slot_number : 1;
    }
    slotNumber = Number(slotNumber);

    var doneLabels = [];
    pb.steps.forEach(function (stepDef) {
      var act = stepDef[0], extra = stepDef[1], label = stepDef[2];
      if (act === "CUT_ALL") {
        slots.forEach(function (s) {
          if (s.charger_on) adminControlStation(stationCode, actor, { action: "SET_CHARGER", slot_number: s.slot_number, charger_on: false });
        });
      } else {
        adminControlStation(stationCode, actor, Object.assign({ action: act, slot_number: slotNumber }, extra));
      }
      doneLabels.push(label);
    });

    var slotObj = slots.find(function (s) { return s.slot_number === slotNumber; }) || null;
    var alertType = "PLAYBOOK_" + String(playbookId).toUpperCase();
    var alert = raiseDedupAlert({
      station_id: st.id,
      slot_id: slotObj ? slotObj.id : null,
      battery_id: slotObj ? slotObj.battery_id : null,
      alert_type: alertType,
      severity: pb.severity,
      message: "[Kịch bản] " + pb.title + " tại " + stationCode + " Ngăn #" + slotNumber + " — đã tự động thực hiện " + doneLabels.length + " bước xử lý.",
    });
    if (!alert) {
      var ex = db.alerts.find(function (a) { return a.station_id === st.id && a.alert_type === alertType && a.status !== "RESOLVED"; });
      alert = ex ? formatAlert(ex) : null;
    }

    var noticeSent = null;
    if (pb.notify_riders && pb.notice) {
      noticeSent = { station_code: stationCode, level: pb.notice[0], title: pb.notice[1], message: pb.notice[2] };
      publishSse("station_notice", noticeSent);
    }

    addAudit("PLAYBOOK_ACTIVATED", "STATION", stationCode, { playbook: playbookId, slot: slotNumber, steps: doneLabels }, actor.id, actor.username);

    var openInc = db.incidents.find(function (i) {
      return i.station_id === st.id && i.playbook_id === playbookId && i.status === "OPEN" && (i.slot_number || -1) === (slotNumber || -1);
    });
    if (!openInc) {
      db.seq.incidents += 1;
      var autoMode = autoOverride == null ? Boolean(db.settings.auto_resolve_default) : Boolean(autoOverride);
      openInc = {
        id: db.seq.incidents,
        station_id: st.id,
        playbook_id: playbookId,
        title: pb.title,
        severity: pb.severity,
        slot_number: slotNumber,
        alert_id: alert ? alert.id : null,
        status: "OPEN",
        auto_mode: autoMode,
        steps: buildResolutionPlan(playbookId),
        log: [{ ts: nowIso(), msg: "Kích hoạt kịch bản bởi " + actor.username + (autoMode ? " · Tự động giải quyết: BẬT" : "") }],
        created_at: nowIso(),
        resolved_at: null,
      };
      db.incidents.unshift(openInc);
      if (noticeSent) {
        db.seq.notices += 1;
        db.notices.unshift({
          id: db.seq.notices, station_code: stationCode, level: noticeSent.level,
          title: noticeSent.title, message: noticeSent.message, source: "INCIDENT",
          incident_id: openInc.id, active: true, created_by: actor.username, created_at: nowIso(), ended_at: null,
        });
        publishSse("notices", { incident_id: openInc.id });
      }
    }
    publishSse("incident", formatIncident(openInc));
    if (openInc.auto_mode) {
      var idx = openInc.steps.findIndex(function (s) { return !s.done; });
      if (idx >= 0) {
        try { runIncidentStep(openInc.id, idx, { id: null, username: "AUTO-RESOLVER", role: "ADMIN" }, true); } catch (_) {}
      }
    }

    return {
      playbook: { id: playbookId, title: pb.title, severity: pb.severity },
      slot_number: slotNumber,
      steps_done: doneLabels,
      alert: alert,
      notice_sent: noticeSent,
      resolution: pb.resolution,
      station: hydrateStation(st),
      incident: formatIncident(openInc),
    };
  }

  /* ---------------- Thông báo chỉ phát khi có kịch bản sự cố / cảnh báo ---------------- */
  function upsertScenarioNotice(stationCode, level, title, message) {
    var exists = db.notices.some(function (n) {
      return n.active && n.station_code === stationCode && n.source === "SCENARIO" && n.title === title;
    });
    if (exists) return;
    db.seq.notices += 1;
    var notice = {
      id: db.seq.notices,
      station_code: stationCode,
      level: level,
      title: title,
      message: message,
      source: "SCENARIO",
      incident_id: null,
      active: true,
      created_by: "SYSTEM",
      created_at: nowIso(),
      ended_at: null,
    };
    db.notices.unshift(notice);
    publishSse("station_notice", { station_code: stationCode, level: level, title: title, message: message });
    publishSse("notices", { id: notice.id, station_code: stationCode });
  }

  function endStationSystemNotices(stationCode, levelFilter) {
    var endedAny = false;
    db.notices.forEach(function (n) {
      if (
        n.active &&
        n.station_code === stationCode &&
        (n.source === "SCENARIO" || n.source === "INCIDENT") &&
        (!levelFilter || n.level === levelFilter)
      ) {
        n.active = false;
        n.ended_at = nowIso();
        endedAny = true;
      }
    });
    if (endedAny) publishSse("notices", { station_code: stationCode });
  }

  /* ---------------- Mô phỏng kịch bản phần cứng (nút trên Safety Console) ---------------- */
  function applyHardwareScenario(stationCode, scenarioName, slotNum) {
    reloadFromStorage();
    var st = findStation(stationCode) || db.stations[0];
    if (!st) return;
    var slots = db.slots.filter(function (s) { return s.station_id === st.id; }).sort(function (a, b) { return a.slot_number - b.slot_number; });
    var targetNo = Math.max(1, Math.min(6, Number(slotNum || 4)));
    var targetSlot = slots.find(function (s) { return s.slot_number === targetNo; }) || slots[0];
    var name = String(scenarioName || "").toLowerCase().trim();

    if (name === "normal") {
      st.fault_mode = "normal";
      st.fault_slot_number = null;
      st.wifi_connected = true;
      st.maintenance_mode = false;
      st.edge_failsafe_active = false;
      st.status = "ONLINE";
      st.cabinet_temp_c = 28.8;
      st.smoke_ppm = 16.0;
      st.fan_on = false;
      st.fire_suppression_on = false;
      st.buzzer_on = false;
      slots.forEach(function (s) {
        s.slot_temp_c = 29.0;
        var bat = s.battery_id ? findBattery(s.battery_id) : null;
        if (bat) {
          bat.bms_status = "OK";
          bat.cell_delta_mv = 14.0;
          bat.temp_c = 29.0;
          if (bat.soh < 80.0) bat.soh = 95.0;
          bat.updated_at = nowIso();
          s.status = bat.soc >= 90.0 ? "READY" : "CHARGING";
          s.charger_on = bat.soc < 98.0;
        } else {
          s.status = "EMPTY";
          s.charger_on = false;
        }
        s.updated_at = nowIso();
      });
      db.alerts.forEach(function (a) {
        if (a.station_id === st.id && a.status !== "RESOLVED") {
          a.status = "RESOLVED";
          a.resolved_by = null;
          a.resolved_at = nowIso();
        }
      });
      endStationSystemNotices(st.station_code);
    } else if (name === "thermal_runaway") {
      st.fault_mode = "thermal_runaway";
      st.fault_slot_number = targetSlot.slot_number;
      targetSlot.slot_temp_c = 66.5;
      st.cabinet_temp_c = 62.4;
      st.smoke_ppm = 440.0;
      var tBat = targetSlot.battery_id ? findBattery(targetSlot.battery_id) : null;
      if (tBat) { tBat.temp_c = 66.5; tBat.bms_status = "OVERTEMP"; tBat.updated_at = nowIso(); }
      upsertScenarioNotice(st.station_code, "danger", "KHẨN CẤP — Quá nhiệt / Khói tại trạm", "Phát hiện nhiệt độ/khói vượt ngưỡng nguy hiểm. Tủ đã kích hoạt Edge Fail-safe ngắt sạc & dập cháy.");
    } else if (name === "bms_fault") {
      st.fault_mode = "bms_fault";
      if (!targetSlot.battery_id) {
        var occ = slots.find(function (s) { return s.battery_id; });
        if (occ) targetSlot = occ;
      }
      st.fault_slot_number = targetSlot.slot_number;
      var fBat = targetSlot.battery_id ? findBattery(targetSlot.battery_id) : null;
      if (fBat) {
        fBat.cell_delta_mv = 185.0;
        fBat.soh = 68.0;
        fBat.bms_status = "CELL_IMBALANCE";
        fBat.updated_at = nowIso();
      }
      targetSlot.charger_on = false;
    } else if (name === "wifi_loss") {
      st.wifi_connected = false;
      st.status = "OFFLINE";
      raiseDedupAlert({
        station_id: st.id, alert_type: "STATION_OFFLINE", severity: "WARNING",
        message: "Mất kết nối WiFi/4G tới trạm " + st.station_code + " (Edge Fail-safe vẫn hoạt động độc lập tại tủ).",
        threshold_value: HEARTBEAT_TIMEOUT,
      });
      upsertScenarioNotice(st.station_code, "warn", "Trạm tạm mất kết nối mạng", "Trạm đang mất WiFi/4G, tạm ngưng đổi pin từ xa (Edge Fail-safe vẫn bảo vệ tại tủ).");
    } else if (name === "restore_wifi") {
      st.wifi_connected = true;
      st.last_seen_at = nowIso();
      st.status = st.fire_suppression_on ? "EMERGENCY" : st.maintenance_mode ? "MAINTENANCE" : "ONLINE";
      endStationSystemNotices(st.station_code, "warn");
    }

    stepStationPhysics(st);
    saveDb(db, true);
    publishSse("telemetry", hydrateStation(st));
  }

  /* ---------------- Bộ định tuyến API REST ---------------- */
  function routeApi(method, rawUrl, headers, rawBody) {
    reloadFromStorage();
    var u = new URL(rawUrl, location.origin);
    var path = u.pathname.replace(/\/+$/, "") || "/";
    var qs = u.searchParams;
    var body = {};
    if (rawBody && typeof rawBody === "string") {
      try { body = JSON.parse(rawBody); if (!body || typeof body !== "object") body = {}; }
      catch (_) { throw AppError("Dữ liệu JSON không hợp lệ", 400, "INVALID_JSON"); }
    }

    if (method === "GET") {
      if (path === "/api/health") {
        return { status: 200, data: { status: "OK", service: "SmartSwapEV Demo Engine", time: nowIso(), stations_count: db.stations.length, sse_subscribers: sseClients.length } };
      }
      if (path === "/api/auth/me") {
        var me = requireAuth(headers);
        var activeBat = db.batteries.find(function (b) { return b.holder_type === "USER" && b.holder_user_id === me.id; }) || null;
        return { status: 200, data: { user: publicUser(me), active_battery: clone(activeBat), active_swap: activeSwapForUser(me.id) } };
      }
      if (path === "/api/stations") {
        return { status: 200, data: { stations: db.stations.map(hydrateStation) } };
      }
      if (path.indexOf("/api/stations/") === 0) {
        var stCode = decodeURIComponent(path.slice("/api/stations/".length));
        var stObj = findStation(stCode);
        if (!stObj) throw AppError("Không tìm thấy trạm " + stCode, 404, "STATION_NOT_FOUND");
        return { status: 200, data: { station: hydrateStation(stObj) } };
      }
      if (path === "/api/auth/biometric") {
        var bu = requireAuth(headers);
        var devs = db.biometrics.filter(function (d) { return d.user_id === bu.id; }).map(function (d) {
          var c = clone(d); delete c.secret; return c;
        }).reverse();
        return { status: 200, data: { devices: devs } };
      }
      if (path === "/api/stats/me") {
        var su = requireAuth(headers);
        return { status: 200, data: userStats(su.id) };
      }
      if (path === "/api/batteries") {
        var list = db.batteries.map(function (b) {
          var copy = clone(b);
          var holder = b.holder_user_id ? db.users.find(function (x) { return x.id === b.holder_user_id; }) : null;
          var sl = db.slots.find(function (s) { return s.battery_id === b.id; });
          var stn = sl ? findStationById(sl.station_id) : null;
          copy.holder_username = holder ? holder.username : null;
          copy.holder_full_name = holder ? holder.full_name : null;
          copy.slot_number = sl ? sl.slot_number : null;
          copy.station_code = stn ? stn.station_code : null;
          return copy;
        }).sort(function (a, b) { return a.battery_uid.localeCompare(b.battery_uid); });
        return { status: 200, data: { batteries: list } };
      }
      if (path === "/api/telemetry/history") {
        var hCode = qs.get("station_code") || "STN-HUST-01";
        var lim = Number(qs.get("limit") || 40);
        var hSt = findStation(hCode);
        if (!hSt) throw AppError("Không tìm thấy trạm " + hCode, 404, "STATION_NOT_FOUND");
        var hRows = db.telemetry_history.filter(function (h) { return h.station_id === hSt.id; }).slice(-lim);
        return { status: 200, data: { station_code: hCode, history: clone(hRows) } };
      }
      if (path === "/api/swaps") {
        var wu = requireAuth(headers);
        var rows = db.swaps.filter(function (s) { return wu.role === "ADMIN" || s.user_id === wu.id; }).slice(0, 50).map(formatSwap);
        return { status: 200, data: { swaps: rows } };
      }
      if (path === "/api/wallet") {
        var wau = requireAuth(headers);
        var allTx = wau.role === "ADMIN" && qs.get("all") === "1";
        var txs = db.transactions.filter(function (t) { return allTx || t.user_id === wau.id; }).slice(0, 50).map(function (t) {
          var tu = db.users.find(function (x) { return x.id === t.user_id; }) || {};
          var sw = t.swap_session_id ? db.swaps.find(function (x) { return x.id === t.swap_session_id; }) : null;
          return Object.assign(clone(t), { username: tu.username || "", session_code: sw ? sw.session_code : null });
        });
        return { status: 200, data: { wallet_balance_vnd: wau.wallet_balance_vnd, transactions: txs } };
      }
      if (path === "/api/alerts") {
        var sf = qs.get("status");
        var aList = db.alerts.filter(function (a) { return !sf || a.status === sf; }).slice(0, 80).map(formatAlert);
        return { status: 200, data: { alerts: aList } };
      }
      if (path === "/api/rules") {
        var rList = db.rules.map(function (r) {
          var st = findStationById(r.station_id) || {};
          return Object.assign(clone(r), { station_code: st.station_code || "", station_name: st.name || "" });
        });
        return { status: 200, data: { rules: rList } };
      }
      if (path === "/api/notices") {
        var nu = requireAuth(headers);
        var showAll = nu.role === "ADMIN" && qs.get("all") === "1";
        var nList = db.notices.filter(function (n) { return showAll || n.active; }).slice(0, 30);
        return { status: 200, data: { notices: clone(nList) } };
      }
      if (path === "/api/feedback/me") {
        var mfbu = requireAuth(headers);
        var mine = db.feedback.find(function (f) { return f.user_id === mfbu.id; }) || null;
        return { status: 200, data: { feedback: mine ? clone(mine) : null } };
      }
      if (path === "/api/feedback") {
        requireAuth(headers, ["ADMIN"]);
        var items = db.feedback.slice(0, 200).map(function (f) {
          var fu = db.users.find(function (x) { return x.id === f.user_id; }) || {};
          return Object.assign(clone(f), { full_name: fu.full_name || "", username: fu.username || "", phone: fu.phone || "", email: fu.email || "" });
        });
        var avg = items.length ? Math.round((items.reduce(function (a, x) { return a + x.rating; }, 0) / items.length) * 100) / 100 : 0;
        return { status: 200, data: { feedback: items, summary: { count: items.length, avg: avg } } };
      }
      if (path === "/api/incidents") {
        requireAuth(headers, ["ADMIN"]);
        var incSorted = db.incidents.slice().sort(function (a, b) {
          if ((a.status === "OPEN") !== (b.status === "OPEN")) return a.status === "OPEN" ? -1 : 1;
          return b.id - a.id;
        }).slice(0, 20).map(formatIncident);
        return { status: 200, data: { incidents: incSorted, auto_default: Boolean(db.settings.auto_resolve_default) } };
      }
      if (path === "/api/audit-logs") {
        requireAuth(headers, ["ADMIN"]);
        return { status: 200, data: { audit_logs: clone(db.audit_logs.slice(0, 80)) } };
      }
      if (path === "/api/promos") {
        return { status: 200, data: { promos: clone(db.promos || []) } };
      }
      if (path === "/api/loyalty/me") {
        var lu = requireAuth(headers);
        return { status: 200, data: { loyalty: clone(Object.assign(defaultLoyalty(), (db.loyalty && db.loyalty[String(lu.id)]) || {})) } };
      }
      if (path === "/api/admin/overview") {
        requireAuth(headers, ["ADMIN"]);
        var done = db.swaps.filter(function (s) { return s.state === "COMPLETED"; });
        var rev = done.reduce(function (a, s) { return a + Number(s.fee_vnd || 0); }, 0);
        var kwh = Math.round((done.reduce(function (a, s) { return a + Number(s.energy_delta_wh || 0); }, 0) / 1000.0) * 100) / 100;
        var riders = db.users.filter(function (x) { return x.role === "RIDER"; }).map(function (r) {
          var bat = db.batteries.find(function (b) { return b.holder_type === "USER" && b.holder_user_id === r.id; });
          var rDone = done.filter(function (s) { return s.user_id === r.id; });
          return {
            id: r.id, username: r.username, full_name: r.full_name, phone: r.phone, email: r.email,
            vehicle_plate: r.vehicle_plate, rfid_uid: r.rfid_uid, wallet_balance_vnd: r.wallet_balance_vnd, created_at: r.created_at,
            active_battery_uid: bat ? bat.battery_uid : null,
            active_battery_soc: bat ? bat.soc : null,
            active_battery_bms: bat ? bat.bms_status : null,
            completed_swaps: rDone.length,
            total_spent_vnd: rDone.reduce(function (a, s) { return a + Number(s.fee_vnd || 0); }, 0),
          };
        });
        return {
          status: 200,
          data: {
            total_revenue_vnd: rev,
            completed_swaps: done.length,
            total_kwh: kwh,
            riders: riders,
            recent_swaps: db.swaps.slice(0, 20).map(formatSwap),
          },
        };
      }
      throw AppError("Endpoint GET " + path + " không tồn tại", 404, "NOT_FOUND");
    }

    if (method === "POST") {
      if (path === "/api/auth/login") {
        var ident = String(body.identifier || body.username || "");
        var pw = String(body.password || "");
        var lu = findByIdentifier(ident);
        if (!lu || lu._pw !== pw) throw AppError("Sai số điện thoại/Gmail hoặc mật khẩu", 401, "INVALID_CREDENTIALS");
        return { status: 200, data: issueSession(lu, "PASSWORD") };
      }
      if (path === "/api/auth/guest") {
        var phone = "";
        for (var tries = 0; tries < 30; tries++) {
          phone = "09" + String(Math.floor(Math.random() * 100000000)).padStart(8, "0");
          if (!db.users.some(function (x) { return x.phone === phone; })) break;
        }
        var num = 1000 + Math.floor(Math.random() * 9000);
        var gu = createRiderRecord("Khách dùng thử #" + num, phone, "guest" + num + randHex(2) + "@demo.local", randHex(8), "29TEST-" + num);
        saveDb(db, true);
        var sess = issueSession(gu, "PASSWORD");
        sess.welcome_bonus_vnd = WELCOME_BONUS;
        sess.guest = true;
        return { status: 201, data: sess };
      }
      if (path === "/api/auth/register") {
        var rName = String(body.full_name || "").trim();
        var rPhone = normalizePhone(body.phone || "");
        var rEmail = String(body.email || "").trim().toLowerCase();
        var rPw = String(body.password || "");
        var rPlate = String(body.vehicle_plate || "").trim().toUpperCase();
        if (rName.length < 2) throw AppError("Vui lòng nhập họ tên", 400, "INVALID_NAME");
        if (!PHONE_RE.test(rPhone)) throw AppError("Số điện thoại không hợp lệ (10 số, bắt đầu bằng 0)", 400, "INVALID_PHONE");
        if (!EMAIL_RE.test(rEmail)) throw AppError("Địa chỉ Gmail/email không hợp lệ", 400, "INVALID_EMAIL");
        if (rPw.length < 6) throw AppError("Mật khẩu phải có ít nhất 6 ký tự", 400, "WEAK_PASSWORD");
        if (db.users.some(function (x) { return x.phone === rPhone; })) throw AppError("Số điện thoại đã được đăng ký", 409, "PHONE_TAKEN");
        if (db.users.some(function (x) { return (x.email || "").toLowerCase() === rEmail; })) throw AppError("Gmail/email đã được đăng ký", 409, "EMAIL_TAKEN");
        var regU = createRiderRecord(rName, rPhone, rEmail, rPw, rPlate);
        saveDb(db, true);
        var regSess = issueSession(regU, "PASSWORD");
        regSess.welcome_bonus_vnd = WELCOME_BONUS;
        return { status: 201, data: regSess };
      }
      if (path === "/api/auth/otp/request") {
        var op = normalizePhone(body.phone || "");
        if (!PHONE_RE.test(op)) throw AppError("Số điện thoại không hợp lệ", 400, "INVALID_PHONE");
        var ou = db.users.find(function (x) { return x.phone === op; });
        if (!ou) throw AppError("Số điện thoại chưa đăng ký tài khoản", 404, "PHONE_NOT_FOUND");
        var curT = Date.now() / 1000;
        var prevO = otpStore[op];
        if (prevO && curT - prevO.sentAt < OTP_COOLDOWN) {
          throw AppError("Vui lòng đợi " + (Math.floor(OTP_COOLDOWN - (curT - prevO.sentAt)) + 1) + " giây để gửi lại mã", 429, "OTP_COOLDOWN");
        }
        var code = String(Math.floor(Math.random() * 1000000)).padStart(6, "0");
        otpStore[op] = { code: code, exp: curT + OTP_TTL, attempts: 0, sentAt: curT };
        return { status: 200, data: { sent: true, masked_phone: op.slice(0, 3) + "****" + op.slice(-3), expires_in_seconds: OTP_TTL, resend_after_seconds: OTP_COOLDOWN, demo_otp: code } };
      }
      if (path === "/api/auth/otp/verify") {
        var vp = normalizePhone(body.phone || "");
        var entry = otpStore[vp];
        if (!entry || entry.exp < Date.now() / 1000) {
          delete otpStore[vp];
          throw AppError("Mã OTP đã hết hạn, vui lòng gửi lại", 400, "OTP_EXPIRED");
        }
        entry.attempts += 1;
        if (entry.attempts > 5) {
          delete otpStore[vp];
          throw AppError("Nhập sai quá nhiều lần, vui lòng gửi lại mã", 429, "OTP_LOCKED");
        }
        if (entry.code !== String(body.otp || "").trim()) throw AppError("Mã OTP không đúng", 400, "OTP_INVALID");
        delete otpStore[vp];
        var vu = db.users.find(function (x) { return x.phone === vp; });
        return { status: 200, data: issueSession(vu, "SMS_OTP") };
      }
      if (path === "/api/auth/biometric/enroll") {
        var beu = requireAuth(headers);
        var cid = String(body.credential_id || "").trim();
        var mtd = String(body.method || "WEBAUTHN").toUpperCase();
        if (cid.length < 8) throw AppError("Mã thiết bị sinh trắc học không hợp lệ", 400, "INVALID_CREDENTIAL");
        if (mtd !== "WEBAUTHN" && mtd !== "SIMULATED") throw AppError("Phương thức sinh trắc học không hợp lệ", 400, "INVALID_METHOD");
        db.biometrics = db.biometrics.filter(function (b) { return b.credential_id !== cid; });
        db.seq.bio += 1;
        var secret = randHex(16);
        var rec = { id: db.seq.bio, user_id: beu.id, credential_id: cid, device_name: String(body.device_name || "Thiết bị").slice(0, 80), method: mtd, secret: secret, created_at: nowIso(), last_used_at: null };
        db.biometrics.push(rec);
        addAudit("BIOMETRIC_ENABLED", "USER", beu.username, { device: rec.device_name, method: mtd }, beu.id, beu.username);
        saveDb(db, true);
        var pubRec = clone(rec); delete pubRec.secret;
        return { status: 201, data: { device_secret: secret, credential: pubRec } };
      }
      if (path === "/api/auth/biometric/login") {
        var bRec = db.biometrics.find(function (b) { return b.credential_id === String(body.credential_id || "").trim(); });
        if (!bRec || bRec.secret !== String(body.device_secret || "")) {
          throw AppError("Thiết bị chưa được bật đăng nhập vân tay hoặc đã bị thu hồi. Vui lòng đăng nhập bằng mật khẩu.", 401, "BIOMETRIC_REVOKED");
        }
        var bioU = db.users.find(function (x) { return x.id === bRec.user_id; });
        if (!bioU) throw AppError("Tài khoản không tồn tại", 401, "UNAUTHORIZED");
        bRec.last_used_at = nowIso();
        saveDb(db, true);
        return { status: 200, data: issueSession(bioU, "BIOMETRIC") };
      }
      if (path === "/api/auth/biometric/disable") {
        var bdu = requireAuth(headers);
        var beforeLen = db.biometrics.length;
        db.biometrics = db.biometrics.filter(function (b) {
          if (b.user_id !== bdu.id) return true;
          return body.credential_id ? b.credential_id !== body.credential_id : false;
        });
        var removed = beforeLen - db.biometrics.length;
        addAudit("BIOMETRIC_DISABLED", "USER", bdu.username, { removed: removed }, bdu.id, bdu.username);
        saveDb(db, true);
        return { status: 200, data: { removed: removed } };
      }
      if (path === "/api/auth/change-password") {
        var cpu = requireAuth(headers);
        if (cpu._pw !== String(body.old_password || "")) throw AppError("Mật khẩu hiện tại không đúng", 400, "INVALID_PASSWORD");
        if (String(body.new_password || "").length < 6) throw AppError("Mật khẩu mới phải có ít nhất 6 ký tự", 400, "WEAK_PASSWORD");
        cpu._pw = String(body.new_password);
        saveDb(db, true);
        return { status: 200, data: { ok: true } };
      }
      if (path === "/api/auth/qr-token") {
        var qru = requireAuth(headers);
        var qCode = String(body.station_code || "STN-HUST-01");
        if (!findStation(qCode)) throw AppError("Không tìm thấy trạm " + qCode, 404, "STATION_NOT_FOUND");
        var nowS = nowEpoch(), expS = nowS + QR_TTL;
        var qTok = "SWAPQR-" + signPayload({ typ: "SWAP_QR", sub: qru.id, stn: qCode, nonce: randHex(4), iat: nowS, exp: expS });
        return { status: 200, data: { qr_token: qTok, station_code: qCode, expires_in_seconds: QR_TTL, expires_at_epoch: expS } };
      }
      if (path === "/api/swaps/initiate") {
        var swu = requireAuth(headers);
        var stC = String(body.station_code || "");
        var mtdSw = String(body.auth_method || "QR").toUpperCase().trim();
        if (mtdSw === "QR") {
          var qStr = String(body.qr_token || "");
          if (qStr.indexOf("SWAPQR-") !== 0) throw AppError("Mã QR không đúng định dạng SWAPQR", 400, "INVALID_QR_TOKEN");
          var qp = verifyPayload(qStr.slice(7));
          if (qp.typ !== "SWAP_QR") throw AppError("Mã QR không phải loại dùng để đổi pin", 400, "INVALID_QR_TOKEN");
          if (Number(qp.sub) !== swu.id) throw AppError("Mã QR không thuộc về tài khoản hiện tại", 403, "QR_USER_MISMATCH");
          if (qp.stn !== stC) throw AppError("Mã QR cấp cho trạm " + qp.stn + ", không khớp trạm " + stC, 400, "QR_STATION_MISMATCH");
        }
        var exSw = activeSwapForUser(swu.id);
        if (exSw) throw AppError("Bạn đang có phiên đổi pin chưa hoàn tất (" + exSw.session_code + ")", 409, "ACTIVE_SWAP_EXISTS");
        var swSt = findStation(stC);
        if (!swSt) throw AppError("Không tìm thấy trạm " + stC, 404, "STATION_NOT_FOUND");
        if (swSt.status === "EMERGENCY") throw AppError("Trạm " + stC + " đang ở chế độ KHẨN CẤP chống cháy nổ", 409, "STATION_EMERGENCY");
        if (swSt.status === "MAINTENANCE") throw AppError("Trạm " + stC + " đang tạm dừng để bảo trì kỹ thuật", 409, "STATION_MAINTENANCE");
        if (swSt.status === "OFFLINE") throw AppError("Trạm " + stC + " đang mất kết nối (OFFLINE)", 409, "STATION_OFFLINE");
        var rule = findRule(swSt.id);
        if (swu.wallet_balance_vnd < rule.swap_base_fee_vnd) throw AppError("Số dư ví thấp hơn phí mở tủ tối thiểu (" + rule.swap_base_fee_vnd.toLocaleString("vi-VN") + "đ). Vui lòng nạp thêm tiền!", 400, "INSUFFICIENT_BALANCE");
        var uBat = db.batteries.find(function (b) { return b.holder_type === "USER" && b.holder_user_id === swu.id; });
        if (!uBat) throw AppError("Tài khoản hiện không gắn viên pin nào trên xe để trả lại tủ", 400, "NO_USER_BATTERY");
        var stSlots = db.slots.filter(function (s) { return s.station_id === swSt.id; }).sort(function (a, b) { return a.slot_number - b.slot_number; });
        var emptySl = stSlots.find(function (s) { return s.status === "EMPTY" && !s.battery_id && !s.reserved_for_session_id; });
        if (!emptySl) throw AppError("Trạm " + stC + " không còn ngăn trống để nhận pin cũ", 409, "NO_EMPTY_SLOT");
        var readyCands = stSlots.filter(function (s) {
          if (s.status !== "READY" || s.reserved_for_session_id || !s.battery_id) return false;
          var b = findBattery(s.battery_id);
          return b && b.soc >= rule.min_soc_ready && b.soh >= rule.min_soh_healthy && b.bms_status === "OK";
        }).sort(function (a, b) {
          var ba = findBattery(a.battery_id), bb = findBattery(b.battery_id);
          return bb.soc - ba.soc || bb.soh - ba.soh || a.slot_number - b.slot_number;
        });
        if (!readyCands.length) throw AppError("Trạm " + stC + " hiện không có pin đầy đạt chuẩn BMS sẵn sàng", 409, "NO_READY_BATTERY");
        var dispSl = readyCands[0];
        var dispBat = findBattery(dispSl.battery_id);
        db.seq.swaps += 1;
        var sCode = "SWP-" + randHex(3).toUpperCase();
        var tsNow = nowIso();
        var swapObj = {
          id: db.seq.swaps, session_code: sCode, user_id: swu.id, station_id: swSt.id, auth_method: mtdSw,
          qr_token: mtdSw === "QR" ? body.qr_token : null, state: "AWAITING_RETURN",
          return_slot_id: emptySl.id, dispense_slot_id: dispSl.id, returned_battery_id: uBat.id, dispensed_battery_id: dispBat.id,
          return_soc: uBat.soc, dispense_soc: dispBat.soc, energy_delta_wh: 0.0, fee_vnd: 0,
          created_at: tsNow, updated_at: tsNow, completed_at: null,
        };
        db.swaps.unshift(swapObj);
        emptySl.status = "RESERVED"; emptySl.reserved_for_session_id = swapObj.id; emptySl.lock_engaged = false; emptySl.charger_on = false; emptySl.updated_at = tsNow;
        dispSl.status = "RESERVED"; dispSl.reserved_for_session_id = swapObj.id; dispSl.charger_on = false; dispSl.updated_at = tsNow;
        addAudit("SWAP_INITIATED", "SWAP_SESSION", sCode, { station_code: stC, auth_method: mtdSw, return_slot: emptySl.slot_number, dispense_slot: dispSl.slot_number }, swu.id, swu.username);
        saveDb(db, true);
        var fSwap = formatSwap(swapObj);
        publishSse("swap_update", fSwap);
        return { status: 201, data: { swap: fSwap } };
      }
      if (path.indexOf("/api/swaps/") === 0 && path.slice(-7) === "/return") {
        var rUser = requireAuth(headers);
        var sid = decodeURIComponent(path.slice("/api/swaps/".length, -7));
        var swR = db.swaps.find(function (s) { return s.session_code === sid || String(s.id) === sid; });
        if (!swR) throw AppError("Không tìm thấy phiên đổi pin", 404, "SWAP_NOT_FOUND");
        if (rUser.role !== "ADMIN" && swR.user_id !== rUser.id) throw AppError("Không có quyền thao tác phiên này", 403, "FORBIDDEN");
        if (swR.state !== "INITIATED" && swR.state !== "AWAITING_RETURN") throw AppError("Phiên không ở trạng thái chờ trả pin", 409, "INVALID_SWAP_STATE");
        var ruleR = findRule(swR.station_id);
        var rBat = findBattery(swR.returned_battery_id);
        var retSl = db.slots.find(function (s) { return s.id === swR.return_slot_id; });
        var dispSlR = db.slots.find(function (s) { return s.id === swR.dispense_slot_id; });
        var bms = body.measured_bms || {};
        var bSoc = Number(bms.soc != null ? bms.soc : rBat.soc);
        var bSoh = Number(bms.soh != null ? bms.soh : rBat.soh);
        var bTemp = Number(bms.temp_c != null ? bms.temp_c : rBat.temp_c);
        var bDelta = Number(bms.cell_delta_mv != null ? bms.cell_delta_mv : rBat.cell_delta_mv);
        var bVolt = Number(bms.voltage_v != null ? bms.voltage_v : rBat.voltage_v);
        var newBms = "OK", newSlSt = bSoc >= 95 ? "READY" : "CHARGING", chgOn = bSoc < 98;
        if (bTemp >= ruleR.max_temp_crit) { newBms = "OVERTEMP"; newSlSt = "QUARANTINE"; chgOn = false; }
        else if (bDelta > ruleR.max_cell_delta_mv) { newBms = "CELL_IMBALANCE"; newSlSt = "FAULT"; chgOn = false; }
        else if (bSoh < ruleR.min_soh_healthy) { newBms = "DEGRADED"; newSlSt = "FAULT"; chgOn = false; }
        var tsR = nowIso();
        rBat.soc = bSoc; rBat.soh = bSoh; rBat.temp_c = bTemp; rBat.cell_delta_mv = bDelta; rBat.voltage_v = bVolt;
        rBat.current_a = chgOn ? 14.0 : 0.0; rBat.bms_status = newBms; rBat.holder_type = "SLOT"; rBat.holder_user_id = null;
        rBat.cycle_count += 1; rBat.updated_at = tsR;
        retSl.status = newSlSt; retSl.battery_id = rBat.id; retSl.lock_engaged = true; retSl.door_closed = true;
        retSl.charger_on = chgOn; retSl.slot_temp_c = bTemp; retSl.reserved_for_session_id = null; retSl.updated_at = tsR;
        dispSlR.lock_engaged = false; dispSlR.charger_on = false; dispSlR.updated_at = tsR;
        swR.state = "DISPENSING"; swR.return_soc = bSoc; swR.updated_at = tsR;
        if (newBms !== "OK") {
          var stR = findStationById(swR.station_id);
          raiseDedupAlert({
            station_id: swR.station_id, slot_id: retSl.id, battery_id: rBat.id,
            alert_type: "RETURN_BMS_" + newBms, severity: newBms === "OVERTEMP" ? "CRITICAL" : "WARNING",
            message: "Pin trả lại " + rBat.battery_uid + " tại " + stR.station_code + " Ngăn #" + retSl.slot_number + " có lỗi BMS (" + newBms + "). Đã ngắt sạc cách ly.",
          });
        }
        saveDb(db, true);
        var fSwR = formatSwap(swR);
        publishSse("swap_update", fSwR);
        return { status: 200, data: { swap: fSwR } };
      }
      if (path.indexOf("/api/swaps/") === 0 && path.slice(-9) === "/dispense") {
        var dUser = requireAuth(headers);
        var dSid = decodeURIComponent(path.slice("/api/swaps/".length, -9));
        var swD = db.swaps.find(function (s) { return s.session_code === dSid || String(s.id) === dSid; });
        if (!swD) throw AppError("Không tìm thấy phiên đổi pin", 404, "SWAP_NOT_FOUND");
        if (dUser.role !== "ADMIN" && swD.user_id !== dUser.id) throw AppError("Không có quyền thao tác phiên này", 403, "FORBIDDEN");
        if (swD.state !== "DISPENSING") throw AppError("Phiên chưa sẵn sàng lấy pin", 409, "INVALID_SWAP_STATE");
        var owner = db.users.find(function (x) { return x.id === swD.user_id; });
        var ruleD = findRule(swD.station_id);
        var dispSlD = db.slots.find(function (s) { return s.id === swD.dispense_slot_id; });
        var dispBatD = findBattery(swD.dispensed_battery_id);
        var retSoc = Number(swD.return_soc || 0), dispSoc = Number(dispBatD.soc);
        var wh = Math.max(0.0, ((dispSoc - retSoc) / 100.0) * Number(dispBatD.capacity_wh));
        var rawFee = ruleD.swap_base_fee_vnd + (wh / 1000.0) * ruleD.price_per_kwh_vnd;
        var baseFee = Math.round(rawFee / 100.0) * 100;
        var appliedDiscount = Math.max(0, Math.min(parseInt(body.discount_vnd, 10) || 0, baseFee));
        var fee = Math.max(0, baseFee - appliedDiscount);
        var vCode = String(body.voucher_code || "").trim().slice(0, 32) || null;
        if (owner.wallet_balance_vnd < fee) {
          throw AppError("Số dư ví (" + owner.wallet_balance_vnd.toLocaleString("vi-VN") + "đ) không đủ thanh toán hóa đơn " + fee.toLocaleString("vi-VN") + "đ. Hãy nạp thêm tiền rồi xác nhận lại!", 400, "INSUFFICIENT_BALANCE");
        }
        var tsD = nowIso();
        owner.wallet_balance_vnd -= fee;
        dispBatD.holder_type = "USER"; dispBatD.holder_user_id = owner.id; dispBatD.current_a = 0.0; dispBatD.updated_at = tsD;
        dispSlD.status = "EMPTY"; dispSlD.battery_id = null; dispSlD.lock_engaged = true; dispSlD.door_closed = true;
        dispSlD.charger_on = false; dispSlD.reserved_for_session_id = null; dispSlD.updated_at = tsD;
        swD.state = "COMPLETED"; swD.dispense_soc = dispSoc; swD.energy_delta_wh = Math.round(wh * 100) / 100;
        swD.fee_vnd = fee; swD.completed_at = tsD; swD.updated_at = tsD;
        var stD = findStationById(swD.station_id);
        db.seq.txs += 1;
        var txD = {
          id: db.seq.txs, tx_code: "TX-" + randHex(4).toUpperCase(), user_id: owner.id, swap_session_id: swD.id,
          tx_type: "SWAP_PAYMENT", amount_vnd: -fee, balance_after_vnd: owner.wallet_balance_vnd,
          payment_method: "AUTO_WALLET_" + swD.auth_method,
          description: "Đổi pin " + stD.station_code + " (" + retSoc.toFixed(0) + "% → " + dispSoc.toFixed(0) + "%, +" + (wh / 1000).toFixed(2) + " kWh)" + (appliedDiscount > 0 ? " · Giảm " + (vCode || "ưu đãi") + " -" + appliedDiscount.toLocaleString("vi-VN") + "đ" : ""),
          created_at: tsD,
        };
        db.transactions.unshift(txD);
        addAudit("SWAP_COMPLETED_AND_PAID", "SWAP_SESSION", swD.session_code, { fee_vnd: fee, discount_vnd: appliedDiscount, voucher_code: vCode, energy_delta_wh: swD.energy_delta_wh, tx_code: txD.tx_code }, owner.id, owner.username);
        saveDb(db, true);
        var fSwD = formatSwap(swD);
        publishSse("swap_update", fSwD);
        publishSse("payment", clone(txD));
        return { status: 200, data: { swap: fSwD, transaction: clone(txD) } };
      }
      if (path.indexOf("/api/swaps/") === 0 && path.slice(-7) === "/cancel") {
        var cUser = requireAuth(headers);
        var cSid = decodeURIComponent(path.slice("/api/swaps/".length, -7));
        var swC = db.swaps.find(function (s) { return s.session_code === cSid || String(s.id) === cSid; });
        if (!swC) throw AppError("Không tìm thấy phiên đổi pin", 404, "SWAP_NOT_FOUND");
        if (cUser.role !== "ADMIN" && swC.user_id !== cUser.id) throw AppError("Bạn không có quyền hủy phiên đổi pin này", 403, "FORBIDDEN");
        if (swC.state !== "INITIATED" && swC.state !== "AWAITING_RETURN") throw AppError("Chỉ có thể hủy phiên khi chưa đưa pin cũ vào tủ", 409, "CANNOT_CANCEL_SWAP");
        var rSlC = db.slots.find(function (s) { return s.id === swC.return_slot_id; });
        var dSlC = db.slots.find(function (s) { return s.id === swC.dispense_slot_id; });
        if (rSlC) { rSlC.status = "EMPTY"; rSlC.lock_engaged = true; rSlC.door_closed = true; rSlC.reserved_for_session_id = null; }
        if (dSlC) {
          var dbC = dSlC.battery_id ? findBattery(dSlC.battery_id) : null;
          dSlC.status = dbC && dbC.soc >= 80 ? "READY" : "CHARGING";
          dSlC.lock_engaged = true; dSlC.door_closed = true; dSlC.reserved_for_session_id = null;
        }
        swC.state = "CANCELLED"; swC.updated_at = nowIso();
        saveDb(db, true);
        var fSwC = formatSwap(swC);
        publishSse("swap_update", fSwC);
        return { status: 200, data: { swap: fSwC } };
      }
      if (path === "/api/wallet/topup") {
        var tu = requireAuth(headers);
        var amt = parseInt(body.amount_vnd, 10) || 0;
        var pm = String(body.payment_method || "MOMO_QR");
        if (amt <= 0 || amt > 50000000) throw AppError("Số tiền không hợp lệ (1đ - 50,000,000đ)", 400, "INVALID_AMOUNT");
        tu.wallet_balance_vnd += amt;
        db.seq.txs += 1;
        var txTop = { id: db.seq.txs, tx_code: "TX-" + randHex(4).toUpperCase(), user_id: tu.id, swap_session_id: null, tx_type: "TOPUP", amount_vnd: amt, balance_after_vnd: tu.wallet_balance_vnd, payment_method: pm, description: "Nạp tiền vào ví SmartSwapEV qua " + pm, created_at: nowIso() };
        db.transactions.unshift(txTop);
        addAudit("WALLET_TOPUP", "USER", tu.username, { amount_vnd: amt, balance_after_vnd: tu.wallet_balance_vnd }, tu.id, tu.username);
        saveDb(db, true);
        publishSse("payment", clone(txTop));
        return { status: 200, data: { wallet_balance_vnd: tu.wallet_balance_vnd, transaction: clone(txTop) } };
      }
      if (path === "/api/feedback") {
        var fbu = requireAuth(headers);
        if (db.feedback.some(function (f) { return f.user_id === fbu.id; })) {
          throw AppError("Mỗi tài khoản chỉ được gửi đánh giá 1 lần duy nhất", 409, "FEEDBACK_ALREADY_SUBMITTED");
        }
        var rating = parseInt(body.rating, 10) || 0;
        if (rating < 1 || rating > 5) throw AppError("Vui lòng chọn số sao từ 1 đến 5", 400, "INVALID_RATING");
        db.seq.feedback += 1;
        var fb = { id: db.seq.feedback, user_id: fbu.id, rating: rating, category: String(body.category || "general").slice(0, 30), comment: String(body.comment || "").trim().slice(0, 1000), created_at: nowIso() };
        db.feedback.unshift(fb);
        addAudit("FEEDBACK_SUBMITTED", "USER", fbu.username, { rating: rating }, fbu.id, fbu.username);
        saveDb(db, true);
        publishSse("feedback", { id: fb.id, rating: rating });
        return { status: 201, data: { feedback: fb } };
      }
      if (path === "/api/notices") {
        var nuAdm = requireAuth(headers, ["ADMIN"]);
        var nTitle = String(body.title || "").trim(), nMsg = String(body.message || "").trim();
        if (!nTitle || !nMsg) throw AppError("Vui lòng nhập tiêu đề và nội dung thông báo", 400, "INVALID_NOTICE");
        var nLvl = ["info", "warn", "danger"].indexOf(body.level) >= 0 ? body.level : "info";
        var nSt = body.station_code || null;
        db.seq.notices += 1;
        var notice = { id: db.seq.notices, station_code: nSt, level: nLvl, title: nTitle, message: nMsg, source: "ADMIN", incident_id: null, active: true, created_by: nuAdm.username, created_at: nowIso(), ended_at: null };
        db.notices.unshift(notice);
        addAudit("BROADCAST_NOTICE", "NOTICE", String(notice.id), { title: nTitle, level: nLvl }, nuAdm.id, nuAdm.username);
        saveDb(db, true);
        publishSse("station_notice", { station_code: nSt || "Tất cả trạm", level: nLvl, title: nTitle, message: nMsg });
        publishSse("notices", { id: notice.id });
        return { status: 201, data: { notice: clone(notice) } };
      }
      if (path === "/api/promos") {
        var pAdm = requireAuth(headers, ["ADMIN"]);
        var pCode = String(body.code || "").trim().toUpperCase().replace(/[^A-Z0-9_-]/g, "");
        var pTitle = String(body.title || "").trim();
        var pType = String(body.type || "fixed").trim().toLowerCase();
        var pVal = parseInt(body.value, 10) || 0;
        var pMax = parseInt(body.max || pVal, 10) || pVal;
        if (pCode.length < 3 || pCode.length > 24 || !pTitle || pVal <= 0 || (pType !== "fixed" && pType !== "pct")) {
          throw AppError("Vui lòng nhập mã (>=3 ký tự), tiêu đề và mức giảm hợp lệ", 400, "INVALID_PROMO");
        }
        pMax = pType === "fixed" ? pVal : Math.max(1, pMax);
        var pDesc = String(body.desc || "").trim() || (pType === "pct" ? ("Giảm " + pVal + "% tối đa " + pMax.toLocaleString("vi-VN") + " đ khi đổi pin") : ("Giảm trực tiếp " + pVal.toLocaleString("vi-VN") + " đ cho mọi lượt đổi pin"));
        var exP = db.promos.find(function (x) { return x.code === pCode; });
        var promoObj = { code: pCode, title: pTitle, desc: pDesc, type: pType, value: pVal, max: pMax, tag: String(body.tag || "Mới").slice(0, 20) || "Mới", builtin: Boolean(exP && exP.builtin), created_at: nowIso() };
        db.promos = [promoObj].concat(db.promos.filter(function (x) { return x.code !== pCode; }));
        addAudit("CREATE_PROMO", "PROMO", pCode, { title: pTitle, type: pType, value: pVal }, pAdm.id, pAdm.username);
        saveDb(db, true);
        publishSse("promos", { code: pCode });
        return { status: 201, data: { promo: clone(promoObj) } };
      }
      if (path.indexOf("/api/notices/") === 0 && path.slice(-4) === "/end") {
        requireAuth(headers, ["ADMIN"]);
        var nid = parseInt(path.slice("/api/notices/".length, -4), 10);
        var nObj = db.notices.find(function (x) { return x.id === nid; });
        if (!nObj) throw AppError("Không tìm thấy thông báo", 404, "NOTICE_NOT_FOUND");
        nObj.active = false; nObj.ended_at = nowIso();
        saveDb(db, true);
        publishSse("notices", { id: nid });
        return { status: 200, data: { notice: clone(nObj) } };
      }
      if (path.indexOf("/api/alerts/") === 0 && (path.slice(-4) === "/ack" || path.slice(-8) === "/resolve")) {
        var alUser = requireAuth(headers, ["ADMIN"]);
        var isAck = path.slice(-4) === "/ack";
        var aid = parseInt(path.slice("/api/alerts/".length, isAck ? -4 : -8), 10);
        var alObj = db.alerts.find(function (a) { return a.id === aid; });
        if (!alObj) throw AppError("Không tìm thấy cảnh báo", 404, "ALERT_NOT_FOUND");
        if (isAck && alObj.status === "OPEN") { alObj.status = "ACKNOWLEDGED"; alObj.acknowledged_by = alUser.id; alObj.acknowledged_at = nowIso(); }
        else if (!isAck) { alObj.status = "RESOLVED"; alObj.resolved_by = alUser.id; alObj.resolved_at = nowIso(); }
        saveDb(db, true);
        var fal = formatAlert(alObj);
        publishSse("alert", fal);
        return { status: 200, data: { alert: fal } };
      }
      if (path.indexOf("/api/stations/") === 0 && path.slice(-8) === "/control") {
        var ctlU = requireAuth(headers, ["ADMIN"]);
        var ctlCode = decodeURIComponent(path.slice("/api/stations/".length, -8));
        var ctlRes = adminControlStation(ctlCode, ctlU, body);
        saveDb(db, true);
        return { status: 200, data: ctlRes };
      }
      if (path.indexOf("/api/stations/") === 0 && path.slice(-9) === "/playbook") {
        var pbU = requireAuth(headers, ["ADMIN"]);
        var pbCode = decodeURIComponent(path.slice("/api/stations/".length, -9));
        var pbRes = activatePlaybook(pbCode, pbU, body.playbook, body.slot_number, body.auto);
        saveDb(db, true);
        return { status: 200, data: pbRes };
      }
      if (path.indexOf("/api/incidents/") === 0) {
        var incU = requireAuth(headers, ["ADMIN"]);
        var parts = path.slice("/api/incidents/".length).split("/");
        var incId = parseInt(parts[0], 10);
        if (parts.length === 4 && parts[1] === "steps" && parts[3] === "run") {
          var incStepRes = runIncidentStep(incId, parseInt(parts[2], 10), incU, false);
          saveDb(db, true);
          return { status: 200, data: { incident: incStepRes } };
        }
        if (parts.length === 2 && parts[1] === "auto") {
          var incA = db.incidents.find(function (x) { return x.id === incId; });
          if (!incA) throw AppError("Không tìm thấy sự cố", 404, "INCIDENT_NOT_FOUND");
          if (incA.status !== "OPEN") throw AppError("Sự cố đã được đóng", 409, "INCIDENT_CLOSED");
          incA.auto_mode = Boolean(body.enabled);
          incA.log.push({ ts: nowIso(), msg: incU.username + (incA.auto_mode ? " BẬT" : " TẮT") + " chế độ Tự động giải quyết" });
          publishSse("incident", formatIncident(incA));
          if (incA.auto_mode) {
            var nextIdx = incA.steps.findIndex(function (s) { return !s.done; });
            if (nextIdx >= 0) try { runIncidentStep(incA.id, nextIdx, { id: null, username: "AUTO-RESOLVER", role: "ADMIN" }, true); } catch (_) {}
          }
          saveDb(db, true);
          return { status: 200, data: { incident: formatIncident(incA) } };
        }
        if (parts.length === 2 && parts[1] === "close") {
          var incC = db.incidents.find(function (x) { return x.id === incId; });
          if (!incC) throw AppError("Không tìm thấy sự cố", 404, "INCIDENT_NOT_FOUND");
          if (incC.status === "OPEN") {
            incC.auto_mode = false;
            incC.log.push({ ts: nowIso(), msg: incU.username + " đóng sự cố thủ công (bỏ qua các bước còn lại)" });
            finishIncident(incC, incU);
            publishSse("incident", formatIncident(incC));
            saveDb(db, true);
          }
          return { status: 200, data: { incident: formatIncident(incC) } };
        }
      }
      if (path.indexOf("/api/admin/users/") === 0 && path.slice(-7) === "/credit") {
        var crAdm = requireAuth(headers, ["ADMIN"]);
        var targetId = parseInt(path.slice("/api/admin/users/".length, -7), 10);
        var crAmt = parseInt(body.amount_vnd, 10) || 0;
        if (crAmt <= 0 || crAmt > 50000000) throw AppError("Số tiền không hợp lệ (1đ - 50,000,000đ)", 400, "INVALID_AMOUNT");
        var targetU = db.users.find(function (x) { return x.id === targetId; });
        if (!targetU) throw AppError("Không tìm thấy tài khoản", 404, "USER_NOT_FOUND");
        targetU.wallet_balance_vnd += crAmt;
        var reason = String(body.reason || "").trim() || ("Hoàn/cộng tiền từ quản trị viên (" + crAdm.username + ")");
        db.seq.txs += 1;
        var crTx = { id: db.seq.txs, tx_code: "TX-" + randHex(4).toUpperCase(), user_id: targetU.id, swap_session_id: null, tx_type: "REFUND", amount_vnd: crAmt, balance_after_vnd: targetU.wallet_balance_vnd, payment_method: "ADMIN_CREDIT", description: reason, created_at: nowIso() };
        db.transactions.unshift(crTx);
        addAudit("ADMIN_WALLET_CREDIT", "USER", targetU.username, { amount_vnd: crAmt, balance_after_vnd: targetU.wallet_balance_vnd, reason: reason }, crAdm.id, crAdm.username);
        saveDb(db, true);
        publishSse("payment", clone(crTx));
        return { status: 200, data: { wallet_balance_vnd: targetU.wallet_balance_vnd, transaction: clone(crTx) } };
      }
      throw AppError("Endpoint POST " + path + " không tồn tại", 404, "NOT_FOUND");
    }

    if (method === "PUT") {
      if (path === "/api/loyalty/me") {
        var lpu = requireAuth(headers);
        var savedLoy = sanitizeLoyalty(body);
        db.loyalty[String(lpu.id)] = savedLoy;
        saveDb(db, true);
        return { status: 200, data: { loyalty: clone(savedLoy) } };
      }
      if (path === "/api/settings") {
        var setU = requireAuth(headers, ["ADMIN"]);
        var en = Boolean(body.auto_resolve_default);
        db.settings.auto_resolve_default = en;
        addAudit("SET_AUTO_RESOLVE_DEFAULT", "SETTING", "auto_resolve_default", { enabled: en }, setU.id, setU.username);
        saveDb(db, true);
        return { status: 200, data: { auto_resolve_default: en } };
      }
      if (path === "/api/users/me") {
        var upU = requireAuth(headers);
        var fullName = String(body.full_name != null ? body.full_name : upU.full_name).trim();
        var phoneP = normalizePhone(body.phone != null ? body.phone : upU.phone);
        var emailP = String(body.email != null ? body.email : (upU.email || "")).trim().toLowerCase();
        var plateP = String(body.vehicle_plate != null ? body.vehicle_plate : upU.vehicle_plate).trim().toUpperCase();
        if (fullName.length < 2) throw AppError("Vui lòng nhập họ tên", 400, "INVALID_NAME");
        if (phoneP && !PHONE_RE.test(phoneP)) throw AppError("Số điện thoại không hợp lệ", 400, "INVALID_PHONE");
        if (emailP && !EMAIL_RE.test(emailP)) throw AppError("Gmail/email không hợp lệ", 400, "INVALID_EMAIL");
        if (phoneP && db.users.some(function (x) { return x.phone === phoneP && x.id !== upU.id; })) throw AppError("Số điện thoại đã thuộc về tài khoản khác", 409, "PHONE_TAKEN");
        if (emailP && db.users.some(function (x) { return (x.email || "").toLowerCase() === emailP && x.id !== upU.id; })) throw AppError("Gmail/email đã thuộc về tài khoản khác", 409, "EMAIL_TAKEN");
        upU.full_name = fullName; upU.phone = phoneP; upU.email = emailP; upU.vehicle_plate = plateP;
        saveDb(db, true);
        return { status: 200, data: { user: publicUser(upU) } };
      }
      if (path.indexOf("/api/rules/") === 0) {
        var rU = requireAuth(headers, ["ADMIN"]);
        var rCode = decodeURIComponent(path.slice("/api/rules/".length));
        var rSt = findStation(rCode);
        if (!rSt) throw AppError("Không tìm thấy trạm " + rCode, 404, "STATION_NOT_FOUND");
        var ruleObj = findRule(rSt.id);
        var allowed = ["max_temp_warn", "max_temp_crit", "max_smoke_warn", "max_smoke_crit", "min_soh_healthy", "max_cell_delta_mv", "min_soc_ready", "swap_base_fee_vnd", "price_per_kwh_vnd"];
        allowed.forEach(function (k) {
          if (body[k] != null && !isNaN(Number(body[k]))) ruleObj[k] = Number(body[k]);
        });
        ruleObj.updated_at = nowIso();
        addAudit("UPDATE_SAFETY_RULE", "STATION", rCode, body, rU.id, rU.username);
        saveDb(db, true);
        publishSse("telemetry", hydrateStation(rSt));
        return { status: 200, data: { rule: clone(ruleObj) } };
      }
      throw AppError("Endpoint PUT " + path + " không tồn tại", 404, "NOT_FOUND");
    }

    if (method === "DELETE") {
      if (path.indexOf("/api/promos/") === 0) {
        var pdAdm = requireAuth(headers, ["ADMIN"]);
        var dCode = decodeURIComponent(path.slice("/api/promos/".length)).trim().toUpperCase();
        var targetP = db.promos.find(function (x) { return x.code === dCode; });
        if (!targetP) throw AppError("Không tìm thấy mã ưu đãi " + dCode, 404, "PROMO_NOT_FOUND");
        if (targetP.builtin) throw AppError("Không thể xóa mã mặc định của hệ thống", 400, "CANNOT_DELETE_BUILTIN_PROMO");
        db.promos = db.promos.filter(function (x) { return x.code !== dCode; });
        addAudit("DELETE_PROMO", "PROMO", dCode, {}, pdAdm.id, pdAdm.username);
        saveDb(db, true);
        publishSse("promos", { code: dCode, deleted: true });
        return { status: 200, data: { deleted: true, code: dCode } };
      }
      throw AppError("Endpoint DELETE " + path + " không tồn tại", 404, "NOT_FOUND");
    }

    throw AppError("Method " + method + " không hỗ trợ", 405, "METHOD_NOT_ALLOWED");
  }

  /* ---------------- Chặn fetch /api/* vào engine trong trình duyệt ---------------- */
  var origFetch = window.fetch ? window.fetch.bind(window) : null;
  window.fetch = async function (input, init) {
    var rawUrl = typeof input === "string" ? input : (input && input.url) || "";
    var parsed;
    try { parsed = new URL(rawUrl, location.origin); } catch (_) { parsed = null; }
    if (!parsed || parsed.pathname.indexOf("/api/") !== 0) {
      return origFetch(input, init);
    }
    init = init || {};
    var method = (init.method || (input && input.method) || "GET").toUpperCase();
    var headers = {};
    if (init.headers) {
      if (init.headers instanceof Headers) init.headers.forEach(function (v, k) { headers[k] = v; });
      else Object.keys(init.headers).forEach(function (k) { headers[k] = init.headers[k]; });
    }
    var rawBody = init.body || "";
    try {
      var res = routeApi(method, rawUrl, headers, rawBody);
      return new Response(JSON.stringify(res.data), {
        status: res.status || 200,
        headers: { "Content-Type": "application/json; charset=utf-8" },
      });
    } catch (err) {
      return new Response(JSON.stringify({ error: err.message || "Lỗi hệ thống", code: err.code || "INTERNAL_ERROR" }), {
        status: err.status || 500,
        headers: { "Content-Type": "application/json; charset=utf-8" },
      });
    }
  };

  /* ---------------- Định kỳ vật lý phần cứng + tự xử lý sự cố ---------------- */
  setInterval(simTick, 2000);
  setInterval(resolverTick, 3000);

  function resetDemo() {
    if (!confirm("Xóa toàn bộ dữ liệu dùng thử trên trình duyệt này và bắt đầu lại?")) return;
    try {
      localStorage.removeItem(STORE_KEY);
      localStorage.removeItem("ssev_demo_v2");
      localStorage.removeItem("smartswapev_token");
      localStorage.removeItem("ssev_promos");
      Object.keys(localStorage).forEach(function (k) {
        if (k.indexOf("ssev_loyalty_") === 0) localStorage.removeItem(k);
      });
      if (bc) bc.postMessage({ kind: "reset" });
    } catch (_) {}
    location.reload();
  }

  window.DEMO = {
    sim: applyHardwareScenario,
    reset: resetDemo,
  };

  /* ---------------- Huy hiệu Demo gọn gàng, không che nút ---------------- */
  var style = document.createElement("style");
  style.textContent = [
    "#demoBadge{position:fixed;right:12px;bottom:12px;z-index:45;display:inline-flex;gap:8px;align-items:center;",
    "padding:5px 7px 5px 11px;border-radius:999px;font:600 11.5px Inter,system-ui,sans-serif;",
    "background:rgba(15,25,48,.86);color:#c5d0e6;border:1px solid rgba(148,170,214,.28);",
    "backdrop-filter:blur(12px);-webkit-backdrop-filter:blur(12px);box-shadow:0 10px 26px -10px rgba(0,0,0,.55)}",
    "#demoBadge b{color:#10d9a0}#demoBadge button{border:none;border-radius:999px;padding:4px 10px;",
    "font:700 11px Inter,system-ui,sans-serif;cursor:pointer;background:rgba(255,255,255,.14);color:#fff}",
    "#demoBadge button:hover{background:rgba(251,93,109,.55)}",
    "body.mobile-preview #demoBadge{bottom:12px;right:12px}",
    "@media(max-width:860px){body:not(.auth-mode) #demoBadge{bottom:94px;right:12px}}",
    ".demo-sim{display:flex;gap:6px;flex-wrap:wrap}",
  ].join("");
  document.head.appendChild(style);

  function mountBadge() {
    if (document.getElementById("demoBadge") || !document.body) return;
    var badge = document.createElement("div");
    badge.id = "demoBadge";
    badge.innerHTML = '<span><b>●</b> Demo · Dữ liệu lưu tại máy bạn</span><button type="button" id="demoResetBtn">Đặt lại</button>';
    document.body.appendChild(badge);
    document.getElementById("demoResetBtn").onclick = resetDemo;
  }
  if (document.body) mountBadge();
  else window.addEventListener("DOMContentLoaded", mountBadge);
})();
