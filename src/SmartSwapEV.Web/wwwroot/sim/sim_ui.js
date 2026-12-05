let selectedStationCode = "STN-HUST-01";
let latestState = null;

function selectStation(code) {
  selectedStationCode = code;
  render();
}

async function fetchState() {
  try {
    const res = await fetch("/sim/state");
    latestState = await res.json();
    render();
  } catch (err) {
    console.error("Failed to poll simulator state", err);
  }
}

function render() {
  if (!latestState || !latestState.stations) return;
  const st = latestState.stations.find((s) => s.station_code === selectedStationCode) || latestState.stations[0];
  if (!st) return;

  document.getElementById("stationTitle").textContent = `${st.station_code} — ${st.name}`;

  const wifiBadge = document.getElementById("wifiBadge");
  if (st.wifi_connected) {
    wifiBadge.className = "badge " + (st.last_sync_ok ? "badge-ok" : "badge-warn");
    wifiBadge.textContent = st.last_sync_ok ? "WiFi: ONLINE (Synced Tier 2)" : "WiFi: Đang kết nối Tier 2...";
  } else {
    wifiBadge.className = "badge badge-danger";
    wifiBadge.textContent = "WiFi: MẤT KẾT NỐI (Edge Mode)";
  }

  const pills = [];
  pills.push(`<span class="badge ${st.fan_on ? "badge-info" : "badge-muted"}">Quạt: ${st.fan_on ? "BẬT" : "TẮT"}</span>`);
  pills.push(`<span class="badge ${st.fire_suppression_on ? "badge-danger" : "badge-muted"}">Dập cháy: ${st.fire_suppression_on ? "KÍCH HOẠT" : "Sẵn sàng"}</span>`);
  pills.push(`<span class="badge ${st.buzzer_on ? "badge-danger" : "badge-muted"}">Còi: ${st.buzzer_on ? "KÊU" : "Tắt"}</span>`);
  if (st.edge_failsafe_active) {
    pills.push(`<span class="badge badge-danger">EDGE FAIL-SAFE ACTIVE</span>`);
  }
  document.getElementById("cabinetPills").innerHTML = pills.join("");

  const readyCount = st.slots.filter((x) => x.status === "READY").length;
  const chargingCount = st.slots.filter((x) => x.status === "CHARGING").length;
  document.getElementById("cabinetMetrics").innerHTML = `
    <div class="metric"><div class="label">Nhiệt độ Tủ</div><div class="val">${st.cabinet_temp_c.toFixed(1)} °C</div></div>
    <div class="metric"><div class="label">Khói MQ-2</div><div class="val">${st.smoke_ppm.toFixed(0)} ppm</div></div>
    <div class="metric"><div class="label">Pin Đầy / Đang Sạc</div><div class="val">${readyCount} / ${chargingCount}</div></div>
    <div class="metric"><div class="label">Đồng bộ Tier 2</div><div class="val" style="font-size:13px;">${st.last_sync_ok ? "OK" : (st.last_sync_error || "Chờ...")}</div></div>
  `;

  document.getElementById("slotsGrid").innerHTML = st.slots
    .map((slot) => {
      const badgeClass =
        slot.status === "READY" ? "badge-ok" :
        slot.status === "CHARGING" ? "badge-info" :
        slot.status === "RESERVED" ? "badge-warn" :
        slot.status === "QUARANTINE" ? "badge-danger" :
        slot.status === "FAULT" ? "badge-warn" : "badge-muted";

      const batHtml = slot.battery_uid
        ? `
          <div>Pin: <strong>${slot.battery_uid}</strong></div>
          <div class="soc-bar"><div class="soc-fill" style="width:${Math.min(100, Math.max(0, slot.soc))}%"></div></div>
          <div>SoC: <strong>${slot.soc.toFixed(1)}%</strong> • SoH: ${slot.soh.toFixed(1)}%</div>
          <div>${slot.voltage_v.toFixed(1)}V / ${slot.current_a.toFixed(1)}A • ΔV: ${slot.cell_delta_mv.toFixed(0)}mV</div>
          <div>Nhiệt ngăn: <strong>${slot.slot_temp_c.toFixed(1)}°C</strong> • BMS: ${slot.bms_status}</div>
        `
        : `<div style="padding:18px 0;color:#64748b;text-align:center;">Ngăn trống — Chờ nhận pin cũ</div>`;

      return `
        <div class="slot-card ${slot.status}">
          <div class="slot-head">
            <span>NGĂN #${slot.slot_number}</span>
            <span class="badge ${badgeClass}">${slot.status}</span>
          </div>
          <div class="slot-meta">${batHtml}</div>
          <div class="slot-hw">
            Khóa: ${slot.lock_engaged ? "ĐÓNG" : "MỞ"} •
            Cửa: ${slot.door_closed ? "Đóng" : "Mở"} •
            Sạc: ${slot.charger_on ? "BẬT" : "Tắt"}
          </div>
        </div>
      `;
    })
    .join("");

  const swapBox = document.getElementById("activeSwapBox");
  const btnInsert = document.getElementById("btnInsertBat");
  const btnTake = document.getElementById("btnTakeBat");
  const sw = st.active_swap;
  if (sw) {
    swapBox.innerHTML = `
      <div><strong>Phiên: ${sw.session_code}</strong> (${sw.auth_method}) — Trạng thái: <span class="badge badge-warn">${sw.state}</span></div>
      <div>Khách: ${sw.full_name} (${sw.username}) • Xe: ${sw.vehicle_plate}</div>
      <div>Trả pin <strong>${sw.returned_battery_uid}</strong> vào Ngăn #${sw.return_slot_number} → Nhận <strong>${sw.dispensed_battery_uid}</strong> tại Ngăn #${sw.dispense_slot_number}</div>
    `;
    btnInsert.disabled = sw.state !== "AWAITING_RETURN";
    btnTake.disabled = sw.state !== "DISPENSING";
  } else {
    swapBox.innerHTML = `<strong>Không có phiên đổi pin đang mở tại tủ này.</strong>`;
    btnInsert.disabled = true;
    btnTake.disabled = true;
  }

  const serialEl = document.getElementById("serialMonitor");
  const atBottom = serialEl.scrollTop + serialEl.clientHeight >= serialEl.scrollHeight - 20;
  serialEl.textContent = (st.serial_logs || []).join("\n");
  if (atBottom) {
    serialEl.scrollTop = serialEl.scrollHeight;
  }
}

