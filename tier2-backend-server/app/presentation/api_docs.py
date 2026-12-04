"""Interactive HTML API documentation page served at /api/docs."""

API_DOCS_HTML = """<!DOCTYPE html>
<html lang="vi">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>SmartSwapEV IoT — API Documentation (Tier 2)</title>
  <style>
    body { font-family: system-ui, -apple-system, sans-serif; background: #0b131e; color: #e2e8f0; margin: 0; padding: 24px; line-height: 1.5; }
    .wrap { max-width: 1020px; margin: 0 auto; }
    h1 { color: #34d399; margin-bottom: 4px; }
    .sub { color: #94a3b8; margin-bottom: 24px; }
    .card { background: #132033; border: 1px solid #24364f; border-radius: 10px; padding: 16px; margin-bottom: 14px; }
    .ep { display: flex; gap: 10px; align-items: center; margin-bottom: 6px; font-family: monospace; font-size: 14px; }
    .m { padding: 2px 8px; border-radius: 5px; font-weight: 700; font-size: 12px; }
    .GET { background: #064e3b; color: #6ee7b7; }
    .POST { background: #1e3a8a; color: #93c5fd; }
    .PUT { background: #78350f; color: #fcd34d; }
    code { background: #0f172a; padding: 2px 6px; border-radius: 4px; color: #7dd3fc; }
    button { background: #10b981; color: #052e16; border: none; border-radius: 6px; padding: 8px 14px; font-weight: 700; cursor: pointer; }
    pre { background: #09101a; padding: 12px; border-radius: 8px; overflow-x: auto; font-size: 12px; color: #a7f3d0; }
  </style>
</head>
<body>
  <div class="wrap">
    <h1>SmartSwapEV IoT — Tier 2 Backend API</h1>
    <p class="sub">Hệ thống Quản lý Mạng lưới Tủ Đổi Pin Tự động Xe Máy Điện (QR/RFID + BMS + Thanh toán IoT)</p>

    <div class="card">
      <button onclick="probeHealth()">Kiểm tra /api/health</button>
      <button onclick="probeStations()" style="margin-left:8px;background:#38bdf8;color:#082f49;">Xem /api/stations</button>
      <pre id="out">Nhấn nút phía trên để kiểm tra API trực tiếp...</pre>
    </div>

    <div class="card">
      <h3>1. Xác thực (SĐT/Gmail, OTP, Vân tay) & QR/RFID</h3>
      <div class="ep"><span class="m POST">POST</span><span>/api/auth/login {identifier: SĐT | Gmail | username, password}</span></div>
      <div class="ep"><span class="m POST">POST</span><span>/api/auth/register</span></div>
      <div class="ep"><span class="m POST">POST</span><span>/api/auth/otp/request &nbsp;·&nbsp; /api/auth/otp/verify</span></div>
      <div class="ep"><span class="m POST">POST</span><span>/api/auth/biometric/enroll &nbsp;·&nbsp; /login &nbsp;·&nbsp; /disable</span></div>
      <div class="ep"><span class="m GET">GET</span><span>/api/auth/biometric (danh sách thiết bị vân tay)</span></div>
      <div class="ep"><span class="m POST">POST</span><span>/api/auth/change-password</span></div>
      <div class="ep"><span class="m PUT">PUT</span><span>/api/users/me</span></div>
      <div class="ep"><span class="m GET">GET</span><span>/api/stats/me (lượt đổi, kWh, CO₂, điểm thưởng)</span></div>
      <div class="ep"><span class="m GET">GET</span><span>/api/auth/me</span></div>
      <div class="ep"><span class="m POST">POST</span><span>/api/auth/qr-token</span></div>
    </div>

    <div class="card">
      <h3>2. Trạm, Ngăn tủ, BMS & Telemetry</h3>
      <div class="ep"><span class="m GET">GET</span><span>/api/stations</span></div>
      <div class="ep"><span class="m GET">GET</span><span>/api/stations/&lt;station_code&gt;</span></div>
      <div class="ep"><span class="m GET">GET</span><span>/api/batteries</span></div>
      <div class="ep"><span class="m GET">GET</span><span>/api/telemetry/history?station_code=STN-HUST-01</span></div>
      <div class="ep"><span class="m GET">GET</span><span>/api/stream (Server-Sent Events)</span></div>
    </div>

    <div class="card">
      <h3>3. Quy trình Đổi Pin & Thanh toán Tự động</h3>
      <div class="ep"><span class="m POST">POST</span><span>/api/swaps/initiate</span></div>
      <div class="ep"><span class="m POST">POST</span><span>/api/swaps/&lt;code_or_id&gt;/return</span></div>
      <div class="ep"><span class="m POST">POST</span><span>/api/swaps/&lt;code_or_id&gt;/dispense</span></div>
      <div class="ep"><span class="m POST">POST</span><span>/api/swaps/&lt;code_or_id&gt;/cancel</span></div>
      <div class="ep"><span class="m GET">GET</span><span>/api/swaps</span></div>
      <div class="ep"><span class="m GET">GET</span><span>/api/wallet</span></div>
      <div class="ep"><span class="m POST">POST</span><span>/api/wallet/topup</span></div>
    </div>

    <div class="card">
      <h3>4. An toàn Cháy nổ, Điều khiển & Cấu hình (RBAC)</h3>
      <div class="ep"><span class="m GET">GET</span><span>/api/alerts</span></div>
      <div class="ep"><span class="m POST">POST</span><span>/api/alerts/&lt;id&gt;/ack</span></div>
      <div class="ep"><span class="m POST">POST</span><span>/api/alerts/&lt;id&gt;/resolve</span></div>
      <div class="ep"><span class="m POST">POST</span><span>/api/stations/&lt;code&gt;/control (ADMIN)</span></div>
      <div class="ep"><span class="m GET">GET</span><span>/api/rules</span></div>
      <div class="ep"><span class="m PUT">PUT</span><span>/api/rules/&lt;station_code&gt; (ADMIN)</span></div>
      <div class="ep"><span class="m GET">GET</span><span>/api/audit-logs (ADMIN)</span></div>
    </div>

    <div class="card">
      <h3>5. Giao tiếp Tầng 1 Phần cứng (Edge IoT)</h3>
      <div class="ep"><span class="m POST">POST</span><span>/api/iot/telemetry</span></div>
      <div class="ep"><span class="m POST">POST</span><span>/api/iot/commands/&lt;id&gt;/ack</span></div>
      <div class="ep"><span class="m POST">POST</span><span>/api/iot/rfid-tap</span></div>
      <div class="ep"><span class="m POST">POST</span><span>/api/iot/swap-event</span></div>
    </div>
  </div>
  <script>
    async function probeHealth() {
      const r = await fetch('/api/health');
      document.getElementById('out').textContent = JSON.stringify(await r.json(), null, 2);
    }
    async function probeStations() {
      const r = await fetch('/api/stations');
      document.getElementById('out').textContent = JSON.stringify(await r.json(), null, 2);
    }
  </script>
</body>
</html>
"""
