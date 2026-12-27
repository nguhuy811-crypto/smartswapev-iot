let selectedStationCode = "STN-HUST-01";
let latestState = null;
let sliderEditing = false;

function esc(v) {
  return String(v ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function pad20(s) {
  const txt = String(s ?? "");
  return txt.length >= 20 ? txt.slice(0, 20) : txt + " ".repeat(20 - txt.length);
}

function selectStation(code) {
  selectedStationCode = code;
  sliderEditing = false;
  render(true);
}

async function fetchState() {
  try {
    const res = await fetch("/sim/state");
    latestState = await res.json();
    render(false);
  } catch (err) {
    console.error("Failed to poll simulator state", err);
  }
}

function buildLcdLines(st) {
  const stShort = st.station_code === "STN-HUST-01" ? "STN-HUST" : "STN-CG  ";
  let l0;
  if (st.edge_failsafe_active) {
    l0 = `${stShort}  KHAN CAP!`;
  } else if (st.external_hardware_active) {
    l0 = `${stShort}  WOKWI:LIVE`;
  } else if (!st.wifi_connected) {
    l0 = `${stShort}  WiFi:TAT`;
  } else if (st.last_sync_ok) {
    l0 = `${stShort}  ONLINE:OK`;
  } else {
    l0 = `${stShort}  SYNC...`;
  }

  let l1;
  const sw = st.active_swap;
  if (st.edge_failsafe_active) {
    l1 = "NGAT SAC + XA CHAY!";
  } else if (sw && sw.state === "AWAITING_RETURN") {
    l1 = `DUT PIN->N${sw.return_slot_number} ROI DONG`;
  } else if (sw && sw.state === "DISPENSING") {
    l1 = `LAY PIN<-N${sw.dispense_slot_number} ROI DONG`;
  } else if (st.maintenance_mode) {
    l1 = "CHE DO BAO TRI";
  } else {
    const readyCnt = st.slots.filter((x) => x.status === "READY").length;
    const chgA = Number(st.max_charge_current_a || 14).toFixed(0);
    l1 = `SAN:${readyCnt}/6 SAC:${chgA}A`;
  }

  const doors = st.slots.map((s) => `${s.slot_number}${s.door_closed ? "D" : "M"}`).join(" ");
  const l2 = `C:${doors}`;
  const bmsLbl = st.bms_fault_switch ? "LOI" : "OK";
  const l3 = `T:${Number(st.cabinet_temp_c).toFixed(1)}C S:${String(Math.round(st.smoke_ppm)).padStart(3, " ")} BMS:${bmsLbl}`;

  return [pad20(l0), pad20(l1), pad20(l2), pad20(l3)].join("\n");
}

function render(forceSliders) {
  if (!latestState || !latestState.stations) return;
  const st = latestState.stations.find((s) => s.station_code === selectedStationCode) || latestState.stations[0];
  if (!st) return;

  document.getElementById("stationTitle").textContent = `${st.station_code} — ${st.name}`;

  const wifiBadge = document.getElementById("wifiBadge");
  if (st.external_hardware_active) {
    wifiBadge.className = "badge badge-info";
    wifiBadge.textContent = "ESP32 WOKWI TRỰC TIẾP";
  } else if (st.wifi_connected) {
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

  document.getElementById("lcdScreen").textContent = buildLcdLines(st);

  document.getElementById("switchboard").innerHTML = `
    <div class="hw-switch-row">
      <div class="hw-switch-meta"><b>WiFi / 4G Link</b><span>GPIO 39 (VN)</span></div>
      <button type="button" role="switch" aria-checked="${st.wifi_connected}" class="hw-toggle ${st.wifi_connected ? "on" : "danger-on"}" onclick="toggleSwitch('wifi')">
        <span class="led-dot ${st.wifi_connected ? "green" : "red"}"></span>${st.wifi_connected ? "ONLINE" : "OFF"}
      </button>
    </div>
    <div class="hw-switch-row">
      <div class="hw-switch-meta"><b>Giả lập Lỗi BMS</b><span>GPIO 15 (SW_BMS)</span></div>
      <button type="button" role="switch" aria-checked="${!!st.bms_fault_switch}" class="hw-toggle ${st.bms_fault_switch ? "warn-on" : ""}" onclick="toggleSwitch('bms_fault')">
        <span class="led-dot ${st.bms_fault_switch ? "amber" : ""}"></span>${st.bms_fault_switch ? "LỖI 185mV" : "OK"}
      </button>
    </div>
    <div class="hw-switch-row">
      <div class="hw-switch-meta"><b>Quạt tản nhiệt</b><span>GPIO 25 (FAN)</span></div>
      <button type="button" role="switch" aria-checked="${st.fan_on}" class="hw-toggle ${st.fan_on ? "on" : ""}" onclick="toggleSwitch('fan')">
        <span class="led-dot ${st.fan_on ? "cyan" : ""}"></span>${st.fan_on ? "BẬT" : "TẮT"}
      </button>
    </div>
    <div class="hw-switch-row">
      <div class="hw-switch-meta"><b>Còi báo động</b><span>GPIO 27 (BUZZER)</span></div>
      <button type="button" role="switch" aria-checked="${st.buzzer_on}" class="hw-toggle ${st.buzzer_on ? "danger-on" : ""}" onclick="toggleSwitch('buzzer')">
        <span class="led-dot ${st.buzzer_on ? "red" : ""}"></span>${st.buzzer_on ? "KÊU" : "TẮT"}
      </button>
    </div>
    <div class="hw-status-strip">
      <div class="gpio-leds">
        <span class="gpio-led-item"><span class="led-dot ${st.fire_suppression_on ? "red" : ""}"></span>GPIO26 Dập cháy</span>
        <span class="gpio-led-item"><span class="led-dot ${st.edge_failsafe_active ? "red" : "green"}"></span>Edge Fail-Safe</span>
        <span class="gpio-led-item">Dòng sạc: <b>${Number(st.max_charge_current_a || 14).toFixed(1)}A</b></span>
      </div>
      <button type="button" id="btnLocalReset" class="btn btn-danger btn-sm" onclick="toggleSwitch('local_reset')">RESET TỦ (GPIO 16)</button>
    </div>
  `;

  const readyCount = st.slots.filter((x) => x.status === "READY").length;
  const chargingCount = st.slots.filter((x) => x.status === "CHARGING").length;
  document.getElementById("cabinetMetrics").innerHTML = `
    <div class="metric"><div class="label">Nhiệt độ Tủ DHT22</div><div class="val">${Number(st.cabinet_temp_c).toFixed(1)} °C</div></div>
    <div class="metric"><div class="label">Khói MQ-2</div><div class="val">${Number(st.smoke_ppm).toFixed(0)} ppm</div></div>
    <div class="metric"><div class="label">Pin Đầy / Đang Sạc</div><div class="val">${readyCount} / ${chargingCount}</div></div>
    <div class="metric"><div class="label">Đồng bộ Tier 2</div><div class="val" style="font-size:13px;">${st.last_sync_ok ? "OK" : esc(st.last_sync_error || "Chờ...")}</div></div>
  `;

  const sw = st.active_swap;
  document.getElementById("slotsGrid").innerHTML = st.slots
    .map((slot) => {
      const badgeClass =
        slot.status === "READY" ? "badge-ok" :
        slot.status === "CHARGING" ? "badge-info" :
        slot.status === "RESERVED" ? "badge-warn" :
        slot.status === "QUARANTINE" ? "badge-danger" :
        slot.status === "FAULT" ? "badge-warn" : "badge-muted";

      const isSwapTarget = sw && (
        (sw.state === "AWAITING_RETURN" && sw.return_slot_number === slot.slot_number) ||
        (sw.state === "DISPENSING" && sw.dispense_slot_number === slot.slot_number)
      );

      const powerW = Math.round(Number(slot.voltage_v || 0) * Number(slot.current_a || 0));
      const batHtml = slot.battery_uid
        ? `
          <div>Pin: <strong>${esc(slot.battery_uid)}</strong></div>
          <div class="soc-bar"><div class="soc-fill" style="width:${Math.min(100, Math.max(0, slot.soc))}%"></div></div>
          <div>SoC: <strong>${Number(slot.soc).toFixed(1)}%</strong> · SoH: ${Number(slot.soh).toFixed(1)}%</div>
          <div>${Number(slot.voltage_v).toFixed(1)}V / ${Number(slot.current_a).toFixed(1)}A (${powerW}W) · ΔV: ${Number(slot.cell_delta_mv).toFixed(0)}mV</div>
          <div>Nhiệt ngăn: <strong>${Number(slot.slot_temp_c).toFixed(1)}°C</strong> · BMS: ${esc(slot.bms_status)}</div>
        `
        : `<div style="padding:18px 0;color:#64748b;text-align:center;">Ngăn trống — Nhiệt: ${Number(slot.slot_temp_c).toFixed(1)}°C</div>`;

      return `
        <div class="slot-card ${esc(slot.status)} ${isSwapTarget ? "swap-target" : ""}">
          <div>
            <div class="slot-head">
              <span>NGĂN #${slot.slot_number}</span>
              <span class="badge ${badgeClass}">${esc(slot.status)}</span>
            </div>
            <div class="slot-leds">
              <span class="gpio-led-item"><span class="led-dot ${!slot.lock_engaged ? "green" : ""}"></span>M${slot.slot_number} Khóa</span>
              <span class="gpio-led-item"><span class="led-dot ${slot.charger_on ? "amber" : ""}"></span>C${slot.slot_number} Sạc</span>
            </div>
            <div class="slot-meta">${batHtml}</div>
          </div>
          <div class="slot-hw-controls">
            <button type="button" class="mini-sw ${slot.door_closed ? "" : (isSwapTarget ? "warn" : "active")}" onclick="toggleSlotSwitch('slot_door', ${slot.slot_number})">
              Cửa: ${slot.door_closed ? "ĐÓNG" : "MỞ"}
            </button>
            <button type="button" class="mini-sw ${slot.lock_engaged ? "" : "active"}" onclick="toggleSlotSwitch('slot_lock', ${slot.slot_number})">
              Khóa: ${slot.lock_engaged ? "ĐÓNG" : "MỞ"}
            </button>
            <button type="button" class="mini-sw ${slot.charger_on ? "info" : ""}" onclick="toggleSlotSwitch('slot_charger', ${slot.slot_number})">
              Sạc: ${slot.charger_on ? "BẬT" : "TẮT"}
            </button>
          </div>
        </div>
      `;
    })
    .join("");

  const swapBox = document.getElementById("activeSwapBox");
  const btnInsert = document.getElementById("btnInsertBat");
  const btnTake = document.getElementById("btnTakeBat");
  if (sw) {
    swapBox.innerHTML = `
      <div><strong>Phiên: ${esc(sw.session_code)}</strong> (${esc(sw.auth_method)}) — <span class="badge badge-warn">${esc(sw.state)}</span></div>
      <div>Khách: ${esc(sw.full_name)} (${esc(sw.username)}) · Xe: ${esc(sw.vehicle_plate)}</div>
      <div>Trả pin <strong>${esc(sw.returned_battery_uid)}</strong> vào Ngăn #${sw.return_slot_number} → Nhận <strong>${esc(sw.dispensed_battery_uid)}</strong> tại Ngăn #${sw.dispense_slot_number}</div>
    `;
    btnInsert.disabled = sw.state !== "AWAITING_RETURN";
    btnTake.disabled = sw.state !== "DISPENSING";
  } else {
    swapBox.innerHTML = `<strong>Không có phiên đổi pin đang mở tại tủ này.</strong>`;
    btnInsert.disabled = true;
    btnTake.disabled = true;
  }

  document.getElementById("thresholdHint").textContent =
    `Ngưỡng Cảnh báo: ${Number(st.edge_max_temp_warn || 48)}°C / ${Number(st.edge_max_smoke_warn || 200)}ppm · Khẩn cấp: ${Number(st.edge_max_temp_crit || 60)}°C / ${Number(st.edge_max_smoke_crit || 380)}ppm`;

  syncSlidersFromState(forceSliders);

  const serialEl = document.getElementById("serialMonitor");
  const atBottom = serialEl.scrollTop + serialEl.clientHeight >= serialEl.scrollHeight - 24;
  serialEl.innerHTML = (st.serial_logs || [])
    .map((line) => {
      let cls = "ser-line";
      if (line.includes("[EDGE FAIL-SAFE]") || line.includes("[SECURITY]") || line.includes("REJECTED")) cls += " ser-crit";
      else if (line.includes("[CMD]") || line.includes("[WOKWI/ESP32]")) cls += " ser-cmd";
      else if (line.includes("BMS OK") || line.includes("COMPLETED") || line.includes("[RESET]") || line.includes("ONLIN")) cls += " ser-ok";
      else if (line.includes("[FAULT") || line.includes("[DOOR") || line.includes("[SWITCH]")) cls += " ser-warn";
      return `<div class="${cls}">${esc(line)}</div>`;
    })
    .join("");
  if (atBottom) {
    serialEl.scrollTop = serialEl.scrollHeight;
  }
}

function syncSlidersFromState(force) {
  if (!latestState || !latestState.stations) return;
  if (sliderEditing && !force) return;
  const st = latestState.stations.find((s) => s.station_code === selectedStationCode) || latestState.stations[0];
  if (!st) return;

  const slotNo = parseInt(document.getElementById("faultSlotSelect").value, 10) || 4;
  const slot = st.slots.find((x) => x.slot_number === slotNo) || st.slots[0];

  const cab = Number(st.cabinet_temp_c || 28.8);
  const smk = Number(st.smoke_ppm || 16);
  const slt = Number(slot ? slot.slot_temp_c : cab);

  document.getElementById("rngCabTemp").value = cab.toFixed(1);
  document.getElementById("valCabTemp").textContent = `${cab.toFixed(1)} °C`;
  document.getElementById("rngSmoke").value = String(Math.round(smk));
  document.getElementById("valSmoke").textContent = `${Math.round(smk)} ppm`;
  document.getElementById("rngSlotTemp").value = slt.toFixed(1);
  document.getElementById("valSlotTemp").textContent = `${slt.toFixed(1)} °C`;
}

function onSensorInput(which) {
  sliderEditing = true;
  if (which === "cab") {
    document.getElementById("valCabTemp").textContent = `${parseFloat(document.getElementById("rngCabTemp").value).toFixed(1)} °C`;
  } else if (which === "smoke") {
    document.getElementById("valSmoke").textContent = `${Math.round(parseFloat(document.getElementById("rngSmoke").value))} ppm`;
  } else if (which === "slot") {
    document.getElementById("valSlotTemp").textContent = `${parseFloat(document.getElementById("rngSlotTemp").value).toFixed(1)} °C`;
  }
}

async function applySensors() {
  const slotNo = parseInt(document.getElementById("faultSlotSelect").value, 10) || 4;
  const cabTemp = parseFloat(document.getElementById("rngCabTemp").value);
  const smoke = parseFloat(document.getElementById("rngSmoke").value);
  const slotTemp = parseFloat(document.getElementById("rngSlotTemp").value);
  sliderEditing = false;
  await postSim("/sim/sensors", {
    station_code: selectedStationCode,
    cabinet_temp_c: cabTemp,
    smoke_ppm: smoke,
    slot_number: slotNo,
    slot_temp_c: slotTemp,
  });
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

function toggleSwitch(switchType) {
  postSim("/sim/switch", { station_code: selectedStationCode, switch_type: switchType });
}

function toggleSlotSwitch(switchType, slotNumber) {
  const payload = { station_code: selectedStationCode, switch_type: switchType, slot_number: slotNumber };
  const profile = document.getElementById("bmsReturnProfile").value;
  if (switchType === "slot_door" && profile !== "normal") {
    payload.measured_bms = measuredBmsForProfile(profile);
  }
  postSim("/sim/switch", payload);
}

function measuredBmsForProfile(profile) {
  if (profile === "cell") return { soc: 18.0, soh: 72.0, temp_c: 39.0, cell_delta_mv: 185.0 };
  if (profile === "overtemp") return { soc: 24.0, soh: 90.0, temp_c: 64.0, cell_delta_mv: 18.0 };
  if (profile === "soh") return { soc: 22.0, soh: 65.0, temp_c: 34.0, cell_delta_mv: 22.0 };
  return null;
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
  if (action === "BATTERY_INSERTED") {
    const profile = document.getElementById("bmsReturnProfile").value;
    const bms = measuredBmsForProfile(profile);
    if (bms) payload.measured_bms = bms;
  }
  postSim("/sim/swap-event", payload);
}

function injectScenario(scenario) {
  sliderEditing = false;
  const slotNum = parseInt(document.getElementById("faultSlotSelect").value, 10);
  postSim("/sim/scenario", {
    station_code: selectedStationCode,
    scenario,
    slot_number: slotNum,
  });
}

function clearLogs() {
  postSim("/sim/clear-logs", { station_code: selectedStationCode });
}

fetchState();
setInterval(fetchState, 1200);
