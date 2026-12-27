/* =====================================================================
   SmartSwapEV — Tầng 3 Client App (Vanilla JS, không cần build)
   Cấu trúc file (dễ tìm khi chỉnh sửa trong VS Code):
     1. STATE & TIỆN ÍCH     — state, icons, format, toast, modal
     2. API & PHIÊN          — apiFetch, refreshCore, SSE realtime
     3. XÁC THỰC             — đăng nhập SĐT/Gmail, OTP, đăng ký, vân tay
     4. KHUNG ỨNG DỤNG       — điều hướng, theme, xem dạng điện thoại, thông báo
     5. CÁC TRANG            — PAGES.home / stations / swap / wallet / battery / safety / profile
     6. KHỞI ĐỘNG
   ===================================================================== */

/* ============================ 1. STATE & TIỆN ÍCH ============================ */
const BIO_KEY = "ssev_biometric";      // {credential_id, device_secret, method, label, name}
const LAST_ID_KEY = "ssev_last_identifier";
const NOTIF_KEY = "ssev_notifications";
const FAV_KEY = "ssev_favorites";
const DEFAULT_POS = { lat: 21.0285, lng: 105.8542 }; // Hồ Gươm (dùng khi không lấy được GPS)

const API_BASE = (() => {
  try {
    const q = new URLSearchParams(location.search).get("api");
    if (q !== null) {
      const c = q.trim().replace(/\/+$/, "");
      if (!c || /^(off|local|demo|none)$/i.test(c)) localStorage.removeItem("ssev_api_base");
      else if (/^https?:\/\//i.test(c)) localStorage.setItem("ssev_api_base", c);
    }
    const saved = window.__API_BASE__ || localStorage.getItem("ssev_api_base") || "";
    return /^https?:\/\//i.test(saved) ? saved.replace(/\/+$/, "") : "";
  } catch (_) { return ""; }
})();
const apiUrl = (path) => (API_BASE && path.startsWith("/api/") ? API_BASE + path : path);

const state = {
  token: localStorage.getItem("smartswapev_token") || "",
  user: null, activeBattery: null, activeSwap: null,
  stations: [], batteries: [], swaps: [], wallet: { wallet_balance_vnd: 0, transactions: [] },
  alerts: [], rules: [], auditLogs: [], stats: null, devices: [],
  history: [], selectedStation: "STN-HUST-01",
  page: "home", qr: null, qrTimer: null,
  alertFilter: "OPEN", authTab: "password", otpPhone: "", otpTimer: null,
  notifications: JSON.parse(localStorage.getItem(NOTIF_KEY) || "[]"),
  favorites: JSON.parse(localStorage.getItem(FAV_KEY) || "[]"),
  pos: { ...DEFAULT_POS, real: false },
  payMethod: "MOMO_QR", alarmSound: true, sse: null, lastCritAlert: 0, refreshing: false,
  pendingRefresh: false, pendingRender: false, savingLoyalty: 0, refreshSeq: 0, swapBusy: false, visitedPages: new Set(),
  adminOverview: null, chargeSliderVal: null, countCache: {}, incidents: [], autoDefault: false, notices: [], feedback: [], myFeedback: null, fbRating: 0,
  guideTab: "", calcKm: 25, selectedVoucher: "", promos: [], loyalty: null,
  safetyTab: "alerts", adminSlot: 1, batFilter: "ALL", batQuery: "", custQuery: "",
  selectedUsers: new Set(),
};

const IC = {
  home: '<path d="M3 11l9-8 9 8v9a2 2 0 0 1-2 2h-4v-7H9v7H5a2 2 0 0 1-2-2z"/>',
  pin: '<path d="M12 21s-7-6.2-7-11a7 7 0 0 1 14 0c0 4.8-7 11-7 11z"/><circle cx="12" cy="10" r="2.5"/>',
  swap: '<path d="M7 7h11l-3-3M17 17H6l3 3"/>',
  wallet: '<rect x="3" y="6" width="18" height="14" rx="3"/><path d="M3 10h18M16 15h2"/>',
  user: '<circle cx="12" cy="8" r="4"/><path d="M4 21c1-4 4-6 8-6s7 2 8 6"/>',
  battery: '<rect x="2" y="7" width="17" height="10" rx="2"/><path d="M22 11v2M6 10v4M10 10v4"/>',
  shield: '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/><path d="M9 12l2 2 4-4"/>',
  bell: '<path d="M6 9a6 6 0 0 1 12 0c0 5 2 6 2 6H4s2-1 2-6M10 19a2 2 0 0 0 4 0"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
  moon: '<path d="M21 13a9 9 0 1 1-10-10 7 7 0 0 0 10 10z"/>',
  phone: '<rect x="7" y="2" width="10" height="20" rx="3"/><path d="M11 18h2"/>',
  mail: '<rect x="3" y="5" width="18" height="14" rx="3"/><path d="M3 7l9 6 9-6"/>',
  lock: '<rect x="5" y="11" width="14" height="10" rx="3"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>',
  eye: '<path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
  finger: '<path d="M12 11v4a4 4 0 0 1-1 2.5M8 15a8 8 0 0 0 1 3M16 9a4 4 0 0 0-8 0v1M5 12a7 7 0 0 1 .5-6M19 14a8 8 0 0 1-2 5M12 6a6 6 0 0 1 6 6c0 1.5-.2 3-.7 4.3M15 12v2a7 7 0 0 1-1 3.5"/>',
  bolt: '<path d="M13 2L4 14h7l-1 8 9-12h-7z"/>',
  qr: '<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><path d="M14 14h3v3h-3zM20 14v3M14 20h3M20 20h1"/>',
  leaf: '<path d="M5 19c0-9 5-14 15-14 0 10-5 15-14 15"/><path d="M5 19c3-5 6-8 11-10"/>',
  co2: '<path d="M12 3c4 4 6 7 6 10a6 6 0 0 1-12 0c0-3 2-6 6-10z"/>',
  route: '<circle cx="6" cy="18" r="2.5"/><circle cx="18" cy="6" r="2.5"/><path d="M8.5 18H15a3 3 0 0 0 0-6H9a3 3 0 0 1 0-6h6.5"/>',
  star: '<path d="M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1L3.2 9.5l6.1-.9z"/>',
  check: '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
  x: '<path d="M6 6l12 12M18 6L6 18"/>',
  alert: '<path d="M12 3l10 18H2z"/><path d="M12 10v5M12 18h.01"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  logout: '<path d="M9 4H5a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h4M16 8l4 4-4 4M20 12H9"/>',
  nav: '<path d="M3 11l18-8-8 18-2-8z"/>',
  heart: '<path d="M12 20s-8-5-8-11a4.5 4.5 0 0 1 8-2.5A4.5 4.5 0 0 1 20 9c0 6-8 11-8 11z"/>',
  chart: '<path d="M4 20V10M10 20V4M16 20v-8M22 20H2"/>',
  download: '<path d="M12 3v12M7 11l5 5 5-5M4 21h16"/>',
  gift: '<rect x="3" y="8" width="18" height="4" rx="1"/><path d="M5 12v9h14v-9M12 8v13M12 8a3 3 0 1 1 3-3c0 1.7-1.3 3-3 3zM12 8a3 3 0 1 0-3-3c0 1.7 1.3 3 3 3z"/>',
  card: '<rect x="2" y="5" width="20" height="14" rx="3"/><path d="M2 10h20"/>',
  cpu: '<rect x="6" y="6" width="12" height="12" rx="2"/><path d="M9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  fan: '<circle cx="12" cy="12" r="2"/><path d="M12 10c0-4 1-7 4-7 2 0 2 3 0 5zM14 12c4 0 7 1 7 4 0 2-3 2-5 0zM12 14c0 4-1 7-4 7-2 0-2-3 0-5zM10 12c-4 0-7-1-7-4 0-2 3-2 5 0z"/>',
  help: '<circle cx="12" cy="12" r="9"/><path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.7.4-1 1-1 1.7M12 17h.01"/>',
};
IC.arrowRight = '<path d="M5 12h14M13 6l6 6-6 6"/>';
IC.thermo = '<path d="M14 14.8V5a2 2 0 0 0-4 0v9.8a4 4 0 1 0 4 0z"/>';
IC.smoke = '<path d="M7 18a4 4 0 0 1-.6-7.96A5.5 5.5 0 0 1 17 8.5 4.5 4.5 0 0 1 17.5 18z"/>';
IC.siren = '<path d="M7 18v-6a5 5 0 0 1 10 0v6M4 18h16M12 3v2M4.5 6.5l1.4 1.4M19.5 6.5l-1.4 1.4"/>';
IC.unlock = '<rect x="5" y="11" width="14" height="10" rx="3"/><path d="M8 11V8a4 4 0 0 1 7.5-2"/>';
IC.ticket = '<path d="M3 9a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v1a2 2 0 0 0 0 4v1a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-1a2 2 0 0 0 0-4z"/><path d="M13 7v2M13 15v2M13 11v2"/>';
IC.book = '<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/>';
IC.copy = '<rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>';
IC.sparkle = '<path d="M12 3l1.8 4.8L18.5 9.5l-4.7 1.7L12 16l-1.8-4.8L5.5 9.5l4.7-1.7z"/><path d="M5 19l.8 2 .8-2 2-.8-2-.8-.8-2-.8 2-2 .8z"/>';
IC.trash = '<path d="M3 6h18M8 6V4a1 1 0 0 1 1-1h6a1 1 0 0 1 1 1v2M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6M10 11v6M14 11v6"/>';
const BRAND_LOGO_IMG = '<img src="/img/logo.svg" alt="SmartSwapEV" />';
function icon(name, cls = "ic") {
  return `<svg class="${cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${IC[name] || ""}</svg>`;
}

const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const fmtVnd = (n) => Number(n || 0).toLocaleString("vi-VN") + " đ";
const fmtKwh = (wh) => (Number(wh || 0) / 1000).toFixed(2) + " kWh";
const initials = (name) => (name || "?").trim().split(/\s+/).slice(-2).map((w) => w[0]).join("").toUpperCase();
const isAdmin = () => state.user && state.user.role === "ADMIN";
const stationOf = (code) => state.stations.find((s) => s.station_code === code);
const fmtTime = (iso) => { if (!iso) return "-"; const d = new Date(iso); return isNaN(d) ? iso : d.toLocaleString("vi-VN", { hour: "2-digit", minute: "2-digit", day: "2-digit", month: "2-digit" }); };
const timeAgo = (iso) => { const s = Math.max(0, (Date.now() - new Date(iso).getTime()) / 1000); if (s < 60) return "Vừa xong"; if (s < 3600) return Math.floor(s / 60) + " phút trước"; if (s < 86400) return Math.floor(s / 3600) + " giờ trước"; return Math.floor(s / 86400) + " ngày trước"; };

const BADGE = {
  ONLINE: "b-green", READY: "b-green", OK: "b-green", COMPLETED: "b-green", RESOLVED: "b-green",
  CHARGING: "b-blue", DISPENSING: "b-blue", ACKNOWLEDGED: "b-blue",
  RESERVED: "b-warn", AWAITING_RETURN: "b-warn", FAULT: "b-warn", WARNING: "b-warn", DEGRADED: "b-warn", CELL_IMBALANCE: "b-warn", MAINTENANCE: "b-warn",
  EMERGENCY: "b-red", QUARANTINE: "b-red", CRITICAL: "b-red", OVERTEMP: "b-red", OFFLINE: "b-red", OPEN: "b-red", REJECTED: "b-red", CANCELLED: "b-gray", EMPTY: "b-gray",
};
const VN = {
  ONLINE: "Hoạt động", OFFLINE: "Mất kết nối", EMERGENCY: "Khẩn cấp", MAINTENANCE: "Đang bảo trì", READY: "Sẵn sàng", CHARGING: "Đang sạc", EMPTY: "Trống",
  RESERVED: "Đã giữ chỗ", FAULT: "Lỗi BMS", QUARANTINE: "Cách ly", OK: "Tốt", COMPLETED: "Hoàn tất", CANCELLED: "Đã hủy", REJECTED: "Từ chối BMS",
  AWAITING_RETURN: "Chờ trả pin", DISPENSING: "Chờ lấy pin", OPEN: "Mới", ACKNOWLEDGED: "Đã xác nhận", RESOLVED: "Đã xử lý",
  CRITICAL: "Nghiêm trọng", WARNING: "Cảnh báo", DEGRADED: "Suy giảm", CELL_IMBALANCE: "Lệch cell", OVERTEMP: "Quá nhiệt",
  REGISTERED: "Đăng ký ban đầu", RETURNED: "Trả pin vào tủ", DISPENSED: "Nhận pin đầy", REJECTED_RETURN: "Trả lại do lỗi BMS",
};
const badge = (s) => `<span class="badge ${BADGE[s] || "b-gray"}">${esc(VN[s] || s)}</span>`;

function toast(msg, type = "info", ms = 3600) {
  const el = document.createElement("div");
  el.className = `toast ${type}`;
  el.innerHTML = `<div class="t-ic">${icon(type === "success" ? "check" : type === "error" ? "x" : type === "warn" ? "alert" : "bell", "ic")}</div><div>${esc(msg)}</div>`;
  $("toastRoot").appendChild(el);
  setTimeout(() => { el.style.opacity = "0"; el.style.transition = "opacity .3s"; setTimeout(() => el.remove(), 300); }, ms);
}

function openModal(html, { dismiss = true } = {}) {
  $("modalRoot").innerHTML = `<div class="overlay" id="ovl"><div class="modal">${html}</div></div>`;
  if (dismiss) $("ovl").addEventListener("mousedown", (e) => { if (e.target.id === "ovl") closeModal(); });
}
function closeModal() { $("modalRoot").innerHTML = ""; }
function openDrawer(title, body) {
  $("drawerRoot").innerHTML = `<div class="drawer-overlay" onclick="closeDrawer()"></div>
    <div class="drawer"><div class="drawer-head"><b style="font-size:17px">${title}</b>
    <button class="icon-btn" onclick="closeDrawer()">${icon("x")}</button></div><div class="drawer-body">${body}</div></div>`;
}
function closeDrawer() { $("drawerRoot").innerHTML = ""; }
function confirmDialog(title, text, okLabel, onOk, danger = false) {
  window.__confirmOk = () => { closeModal(); onOk(); };
  openModal(`<h3>${title}</h3><p class="muted" style="margin:6px 0 20px;font-size:14px;line-height:1.5">${text}</p>
    <div class="row-between"><button class="btn btn-ghost" style="flex:1" onclick="closeModal()">Hủy</button>
    <button class="btn ${danger ? "btn-danger" : "btn-primary"}" style="flex:1" onclick="__confirmOk()">${okLabel}</button></div>`);
}

/* ============================ 2. API & PHIÊN ============================ */
async function apiFetch(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  if (state.token) headers["Authorization"] = `Bearer ${state.token}`;
  if (options.body && !headers["Content-Type"]) headers["Content-Type"] = "application/json";
  const res = await fetch(apiUrl(path), { ...options, headers });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    if (res.status === 401 && state.token && !path.startsWith("/api/auth/")) { logout(true); }
    const err = new Error(data.error || `Lỗi HTTP ${res.status}`);
    err.code = data.code; throw err;
  }
  return data;
}
const post = (path, body = {}) => apiFetch(path, { method: "POST", body: JSON.stringify(body) });

async function refreshCore({ render = true } = {}) {
  if (!state.token) return;
  if (state.refreshing) {
    state.pendingRefresh = true;
    state.pendingRender = state.pendingRender || render;
    return;
  }
  const reqToken = state.token;
  const reqSeq = ++state.refreshSeq;
  state.refreshing = true;
  try {
    const prevSwap = state.activeSwap;
    const [me, st, bat, sw, wal, al, ru, stats, bio, hist, nt, prRes, loyRes, myFbRes] = await Promise.all([
      apiFetch("/api/auth/me"), apiFetch("/api/stations"), apiFetch("/api/batteries"), apiFetch("/api/swaps"),
      apiFetch("/api/wallet"), apiFetch("/api/alerts"), apiFetch("/api/rules"), apiFetch("/api/stats/me"),
      apiFetch("/api/auth/biometric"),
      apiFetch(`/api/telemetry/history?station_code=${encodeURIComponent(state.selectedStation)}&limit=40`),
      apiFetch("/api/notices"),
      apiFetch("/api/promos").catch(() => null),
      apiFetch("/api/loyalty/me").catch(() => null),
      !isAdmin() ? apiFetch("/api/feedback/me").catch(() => null) : Promise.resolve(null),
    ]);
    if (!state.token || state.token !== reqToken || state.refreshSeq !== reqSeq) return;
    state.notices = nt.notices || [];
    state.user = me.user; state.activeBattery = me.active_battery; state.activeSwap = me.active_swap;
    state.stations = st.stations || []; state.batteries = bat.batteries || []; state.swaps = sw.swaps || [];
    state.wallet = wal; state.alerts = al.alerts || []; state.rules = ru.rules || []; state.stats = stats;
    state.devices = bio.devices || []; state.history = hist.history || [];
    state.myFeedback = myFbRes && myFbRes.feedback ? myFbRes.feedback : null;
    if (prRes && Array.isArray(prRes.promos) && prRes.promos.length) {
      state.promos = prRes.promos;
      savePromos(prRes.promos);
    }
    if (loyRes && loyRes.loyalty && !state.savingLoyalty) {
      state.loyalty = loyRes.loyalty;
      try { localStorage.setItem(loyaltyKey(), JSON.stringify(loyRes.loyalty)); } catch (_) {}
    }
    if (state.token === reqToken && state.refreshSeq === reqSeq && isAdmin()) {
      const [auditRes, ovRes, incRes, fbRes] = await Promise.all([
        apiFetch("/api/audit-logs"),
        apiFetch("/api/admin/overview"),
        apiFetch("/api/incidents"),
        apiFetch("/api/feedback"),
      ]);
      if (!state.token || state.token !== reqToken || state.refreshSeq !== reqSeq) return;
      state.feedback = fbRes.feedback || []; state.feedbackSummary = fbRes.summary || {};
      state.auditLogs = auditRes.audit_logs || [];
      state.adminOverview = ovRes;
      const validIds = new Set((ovRes.riders || []).map((x) => x.id));
      state.selectedUsers = new Set([...(state.selectedUsers || [])].filter((id) => validIds.has(id)));
      state.incidents = incRes.incidents || [];
      state.autoDefault = !!incRes.auto_default;
    } else {
      state.adminOverview = null;
    }

    if (prevSwap && prevSwap.state === "DISPENSING" && !state.activeSwap) {
      const done = state.swaps.find((s) => s.session_code === prevSwap.session_code && s.state === "COMPLETED");
      if (done) showReceipt(done);
    }
    if (prevSwap && prevSwap.state === "AWAITING_RETURN" && !state.activeSwap && !isAdmin()) {
      const rej = state.swaps.find((s) => s.session_code === prevSwap.session_code && s.state === "REJECTED");
      if (rej && state.lastRejectedCode !== rej.session_code) showRejectedModal(rej);
    }
  } catch (e) {
    console.warn("refreshCore", e);
  } finally {
    if (state.refreshSeq === reqSeq) state.refreshing = false;
  }
  if (!state.token || state.token !== reqToken || state.refreshSeq !== reqSeq) return;
  if (render) renderChrome(), renderPage();
  if (state.pendingRefresh) {
    const nextRender = state.pendingRender;
    state.pendingRefresh = false;
    state.pendingRender = false;
    await refreshCore({ render: nextRender });
  }
}

function connectSSE() {
  if (state.sse) state.sse.close();
  const sse = new EventSource(apiUrl("/api/stream"));
  state.sse = sse;
  const pill = $("sseStatus");
  sse.addEventListener("connected", () => { pill.className = "live-pill"; pill.innerHTML = "<i></i>Trực tiếp"; });
  sse.onerror = () => { pill.className = "live-pill off"; pill.innerHTML = "<i></i>Đang kết nối lại"; };
  let t = null;
  let tt = null;
  const soft = () => { clearTimeout(t); t = setTimeout(() => refreshCore(), 350); };
  const softTelemetry = () => {
    clearTimeout(tt);
    tt = setTimeout(() => {
      const ae = document.activeElement;
      const editing = ae && $("page") && $("page").contains(ae) && ["INPUT", "SELECT", "TEXTAREA"].includes(ae.tagName);
      const livePage = ["home", "stations", "battery", "safety"].includes(state.page);
      refreshCore({ render: livePage && !editing });
    }, 350);
  };
  sse.addEventListener("telemetry", softTelemetry);
  sse.addEventListener("swap_update", (ev) => { handleSwapEvent(ev); soft(); });
  sse.addEventListener("payment", soft);
  sse.addEventListener("users", soft);
  sse.addEventListener("notices", () => refreshNotices());
  sse.addEventListener("promos", soft);
  sse.addEventListener("incident", (ev) => {
    try {
      const inc = JSON.parse(ev.data).data;
      if (isAdmin() && inc && inc.status === "RESOLVED") { toast(`Sự cố "${inc.title}" đã được giải quyết xong`, "success"); pushNotif({ type: "success", title: "Sự cố đã giải quyết", body: `${inc.station_code}: ${inc.title}` }); }
    } catch (_) {}
    soft();
  });
  sse.addEventListener("station_notice", (ev) => {
    try {
      const n = JSON.parse(ev.data).data;
      if (!n || isAdmin()) return;
      toast(`${n.title} — ${n.message}`, n.level === "danger" ? "error" : "warn", 8000);
      pushNotif({ type: n.level === "danger" ? "danger" : "warn", title: n.title, body: `${n.station_code}: ${n.message}` });
    } catch (_) {}
    soft();
  });
  sse.addEventListener("alert", (ev) => {
    try {
      const a = JSON.parse(ev.data).data;
      if (a && a.status === "OPEN" && isAdmin()) {
        pushNotif({ type: a.severity === "CRITICAL" ? "danger" : "warn", title: a.severity === "CRITICAL" ? "Cảnh báo nghiêm trọng" : "Cảnh báo hệ thống", body: a.message });
        if (a.severity === "CRITICAL") { toast(a.message, "error", 6000); if (state.alarmSound && a.id !== state.lastCritAlert) beep(); state.lastCritAlert = a.id; }
      }
    } catch (_) {}
    soft();
  });
}
function handleSwapEvent(ev) {
  try {
    const s = JSON.parse(ev.data).data;
    if (!s || !state.user || (s.user_id !== state.user.id && !isAdmin())) return;
    const msg = {
      AWAITING_RETURN: `Đã mở Ngăn #${s.return_slot_number} — hãy đặt pin cũ vào`,
      DISPENSING: `BMS đạt chuẩn — lấy pin đầy ở Ngăn #${s.dispense_slot_number}`,
      COMPLETED: `Đổi pin xong, đã thanh toán ${fmtVnd(s.fee_vnd)}`,
      REJECTED: `Pin cũ không đạt BMS (${s.rejection_reason || "lỗi BMS"}) — trả lại pin & hoàn tiền 100%`,
      CANCELLED: "Phiên đổi pin đã hủy",
    }[s.state];
    if (msg) {
      const kind = s.state === "REJECTED" ? "error" : s.state === "CANCELLED" ? "info" : "success";
      toast(msg, kind, s.state === "REJECTED" ? 6000 : 3500);
      pushNotif({ type: s.state === "REJECTED" ? "danger" : "success", title: `Phiên ${s.session_code}`, body: msg });
    }
  } catch (_) {}
}
function beep() {
  try {
    const C = window.AudioContext || window.webkitAudioContext; const c = new C(); const o = c.createOscillator(); const g = c.createGain();
    o.type = "sawtooth"; o.frequency.setValueAtTime(880, c.currentTime); o.frequency.setValueAtTime(620, c.currentTime + 0.2);
    g.gain.value = 0.07; o.connect(g); g.connect(c.destination); o.start(); o.stop(c.currentTime + 0.4);
  } catch (_) {}
}
function pushNotif(n) {
  state.notifications.unshift({ id: Date.now() + Math.random(), ts: new Date().toISOString(), read: false, ...n });
  state.notifications = state.notifications.slice(0, 40);
  localStorage.setItem(NOTIF_KEY, JSON.stringify(state.notifications));
  renderChrome();
}