async function postSim(path, payload) {
  const fb = document.getElementById("actionFeedback");
  fb.style.color = "#38bdf8";
  fb.textContent = "Đang gửi lệnh tới vi điều khiển mô phỏng...";
  try {
    const res = await fetch(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.error || "Thao tác thất bại");
    }
    fb.style.color = "#34d399";
    fb.textContent = "Thành công!";
    await fetchState();
  } catch (err) {
    fb.style.color = "#f87171";
    fb.textContent = "Lỗi: " + err.message;
  }
}

function tapRfid(uid) {
  postSim("/sim/rfid-tap", { station_code: selectedStationCode, rfid_uid: uid });
}

function tapCustomRfid() {
  const uid = document.getElementById("customRfidInput").value.trim();
  if (!uid) return;
  tapRfid(uid);
}

function sendSwapEvent(action) {
  const payload = { station_code: selectedStationCode, action };
  if (action === "BATTERY_INSERTED" && document.getElementById("chkFaultyReturn").checked) {
    payload.measured_bms = { soc: 18.0, soh: 72.0, temp_c: 39.0, cell_delta_mv: 185.0 };
  }
  postSim("/sim/swap-event", payload);
}

function injectScenario(scenario) {
  const slotNum = parseInt(document.getElementById("faultSlotSelect").value, 10);
  postSim("/sim/scenario", {
    station_code: selectedStationCode,
    scenario,
    slot_number: slotNum,
  });
}

fetchState();
setInterval(fetchState, 1200);
