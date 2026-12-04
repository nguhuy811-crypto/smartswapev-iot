/* SmartSwapEV — bản "mở là chạy" trên trình duyệt (GitHub Pages).
 * Chạy Backend (Tầng 2) + Phần cứng mô phỏng (Tầng 1) bằng Python thật qua Pyodide (WebAssembly),
 * rồi nạp App (Tầng 3). Mọi lời gọi /api/* và /api/stream được chuyển vào Python trong trình duyệt. */
(async function () {
  window.__DEMO__ = true;
  const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v0.27.2/full/";
  const origFetch = window.fetch.bind(window);

  const style = document.createElement("style");
  style.textContent = `
    #demoSplash{position:fixed;inset:0;z-index:9999;display:grid;place-items:center;background:radial-gradient(900px 560px at 10% 0%,rgba(16,217,160,.25),transparent 60%),radial-gradient(800px 560px at 100% 10%,rgba(99,102,241,.3),transparent 60%),#050a16;color:#eef3ff;font-family:Inter,"Segoe UI",system-ui,sans-serif;text-align:center;padding:24px}
    #demoSplash .logo{width:76px;height:76px;border-radius:24px;margin:0 auto 20px;display:grid;place-items:center;font-size:36px;background:linear-gradient(135deg,#10d9a0,#06b6d4 55%,#3b82f6);box-shadow:0 20px 44px -12px #10d9a0;animation:dsPulse 1.8s infinite}
    #demoSplash h1{margin:0 0 6px;font-size:26px;letter-spacing:-.8px}#demoSplash p{margin:4px 0;color:#9fb2d0;font-size:14px;max-width:420px}
    #demoSplash .bar{width:260px;height:6px;border-radius:6px;background:rgba(255,255,255,.12);margin:20px auto 10px;overflow:hidden}
    #demoSplash .bar i{display:block;height:100%;width:40%;border-radius:6px;background:linear-gradient(90deg,#10d9a0,#38bdf8);animation:dsBar 1.4s ease-in-out infinite}
    @keyframes dsPulse{0%,100%{transform:scale(1)}50%{transform:scale(1.07)}}@keyframes dsBar{0%{margin-left:-40%}100%{margin-left:100%}}
    #demoBadge{position:fixed;left:14px;bottom:14px;z-index:90;display:flex;gap:8px;align-items:center;padding:7px 8px 7px 12px;border-radius:999px;font:600 11.5px Inter,system-ui,sans-serif;background:rgba(15,25,48,.88);color:#c5d0e6;border:1px solid rgba(148,170,214,.3);backdrop-filter:blur(12px);box-shadow:0 10px 30px -10px rgba(0,0,0,.6)}
    #demoBadge b{color:#10d9a0}#demoBadge button{border:none;border-radius:999px;padding:5px 10px;font:700 11px Inter,system-ui,sans-serif;cursor:pointer;background:rgba(255,255,255,.12);color:#fff}
    #demoBadge button:hover{background:rgba(251,93,109,.5)}
    .demo-sim{display:flex;gap:6px;flex-wrap:wrap}`;
  document.head.appendChild(style);

  const splash = document.createElement("div");
  splash.id = "demoSplash";
  splash.innerHTML = `<div><div class="logo">⚡</div><h1>SmartSwapEV</h1><p id="demoMsg">Đang khởi động hệ thống 3 tầng ngay trong trình duyệt của bạn…</p>
    <div class="bar"><i></i></div><p style="font-size:12px">Lần đầu mất khoảng 10–25 giây (tải Python chạy trên WebAssembly). Những lần sau nhanh hơn.</p></div>`;
  document.body.appendChild(splash);
  const msg = (t) => { const m = document.getElementById("demoMsg"); if (m) m.textContent = t; };
  const loadScript = (src) => new Promise((res, rej) => { const s = document.createElement("script"); s.src = src; s.onload = res; s.onerror = () => rej(new Error("Không tải được " + src)); document.head.appendChild(s); });

  try {
    msg("Đang tải trình thông dịch Python (WebAssembly)…");
    await loadScript(PYODIDE + "pyodide.js");
    const py = await loadPyodide({ indexURL: PYODIDE });
    msg("Đang nạp thư viện SQLite…");
    await py.loadPackage("sqlite3");
    try { await py.loadPackage("hashlib"); } catch (_) { /* có bản PBKDF2 dự phòng */ }
    msg("Đang nạp mã Backend + Phần cứng mô phỏng…");
    const zip = await (await origFetch("backend.zip")).arrayBuffer();
    py.unpackArchive(zip, "zip", { extractDir: "/home/pyodide/ssev" });
    py.runPython(`import sys\nsys.path.insert(0, "/home/pyodide/ssev/static-demo")`);
    const demo = py.pyimport("demo_runtime");
    msg("Đang khởi tạo cơ sở dữ liệu & tủ đổi pin…");
    const saved = localStorage.getItem("ssev_demo_db") || "";
    try { demo.boot(saved); }
    catch (e) { if (!saved) throw e; localStorage.removeItem("ssev_demo_db"); demo.boot(""); }

    /* ---- Chuyển /api/* vào Python ---- */
    let saveTimer = null;
    const saveDb = () => { try { localStorage.setItem("ssev_demo_db", demo.export_db()); } catch (_) {} };
    const scheduleSave = () => { clearTimeout(saveTimer); saveTimer = setTimeout(saveDb, 1500); };
    window.fetch = async (input, init = {}) => {
      const url = typeof input === "string" ? input : input.url;
      if (!url.startsWith("/api/")) return origFetch(input, init);
      const method = (init.method || "GET").toUpperCase();
      let headers = init.headers || {};
      if (headers instanceof Headers) headers = Object.fromEntries(headers.entries());
      const res = JSON.parse(demo.dispatch(method, url, JSON.stringify(headers), init.body || ""));
      if (method !== "GET") scheduleSave();
      return new Response(res.body, { status: res.status, headers: { "Content-Type": res.ctype } });
    };

    /* ---- EventSource giả: đọc sự kiện realtime từ Python ---- */
    window.EventSource = class FakeEventSource {
      constructor() {
        this.listeners = {}; this.onerror = null; this.closed = false;
        this.cid = demo.stream_open();
        setTimeout(() => this.emit("connected", JSON.stringify({ event: "connected", data: {}, ts: new Date().toISOString() })), 50);
        this.timer = setInterval(() => this.poll(), 700);
      }
      addEventListener(type, fn) { (this.listeners[type] = this.listeners[type] || []).push(fn); }
      emit(type, data) { (this.listeners[type] || []).forEach((fn) => { try { fn({ data }); } catch (e) { console.warn(e); } }); }
      poll() {
        if (this.closed) return;
        const raw = demo.stream_pull(this.cid);
        if (raw === "null") { this.cid = demo.stream_open(); return; }
        JSON.parse(raw).forEach(([type, payload]) => this.emit(type, payload));
      }
      close() { this.closed = true; clearInterval(this.timer); try { demo.stream_close(this.cid); } catch (_) {} }
    };

    /* ---- Phần cứng mô phỏng + tự xử lý sự cố chạy định kỳ ---- */
    setInterval(() => { try { demo.sim_tick(); } catch (e) { console.warn("sim", e); } }, 2000);
    setInterval(() => { try { demo.resolver_tick(); } catch (e) { console.warn("resolver", e); } }, 3000);
    setInterval(saveDb, 20000);
    window.addEventListener("beforeunload", saveDb);
    window.DEMO = {
      sim(station, name, slot) { demo.sim_scenario(station, name, slot || 4); scheduleSave(); },
    };

    /* ---- Huy hiệu "chế độ dùng thử" + nút đặt lại ---- */
    const badge = document.createElement("div");
    badge.id = "demoBadge";
    badge.innerHTML = `<span><b>●</b> Bản dùng thử trên trình duyệt · dữ liệu lưu trên máy bạn</span><button id="demoReset">Đặt lại</button>`;
    document.body.appendChild(badge);
    document.getElementById("demoReset").onclick = () => {
      if (confirm("Xóa toàn bộ dữ liệu dùng thử trên trình duyệt này và bắt đầu lại?")) {
        localStorage.removeItem("ssev_demo_db"); localStorage.removeItem("smartswapev_token"); location.reload();
      }
    };

    msg("Sẵn sàng!");
    await loadScript("js/app.js");
    window.dispatchEvent(new Event("DOMContentLoaded")); // app.js khởi động khi nhận sự kiện này
    splash.remove();
  } catch (err) {
    console.error(err);
    splash.innerHTML = `<div><div class="logo">⚠️</div><h1>Không khởi động được</h1><p>${String(err.message || err)}</p><p>Hãy thử tải lại trang (Ctrl+F5) hoặc dùng Chrome/Edge/Safari bản mới và kiểm tra kết nối Internet (cần tải Python WebAssembly từ CDN).</p></div>`;
  }
})();