/* ============================ 3. XÁC THỰC ============================ */
const getBio = () => { try { return JSON.parse(localStorage.getItem(BIO_KEY) || "null"); } catch (_) { return null; } };
const b64 = (buf) => btoa(String.fromCharCode(...new Uint8Array(buf))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const unb64 = (s) => Uint8Array.from(atob(s.replace(/-/g, "+").replace(/_/g, "/")), (c) => c.charCodeAt(0));
const deviceName = () => { const ua = navigator.userAgent; const os = /Windows/.test(ua) ? "Windows" : /Android/.test(ua) ? "Android" : /iPhone|iPad/.test(ua) ? "iOS" : /Mac/.test(ua) ? "macOS" : "Thiết bị"; const br = /Edg\//.test(ua) ? "Edge" : /Chrome\//.test(ua) ? "Chrome" : /Safari\//.test(ua) ? "Safari" : /Firefox\//.test(ua) ? "Firefox" : "Trình duyệt"; return `${br} trên ${os}`; };
const bioLabel = () => (/Mac|iPhone|iPad/.test(navigator.userAgent) ? "Touch ID / Face ID" : /Windows/.test(navigator.userAgent) ? "Windows Hello / vân tay" : "vân tay");

async function webauthnAvailable() {
  try { return !!(window.PublicKeyCredential && window.isSecureContext && (await PublicKeyCredential.isUserVerifyingPlatformAuthenticatorAvailable())); } catch (_) { return false; }
}

/** Quét sinh trắc học: dùng WebAuthn nếu thiết bị hỗ trợ, nếu không thì mô phỏng (nhấn giữ để quét). */
async function scanBiometric({ mode, credentialId, title, subtitle }) {
  if (await webauthnAvailable()) {
    try {
      const challenge = crypto.getRandomValues(new Uint8Array(32));
      if (mode === "create") {
        const cred = await navigator.credentials.create({ publicKey: {
          challenge, rp: { name: "SmartSwapEV" },
          user: { id: crypto.getRandomValues(new Uint8Array(16)), name: state.user.username, displayName: state.user.full_name },
          pubKeyCredParams: [{ type: "public-key", alg: -7 }, { type: "public-key", alg: -257 }],
          authenticatorSelection: { authenticatorAttachment: "platform", userVerification: "required", residentKey: "discouraged" },
          timeout: 60000,
        } });
        return { ok: true, credentialId: b64(cred.rawId), method: "WEBAUTHN" };
      }
      await navigator.credentials.get({ publicKey: { challenge, allowCredentials: [{ type: "public-key", id: unb64(credentialId) }], userVerification: "required", timeout: 60000 } });
      return { ok: true, credentialId, method: "WEBAUTHN" };
    } catch (e) { return { ok: false, error: e.name === "NotAllowedError" ? "Bạn đã hủy hoặc xác thực thất bại" : e.message }; }
  }
  // Mô phỏng: giữ nút ~1,2 giây
  return new Promise((resolve) => {
    const C = 2 * Math.PI * 70;
    openModal(`<div class="modal-center"><h3>${title}</h3><p class="muted" style="font-size:13px">${subtitle}</p>
      <div class="scan-ring" id="scanRing"><svg class="ring" viewBox="0 0 150 150"><circle cx="75" cy="75" r="70" fill="none" stroke="var(--surface-3)" stroke-width="6"/>
      <circle id="scanArc" cx="75" cy="75" r="70" fill="none" stroke="var(--primary)" stroke-width="6" stroke-linecap="round" stroke-dasharray="${C}" stroke-dashoffset="${C}"/></svg>
      <div class="fp">${icon("finger")}</div></div>
      <p class="hint-box warn" style="text-align:left">Trình duyệt này chưa có cảm biến vân tay hợp lệ nên đang dùng <b>chế độ mô phỏng</b>. Trên điện thoại/laptop có Touch ID, Windows Hello sẽ tự dùng cảm biến thật (cần HTTPS hoặc localhost).</p>
      <button class="btn btn-ghost btn-block" id="scanCancel">Hủy</button></div>`, { dismiss: false });
    const ring = $("scanRing"), arc = $("scanArc"); let raf = null, start = 0, done = false;
    const tick = () => { const p = Math.min(1, (performance.now() - start) / 1200); arc.setAttribute("stroke-dashoffset", C * (1 - p)); if (p >= 1) finish(); else raf = requestAnimationFrame(tick); };
    const fallbackId = () => (window.crypto && crypto.randomUUID ? crypto.randomUUID().replace(/-/g, "") : (Date.now().toString(36) + Math.random().toString(36).slice(2, 12)));
    const finish = () => { if (done) return; done = true; ring.classList.add("ok"); setTimeout(() => { closeModal(); resolve({ ok: true, credentialId: credentialId || "SIM-" + fallbackId().slice(0, 20), method: "SIMULATED" }); }, 350); };
    const down = (e) => { e.preventDefault(); if (done) return; start = performance.now(); ring.classList.add("holding"); raf = requestAnimationFrame(tick); };
    const up = () => { if (done) return; cancelAnimationFrame(raf); ring.classList.remove("holding"); arc.setAttribute("stroke-dashoffset", C); };
    ring.addEventListener("pointerdown", down); ring.addEventListener("pointerup", up); ring.addEventListener("pointerleave", up);
    $("scanCancel").onclick = () => { done = true; cancelAnimationFrame(raf); closeModal(); resolve({ ok: false, error: "Đã hủy quét vân tay" }); };
  });
}

async function startSession(res) {
  state.token = res.token;
  localStorage.setItem("smartswapev_token", res.token);
  state.user = res.user;
  await enterApp();
}

function renderAuth() {
  document.body.classList.add("auth-mode");
  $("shell").classList.add("hidden");
  $("authScreen").classList.remove("hidden");
  const bio = getBio();
  const last = localStorage.getItem(LAST_ID_KEY) || "";
  const tab = state.authTab;
  const tabs = [["password", "lock", "Mật khẩu"], ["otp", "phone", "Mã OTP"], ["register", "user", "Đăng ký"]];

  let form = "";
  if (tab === "password") {
    form = `<form onsubmit="doPasswordLogin(event)">
      <label class="field"><span>Số điện thoại hoặc Gmail</span><div class="input-wrap">${icon("mail")}<input id="lgId" autocomplete="username" placeholder="0912345678 hoặc ten@gmail.com" value="${esc(last)}" required></div></label>
      <label class="field"><span>Mật khẩu</span><div class="input-wrap">${icon("lock")}<input id="lgPw" type="password" autocomplete="current-password" placeholder="Nhập mật khẩu" required>
        <button type="button" class="suffix" onclick="togglePw('lgPw')">${icon("eye")}</button></div></label>
      <div class="row-between" style="margin:-4px 0 14px"><span class="small muted">Quên mật khẩu? Chọn tab <b>Mã OTP</b>.</span></div>
      <button class="btn btn-primary btn-lg btn-block" id="lgBtn">Đăng nhập</button></form>`;
  } else if (tab === "otp") {
    form = state.otpPhone ? `<form onsubmit="doOtpVerify(event)">
      <div class="hint-box" id="otpHint">Mã 6 số gửi tới <b>${esc(state.otpMasked || state.otpPhone)}</b> · Demo OTP: <b id="otpDemo" style="font-size:18px;letter-spacing:3px">${esc(state.otpDemo || "")}</b></div>
      <label class="field"><span>Nhập mã OTP</span><div class="input-wrap"><input id="otpCode" class="otp-input" inputmode="numeric" maxlength="6" placeholder="••••••" autocomplete="one-time-code" required></div></label>
      <button class="btn btn-primary btn-lg btn-block">Xác nhận</button>
      <div class="row-between" style="margin-top:12px"><button type="button" class="link-btn" onclick="otpBack()">← Đổi số</button>
      <button type="button" class="link-btn" id="otpResend" onclick="doOtpRequest()" disabled>Gửi lại</button></div></form>`
    : `<form onsubmit="doOtpRequest(event)">
      <label class="field"><span>Số điện thoại</span><div class="input-wrap">${icon("phone")}<input id="otpPhone" inputmode="tel" placeholder="0912 345 678" value="${esc(/^[0-9+ ]+$/.test(last) ? last : "")}" required></div></label>
      <button class="btn btn-primary btn-lg btn-block">Gửi mã OTP</button></form>`;
  } else {
    form = `<form onsubmit="doRegister(event)">
      <label class="field"><span>Họ và tên</span><div class="input-wrap">${icon("user")}<input id="rgName" placeholder="Nguyễn Văn A" required></div></label>
      <div class="grid-2" style="gap:12px">
        <label class="field"><span>Số điện thoại</span><div class="input-wrap">${icon("phone")}<input id="rgPhone" inputmode="tel" placeholder="09xx xxx xxx" required></div></label>
        <label class="field"><span>Biển số xe</span><div class="input-wrap"><input id="rgPlate" placeholder="29MD1-123.45"></div></label>
      </div>
      <label class="field"><span>Mã số pin trên xe (nhập 1 lần duy nhất)</span><div class="input-wrap">${icon("battery")}<input id="rgBatUid" placeholder="VD: BAT-LFP-101" minlength="4" maxlength="32" required style="text-transform:uppercase"></div></label>
      <label class="field"><span>Gmail / Email</span><div class="input-wrap">${icon("mail")}<input id="rgEmail" type="email" placeholder="ten@gmail.com" required></div></label>
      <label class="field"><span>Mật khẩu (≥ 6 ký tự)</span><div class="input-wrap">${icon("lock")}<input id="rgPw" type="password" autocomplete="new-password" required>
        <button type="button" class="suffix" onclick="togglePw('rgPw')">${icon("eye")}</button></div></label>
      <button class="btn btn-primary btn-lg btn-block">Tạo tài khoản</button></form>`;
  }

  const bioBlock = bio && tab !== "register" ? `<div class="bio-quick"><b>Chào ${bio.name ? esc(bio.name.split(" ").pop()) : "bạn"}!</b>
      <div class="small muted">Chạm để mở khóa bằng ${bioLabel()}</div>
      <button class="bio-btn" onclick="doBiometricLogin()" title="Đăng nhập bằng vân tay">${icon("finger")}</button></div>` : "";

  $("authScreen").innerHTML = `
    <div class="auth-hero">
      <div class="brand"><div class="brand-logo">${BRAND_LOGO_IMG}</div><div><div class="brand-name">SmartSwap<span class="brand-ev">EV</span></div><div class="brand-sub" style="color:#8fa399">Mạng lưới đổi pin xe điện</div></div></div>
      <div>
        <span class="hero-kicker">LFP 60V · IoT CAN-Bus</span>
        <div class="hero-title">Đổi pin nhanh trong <em>60 giây</em>.</div>
        <p class="hero-sub">Quét QR xác thực tại trạm, kiểm tra BMS tự động và truy vết từng viên pin theo thời gian thực.</p>
        <div class="hero-cabinet">
          <div class="hc-head"><span>Tủ trạm <b>STN-HUST-01</b> · 6 ngăn</span><span class="hc-status"><i></i>Trực tuyến · BMS OK</span></div>
          <div class="hc-bays">
            <div class="hc-bay ready"><span>#1</span><b>98%</b><small>Sẵn sàng</small></div>
            <div class="hc-bay ready"><span>#2</span><b>95%</b><small>Sẵn sàng</small></div>
            <div class="hc-bay ready"><span>#3</span><b>92%</b><small>Sẵn sàng</small></div>
            <div class="hc-bay chg"><span>#4</span><b>74%</b><small>Đang sạc</small></div>
            <div class="hc-bay chg"><span>#5</span><b>66%</b><small>Đang sạc</small></div>
            <div class="hc-bay"><span>#6</span><b>—</b><small>Trống</small></div>
          </div>
        </div>
        <div class="hero-features">
          <div class="hero-feature"><div class="hf-ic">${icon("qr")}</div><div><b>QR động / RFID</b>Hết hạn sau 5 phút</div></div>
          <div class="hero-feature"><div class="hf-ic">${icon("cpu")}</div><div><b>Kiểm tra BMS</b>Đạt chuẩn mới cho đổi</div></div>
          <div class="hero-feature"><div class="hf-ic">${icon("shield")}</div><div><b>Truy vết pin</b>Ghi nhận người dùng gần nhất</div></div>
          <div class="hero-feature"><div class="hf-ic">${icon("wallet")}</div><div><b>Ví &amp; Thưởng</b>Rút tiền ví về ngân hàng</div></div>
        </div>
      </div>
      <div class="hero-stats"><div><b>2</b><span>Trạm Hà Nội</span></div><div><b>12</b><span>Ngăn pin thông minh</span></div><div><b>24/7</b><span>Giám sát BMS</span></div></div>
    </div>
    <div class="auth-panel"><div class="auth-card">
      <div class="row-between" style="margin-bottom:18px"><div class="brand" style="padding:0"><div class="brand-logo" style="width:32px;height:32px">${BRAND_LOGO_IMG}</div><div class="brand-name">SmartSwap<span class="brand-ev">EV</span></div></div>
        <div style="display:flex;gap:8px;align-items:center"><button type="button" class="btn btn-sm btn-ghost" onclick="openQuickGuide()">${icon("help")} Hướng dẫn</button><button class="icon-btn" onclick="toggleTheme()">${icon(document.documentElement.dataset.theme === "dark" ? "sun" : "moon")}</button></div></div>
      <h2>${tab === "register" ? "Tạo tài khoản" : "Đăng nhập"}</h2>
      <p class="lead">${tab === "register" ? "Nhập thông tin và mã số pin trên xe (1 lần)." : "Bằng SĐT hoặc Gmail đã đăng ký."}</p>
      ${bioBlock}
      <div class="seg">${tabs.map(([k, ic, l]) => `<button class="${tab === k ? "active" : ""}" onclick="setAuthTab('${k}')">${icon(ic)}${l}</button>`).join("")}</div>
      ${form}
      <p id="authError" class="small" style="color:var(--danger);min-height:18px;margin:10px 0 0"></p>
      <div class="divider">Tài khoản mẫu</div>
      <div class="demo-chips">
        <span class="chip" onclick="fillDemo('0912345678','rider123')">${icon("user")}Khoa · 0912345678</span>
        <span class="chip" onclick="fillDemo('ha.tran@gmail.com','rider123')">${icon("mail")}Hà · ha.tran@gmail.com</span>
        <span class="chip" onclick="fillDemo('admin@gmail.com','admin')">${icon("shield")}Admin NOC</span>
      </div>
    </div></div>`;
  if (state.otpPhone) startOtpCountdown();
}
function togglePw(id) { const e = $(id); e.type = e.type === "password" ? "text" : "password"; }
function setAuthTab(t) { state.authTab = t; state.otpPhone = ""; renderAuth(); }
function authError(m) { const e = $("authError"); if (e) e.textContent = m || ""; }
function fillDemo(id, pw) {
  state.authTab = "password"; renderAuth();
  $("lgId").value = id; $("lgPw").value = pw; $("lgPw").focus();
}
async function doPasswordLogin(ev) {
  ev.preventDefault(); authError(""); const btn = $("lgBtn"); btn.disabled = true; btn.textContent = "Đang đăng nhập…";
  try {
    const id = $("lgId").value.trim();
    const res = await post("/api/auth/login", { identifier: id, password: $("lgPw").value });
    localStorage.setItem(LAST_ID_KEY, id);
    await startSession(res);
    toast(`Xin chào ${res.user.full_name}!`, "success");
    maybeOfferBiometric();
  } catch (e) { authError(e.message); btn.disabled = false; btn.textContent = "Đăng nhập"; }
}
async function doOtpRequest(ev) {
  if (ev) ev.preventDefault(); authError("");
  const phone = state.otpPhone || $("otpPhone").value.trim();
  try {
    const r = await post("/api/auth/otp/request", { phone });
    state.otpPhone = phone; state.otpMasked = r.masked_phone; state.otpDemo = r.demo_otp; state.otpResend = r.resend_after_seconds;
    renderAuth(); toast("Đã gửi mã OTP (demo hiển thị trên màn hình)", "info");
  } catch (e) { authError(e.message); }
}
function startOtpCountdown() {
  clearInterval(state.otpTimer); let left = state.otpResend || 30;
  const b = $("otpResend"); if (!b) return;
  state.otpTimer = setInterval(() => { left--; const x = $("otpResend"); if (!x) return clearInterval(state.otpTimer); if (left <= 0) { x.disabled = false; x.textContent = "Gửi lại mã"; clearInterval(state.otpTimer); } else x.textContent = `Gửi lại sau ${left}s`; }, 1000);
  b.textContent = `Gửi lại sau ${left}s`;
}
function otpBack() { state.otpPhone = ""; renderAuth(); }
async function doOtpVerify(ev) {
  ev.preventDefault(); authError("");
  try {
    const res = await post("/api/auth/otp/verify", { phone: state.otpPhone, otp: $("otpCode").value.trim() });
    localStorage.setItem(LAST_ID_KEY, state.otpPhone); state.otpPhone = "";
    await startSession(res); toast(`Xin chào ${res.user.full_name}!`, "success"); maybeOfferBiometric();
  } catch (e) { authError(e.message); }
}
async function doRegister(ev) {
  ev.preventDefault(); authError("");
  try {
    const res = await post("/api/auth/register", {
      full_name: $("rgName").value,
      phone: $("rgPhone").value,
      email: $("rgEmail").value,
      password: $("rgPw").value,
      vehicle_plate: $("rgPlate").value,
      battery_uid: $("rgBatUid").value,
    });
    localStorage.setItem(LAST_ID_KEY, res.user.phone);
    await startSession(res);
    openModal(`<div class="modal-center"><div class="success-ic">${icon("check")}</div><h3>Chào mừng ${esc(res.user.full_name)}!</h3>
      <p class="muted" style="font-size:14px;line-height:1.6">Tài khoản đã được tạo và liên kết pin <b style="color:var(--primary)">${esc(res.battery_uid || "")}</b>. Hãy nạp tiền vào ví để bắt đầu đổi pin.</p>
      <button class="btn btn-primary btn-lg btn-block" onclick="closeModal();maybeOfferBiometric()">Bắt đầu</button></div>`);
  } catch (e) { authError(e.message); }
}
async function doBiometricLogin() {
  const bio = getBio(); authError("");
  if (!bio) return;
  const r = await scanBiometric({ mode: "get", credentialId: bio.credential_id, title: "Xác thực để đăng nhập", subtitle: `Dùng ${bioLabel()}` });
  if (!r.ok) return authError(r.error);
  try { await startSession(await post("/api/auth/biometric/login", { credential_id: bio.credential_id, device_secret: bio.device_secret })); toast("Đăng nhập bằng vân tay thành công", "success"); }
  catch (e) { authError(e.message); if (e.code === "BIOMETRIC_REVOKED") { localStorage.removeItem(BIO_KEY); renderAuth(); authError(e.message); } }
}
/** Gợi ý bật vân tay sau khi đăng nhập (mặc định TẮT, người dùng tự chọn). */
function maybeOfferBiometric() {
  if (getBio() || localStorage.getItem("ssev_bio_dismiss") === state.user?.username) return;
  openModal(`<div class="modal-center"><div class="success-ic" style="background:var(--accent)">${icon("finger")}</div><h3>Bật đăng nhập bằng vân tay?</h3>
    <p class="muted" style="font-size:14px;line-height:1.6">Lần sau chỉ cần chạm ${bioLabel()} để vào ứng dụng, không cần nhập mật khẩu. Bạn có thể bật/tắt bất cứ lúc nào trong <b>Tài khoản → Bảo mật</b>.</p>
    <button class="btn btn-primary btn-block" onclick="closeModal();toggleBiometric(true)">Bật ngay</button>
    <button class="btn btn-ghost btn-block" style="margin-top:8px" onclick="localStorage.setItem('ssev_bio_dismiss','${esc(state.user.username)}');closeModal()">Để sau</button></div>`);
}
async function toggleBiometric(on) {
  const sw = $("bioSwitch");
  if (on) {
    const r = await scanBiometric({ mode: "create", title: "Xác thực để bật vân tay", subtitle: `Quét ${bioLabel()} để liên kết thiết bị này` });
    if (!r.ok) { if (sw) sw.checked = false; return toast(r.error, "error"); }
    try {
      const res = await post("/api/auth/biometric/enroll", { credential_id: r.credentialId, device_name: deviceName(), method: r.method });
      localStorage.setItem(BIO_KEY, JSON.stringify({ credential_id: r.credentialId, device_secret: res.device_secret, method: r.method, name: state.user.full_name }));
      toast("Đã bật đăng nhập bằng vân tay", "success");
    } catch (e) { toast(e.message, "error"); }
  } else {
    const bio = getBio();
    try { await post("/api/auth/biometric/disable", { credential_id: bio ? bio.credential_id : null }); } catch (_) {}
    localStorage.removeItem(BIO_KEY); toast("Đã tắt đăng nhập bằng vân tay", "info");
  }
  await refreshCore();
}
async function removeDevice(cid) {
  await post("/api/auth/biometric/disable", { credential_id: cid });
  const bio = getBio(); if (bio && bio.credential_id === cid) localStorage.removeItem(BIO_KEY);
  toast("Đã thu hồi thiết bị", "info"); await refreshCore();
}
function logout(silent) {
  state.token = ""; state.user = null; state.loyalty = null; state.selectedVoucher = ""; state.promos = [];
  state.myFeedback = null; state.refreshSeq += 1; state.refreshing = false; state.pendingRefresh = false; state.pendingRender = false;
  state.swapBusy = false; state.visitedPages = new Set(); state.selectedUsers = new Set();
  state.activeBattery = null; state.activeSwap = null;
  localStorage.removeItem("smartswapev_token");
  if (state.sse) { state.sse.close(); state.sse = null; }
  clearInterval(state.qrTimer); state.qr = null; closeModal(); closeDrawer();
  state.page = "home"; history.replaceState(null, "", location.pathname);
  renderAuth(); if (!silent) toast("Đã đăng xuất", "info");
}

/* ============================ 4. KHUNG ỨNG DỤNG ============================ */
const RIDER_NAV = [
  { id: "home", icon: "home", label: "Trang chủ", bottom: true },
  { id: "stations", icon: "pin", label: "Trạm", bottom: true },
  { id: "swap", icon: "swap", label: "Đổi pin", bottom: true, fab: true },
  { id: "wallet", icon: "wallet", label: "Ví", bottom: true },
  { id: "battery", icon: "battery", label: "Pin" },
  { id: "rewards", icon: "gift", label: "Ưu đãi" },
  { id: "guide", icon: "book", label: "Hướng dẫn" },
  { id: "feedback", icon: "star", label: "Đánh giá" },
  { id: "profile", icon: "user", label: "Tài khoản", bottom: true },
];
const ADMIN_NAV = [
  { id: "home", icon: "chart", label: "Tổng quan", bottom: true },
  { id: "stations", icon: "pin", label: "Trạm đổi pin", bottom: true },
  { id: "battery", icon: "battery", label: "Quản lý pin", bottom: true },
  { id: "safety", icon: "shield", label: "Vận hành & Cảnh báo", bottom: true },
  { id: "customers", icon: "user", label: "Khách hàng" },
  { id: "rewards", icon: "gift", label: "Khuyến mãi" },
  { id: "guide", icon: "book", label: "Hướng dẫn" },
  { id: "profile", icon: "lock", label: "Tài khoản", bottom: true },
];
function getNav() { return isAdmin() ? ADMIN_NAV : RIDER_NAV; }
function canAccess(page) {
  if (!isAdmin() && (page === "safety" || page === "customers")) return false;
  return !!PAGES[page];
}
function getPageTitle(page) {
  if (isAdmin()) {
    return { home: "Tổng quan quản trị", stations: "Trạm đổi pin", swap: "Phiên đổi pin", wallet: "Ví hệ thống", battery: "Quản lý pin", safety: "Vận hành & Cảnh báo", customers: "Khách hàng & Đánh giá", rewards: "Quản lý khuyến mãi", guide: "Hướng dẫn sử dụng", profile: "Tài khoản quản trị" }[page] || "";
  }
  return { home: "Trang chủ", stations: "Trạm đổi pin", swap: "Đổi pin", wallet: "Ví & Thanh toán", battery: "Pin của tôi", rewards: "Ưu đãi & Tri ân", guide: "Hướng dẫn sử dụng", profile: "Tài khoản", feedback: "Góp ý & đánh giá" }[page] || "";
}

function applyLayout() {
  const mobile = document.body.classList.contains("mobile-preview") || window.innerWidth < 860;
  $("app").classList.toggle("is-mobile", mobile);
  $("app").classList.toggle("role-admin", isAdmin());
}
function togglePreview() {
  document.body.classList.toggle("mobile-preview");
  localStorage.setItem("ssev_preview", document.body.classList.contains("mobile-preview") ? "1" : "0");
  applyLayout(); renderChrome(); renderPage();
}
function syncThemeMeta(theme) {
  const meta = document.querySelector('meta[name="theme-color"]');
  if (meta) meta.setAttribute("content", theme === "dark" ? "#0D100F" : "#00875A");
}
function toggleTheme() {
  const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  document.documentElement.dataset.theme = next; localStorage.setItem("ssev_theme", next);
  syncThemeMeta(next);
  if (state.user) { renderChrome(); renderPage(); } else renderAuth();
}
function go(page) {
  const target = canAccess(page) ? page : "home";
  state.page = target; if (state.visitedPages) state.visitedPages.add(target);
  location.hash = target; closeDrawer(); renderChrome(); renderPage();
  window.scrollTo({ top: 0 }); $("app").scrollTop = 0; $("shell").scrollTop = 0;
}

function renderChrome() {
  if (!state.user) return;
  document.body.classList.remove("auth-mode");
  $("authScreen").classList.add("hidden"); $("shell").classList.remove("hidden");
  $("app").classList.toggle("role-admin", isAdmin());
  const bsub = document.querySelector(".brand-sub");
  if (bsub) bsub.innerHTML = isAdmin() ? '<span class="noc-tag">Quản trị</span>' : "Mạng lưới đổi pin";
  if (!canAccess(state.page)) state.page = "home";
  const nav = getNav();
  const open = state.alerts.filter((a) => a.status === "OPEN").length;
  const unread = state.notifications.filter((n) => !n.read).length;
  $("sideNav").innerHTML = nav.map((n) => `<button class="${state.page === n.id ? "active" : ""}" onclick="go('${n.id}')">${icon(n.icon)}${n.label}${n.id === "safety" && open ? `<span class="nav-count">${open}</span>` : ""}</button>`).join("");
  $("bottomNav").innerHTML = nav.filter((n) => n.bottom).map((n) => n.fab
    ? `<button onclick="go('${n.id}')"><div class="fab">${icon("qr")}</div>${n.label}</button>`
    : `<button class="${state.page === n.id ? "active" : ""}" onclick="go('${n.id}')">${icon(n.icon)}${n.label}</button>`).join("");
  $("sideUser").innerHTML = `<div class="avatar">${esc(initials(state.user.full_name))}</div><div class="meta"><b>${esc(state.user.full_name)}</b><span>${isAdmin() ? "Quản trị viên" : esc(state.user.phone || "Khách hàng")}</span></div>`;
  $("appbarAvatar").textContent = initials(state.user.full_name);
  $("pageTitle").textContent = getPageTitle(state.page);
  if ($("btnHelp")) { $("btnHelp").innerHTML = icon("help"); $("btnHelp").style.borderColor = state.page === "guide" ? "var(--primary)" : ""; $("btnHelp").style.color = state.page === "guide" ? "var(--primary)" : ""; }
  $("btnTheme").innerHTML = icon(document.documentElement.dataset.theme === "dark" ? "sun" : "moon");
  $("btnPreview").innerHTML = icon("phone");
  $("btnBell").innerHTML = icon("bell") + `<span id="bellBadge" class="dot-badge ${unread ? "" : "hidden"}">${unread}</span>`;
  renderNoticeBar();
}
async function refreshNotices() {
  try { state.notices = (await apiFetch("/api/notices")).notices || []; } catch (_) {}
  renderNoticeBar();
}
function isPromoNotice(n) {
  if (!n) return false;
  const t = `${n.title || ""} ${n.message || ""}`;
  return n.station_code === "PROMO" || /^[🎁🎉]/.test((n.title || "").trim()) || /Ưu đãi mới:|Tri ân khách hàng:/i.test(t);
}
function renderNoticeBar() {
  const el = $("noticeBar"); if (!el) return;
  const list = (state.notices || []).filter((n) => !isPromoNotice(n) || state.page === "rewards");
  el.innerHTML = list.map((n) => `<div class="notice ${esc(n.level)}"><div class="nt-ic">${icon(n.level === "danger" ? "siren" : n.level === "warn" ? "alert" : "bell")}</div>
    <div class="nt-main"><b>${esc(n.title)}</b><span>${esc(n.message)}</span><small>${esc(n.station_code === "PROMO" ? "Ưu đãi & Tri ân" : (n.station_code || "Toàn hệ thống"))} · ${timeAgo(n.created_at)}</small></div>
    ${isAdmin() ? `<button class="btn btn-sm btn-ghost" onclick="endNotice(${n.id})">Kết thúc</button>` : ""}</div>`).join("");
}
function noticeComposer() {
  const stations = state.stations.map((s) => `<option value="${s.station_code}">${esc(s.station_code)}</option>`).join("");
  return `<div class="card"><div class="card-head"><div><h3>Gửi thông báo tới khách hàng</h3><div class="sub">Hiển thị ngay trên app của mọi khách đang online (và giữ lại cho đến khi bạn kết thúc)</div></div></div>
    <div class="notice-form"><input class="input" id="ntTitle" placeholder="Tiêu đề (VD: Bảo trì trạm Bách Khoa)"><input class="input" id="ntMsg" placeholder="Nội dung gửi khách hàng…">
      <select class="select" id="ntLevel"><option value="info">Thông tin</option><option value="warn">Cảnh báo</option><option value="danger">Khẩn cấp</option></select>
      <select class="select" id="ntStation"><option value="">Tất cả trạm</option>${stations}</select>
      <button class="btn btn-primary" onclick="sendNotice()">${icon("bell")} Gửi thông báo</button></div></div>`;
}
async function sendNotice() {
  try {
    await post("/api/notices", { title: $("ntTitle").value, message: $("ntMsg").value, level: $("ntLevel").value, station_code: $("ntStation").value });
    toast("Đã gửi thông báo tới khách hàng", "success"); $("ntTitle").value = ""; $("ntMsg").value = ""; await refreshNotices();
  } catch (e) { toast(e.message, "error"); }
}
async function endNotice(id) { try { await post(`/api/notices/${id}/end`); await refreshNotices(); toast("Đã kết thúc thông báo", "info"); } catch (e) { toast(e.message, "error"); } }
function openNotifications() {
  const items = state.notifications;
  const tone = { success: ["b-green", "check"], warn: ["b-warn", "alert"], danger: ["b-red", "alert"], info: ["b-blue", "bell"] };
  openDrawer("Thông báo", `<div class="row-between" style="padding:6px 4px 10px"><span class="small muted">${items.length} thông báo</span><button class="link-btn" onclick="clearNotifs()">Xóa tất cả</button></div>` +
    (items.length ? items.map((n) => { const [c, ic] = tone[n.type] || tone.info;
      return `<div class="notif ${n.read ? "" : "unread"}"><div class="li-ic ${c}">${icon(ic)}</div><div><b>${esc(n.title)}</b><p>${esc(n.body)}</p><span>${timeAgo(n.ts)}</span></div></div>`; }).join("")
      : `<div class="empty">${icon("bell", "ic")}<br>Chưa có thông báo nào</div>`));
  state.notifications.forEach((n) => (n.read = true));
  localStorage.setItem(NOTIF_KEY, JSON.stringify(state.notifications)); renderChrome();
}
function clearNotifs() { state.notifications = []; localStorage.setItem(NOTIF_KEY, "[]"); closeDrawer(); renderChrome(); }

function renderPage() {
  if (!state.user) return;
  const fn = PAGES[state.page] || PAGES.home;
  $("page").innerHTML = fn();
  const after = AFTER[state.page]; if (after) after();
  animateCounts();
}

/* ---------- helpers dùng chung cho các trang ---------- */
function haversine(a, b) {
  const R = 6371, rad = (x) => (x * Math.PI) / 180;
  const dLat = rad(b.lat - a.lat), dLng = rad(b.lng - a.lng);
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(rad(a.lat)) * Math.cos(rad(b.lat)) * Math.sin(dLng / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(h));
}
const distKm = (s) => haversine(state.pos, { lat: s.lat, lng: s.lng });
const readyCount = (s) => s.slots.filter((x) => x.status === "READY").length;
const emptyCount = (s) => s.slots.filter((x) => x.status === "EMPTY").length;
function sortedStations() { return [...state.stations].sort((a, b) => distKm(a) - distKm(b)); }
function isFav(code) { return state.favorites.includes(code); }
function toggleFav(code) {
  state.favorites = isFav(code) ? state.favorites.filter((c) => c !== code) : [...state.favorites, code];
  localStorage.setItem(FAV_KEY, JSON.stringify(state.favorites)); renderPage();
}
function locate() {
  if (!navigator.geolocation) return toast("Thiết bị không hỗ trợ định vị", "warn");
  navigator.geolocation.getCurrentPosition((p) => { state.pos = { lat: p.coords.latitude, lng: p.coords.longitude, real: true }; toast("Đã cập nhật vị trí của bạn", "success"); renderPage(); },
    () => toast("Không lấy được vị trí, đang dùng vị trí mặc định (Hà Nội)", "warn"), { timeout: 6000 });
}
function openMaps(code) { const s = stationOf(code); if (s) window.open(`https://www.google.com/maps/dir/?api=1&destination=${s.lat},${s.lng}`, "_blank"); }
function gauge(pct, color = "var(--primary)") {
  const C = 2 * Math.PI * 62, p = Math.max(0, Math.min(100, pct));
  return `<div class="gauge"><svg viewBox="0 0 150 150"><circle cx="75" cy="75" r="62" fill="none" stroke="var(--surface-3)" stroke-width="14"/>
    <circle cx="75" cy="75" r="62" fill="none" stroke="${color}" stroke-width="14" stroke-linecap="round" stroke-dasharray="${C}" stroke-dashoffset="${C * (1 - p / 100)}" style="transition:stroke-dashoffset .8s ease"/></svg>
    <div class="g-center"><div><div class="g-val">${p.toFixed(0)}<small style="font-size:16px">%</small></div><div class="g-lbl">Dung lượng</div></div></div></div>`;
}
const batColor = (p) => (p < 20 ? "var(--danger)" : p < 45 ? "var(--warn)" : "var(--primary)");
function estimateFee(station) {
  const rule = station && station.safety_rule; if (!rule || !state.activeBattery) return null;
  const best = station.slots.filter((s) => s.status === "READY" && s.bms_status === "OK").sort((a, b) => b.soc - a.soc)[0];
  if (!best) return null;
  const wh = Math.max(0, ((best.soc - state.activeBattery.soc) / 100) * 1800);
  return { fee: Math.round((rule.swap_base_fee_vnd + (wh / 1000) * rule.price_per_kwh_vnd) / 100) * 100, kwh: wh / 1000, soc: best.soc };
}
function slotCard(slot) {
  const soc = Number(slot.soc || 0);
  const soh = Number(slot.soh || 0);
  const volt = Number(slot.voltage_v || 0);
  const temp = Number(slot.slot_temp_c || 0);
  const dMv = Number(slot.cell_delta_mv || 0);
  const body = slot.battery_uid
    ? `<div class="cell-bat ${slot.status === "CHARGING" ? "charging" : ""}"><i class="${soc < 25 ? "low" : ""}" style="width:${Math.min(100, soc)}%"></i><span>${soc.toFixed(0)}%</span></div>
       ${isAdmin()
         ? `<div class="slot-meta"><b>${esc(slot.battery_uid)}</b><br>SoH ${soh.toFixed(0)}% · ${volt.toFixed(1)}V<br>${temp.toFixed(1)}°C · ΔV ${dMv.toFixed(0)}mV</div>
            <div class="slot-hw"><span class="badge b-gray">${slot.lock_engaged ? "Khóa đóng" : "Khóa mở"}</span>${slot.charger_on ? '<span class="badge b-blue">Đang sạc</span>' : ""}</div>`
         : `<div class="slot-meta"><b>${esc(slot.battery_uid)}</b> · SoH ${soh.toFixed(0)}%</div>`}`
    : `<div class="slot-empty">Trống</div>`;
  return `<div class="slot ${slot.status}"><div class="slot-head"><b>Ngăn #${slot.slot_number}</b>${badge(slot.status)}</div>${body}</div>`;
}
function drawChart() {
  const cv = $("telemetryChart"); if (!cv) return;
  const dpr = window.devicePixelRatio || 1, w = cv.clientWidth, h = 240;
  cv.width = w * dpr; cv.height = h * dpr; const c = cv.getContext("2d"); c.scale(dpr, dpr);
  const cs = getComputedStyle(document.documentElement), border = cs.getPropertyValue("--border"), muted = cs.getPropertyValue("--muted");
  c.clearRect(0, 0, w, h); c.strokeStyle = border; c.lineWidth = 1; c.fillStyle = muted; c.font = "11px 'JetBrains Mono', monospace";
  for (let i = 0; i <= 4; i++) { const y = 20 + ((h - 50) / 4) * i; c.beginPath(); c.moveTo(34, y); c.lineTo(w - 10, y); c.stroke(); c.fillText(String(Math.round(90 - (i * 90) / 4)), 4, y + 4); }
  const hist = state.history; if (!hist.length) { c.fillText("Đang thu thập dữ liệu cảm biến…", 50, h / 2); return; }
  const line = (vals, max, color, fill) => {
    const pts = vals.map((v, i) => [34 + (hist.length === 1 ? (w - 44) / 2 : (i / (hist.length - 1)) * (w - 44)), 20 + (h - 50) * (1 - Math.min(1, Math.max(0, v / max)))]);
    if (fill) { const g = c.createLinearGradient(0, 20, 0, h - 30); g.addColorStop(0, color + "40"); g.addColorStop(1, color + "00"); c.beginPath(); pts.forEach(([x, y], i) => (i ? c.lineTo(x, y) : c.moveTo(x, y))); c.lineTo(pts[pts.length - 1][0], h - 30); c.lineTo(pts[0][0], h - 30); c.closePath(); c.fillStyle = g; c.fill(); }
    c.beginPath(); pts.forEach(([x, y], i) => (i ? c.lineTo(x, y) : c.moveTo(x, y))); c.strokeStyle = color; c.lineWidth = 2.4; c.lineJoin = "round"; c.stroke();
  };
  line(hist.map((x) => +x.cabinet_temp_c || 28), 90, "#d97706", true);
  line(hist.map((x) => ((+x.smoke_ppm || 15) / 600) * 90), 90, "#0284c7", false);
  const last = hist[hist.length - 1]; c.fillStyle = "#d97706"; c.fillText(`● Nhiệt tủ ${(+last.cabinet_temp_c).toFixed(1)}°C`, 40, h - 8); c.fillStyle = "#0284c7"; c.fillText(`● Khói ${(+last.smoke_ppm).toFixed(0)} ppm`, 180, h - 8);
}

/* ============================ 5. CÁC TRANG ============================ */
const PAGES = {};
const AFTER = {};

/* ---------------------------- TRANG CHỦ ---------------------------- */
PAGES.home = () => (isAdmin() ? adminHomePage() : riderHomePage());

function riderHomePage() {
  const u = state.user, b = state.activeBattery, st = state.stats || {}, sw = state.activeSwap, mi = memberTierInfo();
  const hour = new Date().getHours(), greet = hour < 11 ? "Chào buổi sáng" : hour < 18 ? "Chào buổi chiều" : "Chào buổi tối";
  const nearest = sortedStations()[0];
  const lowBat = b && b.soc < 25;
  const range = b ? Math.round((b.soc / 100) * 1.8 * 33 * (b.soh / 100)) : 0;
  const tierNext = mi.nextAt ? Math.min(100, Math.round((mi.points / mi.nextAt) * 100)) : 100;

  const banners = [];
  if (sw) banners.push(`<div class="banner" onclick="go('swap')"><div class="bn-ic">${icon("swap")}</div><div><b>Phiên ${esc(sw.session_code)} · ${esc(VN[sw.state] || sw.state)}</b><span>${esc(sw.station_code)} · Chạm để tiếp tục</span></div></div>`);
  if (lowBat && !sw) banners.push(`<div class="banner" onclick="go('swap')"><div class="bn-ic">${icon("battery")}</div><div><b>Pin thấp (${b.soc.toFixed(0)}%)</b><span>${nearest ? `${esc(nearest.name)} · ${distKm(nearest).toFixed(1)} km` : "Tìm trạm đổi pin"}</span></div></div>`);

  const recent = state.swaps.slice(0, 4);
  return `<div class="stack">
    <div class="home-greeting">
      <div class="hg-main">
        <div class="hg-eyebrow"><span>${greet}</span>${nearest ? `<span>· Gần nhất: <b>${esc(nearest.station_code)}</b> (${distKm(nearest).toFixed(1)} km)</span>` : ""}</div>
        <h2>${esc(u.full_name)}</h2>
        <div class="hg-tier">
          <span class="badge b-green">${icon("star")} Hạng ${esc(mi.tier)} · ${mi.points} điểm</span>
          <div class="hg-track"><i style="width:${tierNext}%"></i></div>
          <span class="muted">${mi.nextAt ? `Còn ${mi.nextAt - mi.points} điểm lên hạng tiếp` : "Hạng cao nhất"}</span>
        </div>
      </div>
      <div class="hg-side">
        <button class="btn btn-soft btn-sm" onclick="go('stations')">${icon("pin")} ${nearest ? `${readyCount(nearest)} pin đầy` : "Tìm trạm"}</button>
        <button class="btn btn-primary" onclick="go('swap')">${icon("qr")} Quét QR đổi pin</button>
      </div>
    </div>
    ${banners.join("")}
    <div class="grid-2">
      <div class="card"><div class="card-head"><h3>Pin trên xe</h3>${b ? badge(b.bms_status) : ""}</div>
        ${b ? `<div class="battery-card">${gauge(b.soc, batColor(b.soc))}<div class="metric-list">
          <div class="metric"><span>Quãng đường</span><b>~${range} km</b></div><div class="metric"><span>SoH</span><b>${b.soh.toFixed(0)}%</b></div>
          <div class="metric"><span>Điện áp</span><b>${b.voltage_v.toFixed(1)} V</b></div><div class="metric"><span>Mã pin</span><b style="font-size:13px">${esc(b.battery_uid)}</b></div></div></div>
          <button class="btn btn-primary btn-block mt" onclick="go('swap')">${icon("swap")} Đổi pin ngay</button>`
        : `<div class="empty">${icon("battery", "ic")}<br>Chưa có pin gắn trên xe</div>`}</div>
      <div class="wallet-card"><div><div class="w-label">Tiền ví</div><div class="w-balance">${cnt("wal", state.wallet.wallet_balance_vnd || 0, { vnd: true })}</div>
        <div class="hero-chip" style="margin-top:6px">${icon("gift", "ic-xs")} Tiền thưởng: ${fmtVnd(state.wallet.bonus_balance_vnd || 0)}</div></div>
        <div class="w-row"><span class="small" style="opacity:.85">${esc(u.vehicle_plate || "—")}</span><button class="btn btn-sm" onclick="go('wallet')">${icon("wallet")} Quản lý ví</button></div></div>
    </div>
    <div class="quick-actions">
      <div class="qa" onclick="go('swap')"><div class="qa-ic b-green">${icon("qr")}</div>Quét QR</div>
      <div class="qa" onclick="go('stations')"><div class="qa-ic b-blue">${icon("pin")}</div>Tìm trạm</div>
      <div class="qa" onclick="go('rewards')"><div class="qa-ic b-violet">${icon("gift")}</div>Ưu đãi</div>
      <div class="qa" onclick="go('wallet')"><div class="qa-ic b-warn">${icon("wallet")}</div>Nạp ví</div>
    </div>
    ${homePromoStrip()}
    <div><div class="card-head"><h3>Thống kê</h3><span class="sub">${st.total_swaps || 0} lượt</span></div>
      <div class="green-stats">
        <div class="gstat"><div class="gs-ic b-green">${icon("bolt")}</div><b>${cnt("gkwh", st.total_kwh || 0, { dec: 1 })}</b><span>kWh</span></div>
        <div class="gstat"><div class="gs-ic b-blue">${icon("route")}</div><b>${cnt("gkm", st.green_km || 0)}</b><span>km xanh</span></div>
        <div class="gstat"><div class="gs-ic b-green">${icon("leaf")}</div><b>${cnt("gco2", st.co2_saved_kg || 0, { dec: 1 })}</b><span>kg CO₂</span></div>
        <div class="gstat"><div class="gs-ic b-warn">${icon("wallet")}</div><b>${fmtVnd(st.total_spent_vnd || 0).replace(" đ", "")}</b><span>đã chi</span></div>
      </div></div>
    <div class="grid-2">
      <div class="card"><div class="card-head"><h3>Trạm gần bạn</h3><button class="link-btn" onclick="go('stations')">Xem tất cả</button></div>
        ${sortedStations().slice(0, 2).map(stationItem).join('<div style="height:10px"></div>') || '<div class="empty">Chưa có trạm</div>'}</div>
      <div class="card"><div class="card-head"><h3>Đổi pin gần đây</h3><button class="link-btn" onclick="go('swap')">Lịch sử</button></div>
        ${recent.length ? `<div class="list">${recent.map(swapRow).join("")}</div>` : `<div class="empty">${icon("swap", "ic")}<br>Chưa có lượt đổi pin nào</div>`}</div>
    </div></div>`;
}

function adminHomePage() {
  const u = state.user, ov = state.adminOverview || {}, riders = ov.riders || [];
  const openAlerts = state.alerts.filter((a) => a.status === "OPEN");
  const faultSlots = state.stations.reduce((n, s) => n + s.slots.filter((x) => x.status === "FAULT" || x.status === "QUARANTINE").length, 0);
  const onlineCnt = state.stations.filter((s) => s.status === "ONLINE").length;
  const recent = (ov.recent_swaps || state.swaps).slice(0, 5);

  return `<div class="stack">
    <div class="home-greeting">
      <div class="hg-main">
        <div class="hg-eyebrow"><span>Quản trị hệ thống</span><span>· ${onlineCnt}/${state.stations.length} trạm hoạt động</span></div>
        <h2>Xin chào, ${esc(u.full_name)}</h2>
      </div>
      <div class="hg-side">
        ${openAlerts.length
          ? `<button class="btn btn-danger btn-sm" onclick="state.safetyTab='alerts';go('safety')">${icon("alert")} ${openAlerts.length} cảnh báo mở</button>`
          : `<span class="badge b-green">${icon("check")} Hệ thống ổn định</span>`}
        <button class="btn btn-primary" onclick="state.safetyTab='control';go('safety')">${icon("shield")} Điều khiển trạm</button>
      </div>
    </div>
    ${openAlerts.length ? `<div class="banner" style="background:var(--danger-soft);border-color:var(--danger)" onclick="state.safetyTab='alerts';go('safety')"><div class="bn-ic" style="background:var(--danger);color:#fff">${icon("alert")}</div>
      <div><b>Có ${openAlerts.length} cảnh báo cần xử lý${faultSlots ? ` (${faultSlots} ngăn lỗi)` : ""}</b><span>Nhấn để mở danh sách cảnh báo</span></div></div>` : ""}
    <div class="kpis">
      <div class="kpi"><span>Doanh thu</span><b style="color:var(--primary)">${cnt("rev", ov.total_revenue_vnd || 0, { vnd: true })}</b></div>
      <div class="kpi"><span>Lượt đổi pin</span><b>${cnt("swaps", ov.completed_swaps || 0)}</b></div>
      <div class="kpi"><span>Điện năng cấp</span><b>${cnt("kwh", ov.total_kwh || 0, { dec: 2, suffix: " kWh" })}</b></div>
      <div class="kpi"><span>Khách hàng</span><b>${cnt("riders", riders.length)}</b></div>
    </div>
    <div class="grid-2">
      <div class="card"><div class="card-head"><h3>Tình trạng các trạm</h3><button class="link-btn" onclick="state.safetyTab='control';go('safety')">Điều khiển tủ</button></div>
        <div class="stack" style="gap:10px">${state.stations.map((s) => {
          const faults = s.slots.filter((x) => x.status === "FAULT" || x.status === "QUARANTINE").length;
          return `<div class="station-item" onclick="state.adminStation='${s.station_code}';state.safetyTab='control';go('safety')">
            <div class="st-ic">${icon("cpu")}</div>
            <div class="st-main"><div class="st-name">${esc(s.station_code)} — ${esc(s.name)}</div>
              <div class="st-meta">${badge(s.status)}<span class="badge b-blue">${Number(s.max_charge_current_a || 14).toFixed(1)}A</span>
              <span class="badge ${s.buzzer_on ? "b-red" : "b-gray"}">Còi: ${s.buzzer_on ? "Kêu" : "Tắt"}</span>
              ${faults ? `<span class="badge b-warn">${faults} ngăn lỗi</span>` : ""}</div><div class="strip">${s.slots.map((x) => `<i class="${x.status}" title="Ngăn #${x.slot_number}: ${esc(VN[x.status] || x.status)}"></i>`).join("")}</div></div>
            <div class="st-dist"><b>${s.cabinet_temp_c.toFixed(1)}°C</b>${s.smoke_ppm.toFixed(0)} ppm</div></div>`;
        }).join("")}</div></div>
      <div class="card"><div class="card-head"><h3>Giao dịch đổi pin mới nhất</h3><button class="link-btn" onclick="go('customers')">Xem khách hàng</button></div>
        ${recent.length ? `<div class="list">${recent.map(swapRow).join("")}</div>` : `<div class="empty">${icon("swap", "ic")}<br>Chưa có phiên đổi pin nào trên hệ thống</div>`}</div>
    </div>
    ${adminAnalytics(ov)}
  </div>`;
}
/* ---------- Biểu đồ & hiệu ứng số (Admin NOC + dùng chung) ---------- */
function cnt(key, value, { dec = 0, vnd = false, suffix = "" } = {}) {
  const v = Number(value) || 0;
  const f = vnd ? fmtVnd(v) : v.toLocaleString("vi-VN", { minimumFractionDigits: dec, maximumFractionDigits: dec }) + suffix;
  return `<span data-count="${v}" data-key="${key}" data-dec="${dec}" data-vnd="${vnd ? 1 : 0}" data-suffix="${suffix}">${f}</span>`;
}
function animateCounts() {
  document.querySelectorAll("[data-count]").forEach((el) => {
    const to = parseFloat(el.dataset.count), key = el.dataset.key, dec = +el.dataset.dec, vnd = el.dataset.vnd === "1", suf = el.dataset.suffix || "";
    const fmt = (v) => (vnd ? fmtVnd(Math.round(v)) : Number(v).toLocaleString("vi-VN", { minimumFractionDigits: dec, maximumFractionDigits: dec }) + suf);
    const prev = state.countCache[key];
    state.countCache[key] = to;
    if (prev === to || isNaN(to)) { el.textContent = fmt(to); return; }
    const from = prev === undefined ? 0 : prev, t0 = performance.now(), dur = 900;
    const step = (now) => {
      const p = Math.min(1, (now - t0) / dur), e = 1 - Math.pow(1 - p, 3);
      el.textContent = fmt(from + (to - from) * e);
      if (p < 1 && el.isConnected) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  });
}
function donutSvg(parts, total, centerLabel) {
  const R = 52, C = 2 * Math.PI * R; let off = 0;
  const segs = parts.filter((p) => p.v > 0).map((p) => {
    const len = total ? (p.v / total) * C : 0, dash = Math.max(0, len - 4);
    const s = `<circle cx="70" cy="70" r="${R}" fill="none" stroke="${p.color}" stroke-width="15" stroke-linecap="round" stroke-dasharray="${dash} ${C - dash}" stroke-dashoffset="${-off}"/>`;
    off += len; return s;
  }).join("");
  return `<div class="donut"><svg viewBox="0 0 140 140"><circle cx="70" cy="70" r="${R}" fill="none" stroke="var(--surface-3)" stroke-width="15"/>${segs}</svg><div class="d-center"><div><b>${total}</b><span>${centerLabel}</span></div></div></div>`;
}
function adminAnalytics() {
  const counts = {};
  state.stations.forEach((s) => s.slots.forEach((x) => { counts[x.status] = (counts[x.status] || 0) + 1; }));
  const defs = [["READY", "Sẵn sàng", "#00875a"], ["CHARGING", "Đang sạc", "#0284c7"], ["EMPTY", "Trống", "#64748b"], ["RESERVED", "Giữ chỗ", "#d97706"], ["FAULT", "Lỗi BMS", "#ea580c"], ["QUARANTINE", "Cách ly", "#dc2626"]];
  const total = defs.reduce((a, [k]) => a + (counts[k] || 0), 0);
  return `<div class="analytics">
    <div class="card chart-card"><div class="card-head"><h3>Doanh thu 7 ngày gần nhất</h3><span class="sub">Từ các giao dịch đổi pin hoàn tất</span></div><canvas id="revChart"></canvas></div>
    <div class="card"><div class="card-head"><h3>Tình trạng ngăn pin toàn mạng</h3></div><div class="donut-wrap">${donutSvg(defs.map(([k, , c]) => ({ v: counts[k] || 0, color: c })), total, "ngăn pin")}
      <div class="legend">${defs.map(([k, l, c]) => `<div><i style="background:${c}"></i>${l}<b>${counts[k] || 0}</b></div>`).join("")}</div></div></div></div>`;
}
function revenueSeries() {
  const ov = state.adminOverview || {}, days = [], today = new Date();
  for (let i = 6; i >= 0; i--) {
    const d = new Date(today); d.setDate(d.getDate() - i);
    days.push({ date: d.toISOString().slice(0, 10), label: ["CN", "T2", "T3", "T4", "T5", "T6", "T7"][d.getDay()], v: 0 });
  }
  (ov.recent_swaps || []).filter((s) => s.state === "COMPLETED").forEach((s) => {
    const row = days.find((x) => x.date === (s.completed_at || s.created_at || "").slice(0, 10));
    if (row) row.v += Number(s.fee_vnd) || 0;
  });
  return days;
}
function drawRevenueChart() {
  const cv = $("revChart"); if (!cv) return;
  const data = revenueSeries(), dpr = window.devicePixelRatio || 1, w = cv.clientWidth, h = 220;
  cv.width = w * dpr; cv.height = h * dpr;
  const c = cv.getContext("2d"); c.scale(dpr, dpr);
  const cs = getComputedStyle(cv), muted = cs.getPropertyValue("--muted").trim(), border = cs.getPropertyValue("--border").trim(), prim = cs.getPropertyValue("--primary").trim() || "#00875a";
  const max = Math.max(1, ...data.map((d) => d.v)) * 1.3, L = 16, R = 16, T = 26, B = 30, iw = w - L - R, ih = h - T - B;
  const pts = data.map((d, i) => [L + (i / (data.length - 1)) * iw, T + ih * (1 - d.v / max)]);
  c.strokeStyle = border; c.lineWidth = 1;
  for (let i = 0; i <= 3; i++) { const y = T + (ih * i) / 3; c.beginPath(); c.moveTo(L, y); c.lineTo(w - R, y); c.stroke(); }
  const path = () => { c.beginPath(); c.moveTo(pts[0][0], pts[0][1]); for (let i = 1; i < pts.length; i++) { const [x0, y0] = pts[i - 1], [x1, y1] = pts[i], cx = (x0 + x1) / 2; c.bezierCurveTo(cx, y0, cx, y1, x1, y1); } };
  const g = c.createLinearGradient(0, T, 0, T + ih); g.addColorStop(0, prim + "40"); g.addColorStop(1, prim + "00");
  path(); c.lineTo(pts[pts.length - 1][0], T + ih); c.lineTo(pts[0][0], T + ih); c.closePath(); c.fillStyle = g; c.fill();
  path(); c.strokeStyle = prim; c.lineWidth = 2.5; c.lineJoin = "round"; c.lineCap = "round"; c.stroke();
  c.font = "600 11px 'Be Vietnam Pro', sans-serif"; c.textAlign = "center";
  data.forEach((d, i) => {
    const [x, y] = pts[i];
    c.fillStyle = muted; c.fillText(d.label, x, h - 10);
    if (d.v > 0) {
      c.beginPath(); c.arc(x, y, 5, 0, Math.PI * 2); c.fillStyle = prim; c.fill();
      c.beginPath(); c.arc(x, y, 2.2, 0, Math.PI * 2); c.fillStyle = "#fff"; c.fill();
      c.fillStyle = cs.getPropertyValue("--text").trim(); c.fillText(Math.round(d.v / 1000) + "k", x, y - 12);
    }
  });
  if (!data.some((d) => d.v > 0)) { c.fillStyle = muted; c.font = "500 12px 'Be Vietnam Pro', sans-serif"; c.fillText(w < 360 ? "Chưa có doanh thu 7 ngày qua" : "Chưa có doanh thu trong 7 ngày — hãy thử một phiên đổi pin!", w / 2, T + ih / 2 - 6); }
}
AFTER.home = () => { if (isAdmin()) drawRevenueChart(); };

function swapRow(s) {
  return `<div class="list-item"><div class="li-ic ${BADGE[s.state] || "b-gray"}">${icon("swap")}</div><div class="li-main"><div class="li-title">${esc(s.station_name || s.station_code)}</div>
    <div class="li-sub">${esc(s.session_code)} · ${fmtTime(s.created_at)} · ${s.auth_method}</div></div>
    <div class="li-end">${s.state === "COMPLETED" ? fmtVnd(s.fee_vnd) : badge(s.state)}<span>${s.state === "COMPLETED" ? fmtKwh(s.energy_delta_wh) : ""}</span></div></div>`;
}
function stationItem(s) {
  const d = distKm(s);
  return `<div class="station-item ${state.selectedStation === s.station_code && state.page === "stations" ? "active" : ""}" onclick="selectStation('${s.station_code}')">
    <div class="st-ic">${icon("bolt")}</div><div class="st-main"><div class="st-name">${esc(s.name)}</div><div class="st-addr">${esc(s.address)}</div>
    <div class="st-meta">${badge(s.status)}<span class="badge b-green">${readyCount(s)} đầy · ${emptyCount(s)} trống</span></div></div>
    <div class="st-dist"><b>${d.toFixed(1)}</b>km</div></div>`;
}

/* ---------------------------- TRẠM ---------------------------- */
async function selectStation(code) {
  state.selectedStation = code; state.page = "stations"; location.hash = "stations";
  try { state.history = (await apiFetch(`/api/telemetry/history?station_code=${encodeURIComponent(code)}&limit=40`)).history || []; } catch (_) {}
  renderChrome(); renderPage();
}
function mapSvg() {
  const sts = state.stations; if (!sts.length) return "";
  const lats = sts.map((s) => s.lat).concat(state.pos.lat), lngs = sts.map((s) => s.lng).concat(state.pos.lng);
  const minLa = Math.min(...lats) - 0.01, maxLa = Math.max(...lats) + 0.01, minLn = Math.min(...lngs) - 0.01, maxLn = Math.max(...lngs) + 0.01;
  const W = 640, H = 300, X = (ln) => ((ln - minLn) / (maxLn - minLn)) * W, Y = (la) => H - ((la - minLa) / (maxLa - minLa)) * H;
  const minor = [[0, 48, W, 56], [0, 126, W, 118], [0, 248, W, 236], [90, 0, 110, H], [270, 0, 250, H], [475, 0, 460, H]].map(([a, b, c, d]) => `<path d="M${a} ${b} L${c} ${d}" stroke="var(--border)" stroke-width="2.5" stroke-linecap="round"/>`).join("");
  const major = [[0, 88, W, 108], [0, 204, W, 186], [156, 0, 198, H], [392, 0, 348, H]].map(([a, b, c, d]) => `<path d="M${a} ${b} L${c} ${d}" stroke="var(--border-strong)" stroke-width="6.5" stroke-linecap="round"/>`).join("");
  const features = `<path d="M${W - 88} 0 Q${W - 52} 135 ${W - 32} ${H}" fill="none" stroke="var(--accent-soft)" stroke-width="26" stroke-linecap="round"/><ellipse cx="${W * 0.56}" cy="${H * 0.43}" rx="34" ry="20" fill="var(--accent-soft)" stroke="var(--border)" stroke-width="1"/><rect x="34" y="64" width="66" height="40" rx="8" fill="var(--primary-soft)" opacity="0.6"/>`;
  const pins = sts.map((s) => { const x = X(s.lng), y = Y(s.lat), col = s.status === "ONLINE" ? "#00875a" : s.status === "EMERGENCY" ? "#dc2626" : "#d97706", sel = s.station_code === state.selectedStation;
    return `<g class="map-pin" onclick="selectStation('${s.station_code}')"><circle class="ping" cx="${x}" cy="${y}" r="6" fill="${col}"/><circle class="pin-body" cx="${x}" cy="${y}" r="${sel ? 15 : 12}" fill="${col}" stroke="var(--surface-solid)" stroke-width="3"/>
      <text x="${x}" y="${y + 4}" text-anchor="middle" font-size="11.5" font-weight="700" font-family="JetBrains Mono, monospace" fill="#fff">${readyCount(s)}</text>
      <rect x="${x - 44}" y="${y - 36}" width="88" height="19" rx="5" fill="var(--surface-solid)" stroke="${sel ? col : "var(--border-strong)"}" stroke-width="1"/>
      <text x="${x}" y="${y - 23}" text-anchor="middle" font-size="10.5" font-weight="700" font-family="JetBrains Mono, monospace" fill="var(--text)">${esc(s.station_code)}</text></g>`; }).join("");
  const me = `<g><circle cx="${X(state.pos.lng)}" cy="${Y(state.pos.lat)}" r="16" fill="#0284c7" opacity=".18"/><circle cx="${X(state.pos.lng)}" cy="${Y(state.pos.lat)}" r="6.5" fill="#0284c7" stroke="var(--surface-solid)" stroke-width="2.5"/></g>`;
  return `<div class="map-wrap"><svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="xMidYMid slice"><rect width="${W}" height="${H}" fill="var(--surface-2)"/>${features}${minor}${major}${pins}${me}</svg></div>`;
}
PAGES.stations = () => {
  const st = stationOf(state.selectedStation) || state.stations[0];
  if (!st) return `<div class="empty">Đang tải danh sách trạm…</div>`;
  const rule = st.safety_rule || {};
  const admin = isAdmin();
  return `<div class="grid-2 wide-left"><div class="stack">
      <div class="card"><div class="card-head"><h3>Bản đồ mạng lưới</h3><button class="btn btn-sm btn-soft" onclick="locate()">${icon("nav")} Vị trí của tôi</button></div>${mapSvg()}
        <p class="small muted" style="margin:10px 0 0">● Trạm (số pin đầy) · ● Vị trí của bạn${state.pos.real ? "" : " (mặc định Hà Nội)"}</p></div>
      <div class="card"><div class="card-head"><div><h3>${esc(st.name)}</h3><div class="sub">${esc(st.address)}</div></div>${badge(st.status)}</div>
        <div class="row-between" style="margin-bottom:14px;flex-wrap:wrap"><div class="filter-chips"><span class="badge b-green">${readyCount(st)} pin đầy</span><span class="badge b-blue">${st.slots.filter((s) => s.status === "CHARGING").length} đang sạc</span><span class="badge b-gray">${emptyCount(st)} trống</span></div>
          <div style="display:flex;gap:8px;flex-wrap:wrap"><button class="btn btn-sm btn-ghost" onclick="toggleFav('${st.station_code}')" style="${isFav(st.station_code) ? "color:var(--danger)" : ""}">${icon("heart")} ${isFav(st.station_code) ? "Đã lưu" : "Lưu"}</button>
          <button class="btn btn-sm btn-ghost" onclick="openMaps('${st.station_code}')">${icon("nav")} Chỉ đường</button>
          ${admin
            ? `<button class="btn btn-sm btn-primary" onclick="state.adminStation='${st.station_code}';go('safety')">${icon("shield")} Điều khiển &amp; Sửa chữa</button>`
            : `<button class="btn btn-sm btn-primary" onclick="swapAt('${st.station_code}')">${icon("swap")} Đổi pin tại đây</button>`}
          </div></div>
        <div class="slots-grid">${st.slots.map(slotCard).join("")}</div></div>
      ${admin ? `<div class="card"><div class="card-head"><h3>Cảm biến thời gian thực</h3><span class="sub">Nhiệt độ tủ (°C) &amp; khói MQ-2</span></div><canvas id="telemetryChart" class="chart"></canvas></div>` : ""}
    </div>
    <div class="stack"><div class="card"><div class="card-head"><h3>Danh sách trạm</h3><span class="sub">Gần nhất trước</span></div><div class="stack" style="gap:10px">${sortedStations().map(stationItem).join("")}</div></div>
      <div class="card"><h3 style="margin-bottom:12px">${admin ? "Thông số kỹ thuật tủ" : "Thông tin &amp; Biểu phí"}</h3><div class="metric-list" style="grid-template-columns:1fr 1fr">
        ${admin ? `
          <div class="metric"><span>Nhiệt độ tủ</span><b>${st.cabinet_temp_c.toFixed(1)}°C</b></div><div class="metric"><span>Khói MQ-2</span><b>${st.smoke_ppm.toFixed(0)} ppm</b></div>
          <div class="metric"><span>Dòng sạc max</span><b>${Number(st.max_charge_current_a || 14).toFixed(1)} A</b></div><div class="metric"><span>Còi tủ</span><b>${st.buzzer_on ? "Đang kêu" : "Tắt"}</b></div>
          <div class="metric"><span>Quạt</span><b>${st.fan_on ? "Bật" : "Tắt"}</b></div><div class="metric"><span>Chữa cháy</span><b>${st.fire_suppression_on ? "Đã xả" : "Sẵn sàng"}</b></div>
        ` : `
          <div class="metric"><span>Khoảng cách</span><b>${distKm(st).toFixed(1)} km</b></div><div class="metric"><span>Giờ mở cửa</span><b>24/7</b></div>
        `}
        <div class="metric"><span>Phí mở tủ</span><b>${fmtVnd(rule.swap_base_fee_vnd)}</b></div><div class="metric"><span>Giá điện</span><b>${fmtVnd(rule.price_per_kwh_vnd)}/kWh</b></div></div></div></div></div>`;
};
AFTER.stations = () => { if (isAdmin()) drawChart(); };
function swapAt(code) { state.swapStation = code; go("swap"); }

/* ---------------------------- ĐỔI PIN ---------------------------- */
const SWAP_STEPS = [["Xác thực", "Quét QR / RFID"], ["Đặt pin cũ", "Ngăn trống mở"], ["Kiểm tra BMS", "Đo SoH & nhiệt"], ["Lấy pin đầy", "Mở ngăn pin mới"], ["Thanh toán", "Trừ ví tự động"]];
PAGES.swap = () => {
  const sw = state.activeSwap, b = state.activeBattery, sorted = sortedStations();
  const code = state.swapStation || (sorted.find((s) => s.status === "ONLINE" && readyCount(s) > 0 && emptyCount(s) > 0) || sorted[0] || {}).station_code || state.selectedStation;
  const st = stationOf(code), est = estimateFee(st);
  const noEmpty = !sw && st && emptyCount(st) === 0;
  const noReady = !sw && st && readyCount(st) === 0;
  const blocked = st && (st.status !== "ONLINE" || noEmpty || noReady);
  const blockMsg = !st ? ""
    : st.status !== "ONLINE" ? `⚠ Trạm đang <b>${esc(VN[st.status] || st.status)}</b>. Vui lòng chọn trạm khác.`
    : noEmpty ? "⚠ Trạm tạm hết ngăn trống. Vui lòng chọn trạm khác."
    : noReady ? "⚠ Trạm chưa có pin đầy đạt chuẩn. Vui lòng chọn trạm khác." : "";
  const active = sw ? ({ AWAITING_RETURN: 1, DISPENSING: 3 }[sw.state] ?? 0) : -1;
  const left = state.qr ? Math.max(0, state.qr.expires_at_epoch - Math.floor(Date.now() / 1000)) : 0;

  const availV = availableUserVouchers();
  const estDisc = est ? calcSwapDiscount(est.fee, state.selectedVoucher) : null;
  let dispCalc = null;
  if (sw && sw.state === "DISPENSING") {
    const swSt = stationOf(sw.station_code) || st;
    const rSw = (swSt && swSt.safety_rule) || { swap_base_fee_vnd: 10000, price_per_kwh_vnd: 5000 };
    const whSw = Math.max(0, ((Number(sw.dispense_soc || 95) - Number(sw.return_soc || 0)) / 100) * 1800);
    const baseSw = Math.round((rSw.swap_base_fee_vnd + (whSw / 1000) * rSw.price_per_kwh_vnd) / 100) * 100;
    dispCalc = calcSwapDiscount(baseSw, state.selectedVoucher);
  }
  const voucherSelectHtml = (availV.length || memberTierInfo().pct > 0) ? `
    <div style="margin-top:12px">
      <label class="field" style="margin-bottom:6px"><span>Mã giảm giá</span>
        <select class="select" onchange="pickSwapVoucher(this.value)">
          <option value="">${memberTierInfo().pct ? `Ưu đãi hạng (-${memberTierInfo().pct}%)` : "Không áp dụng mã"}</option>
          ${availV.map((v) => `<option value="${esc(v.code)}" ${state.selectedVoucher === v.code ? "selected" : ""}>${esc(v.code)} — ${esc(v.title)}</option>`).join("")}
        </select>
      </label>
    </div>` : "";

  const startCard = `<div class="card"><div class="card-head"><h3>Bắt đầu đổi pin</h3><span class="sub">QR / RFID</span></div>
    ${b ? `<div class="metric-list" style="grid-template-columns:repeat(3,1fr);margin-bottom:14px"><div class="metric"><span>Pin hiện tại</span><b>${b.soc.toFixed(0)}%</b></div><div class="metric"><span>SoH</span><b>${b.soh.toFixed(0)}%</b></div><div class="metric"><span>Mã pin</span><b style="font-size:12px">${esc(b.battery_uid)}</b></div></div>`
      : sw ? `<div class="hint-box">Pin <b>${esc(sw.returned_battery_uid || "")}</b> đang ở phiên <b>${esc(sw.session_code)}</b> — hoàn tất ở khung Tiến trình.</div>`
      : `<div class="hint-box warn">Tài khoản chưa có pin gắn xe. Hãy dùng tài khoản khách (vd. Khoa 0912345678).</div>`}
    <label class="field"><span>Chọn trạm</span><select class="select" id="swapStation" onchange="state.swapStation=this.value;state.qr=null;renderPage()">${sorted.map((s) => `<option value="${s.station_code}" ${s.station_code === code ? "selected" : ""}>${esc(s.name)} · ${distKm(s).toFixed(1)} km · ${readyCount(s)} đầy · ${emptyCount(s)} trống</option>`).join("")}</select></label>
    ${est ? `<div class="swap-pair"><div class="sp"><b>${b.soc.toFixed(0)}%</b><span>Pin cũ</span></div><div class="arrow">${icon("arrowRight")}</div><div class="sp"><b style="color:var(--primary)">${est.soc.toFixed(0)}%</b><span>Pin mới</span></div></div>
      <div class="estimate"><span>Ước tính ${est.kwh.toFixed(2)} kWh${estDisc && estDisc.totalDisc > 0 ? ` <span class="badge b-green">-${fmtVnd(estDisc.totalDisc)}</span>` : ""}</span>
      <b>${estDisc && estDisc.totalDisc > 0 ? `<s class="muted small" style="margin-right:6px;font-weight:500">${fmtVnd(est.fee)}</s>` : ""}≈ ${fmtVnd(estDisc ? estDisc.finalFee : est.fee)}</b></div>
      ${(!sw || sw.state !== "DISPENSING") ? voucherSelectHtml : ""}` : ""}
    ${state.qr ? `<div class="qr-card"><canvas id="qrCanvas" width="132" height="132"></canvas><div><div class="small muted">Hết hạn sau</div><div class="countdown" id="qrCountdown">${Math.floor(left / 60)}:${String(left % 60).padStart(2, "0")}</div><div class="qr-token">${esc(state.qr.qr_token)}</div></div></div>` : ""}
    ${blocked ? `<div class="hint-box warn">${blockMsg}</div>` : ""}
    <div class="ctl-grid mt"><button class="btn btn-ghost btn-lg" ${b && !state.swapBusy ? "" : "disabled"} onclick="genQr()">${icon("qr")} ${state.qr ? "Tạo mã mới" : "Tạo mã QR"}</button>
      <button class="btn btn-primary btn-lg" ${b && !sw && !blocked && !state.swapBusy ? "" : "disabled"} onclick="startSwap('QR')">${icon("bolt")} Quét &amp; bắt đầu</button></div>
    <p class="small muted" style="margin:10px 0 0">${window.__DEMO__ ? "Bấm <b>Quét &amp; bắt đầu</b> để đổi pin." : `Hoặc quẹt thẻ RFID <b>${esc(state.user.rfid_uid || "—")}</b> trên <a href="https://wokwi.com/projects/484569112219097089" target="_blank" rel="noopener" style="color:var(--primary)">Mạch Wokwi ESP32</a> hoặc <a href="/sim/" target="_blank" style="color:var(--primary)">Bàn mô phỏng (/sim/)</a>.`}</p></div>`;

  const progress = `<div class="card"><div class="card-head"><h3>Tiến trình</h3>${sw ? badge(sw.state) : '<span class="badge b-gray">Chưa có phiên</span>'}</div>
    <div class="stepper">${SWAP_STEPS.map(([t, d], i) => `<div class="step ${i < active ? "done" : i === active ? "active" : ""}"><div class="s-dot">${i < active ? icon("check") : i + 1}</div><div><b>${t}</b><span>${d}</span></div></div>`).join("")}</div>
    ${sw ? `<div class="hint-box mt"><b>${esc(sw.session_code)}</b> · ${esc(sw.station_code)} · ${sw.auth_method}<br>Trả <b>${esc(sw.returned_battery_uid)}</b> → #${sw.return_slot_number} · Nhận <b>${esc(sw.dispensed_battery_uid)}</b> ← #${sw.dispense_slot_number}</div>
      ${dispCalc ? `${voucherSelectHtml}<div class="estimate" style="margin:6px 0 12px"><span>${dispCalc.totalDisc > 0 ? `Giảm ${esc(dispCalc.label)} (-${fmtVnd(dispCalc.totalDisc)})` : "Thanh toán"}</span><b>${fmtVnd(dispCalc.finalFee)}</b></div>` : ""}
      <div class="ctl-grid">${sw.state === "AWAITING_RETURN" ? `<button class="btn btn-warn" ${state.swapBusy ? "disabled" : ""} onclick="stepReturn('${sw.session_code}')">Đặt pin cũ vào tủ</button><button class="btn btn-ghost" ${state.swapBusy ? "disabled" : ""} onclick="stepReturnFault('${sw.session_code}')">Thử pin cũ lỗi BMS</button><button class="btn btn-ghost" style="grid-column:1/-1" ${state.swapBusy ? "disabled" : ""} onclick="cancelSwap('${sw.session_code}')">Hủy phiên (hoàn tạm giữ)</button>`
        : sw.state === "DISPENSING" ? `<button class="btn btn-primary" style="grid-column:1/-1" ${state.swapBusy ? "disabled" : ""} onclick="stepDispense('${sw.session_code}')">Lấy pin đầy &amp; Thanh toán${dispCalc ? " (" + fmtVnd(dispCalc.finalFee) + ")" : ""}</button>` : ""}</div>`
      : `<div class="empty">${icon("qr", "ic")}<br>Bấm <b>Quét &amp; bắt đầu</b> để mở ngăn tủ</div>`}</div>`;

  return `<div class="stack"><div class="grid-2">${startCard}${progress}</div>
    <div class="card"><div class="card-head"><h3>Lịch sử đổi pin</h3><span class="sub">${state.swaps.length} phiên</span></div>
      ${state.swaps.length ? `<div class="table-wrap"><table><thead><tr><th>Mã phiên</th><th>Khách</th><th>Trạm</th><th>Cất pin → Lấy pin</th><th>SoC</th><th>Năng lượng</th><th>Phí</th><th>Trạng thái</th></tr></thead><tbody>${state.swaps.map((s) => `<tr><td><b>${esc(s.session_code)}</b></td><td>${esc(s.full_name)}</td><td>${esc(s.station_code)}</td>
        <td>${s.state === "REJECTED" ? `<span style="color:var(--danger)">Trả lại <b>${esc(s.returned_battery_uid || "-")}</b></span><br><span class="small muted">${esc(s.rejection_reason || "Lỗi BMS")}</span>` : `<b>${esc(s.returned_battery_uid || "-")}</b> → <b>${esc(s.dispensed_battery_uid || "-")}</b>`}</td>
        <td>${s.return_soc != null ? s.return_soc.toFixed(0) : "-"}% → ${s.dispense_soc != null ? s.dispense_soc.toFixed(0) : "-"}%</td><td>${fmtKwh(s.energy_delta_wh)}</td><td><b>${fmtVnd(s.fee_vnd)}</b></td><td>${badge(s.state)}</td></tr>`).join("")}</tbody></table></div>` : `<div class="empty">Chưa có lịch sử</div>`}</div></div>`;
};
AFTER.swap = () => {
  if (state.qr) drawQr(state.qr.qr_token);
  clearInterval(state.qrTimer);
  if (state.qr) state.qrTimer = setInterval(() => {
    const el = $("qrCountdown"); if (!el) return clearInterval(state.qrTimer);
    const left = Math.max(0, state.qr.expires_at_epoch - Math.floor(Date.now() / 1000));
    el.textContent = `${Math.floor(left / 60)}:${String(left % 60).padStart(2, "0")}`;
    if (left <= 0) { clearInterval(state.qrTimer); state.qr = null; toast("Mã QR đã hết hạn, hãy tạo mã mới", "warn"); renderPage(); }
  }, 1000);
};
/** QR minh họa (mẫu pixel sinh từ token). Mã thật chạy ở token SWAPQR-… do Tầng 2 ký HMAC. */
function drawQr(text) {
  const cv = $("qrCanvas"); if (!cv) return; const c = cv.getContext("2d"), n = 25, cell = Math.floor(cv.width / n);
  c.fillStyle = "#fff"; c.fillRect(0, 0, cv.width, cv.height);
  let h = 2166136261; for (const ch of text) { h ^= ch.charCodeAt(0); h = Math.imul(h, 16777619); }
  const finder = (ox, oy) => { c.fillStyle = "#0f172a"; c.fillRect(ox * cell, oy * cell, 7 * cell, 7 * cell); c.fillStyle = "#fff"; c.fillRect((ox + 1) * cell, (oy + 1) * cell, 5 * cell, 5 * cell); c.fillStyle = "#0f172a"; c.fillRect((ox + 2) * cell, (oy + 2) * cell, 3 * cell, 3 * cell); };
  finder(0, 0); finder(n - 7, 0); finder(0, n - 7); c.fillStyle = "#0f172a";
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { if ((x < 8 && y < 8) || (x >= n - 8 && y < 8) || (x < 8 && y >= n - 8)) continue; h = Math.imul(h ^ (x * 31 + y * 17 + 7), 16777619); if ((h >>> 7) & 1) c.fillRect(x * cell, y * cell, cell, cell); }
}
async function genQr() {
  try { state.qr = await post("/api/auth/qr-token", { station_code: $("swapStation").value }); renderPage(); toast("Đã tạo mã QR mới", "success"); } catch (e) { toast(e.message, "error"); }
}
async function startSwap() {
  if (state.swapBusy) return;
  state.swapBusy = true; renderPage();
  try {
    const code = $("swapStation").value;
    if (!state.qr || state.qr.station_code !== code) await genQr();
    if (!state.qr) return;
    const r = await post("/api/swaps/initiate", { station_code: code, auth_method: "QR", qr_token: state.qr.qr_token });
    state.qr = null; clearInterval(state.qrTimer); toast(`Đã mở Ngăn #${r.swap.return_slot_number} — hãy đặt pin cũ vào`, "success"); await refreshCore();
  } catch (e) { toast(e.message, "error"); }
  finally { state.swapBusy = false; renderPage(); }
}
function showRejectedModal(sw) {
  if (sw && sw.session_code) {
    if (state.lastRejectedCode === sw.session_code && $("modalRoot").innerHTML) return;
    state.lastRejectedCode = sw.session_code;
  }
  openModal(`<div class="modal-center"><div class="success-ic" style="background:var(--danger);color:#fff">${icon("alert")}</div>
    <h3>Pin trả lại không đạt yêu cầu</h3>
    <p class="muted" style="font-size:13.5px;line-height:1.55;margin-bottom:14px">Hệ thống BMS phát hiện <b>${esc(sw.rejection_reason || "pin lỗi")}</b> trên pin <b>${esc(sw.returned_battery_uid || "")}</b>.</p>
    <div style="text-align:left">
      <div class="receipt-row"><span>Trạng thái tủ</span><b>Đã mở cửa trả lại pin cũ</b></div>
      <div class="receipt-row"><span>Hoàn tiền tạm giữ</span><b style="color:var(--primary)">+${fmtVnd(sw.refunded_vnd || sw.deposit_vnd || 0)}</b></div>
    </div>
    <button class="btn btn-primary btn-block mt" onclick="closeModal()">Đã hiểu</button></div>`);
}
async function stepReturn(c) {
  if (state.swapBusy) return;
  state.swapBusy = true; renderPage();
  try {
    const r = await post(`/api/swaps/${c}/return`);
    if (r.swap && r.swap.state === "REJECTED") { await refreshCore(); showRejectedModal(r.swap); }
    else { toast("BMS đạt chuẩn, đã mở ngăn pin đầy", "success"); await refreshCore(); }
  } catch (e) { toast(e.message, "error"); }
  finally { state.swapBusy = false; renderPage(); }
}
async function stepReturnFault(c) {
  if (state.swapBusy) return;
  state.swapBusy = true; renderPage();
  try {
    const r = await post(`/api/swaps/${c}/return`, { measured_bms: { temp_c: 64.5, cell_delta_mv: 190, soh: 68, bms_status: "OVERTEMP" } });
    await refreshCore();
    if (r.swap && r.swap.state === "REJECTED") showRejectedModal(r.swap);
  } catch (e) { toast(e.message, "error"); }
  finally { state.swapBusy = false; renderPage(); }
}
async function stepDispense(c) {
  if (state.swapBusy) return;
  state.swapBusy = true; renderPage();
  try {
    const sw = state.activeSwap;
    let payload = {};
    if (sw) {
      const st = stationOf(sw.station_code);
      const r = (st && st.safety_rule) || { swap_base_fee_vnd: 10000, price_per_kwh_vnd: 5000 };
      const wh = Math.max(0, ((Number(sw.dispense_soc || 95) - Number(sw.return_soc || 0)) / 100) * 1800);
      const baseFee = Math.round((r.swap_base_fee_vnd + (wh / 1000) * r.price_per_kwh_vnd) / 100) * 100;
      const calc = calcSwapDiscount(baseFee, state.selectedVoucher);
      if (calc.totalDisc > 0) payload = { discount_vnd: calc.totalDisc, voucher_code: calc.label };
      const usedCode = calc.promo ? calc.promo.code : "";
      await post(`/api/swaps/${c}/dispense`, payload);
      if (usedCode) await markVoucherUsed(usedCode);
      state.selectedVoucher = "";
      saveLoyaltySelected("");
    } else {
      await post(`/api/swaps/${c}/dispense`);
    }
    await refreshCore();
  } catch (e) { toast(e.message, "error"); }
  finally { state.swapBusy = false; renderPage(); }
}
function cancelSwap(c) { confirmDialog("Hủy phiên đổi pin?", "Ngăn đã giữ chỗ sẽ được giải phóng.", "Hủy phiên", async () => { try { await post(`/api/swaps/${c}/cancel`); toast("Đã hủy phiên", "info"); await refreshCore(); } catch (e) { toast(e.message, "error"); } }, true); }
function showReceipt(s) {
  pushNotif({ type: "success", title: "Thanh toán thành công", body: `${fmtVnd(s.fee_vnd)} cho phiên ${s.session_code}` });
  const st = state.stats || {};
  openModal(`<div class="modal-center"><div class="success-ic">${icon("check")}</div><h3>Đổi pin thành công!</h3><p class="muted small">Hóa đơn điện tử · ${esc(s.session_code)}</p>
    <div class="receipt-total">${fmtVnd(s.fee_vnd)}</div>
    <div style="text-align:left"><div class="receipt-row"><span>Trạm</span><b>${esc(s.station_name || s.station_code)}</b></div><div class="receipt-row"><span>Pin cũ → pin mới</span><b>${s.return_soc != null ? s.return_soc.toFixed(0) : "-"}% → ${s.dispense_soc != null ? s.dispense_soc.toFixed(0) : "-"}%</b></div>
      <div class="receipt-row"><span>Năng lượng nạp</span><b>${fmtKwh(s.energy_delta_wh)}</b></div><div class="receipt-row"><span>CO₂ giảm thải (ước tính)</span><b style="color:var(--primary)">${((s.energy_delta_wh / 1000) * 0.8).toFixed(2)} kg</b></div>
      <div class="receipt-row"><span>Tiền ví còn lại</span><b>${fmtVnd(state.wallet.wallet_balance_vnd)}</b></div>
      <div class="receipt-row"><span>Tiền thưởng còn lại</span><b style="color:var(--primary)">${fmtVnd(state.wallet.bonus_balance_vnd || 0)}</b></div></div>
    <button class="btn btn-primary btn-lg btn-block mt" onclick="closeModal()">Hoàn tất</button></div>`);
}

/* ---------------------------- VÍ ---------------------------- */
const PAY = [["MOMO_QR", "Momo", "#d82d8b"], ["ZALOPAY", "ZaloPay", "#0068ff"], ["BANK_TRANSFER", "Ngân hàng", "#0f766e"], ["VISA_CARD", "Thẻ", "#1d4ed8"]];
const BANKS = ["Vietcombank", "Techcombank", "MB Bank", "BIDV", "VietinBank", "ACB", "VPBank", "TPBank"];
const KIND_LABEL = { WALLET: "Tiền ví", BONUS: "Tiền thưởng", MIXED: "Ví + Thưởng" };
PAGES.wallet = () => {
  const txs = state.wallet.transactions || [], daily = (state.stats && state.stats.daily_spending) || [], max = Math.max(1, ...daily.map((d) => d.spent_vnd));
  const dow = (d) => ["CN", "T2", "T3", "T4", "T5", "T6", "T7"][new Date(d + "T12:00:00Z").getUTCDay()];
  const walBal = state.wallet.wallet_balance_vnd || 0, bonusBal = state.wallet.bonus_balance_vnd || 0;
  return `<div class="stack">
    <div class="dual-wallets">
      <div class="wallet-card"><div><div class="w-label">Tiền ví</div><div class="w-balance">${cnt("wal", walBal, { vnd: true })}</div></div>
        <div class="w-row"><span class="small">${esc(state.user.full_name)}</span></div></div>
      <div class="bonus-card"><div><div class="w-label">Tiền thưởng</div><div class="w-balance">${cnt("bon", bonusBal, { vnd: true })}</div></div>
        <div class="w-row"><span class="small">${esc(state.user.vehicle_plate || "SmartSwapEV")}</span></div></div>
    </div>
    <div class="grid-2"><div class="stack">
      <div class="card"><div class="card-head"><h3>Nạp Tiền ví</h3></div>
        <div class="pay-methods">${PAY.map(([k, l, col]) => `<div class="pay-method ${state.payMethod === k ? "active" : ""}" onclick="state.payMethod='${k}';renderPage()"><div class="pm-logo" style="background:${col}">${l[0]}</div>${l}</div>`).join("")}</div>
        <div class="amount-grid">${[50000, 100000, 200000, 500000, 1000000].map((a) => `<button class="amount-opt" onclick="topup(${a})">+${(a / 1000).toLocaleString("vi-VN")}k</button>`).join("")}
          <button class="amount-opt" onclick="topupCustom()">Khác…</button></div>
        <p class="small muted" style="margin:0">Nạp trực tiếp vào Tiền ví.</p></div>
      <div class="card"><div class="card-head"><h3>Rút Tiền ví về ngân hàng</h3><span class="sub">Khả dụng: <b>${fmtVnd(walBal)}</b></span></div>
        <form onsubmit="doWithdraw(event)">
          <div class="grid-2" style="gap:10px">
            <label class="field"><span>Ngân hàng</span><select class="select" id="wdBank">${BANKS.map((b) => `<option value="${b}">${b}</option>`).join("")}</select></label>
            <label class="field"><span>Số tài khoản</span><div class="input-wrap"><input id="wdAcct" placeholder="VD: 1903686868" required></div></label>
          </div>
          <div class="grid-2" style="gap:10px">
            <label class="field"><span>Chủ tài khoản</span><div class="input-wrap"><input id="wdHolder" value="${esc(state.user.full_name)}" required></div></label>
            <label class="field"><span>Số tiền rút (≥ 10.000đ)</span><div class="input-wrap"><input id="wdAmt" type="number" min="10000" step="1000" placeholder="VD: 20000" required></div></label>
          </div>
          <p class="small muted" style="margin:0 0 10px">Chỉ rút từ <b>Tiền ví</b> (Tiền thưởng ${fmtVnd(bonusBal)} chỉ dùng đổi pin).</p>
          <button class="btn btn-primary btn-block" id="wdBtn">Rút về ngân hàng</button>
        </form></div>
    </div>
    <div class="stack"><div class="card"><div class="card-head"><h3>Chi tiêu 7 ngày</h3><span class="sub">${fmtVnd(daily.reduce((a, d) => a + d.spent_vnd, 0))}</span></div>
      <div class="bars">${daily.map((d) => `<div class="bar ${d.spent_vnd ? "" : "zero"}"><em>${d.spent_vnd ? Math.round(d.spent_vnd / 1000) + "k" : ""}</em><i style="height:${Math.max(3, (d.spent_vnd / max) * 100)}%"></i><span>${dow(d.date)}</span></div>`).join("")}</div></div>
      <div class="card"><h3 style="margin-bottom:10px">Biểu phí</h3>${(() => { const s = stationOf(state.selectedStation) || state.stations[0]; const r = s && s.safety_rule; return r ? `<div class="receipt-row"><span>Mở tủ</span><b>${fmtVnd(r.swap_base_fee_vnd)}</b></div><div class="receipt-row"><span>Giá điện</span><b>${fmtVnd(r.price_per_kwh_vnd)} / kWh</b></div><div class="receipt-row"><span>Pin</span><b>LFP 60V · 1,8 kWh</b></div><div class="receipt-row"><span>Ưu tiên trừ tiền</span><b>Thưởng trước, Ví sau</b></div>` : ""; })()}</div></div></div>
    <div class="card"><div class="card-head"><h3>Lịch sử giao dịch</h3><button class="btn btn-sm btn-ghost" onclick="exportCsv()">${icon("download")} Xuất CSV</button></div>
      ${txs.length ? `<div class="list">${txs.map((t) => `<div class="list-item"><div class="li-ic ${t.amount_vnd >= 0 ? "b-green" : "b-red"}">${icon(t.amount_vnd >= 0 ? "plus" : "swap")}</div><div class="li-main"><div class="li-title">${esc(t.description)}<span class="tx-kind">${esc(KIND_LABEL[t.balance_kind] || "Tiền ví")}</span></div><div class="li-sub">${esc(t.tx_code)} · ${esc(t.payment_method)} · ${fmtTime(t.created_at)}</div></div><div class="li-end ${t.amount_vnd >= 0 ? "amount-pos" : "amount-neg"}">${t.amount_vnd >= 0 ? "+" : ""}${fmtVnd(t.amount_vnd)}<span>Tổng ${fmtVnd(t.balance_after_vnd)}</span></div></div>`).join("")}</div>` : `<div class="empty">Chưa có giao dịch</div>`}</div></div>`;
};
async function topup(amount) {
  try { const r = await post("/api/wallet/topup", { amount_vnd: amount, payment_method: state.payMethod }); toast(`Nạp ${fmtVnd(amount)} vào Tiền ví. Số dư ví: ${fmtVnd(r.wallet_balance_vnd)}`, "success"); await refreshCore(); } catch (e) { toast(e.message, "error"); }
}
async function doWithdraw(ev) {
  ev.preventDefault();
  const btn = $("wdBtn"); if (btn) btn.disabled = true;
  try {
    const amt = parseInt($("wdAmt").value, 10) || 0;
    const r = await post("/api/wallet/withdraw", {
      bank_name: $("wdBank").value,
      account_number: $("wdAcct").value.trim(),
      account_holder: $("wdHolder").value.trim(),
      amount_vnd: amt,
    });
    toast(`Đã rút ${fmtVnd(amt)} về ${$("wdBank").value}. Tiền ví còn: ${fmtVnd(r.wallet_balance_vnd)}`, "success", 4500);
    await refreshCore();
  } catch (e) { toast(e.message, "error"); if (btn) btn.disabled = false; }
}
function topupCustom() {
  openModal(`<h3>Nhập số tiền nạp</h3><label class="field" style="margin-top:14px"><span>Số tiền (VND)</span><div class="input-wrap"><input id="customAmt" type="number" min="1000" step="1000" placeholder="VD: 150000"></div></label>
    <div class="row-between"><button class="btn btn-ghost" style="flex:1" onclick="closeModal()">Hủy</button><button class="btn btn-primary" style="flex:1" onclick="const v=parseInt($('customAmt').value,10);closeModal();if(v>0)topup(v)">Nạp tiền</button></div>`);
}
function exportCsv() {
  const rows = [["Mã GD", "Loại", "Số tiền", "Số dư sau", "Phương thức", "Nội dung", "Thời gian"], ...(state.wallet.transactions || []).map((t) => [t.tx_code, t.tx_type, t.amount_vnd, t.balance_after_vnd, t.payment_method, t.description, t.created_at])];
  const csv = "\ufeff" + rows.map((r) => r.map((c) => `"${String(c).replace(/"/g, '""')}"`).join(",")).join("\n");
  const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8" })); a.download = "smartswapev_giao_dich.csv"; a.click();
  toast("Đã xuất file CSV", "success");
}

/* ---------------------------- PIN & BMS ---------------------------- */
PAGES.battery = () => {
  const mine = state.activeBattery;
  if (!isAdmin()) {
    const range = mine ? Math.round((mine.soc / 100) * 1.8 * 33 * (mine.soh / 100)) : 0;
    const recentSwaps = state.swaps.slice(0, 5);
    return `<div class="stack">
      <div class="card"><div class="card-head"><h3>Pin trên xe</h3>${mine ? badge(mine.bms_status) : ""}</div>
        ${mine ? `<div class="battery-card">${gauge(mine.soc, batColor(mine.soc))}<div class="metric-list">
          <div class="metric"><span>Mã pin</span><b style="font-size:13px">${esc(mine.battery_uid)}</b></div>
          <div class="metric"><span>Quãng đường</span><b>~${range} km</b></div>
          <div class="metric"><span>SoH</span><b>${mine.soh.toFixed(1)}%</b></div>
          <div class="metric"><span>Điện áp</span><b>${mine.voltage_v.toFixed(1)} V</b></div>
          <div class="metric"><span>Nhiệt độ</span><b>${mine.temp_c.toFixed(1)}°C</b></div>
          <div class="metric"><span>Lệch cell ΔV</span><b>${mine.cell_delta_mv.toFixed(0)} mV</b></div>
        </div></div>
        <div class="hint-box mt">${mine.bms_status === "OK" ? "Pin ổn định. Nên đổi khi < 20%." : "BMS báo bất thường — hãy ghé trạm đổi pin mới."}</div>
        <button class="btn btn-primary btn-block mt" onclick="go('swap')">${icon("swap")} Tìm trạm &amp; Đổi pin</button>`
        : !state.user.battery_registered_once
          ? `<form onsubmit="registerMyBattery(event)" class="stack" style="gap:12px">
              <div class="hint-box warn">Tài khoản chưa liên kết mã số pin. Bạn được nhập <b>1 lần duy nhất</b> để hệ thống quản lý lịch sử viên pin.</div>
              <label class="field"><span>Mã số pin trên xe</span><div class="input-wrap">${icon("battery")}<input id="onceBatUid" placeholder="VD: BAT-LFP-101" minlength="4" maxlength="32" required style="text-transform:uppercase"></div></label>
              <button class="btn btn-primary btn-block">Xác nhận mã pin (1 lần)</button>
            </form>`
          : `<div class="empty">${icon("battery", "ic")}<br>Chưa gắn pin thuê bao</div>`}
      </div>
      <div class="card"><div class="card-head"><h3>Nhật ký đổi pin của bạn</h3><button class="link-btn" onclick="go('swap')">Chi tiết</button></div>
        ${recentSwaps.length ? `<div class="list">${recentSwaps.map(swapRow).join("")}</div>` : `<div class="empty">Chưa có lượt đổi pin nào</div>`}</div>
    </div>`;
  }

  const list = state.batteries, ok = list.filter((b) => b.bms_status === "OK").length, bad = list.length - ok;
  const avgSoh = list.length ? list.reduce((a, b) => a + b.soh, 0) / list.length : 0, charging = list.filter((b) => b.current_a > 1).length;
  const filtered = filterBatteries();
  return `<div class="stack"><div class="kpis"><div class="kpi"><span>Tổng số pin</span><b>${list.length}</b></div><div class="kpi"><span>Đạt chuẩn BMS</span><b style="color:var(--primary)">${ok}</b></div>
    <div class="kpi"><span>Cần sửa chữa</span><b style="color:${bad ? "var(--danger)" : "inherit"}">${bad}</b></div><div class="kpi"><span>SoH TB · đang sạc</span><b>${avgSoh.toFixed(0)}% · ${charging}</b></div></div>
    <div class="card"><div class="card-head"><div><h3>Danh sách pin &amp; Truy vết</h3><div class="sub" id="batCount">Hiển thị ${filtered.length}/${list.length} pin</div></div>
      <div class="table-toolbar">
        <div class="filter-chips">${[["ALL", "Tất cả"], ["USER", "Trên xe"], ["SLOT", "Trong tủ"], ["FAULT", "Lỗi BMS"]].map(([k, l]) => `<span class="chip ${state.batFilter === k ? "active" : ""}" onclick="setBatFilter('${k}')">${l}</span>`).join("")}</div>
        <input class="input search-input" id="batSearch" placeholder="Tìm mã pin, khách hàng, trạm…" value="${esc(state.batQuery)}" oninput="onBatSearch(this.value)">
      </div></div>
      <div class="table-wrap"><table><thead><tr><th>Mã pin</th><th>SoC</th><th>SoH</th><th>Điện áp / Nhiệt</th><th>Vị trí</th><th>Người dùng gần nhất</th><th>BMS</th><th>Thao tác</th></tr></thead><tbody id="batTbody">
      ${batteryTableRows(filtered)}</tbody></table></div></div></div>`;
};
function filterBatteries() {
  const q = (state.batQuery || "").trim().toLowerCase(), f = state.batFilter || "ALL";
  return (state.batteries || []).filter((b) => {
    if (f === "USER" && b.holder_type !== "USER") return false;
    if (f === "SLOT" && b.holder_type !== "SLOT") return false;
    if (f === "FAULT" && b.bms_status === "OK") return false;
    if (!q) return true;
    const hay = [b.battery_uid, b.station_code, b.holder_full_name, b.holder_username, b.last_user_full_name, b.last_user_phone, b.last_user_username].join(" ").toLowerCase();
    return hay.includes(q);
  });
}
function batteryTableRows(rows) {
  if (!rows.length) return `<tr><td colspan="8" style="text-align:center;padding:24px" class="muted">Không có pin phù hợp bộ lọc</td></tr>`;
  return rows.map((b) => `<tr><td><b>${esc(b.battery_uid)}</b></td><td><span class="mini-bar"><i style="width:${b.soc}%"></i></span>${b.soc.toFixed(0)}%</td><td>${b.soh.toFixed(0)}%</td><td>${b.voltage_v.toFixed(1)}V · ${b.temp_c.toFixed(1)}°C</td>
    <td>${b.holder_type === "SLOT" ? `${esc(b.station_code || "")} #${b.slot_number || ""}` : b.holder_type === "USER" ? "Xe: " + esc(b.holder_full_name || b.holder_username) : "Kho dự phòng"}</td>
    <td>${b.last_user_full_name ? `<b>${esc(b.last_user_full_name)}</b><br><span class="small muted">${esc(b.last_user_phone || b.last_user_username || "")}</span>` : '<span class="muted small">—</span>'}</td>
    <td>${badge(b.bms_status)}</td>
    <td style="white-space:nowrap"><button class="btn btn-sm btn-ghost" onclick="showBatteryHistory('${esc(b.battery_uid)}')">Lịch sử</button>${b.holder_type === "SLOT" && b.bms_status !== "OK" ? ` <button class="btn btn-sm btn-primary" onclick="repairSlot('${esc(b.station_code)}', ${b.slot_number})">Sửa</button>` : ""}</td></tr>`).join("");
}
function setBatFilter(f) { state.batFilter = f; renderPage(); }
function onBatSearch(val) {
  state.batQuery = val;
  const rows = filterBatteries();
  if ($("batTbody")) $("batTbody").innerHTML = batteryTableRows(rows);
  if ($("batCount")) $("batCount").textContent = `Hiển thị ${rows.length}/${(state.batteries || []).length} pin`;
}
async function registerMyBattery(ev) {
  ev.preventDefault();
  try {
    const res = await post("/api/users/me/battery", { battery_uid: $("onceBatUid").value });
    toast(`Đã liên kết pin ${res.battery.battery_uid} với tài khoản!`, "success");
    await refreshCore();
  } catch (e) { toast(e.message, "error"); }
}
async function showBatteryHistory(uid) {
  try {
    const res = await apiFetch(`/api/batteries/${encodeURIComponent(uid)}/history`);
    const bat = res.battery || {}, hist = res.history || [];
    openModal(`<h3>Truy vết lịch sử pin ${esc(bat.battery_uid || uid)}</h3>
      <p class="small muted" style="margin:4px 0 14px">SoC ${Number(bat.soc || 0).toFixed(0)}% · SoH ${Number(bat.soh || 0).toFixed(0)}% · ${esc(VN[bat.bms_status] || bat.bms_status || "OK")}</p>
      ${hist.length ? `<div class="list" style="max-height:360px;overflow:auto">${hist.map((h) => `<div class="list-item"><div class="li-ic ${h.action === "REJECTED_RETURN" ? "b-red" : h.action === "DISPENSED" ? "b-green" : "b-blue"}">${icon(h.action === "REJECTED_RETURN" ? "alert" : "swap")}</div>
        <div class="li-main"><div class="li-title">${esc(VN[h.action] || h.action)} · ${esc(h.user_full_name || "Hệ thống")} ${h.user_phone ? `(${esc(h.user_phone)})` : ""}</div>
        <div class="li-sub">${h.station_code ? `${esc(h.station_code)} #${h.slot_number || ""} · ` : ""}${h.session_code ? `${esc(h.session_code)} · ` : ""}${fmtTime(h.created_at)}</div>
        ${h.note ? `<div class="small muted">${esc(h.note)}</div>` : ""}</div></div>`).join("")}</div>`
      : `<div class="empty">Chưa có lịch sử luân chuyển.</div>`}
      <button class="btn btn-primary btn-block mt" onclick="closeModal()">Đóng</button>`);
  } catch (e) { toast(e.message, "error"); }
}

/* ---------------------------- VẬN HÀNH & CẢNH BÁO (ADMIN) ---------------------------- */
function setSafetyTab(tab) { state.safetyTab = tab; renderPage(); }
function selectAdminSlot(n) {
  state.adminSlot = n;
  if ($("adSlot")) $("adSlot").value = n;
  document.querySelectorAll(".sp-tile").forEach((el) => el.classList.toggle("active", +el.dataset.slot === n));
  document.querySelectorAll("[data-slot-num]").forEach((el) => { el.textContent = "#" + n; });
}
const AUDIT_KEY_VN = {
  station_code: "Trạm", slot_number: "Ngăn", fee_vnd: "Phí", base_fee_vnd: "Phí gốc", discount_vnd: "Giảm",
  amount_vnd: "Số tiền", balance_kind: "Loại ví", bank_name: "Ngân hàng", reason: "Lý do",
  returned_battery_uid: "Pin trả", dispensed_battery_uid: "Pin lấy", battery_uid: "Mã pin",
  auth_method: "Xác thực", voucher_code: "Mã ưu đãi", action: "Lệnh", current_a: "Dòng sạc",
  scenario: "Kịch bản", status: "Trạng thái", rating: "Đánh giá", title: "Tiêu đề",
  deleted_count: "Số TK đã xóa", usernames: "Tài khoản",
};
function formatAuditDetail(detail) {
  if (!detail || typeof detail !== "object") return "—";
  const parts = Object.entries(detail).filter(([, v]) => v !== null && v !== undefined && v !== "").slice(0, 4).map(([k, v]) => {
    const label = AUDIT_KEY_VN[k] || k;
    const val = k.endsWith("_vnd") ? fmtVnd(v) : k === "rating" ? `${v}★` : k === "current_a" ? `${v}A` : k === "slot_number" ? `#${v}` : String(v);
    return `${label}: <b>${esc(val)}</b>`;
  });
  return parts.length ? parts.join(" · ") : "—";
}
function sensorCard({ label, ic, value, unit, min, max, warn, crit, dir, dec = 1 }) {
  const lvl = lvlOf(value, warn, crit, dir);
  const pct = Math.max(4, Math.min(100, ((value - min) / Math.max(1, max - min)) * 100));
  const barCol = lvl === 2 ? "var(--danger)" : lvl === 1 ? "var(--warn)" : "var(--primary)";
  const threshTxt = dir === "high" ? `Cảnh báo ≥ ${warn}${unit} · Nguy hiểm ≥ ${crit}${unit}` : `Cảnh báo ≤ ${warn}${unit} · Nguy hiểm ≤ ${crit}${unit}`;
  return `<div class="sensor-item lvl${lvl}">
    <div class="row-between"><span class="si-lbl">${icon(ic, "ic-xs")} ${label}</span><span class="badge ${LVL_CLS[lvl]}">${LVL_NAME[lvl]}</span></div>
    <div class="si-val">${Number(value).toFixed(dec)}<small>${unit}</small></div>
    <div class="sensor-bar"><i style="width:${pct}%;background:${barCol}"></i></div>
    <div class="small muted">${threshTxt}</div>
  </div>`;
}
PAGES.safety = () => {
  if (!isAdmin()) return `<div class="empty">Khu vực chỉ dành cho tài khoản quản trị.</div>`;
  const st = stationOf(curCode()) || state.stations[0];
  if (!st) return `<div class="empty">Đang tải dữ liệu trạm…</div>`;
  if (!state.adminStation) state.adminStation = st.station_code;

  const m = stationMetrics(st), r = m.rule;
  const tw = r.max_temp_warn || 48, tc = r.max_temp_crit || 60, hotT = m.hot ? m.hot.slot_temp_c : m.cab;
  const sensors = [
    { label: "Nhiệt độ tủ", ic: "thermo", value: m.cab, unit: "°C", min: 15, max: Math.max(80, tc + 15), warn: tw, crit: tc, dir: "high" },
    { label: `Ngăn nóng nhất${m.hot ? " (#" + m.hot.slot_number + ")" : ""}`, ic: "thermo", value: hotT, unit: "°C", min: 15, max: Math.max(80, tc + 15), warn: tw, crit: tc, dir: "high" },
    { label: "Khói MQ-2", ic: "smoke", value: m.smoke, unit: " ppm", min: 0, max: Math.max(600, (r.max_smoke_crit || 380) + 150), warn: r.max_smoke_warn || 200, crit: r.max_smoke_crit || 380, dir: "high", dec: 0 },
    { label: `Lệch áp cell${m.wide ? " (#" + m.wide.slot_number + ")" : ""}`, ic: "cpu", value: m.wide ? m.wide.cell_delta_mv : 0, unit: " mV", min: 0, max: (r.max_cell_delta_mv || 120) * 1.8, warn: Math.round((r.max_cell_delta_mv || 120) * 0.6), crit: r.max_cell_delta_mv || 120, dir: "high", dec: 0 },
    { label: `SoH thấp nhất${m.lowSoh ? " (#" + m.lowSoh.slot_number + ")" : ""}`, ic: "battery", value: m.lowSoh ? m.lowSoh.soh : 100, unit: "%", min: 50, max: 100, warn: (r.min_soh_healthy || 75) + 8, crit: r.min_soh_healthy || 75, dir: "low", dec: 0 },
    { label: "Dòng sạc cài đặt", ic: "bolt", value: m.curA, unit: " A", min: 0, max: 30, warn: 16, crit: 22, dir: "high", dec: 1 },
  ];
  const lv = sensors.map((s) => lvlOf(s.value, s.warn, s.crit, s.dir));
  const overall = Math.max(0, ...lv, st.status === "EMERGENCY" ? 2 : 0);
  const recs = buildRecs(m); window.__recs = recs;

  const open = state.alerts.filter((a) => a.status === "OPEN").length;
  const tab = state.safetyTab || "alerts";
  const f = state.alertFilter, alerts = state.alerts.filter((a) => f === "ALL" || a.status === f);
  const alertsHtml = alerts.length ? alerts.map((a) => `<div class="alert-item ${a.severity} ${a.status}"><div class="al-main"><div class="row-between"><div style="display:flex;gap:6px">${badge(a.severity)}${badge(a.status)}</div><span class="small muted">${fmtTime(a.created_at)}</span></div>
    <div class="al-msg">${esc(a.message)}</div><div class="small muted">${esc(a.station_code)}${a.slot_number ? " · Ngăn #" + a.slot_number : ""}${a.battery_uid ? " · Pin " + esc(a.battery_uid) : ""}${a.last_user_full_name ? ` · Khách gần nhất: ${esc(a.last_user_full_name)} (${esc(a.last_user_phone || "")})` : ""}</div></div>
    <div class="al-actions">${a.status === "OPEN" ? `<button class="btn btn-sm btn-warn" onclick="alertAct(${a.id},'ack')">Xác nhận</button>` : ""}
    ${a.status !== "RESOLVED" && a.slot_number ? `<button class="btn btn-sm btn-soft" onclick="repairSlot('${esc(a.station_code)}', ${a.slot_number})">Sửa ngăn #${a.slot_number}</button>` : ""}
    ${a.status !== "RESOLVED" ? `<button class="btn btn-sm btn-primary" onclick="alertAct(${a.id},'resolve')">Đã xử lý</button>` : ""}</div></div>`).join("") : `<div class="empty">${icon("shield", "ic")}<br>Không có cảnh báo nào</div>`;

  const selSlot = Math.max(1, Math.min(6, state.adminSlot || 1));
  const curA = state.chargeSliderVal != null ? state.chargeSliderVal : Number(st.max_charge_current_a || 14.0);
  const isMaint = st.status === "MAINTENANCE", buzzerOn = !!st.buzzer_on, fanOn = !!st.fan_on;
  const field = (id, label, val, step) => `<label class="field"><span>${label}</span><input class="input" id="${id}" type="number" step="${step}" value="${val ?? ""}"></label>`;

  let bodyHtml = "";
  if (tab === "alerts") {
    bodyHtml = `<div class="stack">
      <div class="card"><div class="card-head"><div><h3>Cảnh báo hệ thống</h3><div class="sub">${open} cảnh báo đang chờ xử lý</div></div>
        <div style="display:flex;gap:8px;flex-wrap:wrap"><div class="filter-chips">${[["OPEN", "Mới"], ["ACKNOWLEDGED", "Đã xác nhận"], ["RESOLVED", "Đã xử lý"], ["ALL", "Tất cả"]].map(([k, l]) => `<span class="chip ${f === k ? "active" : ""}" onclick="state.alertFilter='${k}';renderPage()">${l}</span>`).join("")}</div>
          <button class="btn btn-sm btn-ghost" onclick="state.alarmSound=!state.alarmSound;renderPage()">${icon("bell")} ${state.alarmSound ? "Còi web: Bật" : "Còi web: Tắt"}</button></div></div>${alertsHtml}</div>
      ${incidentPanel()}
      ${noticeComposer()}
    </div>`;
  } else if (tab === "control") {
    bodyHtml = `<input type="hidden" id="adStation" value="${esc(st.station_code)}"><input type="hidden" id="adSlot" value="${selSlot}">
      <div class="grid-2">
        <div class="card"><div class="card-head"><div><h3>Điều khiển ${esc(st.station_code)}</h3><div class="sub">Chọn ngăn bên dưới rồi bấm lệnh thao tác</div></div><div class="row" style="gap:8px;align-items:center"><a class="btn btn-sm btn-ghost" href="https://wokwi.com/projects/484569112219097089" target="_blank" rel="noopener">Mạch Wokwi</a><a class="btn btn-sm btn-ghost" href="/sim/" target="_blank" rel="noopener">Mở Bàn Phần cứng (/sim)</a>${badge(st.status)}</div></div>
          <div class="actuator-strip">
            <span class="badge b-blue">Dòng sạc: <b>${Number(st.max_charge_current_a || 14).toFixed(1)}A</b></span>
            <span class="badge ${buzzerOn ? "b-red" : "b-gray"}">Còi tủ: ${buzzerOn ? "Đang kêu" : "Tắt"}</span>
            <span class="badge ${fanOn ? "b-blue" : "b-gray"}">Quạt: ${fanOn ? "Bật" : "Tắt"}</span>
            <span class="badge ${st.fire_suppression_on ? "b-red" : "b-gray"}">Dập cháy: ${st.fire_suppression_on ? "Đang xả" : "Sẵn sàng"}</span>
          </div>
          <div class="ctl-group"><div class="ctl-group-title">1. Chọn ngăn tủ thao tác</div>
            <div class="slot-picker">${st.slots.map((s) => `<button type="button" class="sp-tile ${s.status} ${s.slot_number === selSlot ? "active" : ""}" data-slot="${s.slot_number}" onclick="selectAdminSlot(${s.slot_number})">
              <div class="row-between"><b>#${s.slot_number}</b>${badge(s.status)}</div>
              <div class="sp-meta">${s.battery_uid ? `${Number(s.soc || 0).toFixed(0)}% · ${Number(s.slot_temp_c || 0).toFixed(1)}°C` : "Ngăn trống"}</div>
            </button>`).join("")}</div>
          </div>
          <div class="ctl-group"><div class="ctl-group-title">2. Thao tác Ngăn <span data-slot-num>#${selSlot}</span></div>
            <div class="ctl-grid">
              <button class="btn btn-ghost" onclick="adminCtl('UNLOCK_SLOT')">Mở khóa</button>
              <button class="btn btn-ghost" onclick="adminCtl('LOCK_SLOT')">Đóng khóa</button>
              <button class="btn btn-soft" onclick="adminCtl('SET_CHARGER',{charger_on:true})">Bật sạc</button>
              <button class="btn btn-warn" onclick="adminCtl('SET_CHARGER',{charger_on:false})">Ngắt sạc</button>
              <button class="btn btn-primary" onclick="adminCtl('REPAIR_SLOT')">${icon("check")} Sửa &amp; khôi phục</button>
              <button class="btn btn-ghost" onclick="adminCtl('QUARANTINE_SLOT')">Cách ly ngăn</button>
            </div>
          </div>
          <div class="ctl-group"><div class="ctl-group-title">3. Dòng sạc toàn tủ</div>
            <div class="slider-box" style="margin-bottom:0">
              <div class="row-between"><span class="small muted">Giới hạn dòng sạc (2–25A)</span><b id="curAmpLabel" style="color:var(--primary);font-family:var(--mono);font-size:15px">${curA.toFixed(1)} A</b></div>
              <input type="range" id="chargeRange" min="2" max="25" step="0.5" value="${curA}" oninput="state.chargeSliderVal=parseFloat(this.value);$('curAmpLabel').textContent=state.chargeSliderVal.toFixed(1)+' A'">
              <div class="row-between" style="flex-wrap:wrap;gap:8px">
                <div class="preset-row">${[[5, "5A Chậm"], [10, "10A Chuẩn"], [14, "14A Mặc định"], [20, "20A Nhanh"]].map(([v, l]) => `<button type="button" class="preset-btn ${Math.abs(curA - v) < 0.1 ? "active" : ""}" onclick="setAmpPreset(${v})">${l}</button>`).join("")}</div>
                <button class="btn btn-sm btn-primary" onclick="applyChargeCurrent()">Áp dụng</button>
              </div>
            </div>
          </div>
          <div class="ctl-danger-zone"><div class="ctl-group-title">4. Điều khiển toàn trạm &amp; Khẩn cấp</div>
            <div class="ctl-grid">
              <button class="btn ${buzzerOn ? "btn-ghost" : "btn-warn"}" onclick="adminCtl('SET_BUZZER',{buzzer_on:${!buzzerOn}})">${icon("bell")} ${buzzerOn ? "Tắt còi tủ" : "Bật còi tủ"}</button>
              <button class="btn btn-ghost" onclick="adminCtl('SET_FAN',{fan_on:${!fanOn}})">${icon("fan")} ${fanOn ? "Tắt quạt" : "Bật quạt"}</button>
              <button class="btn ${isMaint ? "btn-soft" : "btn-warn"}" onclick="adminCtl('SET_MAINTENANCE',{active:${!isMaint}})">${isMaint ? "Mở lại trạm" : "Bảo trì trạm"}</button>
              <button class="btn btn-danger" onclick="adminConfirm('TRIGGER_FIRE_SUPPRESSION',{active:true})">Xả dập cháy</button>
              <button class="btn btn-primary" style="grid-column:1/-1" onclick="adminCtl('RESET_ALARM')">Reset báo động &amp; Khôi phục toàn trạm</button>
            </div>
          </div>
        </div>
        <div class="stack">
          <div class="card"><div class="card-head"><h3>Thông số cảm biến — ${esc(st.station_code)}</h3><span class="sub">Đang sạc ${m.charging}/6 ngăn · Đề xuất ${recCurrent(m)}A</span></div>
            <div class="sensor-grid">${sensors.map(sensorCard).join("")}</div>
          </div>
          <div class="card"><div class="card-head"><h3>Đề xuất xử lý</h3><span class="sub">${recs.length} đề xuất</span></div>
            ${recs.length ? recs.map((x, i) => `<div class="rec-card S${x.sev}"><div class="rc-head"><span class="rc-ic">${icon(x.ic)}</span><b>${x.title}</b></div><p>${x.why}</p>
              <div class="rc-actions"><button class="btn btn-sm ${x.auto.cls}" onclick="recAct(${i},'auto')">${icon("bolt")} ${x.auto.label}</button></div>
              ${x.fallback.length ? `<div class="rc-fb"><span>Hoặc thao tác khác:</span>${x.fallback.map((f2, j) => `<button class="btn btn-sm ${f2.cls}" onclick="recAct(${i},${j})">${f2.label}</button>`).join("")}</div>` : ""}</div>`).join("")
              : `<div class="empty" style="padding:18px 12px">${icon("shield", "ic")}<br>Các chỉ số ổn định, chưa cần can thiệp</div>`}
            <div class="rec-tools"><button class="btn btn-sm btn-ghost" onclick="cutAll()">${icon("bolt")} Ngắt sạc toàn tủ</button><button class="btn btn-sm btn-ghost" onclick="sx('SET_BUZZER',1,{buzzer_on:false},'Đã tắt còi')">${icon("bell")} Tắt còi</button></div>
          </div>
        </div>
      </div>`;
  } else if (tab === "scenarios") {
    bodyHtml = `<div class="stack">
      <div class="card"><div class="card-head"><div><h3>Mô phỏng phần cứng (Kiểm thử / Demo)</h3><div class="sub">Áp dụng trên trạm <b>${esc(st.station_code)}</b> để kiểm tra phản ứng cảnh báo</div></div>
        <div class="demo-sim"><a class="btn btn-sm btn-ghost" href="https://wokwi.com/projects/484569112219097089" target="_blank" rel="noopener">Mạch Wokwi</a><a class="btn btn-sm btn-ghost" href="/sim/" target="_blank" rel="noopener">Mở Bàn Phần cứng (/sim)</a><button class="btn btn-sm btn-danger" onclick="demoSim('thermal_runaway')">${icon("siren")} Cháy pin</button><button class="btn btn-sm btn-warn" onclick="demoSim('bms_fault')">${icon("alert")} Lệch cell</button><button class="btn btn-sm btn-ghost" onclick="demoSim('wifi_loss')">Mất mạng</button><button class="btn btn-sm btn-soft" onclick="demoSim('normal')">${icon("check")} Về bình thường</button></div></div>
      </div>
      <div class="card"><div class="card-head"><div><h3>Quy trình xử lý sự cố chuẩn</h3><div class="sub">Chọn kịch bản để hệ thống tự động thực hiện hoặc xem từng bước hướng dẫn</div></div></div>
        <div class="scn-grid">${SAFETY_SCENARIOS.map((sc) => `<div class="scn-card L${sc.lvl} ${sc.id === "runaway" ? "worst" : ""}">
          <div class="scn-head"><span class="rc-ic">${icon(sc.ic)}</span><div><b>${sc.title}</b><div class="small muted">${sc.sign}</div></div><span class="badge ${sc.id === "runaway" ? "b-red" : sc.lvl === 2 ? "b-warn" : "b-blue"}">${sc.tag}</span></div>
          <div class="scn-risk">${sc.risk}</div>
          <div class="auto-box"><div class="ab-title">${icon("bolt")} Tự động thực hiện:</div><ul>${(PB_AUTO[sc.id] || []).map((s) => `<li>${s}</li>`).join("")}</ul>
            <button class="btn btn-block ${sc.lvl === 2 ? "btn-danger" : "btn-primary"}" onclick="activatePlaybook('${sc.id}')">${icon("siren")} Kích hoạt quy trình</button></div>
          <details class="inc-log"><summary>Xem ${sc.steps.length} bước &amp; nút thao tác lẻ</summary>
            <ol style="margin:8px 0">${sc.steps.map((s) => `<li>${s}</li>`).join("")}</ol>
            <div class="rc-actions">${sc.acts.map((a, i) => `<button class="btn btn-sm ${a[2] || "btn-ghost"}" onclick="scnAct('${sc.id}',${i})">${a[0]}</button>`).join("")}</div>
          </details>
        </div>`).join("")}</div>
      </div>
    </div>`;
  } else {
    bodyHtml = `<div class="stack">
      <div class="card"><div class="card-head"><div><h3>Ngưỡng an toàn &amp; Đơn giá — ${esc(st.station_code)}</h3><div class="sub">Thay đổi áp dụng ngay cho cảm biến và tính tiền đổi pin</div></div></div>
        <form onsubmit="saveRules(event)"><div class="rules-grid">
          ${field("rTW", "Nhiệt cảnh báo (°C)", r.max_temp_warn, 0.5)}${field("rTC", "Nhiệt khẩn cấp (°C)", r.max_temp_crit, 0.5)}${field("rSW", "Khói cảnh báo (ppm)", r.max_smoke_warn, 5)}${field("rSC", "Khói khẩn cấp (ppm)", r.max_smoke_crit, 5)}
          ${field("rSoh", "SoH tối thiểu (%)", r.min_soh_healthy, 1)}${field("rDv", "Lệch cell tối đa (mV)", r.max_cell_delta_mv, 5)}${field("rFee", "Phí mở tủ (VND)", r.swap_base_fee_vnd, 500)}${field("rKwh", "Giá điện (VND/kWh)", r.price_per_kwh_vnd, 500)}</div>
          <button class="btn btn-primary" style="margin-top:4px">Lưu cấu hình</button></form>
      </div>
      <div class="card"><div class="card-head"><h3>Nhật ký hoạt động</h3><span class="sub">${state.auditLogs.length} bản ghi gần nhất</span></div>
        <div class="table-wrap"><table class="compact"><thead><tr><th>Thời gian</th><th>Người thực hiện</th><th>Hành động</th><th>Đối tượng</th><th>Chi tiết</th></tr></thead><tbody>
        ${state.auditLogs.map((l) => `<tr><td>${fmtTime(l.created_at)}</td><td><b>${esc(l.actor_username)}</b></td><td><span class="badge b-gray">${esc(l.action)}</span></td><td>${esc(l.target_type)}:${esc(l.target_id)}</td><td style="white-space:normal;max-width:360px">${formatAuditDetail(l.detail)}</td></tr>`).join("")}
        </tbody></table></div>
      </div>
    </div>`;
  }

  return `<div class="stack">
    <div class="admin-station-bar">
      <div class="asb-left">${state.stations.map((s) => `<button type="button" class="stn-pill ${s.station_code === st.station_code ? "active" : ""}" onclick="pickStation('${s.station_code}')">
        <b>${esc(s.station_code)}</b><span>${s.cabinet_temp_c.toFixed(1)}°C</span>${badge(s.status)}</button>`).join("")}</div>
      <div class="asb-right"><span class="badge ${LVL_CLS[overall]}">${LVL_NAME[overall]}</span>
        ${overall > 0 ? `<button class="btn btn-sm btn-primary" onclick="applyAllRecs()">${icon("bolt")} Áp dụng đề xuất</button>` : ""}</div>
    </div>
    <div class="admin-tabs">
      <button class="admin-tab ${tab === "alerts" ? "active" : ""}" onclick="setSafetyTab('alerts')">${icon("bell")} Cảnh báo &amp; Sự cố${open ? `<span class="tab-badge">${open}</span>` : ""}</button>
      <button class="admin-tab ${tab === "control" ? "active" : ""}" onclick="setSafetyTab('control')">${icon("cpu")} Điều khiển tủ</button>
      <button class="admin-tab ${tab === "scenarios" ? "active" : ""}" onclick="setSafetyTab('scenarios')">${icon("siren")} Kịch bản &amp; Thử nghiệm</button>
      <button class="admin-tab ${tab === "settings" ? "active" : ""}" onclick="setSafetyTab('settings')">${icon("shield")} Cấu hình &amp; Nhật ký</button>
    </div>
    ${bodyHtml}
  </div>`;
};
/* =====================================================================
   TRUNG TÂM AN TOÀN: mức an toàn (từ - đến) · thực tế hiện tại · đề xuất xử lý · kịch bản sự cố
   Ghi chú: "Safety Interlock", "Master Cut-off", "Safety Latch", "Còi cấp 1/2"... là tên gọi
   mô phỏng cho đồ án, ánh xạ về các lệnh thật của Backend (SET_CHARGER, QUARANTINE_SLOT, ...).
   ===================================================================== */
const LVL_NAME = ["AN TOÀN", "CẢNH BÁO", "NGUY HIỂM"];
const LVL_CLS = ["b-green", "b-warn", "b-red"];
function lvlOf(v, warn, crit, dir) {
  if (dir === "high") return v >= crit ? 2 : v >= warn ? 1 : 0;
  return v <= crit ? 2 : v <= warn ? 1 : 0;
}
function stationMetrics(st) {
  const occ = st.slots.filter((s) => s.battery_uid);
  const by = (k, desc) => occ.slice().sort((a, b) => (desc ? b[k] - a[k] : a[k] - b[k]))[0];
  return { st, rule: st.safety_rule || {}, cab: st.cabinet_temp_c, smoke: st.smoke_ppm, hot: by("slot_temp_c", true), lowSoh: by("soh", false), wide: by("cell_delta_mv", true), curA: Number(st.max_charge_current_a || 14), charging: st.slots.filter((s) => s.charger_on).length };
}
function recCurrent(m) {
  const T = Math.max(m.cab, m.hot ? m.hot.slot_temp_c : 0), warn = m.rule.max_temp_warn || 48, crit = m.rule.max_temp_crit || 60;
  if (T >= crit) return 0; if (T >= warn) return 6; if (T >= warn - 8) return 10; if (T >= warn - 16) return 14; return 20;
}
function zoneRow({ label, ic, value, unit, min, max, warn, crit, dir, dec = 1, note = "" }) {
  const lvl = lvlOf(value, warn, crit, dir);
  const p = (v) => Math.max(0, Math.min(100, ((v - min) / (max - min)) * 100));
  const pw = p(warn), pc = p(crit);
  const bg = dir === "high"
    ? `linear-gradient(90deg,#10b981 0 ${pw}%,#f59e0b ${pw}% ${pc}%,#dc2626 ${pc}% 100%)`
    : `linear-gradient(90deg,#dc2626 0 ${pc}%,#f59e0b ${pc}% ${pw}%,#10b981 ${pw}% 100%)`;
  const rng = dir === "high"
    ? `<span class="z0">An toàn &lt; ${warn}${unit}</span><span class="z1">Cảnh báo ${warn} – ${crit}${unit}</span><span class="z2">Nguy hiểm ≥ ${crit}${unit}</span>`
    : `<span class="z0">An toàn &gt; ${warn}${unit}</span><span class="z1">Cảnh báo ${crit} – ${warn}${unit}</span><span class="z2">Nguy hiểm ≤ ${crit}${unit}</span>`;
  return `<div class="zone-row lvl${lvl}"><div class="zr-head"><div class="zr-title">${icon(ic)} ${label}</div>
    <div class="zr-now"><span class="muted small">Thực tế</span> <b>${Number(value).toFixed(dec)}${unit}</b> <span class="badge ${LVL_CLS[lvl]}">${LVL_NAME[lvl]}</span></div></div>
    <div class="zone-bar" style="background:${bg}"><i class="zone-tick" style="left:${pw}%"></i><i class="zone-tick" style="left:${pc}%"></i><i class="zone-marker" style="left:${p(value)}%"><em>${Number(value).toFixed(dec)}</em></i></div>
    <div class="zr-legend">${rng}</div>${note ? `<div class="zr-note">${note}</div>` : ""}</div>`;
}
const curCode = () => state.adminStation || state.selectedStation;
async function sx(action, slot, extra = {}, msg) {
  try { await post(`/api/stations/${curCode()}/control`, { action, slot_number: slot || 1, ...extra }); toast(msg || `Đã thực thi: ${action}`, "success"); await refreshCore(); } catch (e) { toast(e.message, "error"); }
}
async function cutAll() {
  const st = stationOf(curCode()); if (!st) return;
  try {
    for (const s of st.slots.filter((x) => x.charger_on)) await post(`/api/stations/${curCode()}/control`, { action: "SET_CHARGER", slot_number: s.slot_number, charger_on: false });
    toast("Master Cut-off: đã ngắt dòng điện sạc toàn tủ", "success"); await refreshCore();
  } catch (e) { toast(e.message, "error"); }
}
function pickStation(code) { state.adminStation = code; state.chargeSliderVal = null; renderPage(); }
function buildRecs(m) {
  const r = m.rule, recs = [], n = m.hot ? m.hot.slot_number : 1, st = m.st;
  const T = Math.max(m.cab, m.hot ? m.hot.slot_temp_c : 0), tl = lvlOf(T, r.max_temp_warn, r.max_temp_crit, "high"), target = recCurrent(m);
  const A = (label, run, cls = "btn-ghost") => ({ label, run, cls });
  // 1. Nhiệt độ
  if (tl === 2) recs.push({ sev: 2, ic: "thermo", title: `Quá nhiệt nghiêm trọng (${T.toFixed(1)}°C)`, why: "Nguy cơ thermal runaway. Không thể tự giảm → phải ngắt nguồn và cách ly ngay.",
    auto: A("Khóa liên động: ngắt dòng + cách ly ngăn #" + n, async () => { await cutAll(); await sx("QUARANTINE_SLOT", n); }, "btn-danger"),
    fallback: [A("Xả dập cháy", () => sx("TRIGGER_FIRE_SUPPRESSION", n, { active: true }), "btn-danger"), A("Còi cấp 2 (khẩn cấp)", () => sx("SET_BUZZER", n, { buzzer_on: true }, "Đã bật còi cấp 2"), "btn-warn")] });
  else if (tl === 1) recs.push({ sev: 1, ic: "thermo", title: `Nhiệt độ cao (${T.toFixed(1)}°C)`, why: `Giảm dòng sạc xuống ${target}A và bật quạt để hạ nhiệt. Nếu sau ~5 phút không giảm: ngắt sạc ngăn nóng nhất.`,
    auto: A(`Tự động giảm dòng sạc → ${target}A + bật quạt`, async () => { await sx("SET_CHARGE_CURRENT", n, { current_a: target }); await sx("SET_FAN", n, { fan_on: true }); }, "btn-warn"),
    fallback: [A("Còi cấp 1 (cảnh báo)", () => sx("SET_BUZZER", n, { buzzer_on: true }, "Đã bật còi cấp 1")), A(`Ngắt sạc ngăn #${n}`, () => sx("SET_CHARGER", n, { charger_on: false }), "btn-warn")] });
  else if (target > m.curA) recs.push({ sev: 0, ic: "bolt", title: "Có thể TĂNG dòng sạc", why: `Nhiệt độ ${T.toFixed(1)}°C còn rất thấp → an toàn để nâng dòng từ ${m.curA}A lên ${target}A (sạc nhanh hơn, phục vụ nhiều khách).`, auto: A(`Tăng dòng sạc → ${target}A`, () => sx("SET_CHARGE_CURRENT", n, { current_a: target }), "btn-primary"), fallback: [] });
  else if (target < m.curA) recs.push({ sev: 1, ic: "bolt", title: "Nên GIẢM dòng sạc", why: `Nhiệt độ ${T.toFixed(1)}°C đang tiến gần ngưỡng → giảm dòng từ ${m.curA}A xuống ${target}A để phòng ngừa.`, auto: A(`Giảm dòng sạc → ${target}A`, () => sx("SET_CHARGE_CURRENT", n, { current_a: target }), "btn-warn"), fallback: [] });
  // 2. Khói
  const sl = lvlOf(m.smoke, r.max_smoke_warn, r.max_smoke_crit, "high");
  if (sl === 2) recs.push({ sev: 2, ic: "smoke", title: `Khói nguy hiểm (${m.smoke.toFixed(0)} ppm)`, why: "Khả năng pin đang cháy âm ỉ. Ngắt toàn bộ sạc, bật quạt hút, xả dập cháy.", auto: A("Master Cut-off + Xả dập cháy", async () => { await cutAll(); await sx("TRIGGER_FIRE_SUPPRESSION", n, { active: true }); }, "btn-danger"), fallback: [A("Còi cấp 2", () => sx("SET_BUZZER", n, { buzzer_on: true }, "Đã bật còi cấp 2"), "btn-warn")] });
  else if (sl === 1) recs.push({ sev: 1, ic: "smoke", title: `Phát hiện khói nhẹ (${m.smoke.toFixed(0)} ppm)`, why: "Bật quạt hút để loãng khói; nếu không giảm thì báo còi và ngắt sạc.", auto: A("Bật quạt hút khói", () => sx("SET_FAN", n, { fan_on: true }), "btn-warn"), fallback: [A("Còi cấp 1", () => sx("SET_BUZZER", n, { buzzer_on: true }, "Đã bật còi cấp 1")), A("Master Cut-off", cutAll, "btn-warn")] });
  // 3. BMS
  const wl = m.wide ? lvlOf(m.wide.cell_delta_mv, r.max_cell_delta_mv * 0.6, r.max_cell_delta_mv, "high") : 0;
  if (wl > 0) recs.push({ sev: wl, ic: "cpu", title: `Lệch cell ${m.wide.cell_delta_mv.toFixed(0)} mV tại ngăn #${m.wide.slot_number}`, why: "Pin mất cân bằng → không sạc, không cấp cho khách. Cách ly rồi gửi kỹ thuật viên kiểm tra.", auto: A(`Cách ly ngăn #${m.wide.slot_number}`, () => sx("QUARANTINE_SLOT", m.wide.slot_number), wl === 2 ? "btn-danger" : "btn-warn"), fallback: [A("Sửa & khôi phục (sau kiểm tra)", () => sx("REPAIR_SLOT", m.wide.slot_number), "btn-primary")] });
  const hl = m.lowSoh ? lvlOf(m.lowSoh.soh, r.min_soh_healthy + 8, r.min_soh_healthy, "low") : 0;
  if (hl > 0) recs.push({ sev: hl, ic: "battery", title: `SoH thấp ${m.lowSoh.soh.toFixed(0)}% tại ngăn #${m.lowSoh.slot_number}`, why: "Pin xuống cấp → loại khỏi danh sách cấp phát, thay pin dự phòng.", auto: A(`Loại pin #${m.lowSoh.slot_number} khỏi cấp phát`, () => sx("QUARANTINE_SLOT", m.lowSoh.slot_number), "btn-warn"), fallback: [] });
  // 4. Quá dòng cài đặt
  if (m.curA > 22) recs.push({ sev: 2, ic: "bolt", title: `Dòng sạc cài đặt quá cao (${m.curA}A)`, why: "Vượt ngưỡng an toàn của pin LFP 60V 30Ah.", auto: A("Đặt về 14A", () => sx("SET_CHARGE_CURRENT", n, { current_a: 14 }), "btn-warn"), fallback: [] });
  // 5. Trạng thái trạm
  if (st.status === "EMERGENCY") recs.push({ sev: 2, ic: "alert", title: "Trạm đang ở chế độ KHẨN CẤP", why: "Khách không thể đổi pin. Sau khi đã kiểm tra hiện trường và nhiệt độ đã nguội mới được reset.", auto: A("Reset báo động (khi đã an toàn)", () => sx("RESET_ALARM", n), "btn-primary"), fallback: [A(`Mở chốt an toàn ngăn #${n} (Safety Latch)`, () => sx("UNLOCK_SLOT", n, {}, "Đã mở chốt an toàn — chỉ kỹ thuật viên thao tác"), "btn-warn")] });
  if (st.status === "OFFLINE") recs.push({ sev: 1, ic: "alert", title: "Trạm mất kết nối", why: "Edge Fail-safe tại tủ vẫn tự bảo vệ. Kiểm tra nguồn/4G; chuyển bảo trì để chặn khách trong lúc chờ.", auto: A("Chuyển trạm sang Bảo trì", () => sx("SET_MAINTENANCE", n, { active: true }), "btn-warn"), fallback: [] });
  recs.sort((a, b) => b.sev - a.sev);
  return recs;
}
async function recAct(i, j) {
  const rec = (window.__recs || [])[i]; if (!rec) return;
  const a = j === "auto" ? rec.auto : rec.fallback[j]; if (a) await a.run();
}
async function applyAllRecs() {
  const recs = (window.__recs || []).filter((r) => r.sev > 0);
  if (!recs.length) return toast("Không có đề xuất cần xử lý — trạm đang an toàn", "info");
  for (const r of recs) await r.auto.run();
  toast(`Đã áp dụng ${recs.length} đề xuất tự động`, "success");
}
const SAFETY_SCENARIOS = [
  { id: "heat", lvl: 1, tag: "Trung bình", ic: "thermo", title: "Pin nóng dần khi sạc", sign: "Nhiệt ngăn/tủ vào vùng cảnh báo, quạt chạy liên tục.", risk: "Nếu bỏ qua có thể leo lên ngưỡng nguy hiểm trong 10–15 phút.",
    steps: ["Giảm dòng sạc xuống 6A (Smart Throttle).", "Bật quạt tủ, báo còi cấp 1 cho nhân viên trực.", "Theo dõi 5 phút: nếu < 45°C thì tăng dòng lại dần.", "Nếu vẫn tăng: ngắt sạc ngăn nóng nhất và cách ly."],
    acts: [["Giảm 6A", (m) => sx("SET_CHARGE_CURRENT", m.n, { current_a: 6 })], ["Bật quạt", (m) => sx("SET_FAN", m.n, { fan_on: true })], ["Còi cấp 1", (m) => sx("SET_BUZZER", m.n, { buzzer_on: true }, "Đã bật còi cấp 1")], ["Ngắt sạc ngăn nóng", (m) => sx("SET_CHARGER", m.n, { charger_on: false })]] },
  { id: "cell", lvl: 1, tag: "Trung bình", ic: "cpu", title: "Pin lệch cell / SoH thấp", sign: "BMS báo ΔV vượt ngưỡng hoặc SoH dưới mức tối thiểu.", risk: "Pin yếu cấp cho khách sẽ sụt áp, nguy cơ quá nhiệt.",
    steps: ["Ngắt sạc ngăn, đặt trạng thái Cách ly (không cấp cho khách).", "Thông báo kỹ thuật viên kiểm tra pin tại chỗ.", "Sau khi sửa/cân bằng cell: Sửa & khôi phục ngăn.", "Thay pin dự phòng từ kho nếu pin không phục hồi."],
    acts: [["Cách ly ngăn", (m) => sx("QUARANTINE_SLOT", m.n)], ["Sửa & khôi phục", (m) => sx("REPAIR_SLOT", m.n)]] },
  { id: "offline", lvl: 1, tag: "Trung bình", ic: "alert", title: "Trạm mất kết nối mạng", sign: "Không nhận telemetry > 15 giây, cảnh báo STATION_OFFLINE.", risk: "Không giám sát được, nhưng Edge Fail-safe vẫn tự ngắt sạc khi quá nhiệt/khói.",
    steps: ["Chuyển trạm sang Bảo trì để chặn khách đổi pin.", "Kiểm tra nguồn điện, WiFi/4G, khởi động lại ESP32.", "Khi kết nối lại: kiểm tra log, nhấn Reset báo động."],
    acts: [["Chuyển bảo trì", (m) => sx("SET_MAINTENANCE", m.n, { active: true })], ["Mở lại hoạt động", (m) => sx("SET_MAINTENANCE", m.n, { active: false })]] },
  { id: "customer", lvl: 1, tag: "Trung bình", ic: "wallet", title: "Khách gặp lỗi giữa phiên đổi pin", sign: "Ngăn kẹt, trừ tiền nhưng chưa lấy được pin, hoặc pin nhận bị lỗi.", risk: "Mất uy tín, khiếu nại.",
    steps: ["Mở chốt an toàn ngăn để khách lấy pin (chỉ khi ngăn nguội).", "Cách ly ngăn lỗi sau khi lấy pin.", "Vào Khách hàng & Doanh thu → Cộng/Hoàn tiền cho khách kèm lý do."],
    acts: [["Mở chốt an toàn ngăn", (m) => sx("UNLOCK_SLOT", m.n, {}, "Đã mở chốt an toàn")], ["Mở trang Hoàn tiền", () => go("customers")]] },
  { id: "smoke", lvl: 2, tag: "Nặng", ic: "smoke", title: "Phát hiện khói trong tủ", sign: "MQ-2 vượt ngưỡng khói; ít khi kèm nhiệt độ tăng.", risk: "Pin cháy âm ỉ hoặc chập điện — có thể thành cháy thật.",
    steps: ["Bật quạt hút tối đa, còi cấp 2.", "Master Cut-off: ngắt dòng sạc toàn tủ.", "Chuyển bảo trì để chặn khách, cử người ra hiện trường (giữ khoảng cách).", "Xác định ngăn nguồn khói, cách ly ngăn đó."],
    acts: [["Bật quạt", (m) => sx("SET_FAN", m.n, { fan_on: true })], ["Còi cấp 2", (m) => sx("SET_BUZZER", m.n, { buzzer_on: true }, "Đã bật còi cấp 2")], ["Master Cut-off", () => cutAll()], ["Chuyển bảo trì", (m) => sx("SET_MAINTENANCE", m.n, { active: true })], ["Cách ly ngăn", (m) => sx("QUARANTINE_SLOT", m.n)]] },
  { id: "runaway", lvl: 2, tag: "Tồi tệ nhất", ic: "siren", title: "Thermal runaway — cháy lan", sign: "Nhiệt ngăn ≥ ngưỡng nguy hiểm, khói dày, trạm tự chuyển KHẨN CẤP.", risk: "Cháy nổ pin, lan sang các ngăn kế bên, nguy hiểm tính mạng.",
    steps: ["Edge Fail-safe tự ngắt sạc + bật quạt + xả dập cháy + còi (không cần mạng).", "Admin xác nhận cảnh báo, giữ trạm ở trạng thái KHẨN CẤP (chặn khách).", "TUYỆT ĐỐI KHÔNG mở ngăn đang cháy; sơ tán người xung quanh ≥ 10 m, gọi 114.", "Chỉ mở chốt an toàn khi nhiệt ngăn < 45°C để lấy pin ra khu cách ly.", "Sau sự cố: kiểm tra ngăn kế bên, lập biên bản, rồi mới Reset báo động."],
    acts: [["Xả dập cháy", (m) => sx("TRIGGER_FIRE_SUPPRESSION", m.n, { active: true }), "btn-danger"], ["Master Cut-off", () => cutAll(), "btn-warn"], ["Cách ly ngăn nóng", (m) => sx("QUARANTINE_SLOT", m.n), "btn-warn"], ["Mở chốt an toàn (khi đã nguội)", (m) => sx("UNLOCK_SLOT", m.n, {}, "Đã mở chốt an toàn — chỉ kỹ thuật viên thao tác")], ["Reset sau sự cố", (m) => sx("RESET_ALARM", m.n)]] },
];
const PB_AUTO = {
  heat: ["Giảm dòng sạc xuống 6A", "Bật quạt tản nhiệt", "Bật còi cấp 1", "Tạo cảnh báo & gửi thông báo cho Admin"],
  cell: ["Ngắt sạc & cách ly ngăn lỗi (không cấp cho khách)", "Tạo cảnh báo & gửi thông báo cho Admin"],
  offline: ["Chuyển trạm sang Bảo trì (chặn khách)", "Gửi thông báo tới tất cả khách hàng", "Tạo cảnh báo cho Admin"],
  customer: ["Mở chốt an toàn ngăn để khách lấy pin", "Tạo cảnh báo & ghi nhật ký", "Gợi ý hoàn tiền cho khách"],
  smoke: ["Bật quạt hút tối đa + còi cấp 2", "Master Cut-off: ngắt sạc toàn tủ", "Chuyển bảo trì — chặn khách", "Cảnh báo NGHIÊM TRỌNG + thông báo tới khách"],
  runaway: ["Master Cut-off: ngắt sạc toàn tủ", "Cách ly ngăn đang nóng nhất", "Xả dập cháy + quạt + còi, trạm KHẨN CẤP", "Cảnh báo NGHIÊM TRỌNG + thông báo khẩn tới khách"],
};
async function activatePlaybook(id) {
  const sc = SAFETY_SCENARIOS.find((s) => s.id === id); if (!sc) return;
  const run = async () => {
    try {
      const r = await post(`/api/stations/${curCode()}/playbook`, { playbook: id });
      await refreshCore(); showPlaybookResult(r);
    } catch (e) { toast(e.message, "error"); }
  };
  if (sc.lvl === 2) confirmDialog(`Kích hoạt kịch bản "${sc.title}"?`, `Hệ thống sẽ tự động ${PB_AUTO[id].slice(0, 3).join("; ").toLowerCase()}… và gửi cảnh báo. Dùng khi sự cố là thật.`, "Kích hoạt ngay", run, true);
  else run();
}
function showPlaybookResult(r) {
  const sev = r.playbook.severity === "CRITICAL";
  window.__pbAlertId = r.alert && r.alert.id;
  openModal(`<div class="modal-center"><div class="success-ic" style="${sev ? "background:var(--danger);color:#fff" : ""}">${icon(sev ? "siren" : "check")}</div>
    <h3>Đã kích hoạt: ${esc(r.playbook.title)}</h3><p class="muted small">${esc(curCode())} · Ngăn #${r.slot_number} · ${sev ? "Mức NGHIÊM TRỌNG" : "Mức CẢNH BÁO"}</p></div>
    <div class="pb-sec"><b>Đã tự động cài đặt</b><ul>${r.steps_done.map((s) => `<li>${esc(s)}</li>`).join("")}</ul></div>
    <div class="pb-sec"><b>Đã báo động &amp; gửi thông báo</b><ul><li>Cảnh báo #${r.alert ? r.alert.id : "-"} (${esc(r.alert ? r.alert.severity : "")}) đã ghi vào Trung tâm cảnh báo &amp; Nhật ký</li>
      <li>${r.notice_sent ? `Thông báo đã gửi tới khách hàng: “${esc(r.notice_sent.title)}”` : "Không cần thông báo khách hàng cho kịch bản này"}</li></ul></div>
    <div class="pb-sec warn"><b>Hướng giải quyết tiếp theo</b><ol>${r.resolution.map((s) => `<li>${esc(s)}</li>`).join("")}</ol></div>
    ${incidentChoice(r)}<div class="row-between" style="margin-top:14px"><button class="btn btn-ghost" style="flex:1" onclick="closeModal()">Đóng</button>
      <button class="btn btn-primary" style="flex:1" onclick="resolvePlaybookAlert()">Đánh dấu đã xử lý</button></div>`);
}
async function resolvePlaybookAlert() {
  try { if (window.__pbAlertId) await post(`/api/alerts/${window.__pbAlertId}/resolve`); closeModal(); toast("Đã đánh dấu sự cố đã xử lý", "success"); await refreshCore(); } catch (e) { toast(e.message, "error"); }
}
/* ---------- Trung tâm xử lý sự cố: tự xử lý từng bước hoặc bật Tự động giải quyết ---------- */
function incidentChoice(r) {
  const inc = r.incident; if (!inc) return "";
  return `<div class="pb-choice"><b>Chọn cách giải quyết (${inc.steps.length} bước)</b>
    <div class="row-between" style="margin-top:10px;gap:8px"><button class="btn btn-ghost" style="flex:1" onclick="closeModal();document.getElementById('incidentPanel')&&document.getElementById('incidentPanel').scrollIntoView({behavior:'smooth',block:'start'})">Tự xử lý từng bước</button>
      <button class="btn btn-primary" style="flex:1" onclick="closeModal();toggleIncAuto(${inc.id}, true)">${icon("bolt")} Tự động giải quyết</button></div>
    <div class="small muted" style="margin-top:8px">Trạng thái hiện tại: Tự động giải quyết <b>${inc.auto_mode ? "ĐANG BẬT" : "TẮT"}</b> — có thể bật/tắt bất cứ lúc nào trong Trung tâm xử lý sự cố.</div></div>`;
}
function incidentCard(inc) {
  const total = inc.steps.length, done = inc.steps.filter((s) => s.done).length, pct = Math.round((done / total) * 100);
  const sevCls = inc.severity === "CRITICAL" ? "b-red" : "b-warn";
  const steps = inc.steps.map((s, i) => {
    const kindTxt = s.kind === "system" ? "Hệ thống làm" : s.kind === "wait" ? "Chờ điều kiện" : "Cần người làm";
    const btn = s.done ? "" : `<button class="btn btn-sm ${s.kind === "system" ? "btn-primary" : "btn-ghost"}" onclick="runIncStep(${inc.id},${i})">${s.kind === "system" ? "Thực hiện" : s.kind === "wait" ? "Kiểm tra" : "Đã làm xong"}</button>`;
    const nextIdx = inc.steps.findIndex((x) => !x.done);
    return `<div class="inc-step ${s.done ? "done" : i === nextIdx ? "next" : ""}"><span class="is-dot">${s.done ? icon("check") : i + 1}</span>
      <div class="is-main"><b>${esc(s.label)}</b><div class="small muted">${kindTxt}${s.done ? ` · xong ${fmtTime(s.done_at)} bởi ${esc(s.done_by || "")}` : ""}</div>
        ${s.waiting && !s.done ? `<div class="is-wait">Đang chờ: ${esc(s.waiting)}</div>` : ""}${s.note ? `<div class="is-wait" style="color:var(--muted)">${esc(s.note)}</div>` : ""}</div>${btn}</div>`;
  }).join("");
  return `<div class="inc-card ${inc.status === "RESOLVED" ? "closed" : ""}"><div class="inc-head"><div><b>${esc(inc.title)}</b><div class="small muted">${esc(inc.station_code)} · Ngăn #${inc.slot_number || "-"} · bắt đầu ${fmtTime(inc.created_at)}</div></div>
      <span class="badge ${sevCls}">${inc.severity === "CRITICAL" ? "NGHIÊM TRỌNG" : "CẢNH BÁO"}</span></div>
    <div class="inc-progress"><div class="tier-bar" style="background:var(--surface-3);margin:0"><i style="width:${pct}%;background:var(--primary)"></i></div><span>${done}/${total} bước</span></div>
    ${inc.status === "OPEN" ? `<div class="auto-switch"><span><b>${icon("bolt")} Tự động giải quyết</b><small>${inc.auto_mode ? "Đang bật — hệ thống tự chạy từng bước (3 giây/bước), chờ điều kiện an toàn khi cần" : "Đang tắt — bạn tự xử lý từng bước bên dưới"}</small></span>
      <label class="switch"><input type="checkbox" ${inc.auto_mode ? "checked" : ""} onchange="toggleIncAuto(${inc.id}, this.checked)"><span class="track"></span></label></div>` : `<div class="small" style="color:var(--primary);font-weight:700">✔ Đã giải quyết ${fmtTime(inc.resolved_at)}</div>`}
    <div class="inc-steps">${steps}</div>
    ${inc.status === "OPEN" ? `<div class="rc-actions" style="margin-top:12px"><button class="btn btn-sm btn-ghost" onclick="closeIncident(${inc.id})">Đóng sự cố (bỏ qua các bước còn lại)</button></div>` : ""}
    ${inc.log && inc.log.length ? `<details class="inc-log"><summary>Nhật ký xử lý (${inc.log.length})</summary>${inc.log.slice().reverse().map((l) => `<div><span>${fmtTime(l.ts)}</span> ${esc(l.msg)}</div>`).join("")}</details>` : ""}</div>`;
}
function incidentPanel() {
  const open = state.incidents.filter((i) => i.status === "OPEN"), recent = state.incidents.filter((i) => i.status === "RESOLVED").slice(0, 2);
  return `<div class="card" id="incidentPanel"><div class="card-head"><div><h3>Sự cố đang xử lý</h3><div class="sub">${open.length ? `${open.length} sự cố cần xử lý` : "Không có sự cố nào đang mở"}</div></div>
    <div class="auto-switch"><span><b>${icon("bolt")} Tự động giải quyết</b><small>${state.autoDefault ? "Bật: sự cố mới tự động xử lý" : "Tắt: xử lý thủ công từng bước"}</small></span>
      <label class="switch"><input type="checkbox" ${state.autoDefault ? "checked" : ""} onchange="setAutoDefault(this.checked)"><span class="track"></span></label></div></div>
    ${open.length ? `<div class="inc-grid">${open.map(incidentCard).join("")}</div>` : ""}
    ${recent.length ? `<div class="small muted" style="margin:12px 0 8px">Đã giải quyết gần đây</div><div class="inc-grid">${recent.map(incidentCard).join("")}</div>` : ""}</div>`;
}
async function runIncStep(id, i) { try { await post(`/api/incidents/${id}/steps/${i}/run`); toast("Đã hoàn thành bước", "success"); await refreshCore(); } catch (e) { toast(e.message, e.code === "CONDITION_NOT_MET" ? "warn" : "error", 5000); } }
async function toggleIncAuto(id, on) { try { await post(`/api/incidents/${id}/auto`, { enabled: !!on }); toast(on ? "Đã bật Tự động giải quyết cho sự cố" : "Đã tắt Tự động — bạn tự xử lý", "info"); await refreshCore(); } catch (e) { toast(e.message, "error"); } }
async function setAutoDefault(on) { try { await apiFetch("/api/settings", { method: "PUT", body: JSON.stringify({ auto_resolve_default: !!on }) }); state.autoDefault = !!on; toast(on ? "Bật: sự cố mới sẽ tự động giải quyết" : "Tắt: sự cố mới chờ bạn xử lý", "info"); await refreshCore(); } catch (e) { toast(e.message, "error"); } }
function closeIncident(id) { confirmDialog("Đóng sự cố?", "Các bước chưa làm sẽ bị bỏ qua và cảnh báo liên quan được đánh dấu đã xử lý.", "Đóng sự cố", async () => { try { await post(`/api/incidents/${id}/close`); await refreshCore(); } catch (e) { toast(e.message, "error"); } }); }
async function demoSim(name) {
  const st = stationOf(curCode()), hot = st && st.slots.filter((s) => s.battery_uid).sort((a, b) => b.slot_temp_c - a.slot_temp_c)[0];
  const slotNo = hot ? hot.slot_number : 4;
  if (window.DEMO) {
    window.DEMO.sim(curCode(), name, slotNo);
    toast(`Đã mô phỏng phần cứng: ${name}`, "info");
    await refreshCore();
    return;
  }
  try {
    await post("/api/admin/sim", { station_code: curCode(), scenario: name, slot_number: slotNo });
    toast(`Đã kích hoạt kịch bản phần cứng: ${name}`, name === "normal" ? "success" : "info");
    await refreshCore();
  } catch (e) { toast(e.message, "error"); }
}
async function scnAct(id, i) {
  const sc = SAFETY_SCENARIOS.find((s) => s.id === id), st = stationOf(curCode()); if (!sc || !st) return;
  const m = stationMetrics(st); m.n = m.hot ? m.hot.slot_number : 1;
  await sc.acts[i][1](m);
}
function pickStation(code) { state.adminStation = code; state.chargeSliderVal = null; renderPage(); }
function setAmpPreset(v) {
  state.chargeSliderVal = v;
  if ($("chargeRange")) $("chargeRange").value = v;
  if ($("curAmpLabel")) $("curAmpLabel").textContent = v.toFixed(1) + " A";
}
async function applyChargeCurrent() {
  const amp = state.chargeSliderVal != null ? state.chargeSliderVal : parseFloat($("chargeRange").value);
  await adminCtl("SET_CHARGE_CURRENT", { current_a: amp });
  state.chargeSliderVal = null;
}
async function repairSlot(stationCode, slotNumber) {
  try {
    await post(`/api/stations/${stationCode}/control`, { action: "REPAIR_SLOT", slot_number: Number(slotNumber) });
    toast(`Đã sửa chữa và khôi phục Ngăn #${slotNumber} (${stationCode})`, "success");
    await refreshCore();
  } catch (e) { toast(e.message, "error"); }
}
async function alertAct(id, act) { try { await post(`/api/alerts/${id}/${act}`); await refreshCore(); } catch (e) { toast(e.message, "error"); } }
async function adminCtl(action, extra = {}) {
  try { await post(`/api/stations/${$("adStation").value}/control`, { action, slot_number: parseInt($("adSlot").value, 10), ...extra }); toast(`Đã thực thi lệnh ${action}`, "success"); await refreshCore(); } catch (e) { toast(e.message, "error"); }
}
function adminConfirm(action, extra) { confirmDialog("Xả hệ thống dập cháy?", "Thao tác này đặt trạm vào chế độ KHẨN CẤP và dừng mọi phiên đổi pin.", "Xác nhận xả", () => adminCtl(action, extra), true); }
async function saveRules(ev) {
  ev.preventDefault();
  const n = (id) => parseFloat($(id).value);
  try { await apiFetch(`/api/rules/${state.adminStation || state.selectedStation}`, { method: "PUT", body: JSON.stringify({ max_temp_warn: n("rTW"), max_temp_crit: n("rTC"), max_smoke_warn: n("rSW"), max_smoke_crit: n("rSC"), min_soh_healthy: n("rSoh"), max_cell_delta_mv: n("rDv"), swap_base_fee_vnd: Math.round(n("rFee")), price_per_kwh_vnd: Math.round(n("rKwh")) }) }); toast("Đã lưu cấu hình", "success"); await refreshCore(); } catch (e) { toast(e.message, "error"); }
}

/* ---------------------------- KHÁCH HÀNG & DOANH THU (ADMIN) ---------------------------- */
const customersBase = () => {
  if (!isAdmin()) return `<div class="empty">Khu vực chỉ dành cho tài khoản quản trị.</div>`;
  const ov = state.adminOverview || {}, riders = ov.riders || [], filtered = filterRiders();
  const selSet = state.selectedUsers || (state.selectedUsers = new Set());
  const allVisChecked = filtered.length > 0 && filtered.every((r) => selSet.has(r.id));
  const selCount = selSet.size;
  return `<div class="stack">
    <div class="kpis">
      <div class="kpi"><span>Tổng doanh thu</span><b style="color:var(--primary)">${cnt("rev", ov.total_revenue_vnd || 0, { vnd: true })}</b></div>
      <div class="kpi"><span>Lượt đổi hoàn tất</span><b>${cnt("swaps", ov.completed_swaps || 0)}</b></div>
      <div class="kpi"><span>Điện năng đã cấp</span><b>${cnt("kwh", ov.total_kwh || 0, { dec: 2, suffix: " kWh" })}</b></div>
      <div class="kpi"><span>Khách hàng</span><b>${cnt("riders", riders.length)}</b></div>
    </div>
    <div class="card"><div class="card-head"><div><h3>Danh sách khách hàng</h3><div class="sub" id="custCount">Hiển thị ${filtered.length}/${riders.length} tài khoản</div></div>
      <div class="table-toolbar">
        <input class="input search-input" id="custSearch" placeholder="Tìm tên, SĐT, email, biển số, mã pin…" value="${esc(state.custQuery)}" oninput="onCustSearch(this.value)">
        <button class="btn btn-sm btn-ghost" onclick="exportUsersCsv()">${icon("download")} Xuất CSV</button>
      </div></div>
      <div class="cust-bulk-bar" id="custBulkBar">
        <div class="asb-left">
          <button type="button" class="btn btn-sm btn-ghost" onclick="selectTestCustomers()">Chọn acc dùng thử / test</button>
          <button type="button" class="btn btn-sm btn-ghost" onclick="selectUnusedCustomers()">Chọn acc chưa đổi pin (0 lượt)</button>
          ${selCount > 0 ? `<button type="button" class="btn btn-sm btn-ghost" onclick="clearCustomerSelection()">Bỏ chọn (${selCount})</button>` : ""}
        </div>
        <button type="button" class="btn btn-sm btn-danger" id="btnBulkDeleteUsers" ${selCount === 0 ? "disabled" : ""} onclick="confirmDeleteSelectedCustomers()">${icon("trash", "ic-xs")} Xóa đã chọn (${selCount})</button>
      </div>
      <div class="table-wrap"><table class="compact"><thead><tr><th class="col-check"><input type="checkbox" class="row-check" id="custCheckAll" title="Chọn tất cả đang hiển thị" ${allVisChecked ? "checked" : ""} onchange="toggleAllVisibleCustomers(this.checked)"></th><th>Khách hàng</th><th>SĐT / Gmail</th><th>Biển số</th><th>RFID</th><th>Pin trên xe</th><th>Lượt đổi</th><th>Tổng chi</th><th>Tiền ví</th><th>Tiền thưởng</th><th>Thao tác</th></tr></thead><tbody id="custTbody">
      ${customerTableRows(filtered)}
      </tbody></table></div></div>
  </div>`;
};
function filterRiders() {
  const riders = (state.adminOverview && state.adminOverview.riders) || [];
  const q = (state.custQuery || "").trim().toLowerCase();
  if (!q) return riders;
  return riders.filter((r) => [r.full_name, r.username, r.phone, r.email, r.vehicle_plate, r.active_battery_uid].join(" ").toLowerCase().includes(q));
}
function customerTableRows(rows) {
  if (!rows.length) return `<tr><td colspan="11" style="text-align:center;padding:24px" class="muted">Không tìm thấy khách hàng phù hợp</td></tr>`;
  const selSet = state.selectedUsers || new Set();
  return rows.map((r) => {
    const chk = selSet.has(r.id);
    return `<tr class="${chk ? "row-selected" : ""}">
      <td class="col-check"><input type="checkbox" class="row-check" ${chk ? "checked" : ""} onchange="toggleCustomerSelect(${r.id}, this.checked)"></td>
      <td><b>${esc(r.full_name)}</b><br><span class="small muted">${esc(r.username)}</span></td>
      <td>${esc(r.phone || "—")}<br><span class="small muted">${esc(r.email || "")}</span></td>
      <td>${esc(r.vehicle_plate || "—")}</td>
      <td><code>${esc(r.rfid_uid || "—")}</code></td>
      <td>${r.active_battery_uid ? `<b>${esc(r.active_battery_uid)}</b> (${Number(r.active_battery_soc || 0).toFixed(0)}%)` : '<span class="muted">Không có</span>'}</td>
      <td>${r.completed_swaps}</td>
      <td>${fmtVnd(r.total_spent_vnd)}</td>
      <td><b style="color:var(--primary)">${fmtVnd(r.wallet_balance_vnd)}</b></td>
      <td><b style="color:var(--warn)">${fmtVnd(r.bonus_balance_vnd || 0)}</b></td>
      <td><div class="row-actions"><button class="btn btn-sm btn-soft" onclick="openAdminCredit(${r.id})">+ Cộng thưởng</button><button class="btn btn-sm btn-ghost" style="color:var(--danger)" title="Xóa tài khoản này" onclick="confirmDeleteCustomers([${r.id}])">${icon("trash", "ic-xs")} Xóa</button></div></td>
    </tr>`;
  }).join("");
}
function syncCustomerSelectionUi() {
  const rows = filterRiders(), selSet = state.selectedUsers || (state.selectedUsers = new Set());
  if ($("custTbody")) $("custTbody").innerHTML = customerTableRows(rows);
  const allBox = $("custCheckAll");
  if (allBox) allBox.checked = rows.length > 0 && rows.every((r) => selSet.has(r.id));
  const bar = $("custBulkBar");
  if (bar) {
    const selCount = selSet.size;
    bar.innerHTML = `<div class="asb-left">
        <button type="button" class="btn btn-sm btn-ghost" onclick="selectTestCustomers()">Chọn acc dùng thử / test</button>
        <button type="button" class="btn btn-sm btn-ghost" onclick="selectUnusedCustomers()">Chọn acc chưa đổi pin (0 lượt)</button>
        ${selCount > 0 ? `<button type="button" class="btn btn-sm btn-ghost" onclick="clearCustomerSelection()">Bỏ chọn (${selCount})</button>` : ""}
      </div>
      <button type="button" class="btn btn-sm btn-danger" id="btnBulkDeleteUsers" ${selCount === 0 ? "disabled" : ""} onclick="confirmDeleteSelectedCustomers()">${icon("trash", "ic-xs")} Xóa đã chọn (${selCount})</button>`;
  }
}
function toggleCustomerSelect(id, on) {
  if (!state.selectedUsers) state.selectedUsers = new Set();
  if (on) state.selectedUsers.add(id); else state.selectedUsers.delete(id);
  syncCustomerSelectionUi();
}
function toggleAllVisibleCustomers(on) {
  if (!state.selectedUsers) state.selectedUsers = new Set();
  filterRiders().forEach((r) => { if (on) state.selectedUsers.add(r.id); else state.selectedUsers.delete(r.id); });
  syncCustomerSelectionUi();
}
function isCloneOrTestRider(r) {
  const email = (r.email || "").toLowerCase(), name = (r.full_name || "").toLowerCase(), plate = (r.vehicle_plate || "").toUpperCase();
  return email.endsWith("@demo.local") || email.endsWith("@test.vn") || plate.startsWith("29TEST-") || /(dùng thử|kiểm thử|\be2e\b|\btest\b|\bclone\b)/i.test(name);
}
function selectTestCustomers() {
  const rows = filterRiders().filter(isCloneOrTestRider);
  if (!rows.length) return toast("Không tìm thấy tài khoản dùng thử / test nào", "info");
  state.selectedUsers = new Set(rows.map((r) => r.id));
  syncCustomerSelectionUi();
  toast(`Đã chọn ${rows.length} tài khoản dùng thử / test`, "info");
}
function selectUnusedCustomers() {
  const rows = filterRiders().filter((r) => Number(r.completed_swaps || 0) === 0);
  if (!rows.length) return toast("Không có tài khoản nào có 0 lượt đổi", "info");
  state.selectedUsers = new Set(rows.map((r) => r.id));
  syncCustomerSelectionUi();
  toast(`Đã chọn ${rows.length} tài khoản có 0 lượt đổi pin`, "info");
}
function clearCustomerSelection() {
  state.selectedUsers = new Set();
  syncCustomerSelectionUi();
}
function confirmDeleteSelectedCustomers() {
  const ids = [...(state.selectedUsers || [])];
  if (ids.length) confirmDeleteCustomers(ids);
}
function confirmDeleteCustomers(ids) {
  const riders = (state.adminOverview && state.adminOverview.riders) || [];
  const targets = riders.filter((r) => ids.includes(r.id));
  if (!targets.length) return toast("Vui lòng chọn ít nhất 1 tài khoản để xóa", "warn");
  const sample = targets.slice(0, 4).map((r) => `<b>${esc(r.full_name)}</b> (${esc(r.phone || r.username)})`).join(", ") + (targets.length > 4 ? ` và ${targets.length - 4} tài khoản khác` : "");
  confirmDialog(
    `Xóa ${targets.length} tài khoản khách hàng?`,
    `Tài khoản sẽ bị xóa vĩnh viễn: ${sample}. Pin thuộc trạm đang giữ trên xe sẽ tự động chuyển về <b>Kho dự phòng</b> (không ảnh hưởng dữ liệu trạm).`,
    `Xóa ${targets.length} tài khoản`,
    async () => {
      try {
        const res = await post("/api/admin/users/delete", { user_ids: targets.map((r) => r.id) });
        if (!state.selectedUsers) state.selectedUsers = new Set();
        targets.forEach((r) => state.selectedUsers.delete(r.id));
        const stockNote = res.returned_to_stock && res.returned_to_stock.length ? ` · Đã thu hồi ${res.returned_to_stock.length} pin về kho` : "";
        toast(`Đã xóa ${res.deleted_count} tài khoản${stockNote}`, "success", 4500);
        await refreshCore();
      } catch (e) { toast(e.message, "error"); }
    },
    true);
}
function onCustSearch(val) {
  state.custQuery = val;
  const all = (state.adminOverview && state.adminOverview.riders) || [], rows = filterRiders();
  syncCustomerSelectionUi();
  if ($("custCount")) $("custCount").textContent = `Hiển thị ${rows.length}/${all.length} tài khoản`;
}
function downloadCsv(name, rows) {
  const csv = "\ufeff" + rows.map((r) => r.map((c) => `"${String(c ?? "").replace(/"/g, '""')}"`).join(",")).join("\n");
  const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8" })); a.download = name; a.click();
  toast(`Đã xuất ${name}`, "success");
}
function exportUsersCsv() {
  const riders = (state.adminOverview && state.adminOverview.riders) || [];
  downloadCsv("smartswapev_nguoi_dung.csv", [["ID", "Họ tên", "SDT", "Gmail", "Biển số", "RFID", "Ngày tạo", "Số lượt đổi", "Tổng chi (VND)", "Tiền ví (VND)", "Tiền thưởng (VND)"],
    ...riders.map((r) => [r.id, r.full_name, r.phone, r.email, r.vehicle_plate, r.rfid_uid, r.created_at, r.completed_swaps, r.total_spent_vnd, r.wallet_balance_vnd, r.bonus_balance_vnd || 0])]);
}
function exportFeedbackCsv() {
  downloadCsv("smartswapev_gop_y.csv", [["Thời gian", "Người dùng", "SDT", "Gmail", "Số sao", "Chủ đề", "Nội dung"],
    ...state.feedback.map((f) => [f.created_at, f.full_name, f.phone, f.email, f.rating, f.category, f.comment])]);
}
function stars(n) { return "★".repeat(n) + "☆".repeat(5 - n); }
function feedbackAdmin() {
  const sm = state.feedbackSummary || {}, fb = state.feedback || [];
  return `<div class="card"><div class="card-head"><div><h3>Góp ý & đánh giá từ người dùng thử</h3><div class="sub">${sm.count || 0} đánh giá · trung bình <b style="color:var(--warn)">${(sm.avg || 0).toFixed(2)} ★</b></div></div>
    <button class="btn btn-sm btn-ghost" onclick="exportFeedbackCsv()">${icon("download")} Xuất CSV góp ý</button></div>
    ${fb.length ? `<div class="table-wrap"><table class="compact"><thead><tr><th>Thời gian</th><th>Người dùng</th><th>Đánh giá</th><th>Chủ đề</th><th>Nội dung</th></tr></thead><tbody>${fb.map((f) => `<tr><td>${fmtTime(f.created_at)}</td><td><b>${esc(f.full_name)}</b><br><span class="small muted">${esc(f.phone || "")}</span></td><td style="color:var(--warn);white-space:nowrap">${stars(f.rating)}</td><td>${esc(f.category)}</td><td>${esc(f.comment || "—")}</td></tr>`).join("")}</tbody></table></div>` : `<div class="empty">${icon("star", "ic")}<br>Chưa có góp ý nào. Gửi link cho người dùng thử để thu thập đánh giá.</div>`}</div>`;
}
PAGES.customers = () => `<div class="stack">${customersBase()}${feedbackAdmin()}</div>`;

PAGES.feedback = () => {
  if (isAdmin()) return feedbackAdmin();
  const cats = [["general", "Chung"], ["ui", "Giao diện"], ["swap", "Đổi pin"], ["wallet", "Ví & thanh toán"], ["bug", "Báo lỗi"]];
  const catNames = Object.fromEntries(cats);
  const l = getLoyalty(), myFb = state.myFeedback;
  const alreadySent = Boolean(myFb || l.feedbackSent);
  const hasGopy15 = (l.claimedVouchers || []).includes("GOPY15") && !(l.usedVouchers || []).includes("GOPY15");
  const statusBanner = !alreadySent
    ? `<div class="notice" style="margin-bottom:14px;padding:12px 14px"><div class="nt-ic" style="width:36px;height:36px;border-radius:11px">${icon("gift")}</div>
        <div class="nt-main"><b>Quà đánh giá (1 lần)</b><span>Viết ≥ 10 ký tự nhận <b>+20đ &amp; GOPY15 (-15k)</b> · ≥ 4★ &amp; ≥ 15 ký tự thưởng <b>+10.000đ Tiền thưởng</b>.</span></div></div>`
    : `<div class="notice" style="margin-bottom:14px;padding:12px 14px"><div class="nt-ic" style="width:36px;height:36px;border-radius:11px;background:var(--primary);color:#04141a">${icon("check")}</div>
        <div class="nt-main"><b>Bạn đã gửi đánh giá rồi</b><span>Mỗi tài khoản chỉ đánh giá 1 lần${l.feedbackRewarded ? " · Đã nhận thưởng" : ""}.</span></div>
        ${hasGopy15 ? `<button class="btn btn-sm btn-primary" onclick="useVoucherNow('GOPY15')">Dùng GOPY15 →</button>` : `<button class="btn btn-sm btn-soft" onclick="go('rewards')">Xem ưu đãi →</button>`}</div>`;
  const leftBody = alreadySent
    ? `<div class="card" style="background:var(--surface-2);border:1px solid var(--border);padding:16px">
        <div class="row-between" style="margin-bottom:8px;flex-wrap:wrap;gap:8px">
          <span style="color:var(--warn);font-size:18px;letter-spacing:2px">${myFb ? stars(myFb.rating) : "★★★★★"}</span>
          <span class="small muted">${myFb ? `${esc(catNames[myFb.category] || myFb.category)} · ${fmtTime(myFb.created_at)}` : "Đã lưu"}</span>
        </div>
        <p style="margin:6px 0 0;font-size:14px;line-height:1.55;color:var(--text-1)">${myFb ? esc(myFb.comment || "(Không có nhận xét)") : "Đã ghi nhận đánh giá."}</p>
      </div>
      <p class="small muted" style="margin:12px 0 0">Giới hạn 1 lượt / tài khoản.</p>`
    : `<div class="stars" id="fbStars">${[1, 2, 3, 4, 5].map((n) => `<button type="button" class="${state.fbRating >= n ? "on" : ""}" onclick="setFbRating(${n})">★</button>`).join("")}</div>
      <label class="field" style="margin-top:14px"><span>Chủ đề</span><select class="select" id="fbCat">${cats.map(([k, l2]) => `<option value="${k}">${l2}</option>`).join("")}</select></label>
      <label class="field"><span>Nhận xét</span><textarea class="input" id="fbText" rows="4" placeholder="Chia sẻ trải nghiệm (≥ 10 ký tự để nhận quà)..."></textarea></label>
      <button class="btn btn-primary btn-block btn-lg" onclick="submitFeedback()">${icon("star")} Gửi đánh giá</button>
      <p class="small muted" style="margin:10px 0 0">Chỉ gửi 1 lần cho mỗi tài khoản.</p>`;
  return `<div class="grid-2"><div class="card"><div class="card-head"><div><h3>Đánh giá ứng dụng</h3><div class="sub">Góp ý để SmartSwapEV tốt hơn</div></div>
      <span class="badge ${alreadySent ? "b-green" : "b-warn"}">${alreadySent ? "Đã gửi đánh giá" : "1 lần"}</span></div>
    ${statusBanner}${leftBody}</div>
    <div class="stack">
      <div class="card"><div class="card-head"><div><h3>Phần thưởng đánh giá</h3><div class="sub">Tặng ngay khi gửi</div></div><span class="badge b-green">Tức thì</span></div>
        <div class="onboard-list">
          <div class="ob-item ${l.feedbackRewarded ? "done" : ""}"><div class="ob-dot">${l.feedbackRewarded ? icon("check") : "1"}</div><div class="is-main"><b>Chọn sao + ≥ 10 ký tự</b><span class="small muted">+20 điểm &amp; Voucher <code>GOPY15</code> (-15.000đ, HSD 30 ngày)</span></div></div>
          <div class="ob-item ${l.feedbackRewarded ? "done" : ""}"><div class="ob-dot">${l.feedbackRewarded ? icon("check") : "2"}</div><div class="is-main"><b>Đánh giá ≥ 4★ + ≥ 15 ký tự</b><span class="small muted">Thưởng thêm +10.000đ vào Tiền thưởng (dùng đổi pin)</span></div></div>
          <div class="ob-item ${alreadySent ? "done" : ""}"><div class="ob-dot">${alreadySent ? icon("check") : icon("lock")}</div><div class="is-main"><b>Giới hạn 1 lượt / tài khoản</b><span class="small muted">Mỗi tài khoản gửi 1 lần duy nhất</span></div></div>
        </div>
      </div>
    </div></div>`;
};
function setFbRating(n) { state.fbRating = n; document.querySelectorAll("#fbStars button").forEach((b, i) => b.classList.toggle("on", i < n)); }
async function submitFeedback() {
  if (state.myFeedback || getLoyalty().feedbackSent) return toast("Mỗi tài khoản chỉ được gửi đánh giá 1 lần duy nhất", "info");
  try {
    const rating = state.fbRating;
    if (!rating || rating < 1 || rating > 5) return toast("Vui lòng chọn số sao từ 1 đến 5 ★", "warn");
    const category = $("fbCat").value;
    const comment = ($("fbText").value || "").trim();
    const res = await post("/api/feedback", { rating, category, comment });
    state.myFeedback = (res && res.feedback) ? res.feedback : { rating, category, comment, created_at: new Date().toISOString() };
    const l = getLoyalty();
    l.feedbackSent = true;

    if (!l.feedbackRewarded && comment.length >= 10) {
      l.feedbackRewarded = true;
      l.bonusPoints = (l.bonusPoints || 0) + 20;
      stampVoucher(l, "GOPY15");

      let bonusWallet = false;
      if (rating >= 4 && comment.length >= 15) {
        try {
          await post("/api/wallet/topup", { amount_vnd: 10000, payment_method: "FEEDBACK_REWARD" });
          bonusWallet = true;
        } catch (_) {}
      }
      await saveLoyalty(l);
      state.fbRating = 0;
      if ($("fbText")) $("fbText").value = "";
      await refreshCore();
      openModal(`<div class="modal-center"><div class="success-ic">${icon("check")}</div><h3>Cảm ơn đánh giá của bạn!</h3>
        <p class="muted" style="font-size:13.5px;line-height:1.55;margin-bottom:14px">Bạn vừa mở khóa gói quà cảm ơn thành công:</p>
        <div class="onboard-list" style="text-align:left;margin-bottom:18px">
          <div class="ob-item done"><div class="ob-dot">${icon("check")}</div><div class="is-main"><b>+20 điểm Tri ân</b><span class="small muted">Đã cộng vào thẻ thành viên</span></div></div>
          <div class="ob-item done"><div class="ob-dot">${icon("check")}</div><div class="is-main"><b>Voucher GOPY15 — Giảm 15.000đ</b><span class="small muted">HSD 30 ngày · đã lưu trong Kho ưu đãi</span></div></div>
          ${bonusWallet ? `<div class="ob-item done"><div class="ob-dot">${icon("check")}</div><div class="is-main"><b>+10.000 đ Tiền thưởng</b><span class="small muted">Không hết hạn · dùng trực tiếp khi đổi pin</span></div></div>` : ""}
        </div>
        <div class="stack"><button class="btn btn-primary btn-block btn-lg" onclick="closeModal();useVoucherNow('GOPY15')">Dùng mã GOPY15 đổi pin ngay</button>
          <button class="btn btn-soft btn-block" onclick="closeModal();go('rewards')">Xem kho ưu đãi</button></div></div>`);
    } else {
      await saveLoyalty(l);
      state.fbRating = 0;
      if ($("fbText")) $("fbText").value = "";
      toast("Cảm ơn bạn đã gửi đánh giá! Đã ghi nhận lượt đánh giá duy nhất của tài khoản.", "success", 4500);
      renderPage();
    }
  } catch (e) {
    if (e && e.code === "FEEDBACK_ALREADY_SUBMITTED") await refreshCore();
    toast(e.message, e && e.code === "FEEDBACK_ALREADY_SUBMITTED" ? "info" : "error");
  }
}

function openAdminCredit(userId, fullName) {
  const rider = ((state.adminOverview && state.adminOverview.riders) || []).find((x) => x.id === userId);
  const name = fullName || (rider && rider.full_name) || "Khách hàng";
  openModal(`<h3>Cộng tiền thưởng / Hoàn tiền</h3><p class="muted small" style="margin-bottom:14px">Khách hàng: <b>${esc(name)}</b></p>
    <label class="field"><span>Loại tiền</span><select class="select" id="acKind"><option value="BONUS">Tiền thưởng (Tặng / Khuyến mãi — chỉ đổi pin)</option><option value="WALLET">Hoàn Tiền ví (Giao dịch nạp / đổi pin)</option></select></label>
    <label class="field"><span>Số tiền cộng (VND)</span><div class="input-wrap"><input id="acAmt" type="number" min="1000" step="1000" value="50000"></div></label>
    <label class="field"><span>Lý do</span><div class="input-wrap"><input id="acReason" placeholder="VD: Khuyến mãi / Hoàn tiền sự cố ngăn tủ"></div></label>
    <div class="row-between"><button class="btn btn-ghost" style="flex:1" onclick="closeModal()">Hủy</button>
    <button class="btn btn-primary" style="flex:1" onclick="doAdminCredit(${userId})">Xác nhận cộng tiền</button></div>`);
}
async function doAdminCredit(userId) {
  try {
    const amt = parseInt($("acAmt").value, 10);
    const reason = $("acReason").value.trim();
    const balance_kind = $("acKind") ? $("acKind").value : "BONUS";
    const res = await post(`/api/admin/users/${userId}/credit`, { amount_vnd: amt, reason, balance_kind });
    closeModal();
    const label = balance_kind === "WALLET" ? "Tiền ví" : "Tiền thưởng";
    const newBal = balance_kind === "WALLET" ? res.wallet_balance_vnd : res.bonus_balance_vnd;
    toast(`Đã cộng ${fmtVnd(amt)} vào ${label}. Số dư mới: ${fmtVnd(newBal)}`, "success");
    await refreshCore();
  } catch (e) { toast(e.message, "error"); }
}

/* ---------------------------- HƯỚNG DẪN SỬ DỤNG ---------------------------- */
function openQuickGuide() {
  openModal(`<h3>Hướng dẫn sử dụng SmartSwapEV</h3>
    <p class="muted small" style="margin:4px 0 14px;line-height:1.5">Quy trình sử dụng dành cho Khách hàng &amp; Quản trị viên:</p>
    <div class="onboard-list">
      <div class="ob-item"><div class="ob-dot">1</div><div class="is-main"><b>Đăng ký hoặc Đăng nhập</b><span class="small muted">Chọn tab <b>Đăng ký</b>, nhập thông tin &amp; mã số pin xe (1 lần duy nhất), hoặc đăng nhập tài khoản có sẵn.</span></div></div>
      <div class="ob-item"><div class="ob-dot">2</div><div class="is-main"><b>Nạp Tiền ví &amp; Rút ngân hàng</b><span class="small muted">Chỉ tiền tự nạp mới vào <b>Tiền ví</b> (rút được ngân hàng); tiền tặng khởi tạo, đổi điểm &amp; ưu đãi đều vào <b>Tiền thưởng</b> để đổi pin.</span></div></div>
      <div class="ob-item"><div class="ob-dot">3</div><div class="is-main"><b>Đổi pin &amp; Kiểm tra BMS</b><span class="small muted">Đút pin cũ vào tủ: nếu đạt BMS sẽ lấy pin đầy; nếu pin lỗi sẽ tự động trả lại pin và hoàn tiền.</span></div></div>
      <div class="ob-item"><div class="ob-dot">4</div><div class="is-main"><b>Admin NOC</b><span class="small muted">Đăng nhập <code>admin@gmail.com</code> / <code>admin</code> để xem đội pin, truy vết người dùng gần nhất &amp; xử lý sự cố.</span></div></div>
    </div>
    <button class="btn btn-primary btn-block mt" onclick="closeModal()">Đã hiểu</button>`);
}

PAGES.guide = () => {
  const tab = state.guideTab || (isAdmin() ? "admin" : "rider");
  const l = getLoyalty();
  const st = state.stats || {};
  const riderTasks = [
    ["Đăng ký &amp; liên kết mã pin xe", !!(state.user && state.user.battery_registered_once), "battery", "Xem pin"],
    ["Điểm danh / lưu voucher (HSD 30 ngày)", l.checkinDates.length > 0 || l.claimedVouchers.length > 0, "rewards", "Ưu đãi"],
    ["Hoàn tất 1 phiên đổi pin QR", (st.total_swaps || 0) > 0, "swap", "Đổi pin"],
    ["Kiểm tra Tiền ví &amp; Tiền thưởng", (state.visitedPages && state.visitedPages.has("wallet")) || false, "wallet", "Xem ví"],
    ["Gửi đánh giá (1 lần)", l.feedbackSent || false, "feedback", "Đánh giá"],
  ];
  const adminTasks = [
    ["Đăng nhập NOC Admin", true, "home", "Tổng quan"],
    ["Xem Giám sát & Ngưỡng an toàn", !!(state.visitedPages && state.visitedPages.has("safety")), "safety", "An toàn"],
    ["Thử kịch bản sự cố", state.incidents.length > 0, "safety", "Thử ngay"],
    ["Tạo thông báo / mã khuyến mãi", (state.notices || []).length > 0, "rewards", "Ưu đãi"],
    ["Xem Khách hàng & Đánh giá", !!(state.visitedPages && state.visitedPages.has("customers")), "customers", "Khách hàng"],
  ];
  const tasks = isAdmin() ? adminTasks : riderTasks;
  const doneCount = tasks.filter((x) => x[1]).length;
  const pct = Math.round((doneCount / tasks.length) * 100);

  const riderSteps = [
    ["1", "Chọn trạm gần nhất", "Vào <b>Trạm</b> xem bản đồ và số pin <i>Sẵn sàng</i>.", "stations", "Xem trạm"],
    ["2", "Tạo mã QR &amp; đổi pin", "Vào <b>Đổi pin</b>, chọn trạm và voucher (nếu có), bấm <b>Quét &amp; bắt đầu</b>.", "swap", "Đổi pin"],
    ["3", "Đặt pin cũ &amp; đo BMS", "Đặt pin vào ngăn trống, BMS tự kiểm tra nhiệt và độ lệch cell.", "battery", "Xem pin"],
    ["4", "Nhận pin đầy &amp; thanh toán", "Lấy pin mới, hệ thống tự trừ ví và gửi hóa đơn điện tử.", "wallet", "Xem ví"],
    ["5", "Điểm danh &amp; nhận quà", "Vào <b>Ưu đãi</b> điểm danh mỗi ngày để tích điểm lên hạng.", "rewards", "Ưu đãi"],
  ];
  const adminSteps = [
    ["1", "Tổng quan NOC", "Theo dõi doanh thu 7 ngày, trạng thái trạm và 12 ngăn pin.", "home", "Tổng quan"],
    ["2", "An toàn &amp; Dòng sạc", "Tại <b>Giám sát &amp; Sửa chữa</b>, chỉnh dòng sạc 2–25A hoặc còi/quạt.", "safety", "Giám sát"],
    ["3", "6 Kịch bản sự cố", "Kích hoạt kịch bản để tự ngắt điện, cách ly và tự động giải quyết.", "safety", "Kịch bản"],
    ["4", "Thông báo &amp; Khuyến mãi", "Phát thông báo bảo trì hoặc tạo voucher mới tại <b>Ưu đãi</b>.", "rewards", "Ưu đãi"],
    ["5", "Khách hàng &amp; Xuất CSV", "Xem ví, pin đang gắn, đánh giá sao và xuất báo cáo CSV.", "customers", "Khách hàng"],
  ];
  const faqs = [
    ["Phí đổi pin tính thế nào?", "Phí = Mở tủ (10.000đ) + kWh chênh lệch × 5.000đ/kWh, rồi trừ hạng thành viên và voucher."],
    ["Pin lỗi nhiệt hoặc lệch cell xử lý sao?", "BMS tự ngắt sạc, cách ly ngăn lỗi và báo ngay cho Admin."],
    ["Mất mạng trạm có tự bảo vệ không?", "Có. Edge Fail-safe tại tủ tự ngắt sạc, bật quạt, còi và xả dập cháy khi nhiệt ≥ 60°C hoặc khói ≥ 380 ppm."],
    ["Chuyển giao diện điện thoại &amp; Sáng/Tối ở đâu?", "Chạm nút 📱 hoặc ☀️/🌙 trên thanh góc phải."],
  ];
  const activeSteps = tab === "admin" ? adminSteps : riderSteps;

  return `<div class="stack">
    <div class="hero-card">
      <div class="hero-row">
        <div><span class="hero-chip" style="margin-bottom:8px;display:inline-flex">${icon("book")} HƯỚNG DẪN</span>
          <h2>Làm quen trong 1 phút</h2>
          <p>Các bước sử dụng cho Khách hàng &amp; Admin.</p></div>
        <button class="btn btn-lg" style="background:rgba(255,255,255,.22);color:#fff;border-color:rgba(255,255,255,.35)" onclick="openQuickGuide()">Tóm tắt nhanh</button>
      </div>
    </div>
    <div class="card">
      <div class="card-head"><div><h3>Tiến độ trải nghiệm</h3><div class="sub">${doneCount}/${tasks.length} mốc</div></div><span class="badge b-green">${pct}%</span></div>
      <div class="tier-bar" style="background:var(--surface-3);margin:0 0 14px"><i style="width:${pct}%;background:var(--grad);box-shadow:none"></i></div>
      <div class="onboard-list">
        ${tasks.map(([label, done, pg, cta], idx) => `<div class="ob-item ${done ? "done" : ""}">
          <div class="ob-dot">${done ? icon("check") : idx + 1}</div>
          <div class="is-main"><b>${label}</b></div>
          <button class="btn btn-sm ${done ? "btn-ghost" : "btn-primary"}" onclick="go('${pg}')">${cta}</button>
        </div>`).join("")}
      </div>
    </div>
    <div class="card">
      <div class="card-head"><h3>Chi tiết thao tác</h3>
        <div class="filter-chips">
          ${[["rider", "🛵 Khách hàng"], ["admin", "🛡️ Admin"], ["faq", "❓ Hỏi đáp"]].map(([k, l]) => `<span class="chip ${tab === k ? "active" : ""}" onclick="state.guideTab='${k}';renderPage()">${l}</span>`).join("")}
        </div>
      </div>
      ${tab === "faq"
        ? `<div class="faq-list">${faqs.map(([q, a]) => `<details><summary>${q}</summary><p>${a}</p></details>`).join("")}</div>`
        : `<div class="guide-steps">${activeSteps.map(([n, t, d, pg, cta]) => `<div class="gstep">
            <div class="row-between"><div class="gs-num">${n}</div><button class="btn btn-sm btn-soft" onclick="go('${pg}')">${cta} →</button></div>
            <h4>${t}</h4><p>${d}</p>
          </div>`).join("")}</div>`}
    </div>
  </div>`;
};

/* ---------------------------- ƯU ĐÃI & TRI ÂN KHÁCH HÀNG ---------------------------- */
const PROMOS_KEY = "ssev_promos";
const DEFAULT_PROMOS = [
  { code: "CHAOBAN", title: "Chào bạn mới — Giảm 10k", desc: "Giảm 10.000đ mọi lượt đổi pin", type: "fixed", value: 10000, max: 10000, tag: "Mới", builtin: true },
  { code: "XANH2026", title: "Sống xanh 2026 — Giảm 20%", desc: "Giảm 20% (tối đa 15.000đ)", type: "pct", value: 20, max: 15000, tag: "Hot", builtin: true },
  { code: "TRIAN50", title: "Tri ân đặc biệt — Giảm 50%", desc: "Giảm 50% (tối đa 20.000đ)", type: "pct", value: 50, max: 20000, tag: "VIP", builtin: true },
  { code: "GIOCAO", title: "Khung giờ vàng — Giảm 8k", desc: "Giảm cố định 8.000đ", type: "fixed", value: 8000, max: 8000, tag: "Ngày", builtin: true },
];
const SPECIAL_VOUCHERS = {
  CHUYENCAN: { code: "CHUYENCAN", title: "Quà 7 ngày — Giảm 15k", desc: "Thưởng mốc 7 ngày điểm danh", type: "fixed", value: 15000, max: 15000, tag: "7 ngày" },
  QUADIEM10: { code: "QUADIEM10", title: "Đổi điểm — Giảm 10k", desc: "Đổi từ 120 điểm Tri ân", type: "fixed", value: 10000, max: 10000, tag: "Đổi điểm" },
  QUADIEM15: { code: "QUADIEM15", title: "Đổi điểm — Giảm 15k", desc: "Đổi từ 180 điểm (~15 ngày)", type: "fixed", value: 15000, max: 15000, tag: "Đổi điểm" },
  QUADIEM25: { code: "QUADIEM25", title: "Đổi điểm — Giảm 25k", desc: "Đổi từ 300 điểm Tri ân", type: "fixed", value: 25000, max: 25000, tag: "Đổi điểm" },
  QUABIMAT: { code: "QUABIMAT", title: "Hộp quà — Giảm 10k", desc: "Trúng thưởng từ hộp quà ngày", type: "fixed", value: 10000, max: 10000, tag: "May mắn" },
  GOPY15: { code: "GOPY15", title: "Quà đánh giá — Giảm 15k", desc: "Thưởng gửi đánh giá ứng dụng", type: "fixed", value: 15000, max: 15000, tag: "Đánh giá" },
};

function loadPromos() {
  if (Array.isArray(state.promos) && state.promos.length) return state.promos;
  try {
    const raw = JSON.parse(localStorage.getItem(PROMOS_KEY) || "null");
    if (Array.isArray(raw) && raw.length) return raw;
  } catch (_) {}
  return DEFAULT_PROMOS.map((p) => ({ ...p }));
}
function savePromos(list) {
  try { localStorage.setItem(PROMOS_KEY, JSON.stringify(list)); } catch (_) {}
}
function loyaltyKey() { return "ssev_loyalty_" + (state.user ? state.user.id : "guest"); }
function getLoyalty() {
  const def = { bonusPoints: 0, spentPoints: 0, checkinDates: [], claimedVouchers: ["CHAOBAN"], usedVouchers: [], voucherClaims: {}, giftDate: "", refUsed: false, feedbackSent: false, feedbackRewarded: false, selectedVoucher: "" };
  let merged = { ...def };
  if (state.loyalty && typeof state.loyalty === "object") merged = { ...def, ...state.loyalty };
  else {
    try {
      const parsed = JSON.parse(localStorage.getItem(loyaltyKey()) || "null");
      if (parsed && typeof parsed === "object") merged = { ...def, ...parsed };
    } catch (_) {}
  }
  merged.voucherClaims = (merged.voucherClaims && typeof merged.voucherClaims === "object") ? { ...merged.voucherClaims } : {};
  for (const c of merged.claimedVouchers || []) {
    if (!merged.voucherClaims[c]) {
      const now = new Date();
      merged.voucherClaims[c] = { claimedAt: now.toISOString(), expiresAt: new Date(now.getTime() + 30 * 86400000).toISOString() };
    }
  }
  if (merged.selectedVoucher && !state.selectedVoucher) state.selectedVoucher = merged.selectedVoucher;
  return merged;
}
function stampVoucher(l, code) {
  const c = String(code || "").trim().toUpperCase();
  if (!c) return;
  if (!l.claimedVouchers.includes(c)) l.claimedVouchers.push(c);
  else l.usedVouchers = (l.usedVouchers || []).filter((x) => x !== c);
  const now = new Date();
  l.voucherClaims = l.voucherClaims || {};
  l.voucherClaims[c] = { claimedAt: now.toISOString(), expiresAt: new Date(now.getTime() + 30 * 86400000).toISOString() };
}
function voucherClaimInfo(l, code) {
  const rec = l && l.voucherClaims && l.voucherClaims[String(code || "").trim().toUpperCase()];
  if (!rec || !rec.expiresAt) return null;
  const expMs = new Date(rec.expiresAt).getTime();
  if (isNaN(expMs)) return null;
  const leftMs = expMs - Date.now();
  return { expired: leftMs <= 0, daysLeft: Math.max(0, Math.ceil(leftMs / 86400000)), expiresAt: rec.expiresAt };
}
const isVoucherExpired = (l, code) => { const i = voucherClaimInfo(l, code); return !!(i && i.expired); };
async function saveLoyalty(obj) {
  state.loyalty = { ...obj };
  try { localStorage.setItem(loyaltyKey(), JSON.stringify(obj)); } catch (_) {}
  if (!state.token) return;
  state.savingLoyalty = (state.savingLoyalty || 0) + 1;
  try {
    const res = await apiFetch("/api/loyalty/me", { method: "PUT", body: JSON.stringify(obj) });
    if (res && res.loyalty) {
      state.loyalty = res.loyalty;
      try { localStorage.setItem(loyaltyKey(), JSON.stringify(res.loyalty)); } catch (_) {}
    }
  } catch (_) {
  } finally {
    state.savingLoyalty = Math.max(0, (state.savingLoyalty || 1) - 1);
  }
}
function saveLoyaltySelected(code) {
  const l = getLoyalty(); l.selectedVoucher = code || ""; saveLoyalty(l);
}
function memberTierInfo() {
  const st = state.stats || {}, l = getLoyalty();
  const points = Math.max(0, (st.points || 0) + (l.bonusPoints || 0) - (l.spentPoints || 0));
  let tier = "Đồng", cls = "", pct = 0, nextAt = 100;
  if (points >= 600) { tier = "Kim cương"; cls = "tier-kimcuong"; pct = 15; nextAt = null; }
  else if (points >= 300) { tier = "Vàng"; cls = "tier-vang"; pct = 10; nextAt = 600; }
  else if (points >= 100) { tier = "Bạc"; cls = "tier-bac"; pct = 5; nextAt = 300; }
  return { points, tier, cls, pct, nextAt, totalEarned: (st.points || 0) + (l.bonusPoints || 0) };
}
function findPromoByCode(code) {
  const c = String(code || "").trim().toUpperCase();
  return loadPromos().find((p) => p.code === c) || SPECIAL_VOUCHERS[c] || null;
}
function availableUserVouchers() {
  const l = getLoyalty(), used = new Set(l.usedVouchers || []);
  return (l.claimedVouchers || []).filter((c) => !used.has(c) && !isVoucherExpired(l, c)).map(findPromoByCode).filter(Boolean);
}
function calcSwapDiscount(baseFee, code) {
  const info = memberTierInfo();
  const promo = code ? findPromoByCode(code) : null;
  let voucherDisc = 0;
  if (promo) {
    voucherDisc = promo.type === "pct" ? Math.min(promo.max || 50000, Math.round((baseFee * promo.value) / 100 / 100) * 100) : promo.value;
  }
  const afterVoucher = Math.max(0, baseFee - voucherDisc);
  const tierDisc = info.pct ? Math.round((afterVoucher * info.pct) / 100 / 100) * 100 : 0;
  const totalDisc = Math.min(baseFee, voucherDisc + tierDisc);
  const finalFee = Math.max(0, baseFee - totalDisc);
  const label = promo ? (tierDisc > 0 ? `${promo.code}+${info.tier}` : promo.code) : (tierDisc > 0 ? `HẠNG ${info.tier.toUpperCase()}` : "");
  return { baseFee, voucherDisc, tierDisc, totalDisc, finalFee, promo, label };
}
function pickSwapVoucher(code) {
  state.selectedVoucher = code || "";
  saveLoyaltySelected(state.selectedVoucher);
  renderPage();
}
async function markVoucherUsed(code) {
  const c = String(code || "").trim().toUpperCase();
  if (!c) return;
  const l = getLoyalty();
  if (!l.usedVouchers.includes(c)) l.usedVouchers.push(c);
  l.selectedVoucher = "";
  await saveLoyalty(l);
}
function homePromoStrip() {
  const info = memberTierInfo(), avail = availableUserVouchers(), l = getLoyalty();
  const today = new Date().toISOString().slice(0, 10);
  const canCheckin = !l.checkinDates.includes(today);
  return `<div class="promo-strip" onclick="go('rewards')">
    <div class="ps-ic">${icon("gift")}</div>
    <div style="flex:1;min-width:160px"><b>Ưu đãi &amp; Tri ân · ${avail.length} voucher</b>
      <span>${canCheckin ? "Chưa điểm danh (+5đ)" : `Hạng ${esc(info.tier)} · ${info.points}đ`}${info.pct ? ` · Giảm ${info.pct}%` : ""}</span></div>
    <button class="btn btn-sm btn-primary" onclick="event.stopPropagation();go('rewards')">Ưu đãi →</button>
  </div>`;
}
function todayDateStr() { return new Date().toISOString().slice(0, 10); }
async function doCheckin() {
  const l = getLoyalty(), today = todayDateStr();
  if (l.checkinDates.includes(today)) return toast("Hôm nay bạn đã điểm danh rồi!", "info");
  l.checkinDates.push(today);
  const isDay7 = l.checkinDates.length % 7 === 0;
  const pts = isDay7 ? 15 : 5;
  l.bonusPoints = (l.bonusPoints || 0) + pts;
  const extraMsg = isDay7 ? "+15 điểm (mốc 7 ngày)" : "+5 điểm";
  await saveLoyalty(l);
  toast(`Điểm danh ngày #${l.checkinDates.length}: ${extraMsg}`, "success", 4000);
  renderPage();
}
async function openDailyGift() {
  const l = getLoyalty(), today = todayDateStr();
  if (l.giftDate === today) return toast("Bạn đã mở Hộp quà Tri ân hôm nay rồi — quay lại vào ngày mai nhé!", "info");
  l.giftDate = today;
  const r = Math.random();
  let title = "", desc = "";
  if (r < 0.55) {
    l.bonusPoints = (l.bonusPoints || 0) + 5;
    title = "Tặng +5 điểm Tri ân!"; desc = "Điểm đã được cộng vào tài khoản — tích lũy mỗi ngày để đổi Voucher.";
  } else if (r < 0.80) {
    l.bonusPoints = (l.bonusPoints || 0) + 8;
    title = "Tặng +8 điểm Tri ân!"; desc = "Điểm thưởng đã cộng vào thẻ thành viên SmartSwapEV của bạn.";
  } else if (r < 0.88) {
    l.bonusPoints = (l.bonusPoints || 0) + 12;
    title = "Khá may mắn! +12 điểm Tri ân!"; desc = "Nhận thưởng điểm cao hôm nay — tiến gần hơn tới Voucher giảm giá.";
  } else if (r < 0.95) {
    stampVoucher(l, "QUABIMAT");
    title = "May mắn! Voucher giảm 10.000 đ (QUABIMAT)"; desc = "HSD 30 ngày · Đã lưu vào Kho Voucher — áp dụng ngay khi đổi pin.";
  } else {
    try {
      await post("/api/wallet/topup", { amount_vnd: 10000, payment_method: "DAILY_GIFT" });
      title = "Trúng lớn! +10.000đ Tiền thưởng!"; desc = "Đã cộng vào Tiền thưởng (không hết hạn, dùng để đổi pin).";
    } catch (_) {
      l.bonusPoints = (l.bonusPoints || 0) + 15;
      title = "Tặng +15 điểm Tri ân!"; desc = "Điểm thưởng đã được cộng vào thẻ thành viên.";
    }
  }
  await saveLoyalty(l);
  await refreshCore({ render: false });
  renderChrome(); renderPage();
  openModal(`<div class="modal-center"><div class="success-ic">${icon("gift")}</div><h3>${title}</h3>
    <p class="muted" style="font-size:13.5px;line-height:1.55;margin-bottom:18px">${desc}</p>
    <button class="btn btn-primary btn-block btn-lg" onclick="closeModal()">Tuyệt vời!</button></div>`);
}
function claimVoucher(code, silent = false) {
  const c = String(code || "").trim().toUpperCase();
  const p = findPromoByCode(c);
  if (!p) { toast(`Không tìm thấy mã ưu đãi "${c}"`, "error"); return false; }
  const l = getLoyalty();
  if (l.usedVouchers.includes(c)) { toast(`Bạn đã sử dụng mã ${c} rồi`, "warn"); return false; }
  if (isVoucherExpired(l, c)) { toast(`Mã ${c} đã hết hạn (30 ngày)`, "warn"); return false; }
  if (!l.claimedVouchers.includes(c)) {
    stampVoucher(l, c);
    saveLoyalty(l);
    if (!silent) toast(`Đã lưu mã ${c} (HSD 30 ngày)!`, "success");
  } else if (!silent) {
    toast(`Mã ${c} đã có sẵn trong kho của bạn`, "info");
  }
  renderPage();
  return true;
}
function applyPromoCode() {
  const el = $("promoInput");
  if (el && el.value.trim()) {
    if (claimVoucher(el.value.trim())) el.value = "";
  } else {
    toast("Vui lòng nhập mã giảm giá", "warn");
  }
}
function useVoucherNow(code) {
  const c = String(code || "").trim().toUpperCase();
  const l = getLoyalty();
  if (isVoucherExpired(l, c)) return toast(`Mã ${c} đã hết hạn (30 ngày)`, "warn");
  if (!l.claimedVouchers.includes(c)) stampVoucher(l, c);
  l.selectedVoucher = c;
  saveLoyalty(l);
  state.selectedVoucher = c;
  toast(`Đã chọn áp dụng mã ${c} cho phiên đổi pin`, "success");
  go("swap");
}
async function redeemReward(kind) {
  const info = memberTierInfo(), l = getLoyalty();
  const cost = kind === "v10" ? 120 : kind === "v15" ? 180 : kind === "topup15" ? 220 : 300;
  if (info.points < cost) return toast(`Cần ${cost} điểm (bạn đang có ${info.points} điểm)`, "warn");
  l.spentPoints = (l.spentPoints || 0) + cost;
  if (kind === "topup15") {
    try {
      await post("/api/wallet/topup", { amount_vnd: 15000, payment_method: "LOYALTY_REWARD" });
      await saveLoyalty(l);
      toast("Đổi 220 điểm thành công! Đã cộng +15.000đ vào Tiền thưởng", "success", 4500);
      await refreshCore();
    } catch (e) { toast(e.message, "error"); }
    return;
  }
  const code = kind === "v10" ? "QUADIEM10" : kind === "v15" ? "QUADIEM15" : "QUADIEM25";
  stampVoucher(l, code);
  await saveLoyalty(l);
  toast(`Đã đổi ${cost} điểm lấy Voucher ${code} (HSD 30 ngày)!`, "success", 4500);
  renderPage();
}
function myRefCode() { return "SSEV-" + String(state.user ? state.user.username : "DEMO").toUpperCase(); }
function copyRefCode() {
  const c = myRefCode();
  try { if (navigator.clipboard) navigator.clipboard.writeText(c); } catch (_) {}
  toast(`Đã sao chép mã giới thiệu: ${c}`, "success");
}
async function claimReferral() {
  const inp = $("refInput"), code = (inp ? inp.value : "").trim().toUpperCase();
  if (!code || !code.startsWith("SSEV-") || code.length < 7) return toast("Mã giới thiệu không hợp lệ (dạng SSEV-...)", "warn");
  if (code === myRefCode()) return toast("Không thể tự nhập mã của chính mình", "warn");
  const l = getLoyalty();
  if (l.refUsed) return toast("Tài khoản đã nhận thưởng giới thiệu bạn bè trước đó", "info");
  try {
    await post("/api/wallet/topup", { amount_vnd: 20000, payment_method: "REFERRAL_BONUS" });
    l.refUsed = true; l.bonusPoints = (l.bonusPoints || 0) + 20;
    await saveLoyalty(l);
    toast("Nhận thành công +20.000đ Tiền thưởng & +20 điểm Tri ân!", "success", 5000);
    await refreshCore();
  } catch (e) { toast(e.message, "error"); }
}
function calcEvMetrics(kmDay) {
  const info = memberTierInfo();
  const kmMonth = kmDay * 30;
  const swapsMonth = Math.max(1, Math.round((kmMonth / 52) * 10) / 10);
  const kwhPerSwap = 1.45;
  const rawSwapFee = 10000 + kwhPerSwap * 5000;
  const evCost = Math.round(swapsMonth * rawSwapFee * (1 - info.pct / 100));
  const gasCost = Math.round((kmMonth / 100) * 2.5 * 24500);
  const saveMonth = Math.max(0, gasCost - evCost);
  const co2Kg = Math.round(swapsMonth * kwhPerSwap * 0.8 * 10) / 10;
  return { kmMonth, swapsMonth, evCost, gasCost, saveMonth, saveYear: saveMonth * 12, co2Kg };
}
function updateCalcDom(val) {
  state.calcKm = Number(val) || 25;
  const m = calcEvMetrics(state.calcKm);
  if ($("calcKmLabel")) $("calcKmLabel").textContent = `${state.calcKm} km/ngày`;
  if ($("calcSwapCnt")) $("calcSwapCnt").textContent = `${m.swapsMonth} lượt/tháng`;
  if ($("calcEvCost")) $("calcEvCost").textContent = fmtVnd(m.evCost);
  if ($("calcGasCost")) $("calcGasCost").textContent = fmtVnd(m.gasCost);
  if ($("calcSaveMonth")) $("calcSaveMonth").textContent = fmtVnd(m.saveMonth);
  if ($("calcSaveYear")) $("calcSaveYear").textContent = fmtVnd(m.saveYear);
  if ($("calcCo2")) $("calcCo2").textContent = `${m.co2Kg} kg CO₂`;
}
async function adminCreatePromo(ev) {
  ev.preventDefault();
  const code = $("prCode").value.trim().toUpperCase().replace(/[^A-Z0-9_-]/g, "");
  const title = $("prTitle").value.trim();
  const type = $("prType").value;
  const val = parseInt($("prVal").value, 10) || 0;
  const max = parseInt($("prMax").value, 10) || val;
  if (code.length < 3 || !title || val <= 0) return toast("Vui lòng nhập đầy đủ mã, tiêu đề và mức giảm hợp lệ", "warn");
  const desc = type === "pct" ? `Giảm ${val}% tối đa ${fmtVnd(max)} khi đổi pin` : `Giảm trực tiếp ${fmtVnd(val)} cho mọi lượt đổi pin`;
  try {
    await post("/api/promos", { code, title, desc, type, value: val, max: type === "pct" ? max : val, tag: "Mới" });
    if ($("prSendNotice") && $("prSendNotice").checked) {
      try { await post("/api/notices", { title: `Ưu đãi mới: ${code}`, message: `${title} — Nhập mã ${code} tại mục Ưu đãi & Tri ân!`, level: "info", station_code: "PROMO" }); } catch (_) {}
    }
    toast(`Đã phát hành mã ưu đãi ${code}`, "success");
    await refreshCore();
  } catch (e) { toast(e.message, "error"); }
}
async function adminBroadcastPromo(code) {
  const p = findPromoByCode(code); if (!p) return;
  try {
    await post("/api/notices", { title: `Tri ân khách hàng: Mã ${p.code}`, message: `${p.title}. Vào mục Ưu đãi & Tri ân để nhận và dùng ngay!`, level: "info", station_code: "PROMO" });
    toast(`Đã phát thông báo mã ${p.code} tới toàn bộ khách hàng`, "success");
    await refreshCore();
  } catch (e) { toast(e.message, "error"); }
}
async function adminDeletePromo(code) {
  try {
    await apiFetch(`/api/promos/${encodeURIComponent(code)}`, { method: "DELETE" });
    toast(`Đã gỡ mã ${code}`, "info");
    await refreshCore();
  } catch (e) { toast(e.message, "error"); }
}

PAGES.rewards = () => {
  const promos = loadPromos();
  if (isAdmin()) {
    return `<div class="grid-2">
      <div class="card"><div class="card-head"><h3>Tạo mã khuyến mãi mới</h3></div>
        <form onsubmit="adminCreatePromo(event)">
          <div class="grid-2" style="gap:12px">
            <label class="field"><span>Mã voucher (viết liền)</span><div class="input-wrap"><input id="prCode" placeholder="VD: CUOITUAN20" required></div></label>
            <label class="field"><span>Loại ưu đãi</span><select class="select" id="prType"><option value="fixed">Giảm cố định (VND)</option><option value="pct">Giảm theo %</option></select></label>
          </div>
          <label class="field"><span>Tiêu đề chương trình</span><div class="input-wrap"><input id="prTitle" placeholder="VD: Tri ân cuối tuần — Giảm 15.000đ" required></div></label>
          <div class="grid-2" style="gap:12px">
            <label class="field"><span>Mức giảm (VND hoặc %)</span><div class="input-wrap"><input id="prVal" type="number" value="15000" required></div></label>
            <label class="field"><span>Giảm tối đa (VND, nếu %)</span><div class="input-wrap"><input id="prMax" type="number" value="20000"></div></label>
          </div>
          <label class="check-row" style="cursor:pointer"><input type="checkbox" id="prSendNotice" checked><span>Gửi thông báo trong mục Ưu đãi cho khách hàng</span></label>
          <button class="btn btn-primary btn-block">${icon("gift")} Phát hành mã ưu đãi</button>
        </form>
      </div>
      <div class="card"><div class="card-head"><h3>Mã đang kích hoạt</h3><span class="sub">${promos.length} mã · HSD 30 ngày</span></div>
        <div class="stack" style="gap:10px">${promos.map((p) => `<div class="voucher">
          <div class="v-badge">${p.type === "pct" ? `-${p.value}%` : `-${Math.round(p.value / 1000)}k`}<small>${esc(p.tag || "Ưu đãi")}</small></div>
          <div class="v-main"><b>${esc(p.title)}</b><p>${esc(p.desc)}</p>
            <div class="row-between" style="flex-wrap:wrap;gap:6px"><span class="v-code">${esc(p.code)}</span>
              <div style="display:flex;gap:6px"><button class="btn btn-sm btn-soft" onclick="adminBroadcastPromo('${esc(p.code)}')">Phát thông báo</button>
              ${p.builtin ? "" : `<button class="btn btn-sm btn-ghost" onclick="adminDeletePromo('${esc(p.code)}')">Xóa</button>`}</div></div></div>
        </div>`).join("")}</div>
      </div>
    </div>`;
  }

  const info = memberTierInfo(), l = getLoyalty(), today = todayDateStr();
  const checkedToday = l.checkinDates.includes(today), giftOpened = l.giftDate === today;
  const streakCnt = l.checkinDates.length % 7 || (l.checkinDates.length ? 7 : 0);
  const tierPctBar = info.nextAt ? Math.min(100, Math.round((info.points / info.nextAt) * 100)) : 100;
  const claimedSet = new Set(l.claimedVouchers || []), usedSet = new Set(l.usedVouchers || []);
  const allDisplayPromos = [...promos, ...Object.values(SPECIAL_VOUCHERS).filter((sp) => claimedSet.has(sp.code))];
  const calc = calcEvMetrics(state.calcKm || 25);

  return `<div class="stack">
    <div class="member-card ${info.cls}">
      <div class="mc-top">
        <div><span class="hero-chip">${icon("star")} HẠNG ${esc(info.tier.toUpperCase())}</span>
          <div class="mc-pts">${info.points.toLocaleString("vi-VN")} <span style="font-size:16px;font-weight:600;opacity:.85">điểm</span></div>
          <div style="font-size:13px;opacity:.92">${info.pct ? `Giảm tự động <b>-${info.pct}%</b> mỗi lần đổi` : "Đổi pin &amp; điểm danh để lên hạng Bạc (-5%)"}</div>
        </div>
        <div style="text-align:right"><div class="hero-chip">${availableUserVouchers().length} voucher</div></div>
      </div>
      <div class="tier-bar"><i style="width:${tierPctBar}%"></i></div>
      <div style="font-size:12px;margin-top:6px;opacity:.9">${info.nextAt ? `Còn ${info.nextAt - info.points} điểm lên hạng tiếp` : "Hạng cao nhất (-15%)"}</div>
      <div class="tier-perks">
        <div class="tp-item ${info.tier === "Đồng" ? "active" : ""}"><b>Đồng</b><br>0–99đ · 0%</div>
        <div class="tp-item ${info.tier === "Bạc" ? "active" : ""}"><b>Bạc</b><br>100+đ · -5%</div>
        <div class="tp-item ${info.tier === "Vàng" ? "active" : ""}"><b>Vàng</b><br>300+đ · -10%</div>
        <div class="tp-item ${info.tier === "Kim cương" ? "active" : ""}"><b>Kim cương</b><br>600+đ · -15%</div>
      </div>
    </div>

    <div class="grid-2">
      <div class="card">
        <div class="card-head"><div><h3>Điểm danh 7 ngày</h3><div class="sub">Ngày 1–6: +5đ · Ngày 7: +15đ</div></div>
          <span class="badge b-green">${l.checkinDates.length} ngày</span></div>
        <div class="checkin-grid">
          ${[1, 2, 3, 4, 5, 6, 7].map((d) => `<div class="ck-day ${d <= streakCnt ? "done" : ""} ${d === 7 ? "bonus" : ""}">
            <span>Ng ${d}</span><b>${d === 7 ? "+15đ" : "+5đ"}</b><span>${d <= streakCnt ? "✔" : "•"}</span>
          </div>`).join("")}
        </div>
        <button class="btn ${checkedToday ? "btn-ghost" : "btn-primary"} btn-block" onclick="doCheckin()" ${checkedToday ? "disabled" : ""}>
          ${checkedToday ? "✔ Đã điểm danh hôm nay" : ((l.checkinDates.length + 1) % 7 === 0 ? "Điểm danh (+15đ)" : "Điểm danh (+5đ)")}
        </button>
      </div>
      <div class="card" style="display:flex;flex-direction:column;justify-content:space-between;gap:14px">
        <div class="gift-box">
          <div class="gift-ic">${icon("gift")}</div>
          <div style="flex:1;min-width:160px"><b style="font-size:15px">Hộp quà mỗi ngày</b>
            <p class="small muted" style="margin:4px 0 10px">+5–12đ · May mắn trúng Voucher -10k hoặc +10k Tiền thưởng.</p>
            <button class="btn btn-sm ${giftOpened ? "btn-ghost" : "btn-primary"}" onclick="openDailyGift()" ${giftOpened ? "disabled" : ""}>
              ${giftOpened ? "Đã mở hôm nay" : "Mở hộp quà"}
            </button>
          </div>
        </div>
        <div>
          <div style="font-size:13px;font-weight:700;margin-bottom:8px">Giới thiệu bạn · Nhận +20.000đ Tiền thưởng</div>
          <div class="row-between" style="margin-bottom:8px;flex-wrap:wrap">
            <span class="v-code" style="font-size:12.5px;padding:5px 10px">${esc(myRefCode())}</span>
            <button class="btn btn-sm btn-soft" onclick="copyRefCode()">${icon("copy")} Sao chép</button>
          </div>
          <div style="display:flex;gap:8px"><input class="input" id="refInput" placeholder="Mã bạn bè (SSEV-...)" ${l.refUsed ? "disabled" : ""}>
            <button class="btn btn-primary" onclick="claimReferral()" ${l.refUsed ? "disabled" : ""}>${l.refUsed ? "Đã nhận" : "Nhận"}</button></div>
        </div>
      </div>
    </div>

    <div class="card">
      <div class="card-head"><div><h3>Kho Voucher</h3><div class="sub">HSD 30 ngày kể từ ngày nhận / đổi</div></div>
        <div style="display:flex;gap:8px;flex-wrap:wrap"><input class="input" id="promoInput" style="width:155px" placeholder="Nhập mã…">
          <button class="btn btn-sm btn-primary" onclick="applyPromoCode()">Nhận</button></div>
      </div>
      <div class="voucher-grid">
        ${allDisplayPromos.map((p) => {
          const isClaimed = claimedSet.has(p.code), isUsed = usedSet.has(p.code), isPicked = state.selectedVoucher === p.code;
          const expInfo = isClaimed ? voucherClaimInfo(l, p.code) : null;
          const isExp = !!(expInfo && expInfo.expired);
          const hsdLine = isClaimed && expInfo
            ? `<div class="small muted" style="margin-bottom:6px">${isExp ? "Đã hết hạn (30 ngày)" : `HSD: ${new Date(expInfo.expiresAt).toLocaleDateString("vi-VN")} (còn ${expInfo.daysLeft} ngày)`}</div>`
            : `<div class="small muted" style="margin-bottom:6px">HSD: 30 ngày sau khi lưu</div>`;
          return `<div class="voucher ${isUsed || isExp ? "used" : ""}">
            <div class="v-badge">${p.type === "pct" ? `-${p.value}%` : `-${Math.round(p.value / 1000)}k`}<small>${esc(p.tag || "Ưu đãi")}</small></div>
            <div class="v-main"><b>${esc(p.title)}</b><p>${esc(p.desc)}</p>${hsdLine}
              <div class="row-between" style="flex-wrap:wrap;gap:6px"><span class="v-code">${esc(p.code)}</span>
                ${isUsed ? `<span class="badge b-gray">Đã dùng</span>`
                  : isExp ? `<span class="badge b-red">Hết hạn</span>`
                  : isClaimed ? `<button class="btn btn-sm ${isPicked ? "btn-soft" : "btn-primary"}" onclick="useVoucherNow('${esc(p.code)}')">${isPicked ? "Đang chọn ✓" : "Dùng ngay"}</button>`
                  : `<button class="btn btn-sm btn-soft" onclick="claimVoucher('${esc(p.code)}')">Lưu mã</button>`}
              </div>
            </div>
          </div>`;
        }).join("")}
      </div>
    </div>

    <div class="card"><div class="card-head"><div><h3>Đổi điểm lấy quà</h3><div class="sub">Điểm khả dụng: <b>${info.points} điểm</b></div></div></div>
      <div class="grid-2" style="gap:10px">
        <div class="ob-item"><div class="ob-dot">${icon("ticket")}</div><div class="is-main"><b>Voucher -10.000đ (QUADIEM10)</b><span class="small muted">120 điểm · HSD 30 ngày</span></div><button class="btn btn-sm btn-primary" onclick="redeemReward('v10')">Đổi 120đ</button></div>
        <div class="ob-item"><div class="ob-dot">${icon("ticket")}</div><div class="is-main"><b>Voucher -15.000đ (QUADIEM15)</b><span class="small muted">180 điểm (~15 ngày) · HSD 30 ngày</span></div><button class="btn btn-sm btn-primary" onclick="redeemReward('v15')">Đổi 180đ</button></div>
        <div class="ob-item"><div class="ob-dot">${icon("wallet")}</div><div class="is-main"><b>Cộng +15.000đ Tiền thưởng</b><span class="small muted">220 điểm · Không hết hạn</span></div><button class="btn btn-sm btn-primary" onclick="redeemReward('topup15')">Đổi 220đ</button></div>
        <div class="ob-item"><div class="ob-dot">${icon("star")}</div><div class="is-main"><b>Voucher VIP -25.000đ (QUADIEM25)</b><span class="small muted">300 điểm · HSD 30 ngày</span></div><button class="btn btn-sm btn-primary" onclick="redeemReward('v25')">Đổi 300đ</button></div>
      </div>
    </div>

    <details class="card card-collapse">
      <summary><div><h3 style="margin:0">Ước tính tiết kiệm so với xe xăng</h3><div class="sub">Chạm để tính chi phí tháng/năm theo km mỗi ngày</div></div></summary>
      <div class="calc-box">
        <div class="row-between"><span class="small muted">Quãng đường/ngày</span><b id="calcKmLabel" style="color:var(--primary);font-size:17px">${state.calcKm || 25} km/ngày</b></div>
        <input type="range" min="5" max="100" step="5" value="${state.calcKm || 25}" oninput="updateCalcDom(this.value)">
        <div class="metric-list" style="grid-template-columns:1fr 1fr">
          <div class="metric"><span>Số lượt/tháng</span><b id="calcSwapCnt">${calc.swapsMonth} lượt/tháng</b></div>
          <div class="metric"><span>CO₂ giảm/tháng</span><b id="calcCo2" style="color:var(--primary)">${calc.co2Kg} kg CO₂</b></div>
          <div class="metric"><span>Chi phí SmartSwapEV</span><b id="calcEvCost">${fmtVnd(calc.evCost)}</b></div>
          <div class="metric"><span>Tiền xăng</span><b id="calcGasCost" style="color:var(--warn)">${fmtVnd(calc.gasCost)}</b></div>
        </div>
        <div class="estimate" style="margin-top:12px"><span>Tiết kiệm/tháng</span>
          <b><span id="calcSaveMonth">${fmtVnd(calc.saveMonth)}</span> <span class="small muted" style="font-weight:500">/ <span id="calcSaveYear">${fmtVnd(calc.saveYear)}</span>/năm</span></b></div>
      </div>
    </details>
  </div>`;
};

/* ---------------------------- TÀI KHOẢN ---------------------------- */
PAGES.profile = () => {
  const u = state.user, bio = getBio(), st = state.stats || {}, mi = memberTierInfo();
  const row = (ic, color, title, sub, end) => `<div class="setting-row"><div class="sr-ic ${color}">${icon(ic)}</div><div class="sr-main"><b>${title}</b><span>${sub}</span></div>${end}</div>`;
  return `<div class="grid-2"><div class="stack">
    <div class="card"><div class="profile-head"><div class="avatar lg">${esc(initials(u.full_name))}</div><div><h2>${esc(u.full_name)}</h2><div class="sub">${esc(u.email || "Chưa có Gmail")} · ${esc(u.phone || "")}</div>
      <div style="display:flex;gap:6px;margin-top:8px"><span class="badge ${isAdmin() ? "b-violet" : "b-green"}">${isAdmin() ? "Quản trị viên NOC" : "Khách hàng"}</span>${isAdmin() ? "" : `<span class="badge b-warn">${icon("star")} ${esc(mi.tier)}</span>`}</div></div></div>
      <div class="metric-list mt" style="grid-template-columns:repeat(3,1fr)"><div class="metric"><span>Lượt đổi</span><b>${st.total_swaps || 0}</b></div><div class="metric"><span>Điểm</span><b>${mi.points}</b></div><div class="metric"><span>Thẻ RFID</span><b style="font-size:12px">${esc(u.rfid_uid || "—")}</b></div></div></div>
    <div class="card"><div class="card-head"><h3>Thông tin cá nhân</h3></div><form onsubmit="saveProfile(event)">
      <label class="field"><span>Họ và tên</span><div class="input-wrap"><input id="pfName" value="${esc(u.full_name)}" required></div></label>
      <div class="grid-2" style="gap:12px"><label class="field"><span>Số điện thoại</span><div class="input-wrap"><input id="pfPhone" value="${esc(u.phone || "")}"></div></label><label class="field"><span>Biển số xe</span><div class="input-wrap"><input id="pfPlate" value="${esc(u.vehicle_plate || "")}"></div></label></div>
      <label class="field"><span>Gmail / Email</span><div class="input-wrap"><input id="pfEmail" type="email" value="${esc(u.email || "")}"></div></label>
      <button class="btn btn-primary btn-block">Lưu thay đổi</button></form></div></div>
    <div class="stack"><div class="card"><div class="card-head"><h3>Bảo mật</h3></div>
      ${row("finger", "b-blue", "Vân tay / Touch ID", bio ? `Đã bật (${bioLabel()})` : "Đăng nhập 1 chạm", `<label class="switch"><input type="checkbox" id="bioSwitch" ${bio ? "checked" : ""} onchange="toggleBiometric(this.checked)"><span class="track"></span></label>`)}
      ${state.devices.length ? `<div style="padding:4px 0 8px"><div class="small muted" style="margin-bottom:4px">Thiết bị</div>${state.devices.map((d) => `<div class="device">${icon("phone")}<div class="grow"><b>${esc(d.device_name)}</b><br><span class="muted">${d.method === "WEBAUTHN" ? "Sinh trắc học" : "Mô phỏng"} · ${d.last_used_at ? timeAgo(d.last_used_at) : "Mới"}</span></div><button class="btn btn-sm btn-ghost" onclick="removeDevice('${esc(d.credential_id)}')">Thu hồi</button></div>`).join("")}</div>` : ""}
      ${row("lock", "b-green", "Đổi mật khẩu", "Bảo vệ tài khoản", `<button class="btn btn-sm btn-ghost" onclick="openChangePw()">Đổi</button>`)}</div>
    <div class="card"><div class="card-head"><h3>Giao diện</h3></div>
      ${row("moon", "b-violet", "Chế độ tối", "Giảm chói ban đêm", `<label class="switch"><input type="checkbox" ${document.documentElement.dataset.theme === "dark" ? "checked" : ""} onchange="toggleTheme()"><span class="track"></span></label>`)}
      ${isAdmin() ? row("bell", "b-warn", "Còi cảnh báo", "Phát âm thanh khẩn cấp", `<label class="switch"><input type="checkbox" ${state.alarmSound ? "checked" : ""} onchange="state.alarmSound=this.checked"><span class="track"></span></label>`) : ""}
      ${row("phone", "b-blue", "Xem dạng điện thoại", "Khung di động", `<label class="switch"><input type="checkbox" ${document.body.classList.contains("mobile-preview") ? "checked" : ""} onchange="togglePreview()"><span class="track"></span></label>`)}</div>
    <div class="card"><div class="card-head"><h3>Tiện ích &amp; Hỗ trợ</h3></div>
      ${row("gift", "b-violet", "Ưu đãi &amp; Tri ân", "Điểm thưởng &amp; voucher", `<button class="btn btn-sm btn-soft" onclick="go('rewards')">Mở</button>`)}
      ${row("book", "b-blue", "Hướng dẫn", "Các bước thao tác", `<button class="btn btn-sm btn-ghost" onclick="go('guide')">Xem</button>`)}
      ${isAdmin() ? row("user", "b-green", "Khách hàng &amp; Doanh thu", "Ví &amp; đánh giá", `<button class="btn btn-sm btn-ghost" onclick="go('customers')">Mở</button>`)
        : row("battery", "b-green", "Pin của tôi", "SoH, nhiệt độ &amp; BMS", `<button class="btn btn-sm btn-ghost" onclick="go('battery')">Xem</button>`) + row("star", "b-warn", "Đánh giá ứng dụng", "Góp ý 1 lần", `<button class="btn btn-sm btn-ghost" onclick="go('feedback')">Mở</button>`)}
      ${row("help", "b-gray", "Hotline 24/7", "1900 6868", "")}
      ${row("bolt", API_BASE || !window.__DEMO__ ? "b-green" : "b-blue", API_BASE || !window.__DEMO__ ? "Máy chủ trực tuyến" : "Demo cục bộ", API_BASE ? esc(API_BASE) : !window.__DEMO__ ? "Đồng bộ thời gian thực" : "Lưu tại trình duyệt", "")}
      <button class="btn btn-danger btn-block mt" onclick="logout()">${icon("logout")} Đăng xuất</button></div></div></div>`;
};
async function saveProfile(ev) {
  ev.preventDefault();
  try { await apiFetch("/api/users/me", { method: "PUT", body: JSON.stringify({ full_name: $("pfName").value, phone: $("pfPhone").value, email: $("pfEmail").value, vehicle_plate: $("pfPlate").value }) }); toast("Đã cập nhật thông tin", "success"); await refreshCore(); } catch (e) { toast(e.message, "error"); }
}
function openChangePw() {
  openModal(`<h3>Đổi mật khẩu</h3><div style="margin-top:14px"><label class="field"><span>Mật khẩu hiện tại</span><div class="input-wrap"><input id="cpOld" type="password"></div></label>
    <label class="field"><span>Mật khẩu mới</span><div class="input-wrap"><input id="cpNew" type="password"></div></label>
    <div class="row-between"><button class="btn btn-ghost" style="flex:1" onclick="closeModal()">Hủy</button><button class="btn btn-primary" style="flex:1" onclick="doChangePw()">Lưu</button></div></div>`);
}
async function doChangePw() { try { await post("/api/auth/change-password", { old_password: $("cpOld").value, new_password: $("cpNew").value }); closeModal(); toast("Đã đổi mật khẩu", "success"); } catch (e) { toast(e.message, "error"); } }

/* ============================ 6. KHỞI ĐỘNG ============================ */
async function enterApp() {
  closeModal();
  const h = location.hash.replace("#", "");
  state.page = canAccess(h) ? h : "home";
  applyLayout();
  if (state.user) { renderChrome(); $("page").innerHTML = '<div class="skel-page"><div class="skeleton"></div><div class="skeleton"></div><div class="skeleton"></div></div>'; }
  await refreshCore({ render: false }); if (!state.user) return;
  if (!canAccess(state.page)) state.page = "home";
  renderChrome(); renderPage(); connectSSE();
  if (navigator.geolocation && !state.pos.real) navigator.geolocation.getCurrentPosition((p) => { state.pos = { lat: p.coords.latitude, lng: p.coords.longitude, real: true }; if (["home", "stations", "swap"].includes(state.page)) renderPage(); }, () => {}, { timeout: 4000 });
}
window.addEventListener("resize", () => { applyLayout(); if (state.user) { renderChrome(); if (state.page === "stations") drawChart(); } });
window.addEventListener("hashchange", () => { const h = location.hash.replace("#", ""); if (state.user && h !== state.page) go(canAccess(h) ? h : "home"); });
window.addEventListener("DOMContentLoaded", async () => {
  const theme = localStorage.getItem("ssev_theme") || "light";
  document.documentElement.dataset.theme = theme;
  syncThemeMeta(theme);
  if (localStorage.getItem("ssev_preview") === "1") document.body.classList.add("mobile-preview");
  applyLayout();
  if (state.token) {
    try { const me = await apiFetch("/api/auth/me"); state.user = me.user; await enterApp(); return; } catch (_) { state.token = ""; localStorage.removeItem("smartswapev_token"); }
  }
  renderAuth();
});
setInterval(() => { if (state.user && ["stations", "battery"].includes(state.page) && !document.hidden) { /* SSE đã cập nhật; chỉ vẽ lại biểu đồ khi cần */ } }, 15000);
