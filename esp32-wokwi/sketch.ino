/*
 * SmartSwapEV IoT — Firmware ESP32 (Tầng 1 Phần cứng Tủ Đổi Pin 6 Ngăn)
 * Chạy trực tiếp trên Wokwi (https://wokwi.com) hoặc ESP32 DevKitC V4 thật:
 *   - Màn hình LCD I2C 20x4 (0x27, GPIO21/22): trạng thái WiFi, phiên đổi pin, cửa 6 ngăn, nhiệt/khói
 *   - 2x IC dịch 74HC595 nối tầng (DS=23, SHCP=18, STCP=5): điều khiển 6 LED Khóa M1..M6 & 6 LED Sạc C1..C6
 *   - 6x Công tắc gạt cửa ngăn (GPIO 32, 33, 14, 13, 35, 36/VP): gạt Mở -> Đóng để trả/lấy pin thật
 *   - 2x Công tắc chế độ: WiFi ON/OFF (GPIO 39/VN) & Giả lập lỗi BMS (GPIO 15)
 *   - 3x Nút bấm: RFID1 (GPIO 19 - A1B2C3D4), RFID2 (GPIO 17 - E5F60718), RESET (GPIO 16)
 *   - An toàn 2 lớp: DHT22 (GPIO 4) + MQ-2 (GPIO 34) + Quạt (GPIO 25) + Dập cháy (GPIO 26) + Còi (GPIO 27)
 *   - Kết nối trực tiếp Cloud HTTPS Server (Railway) qua Wokwi-GUEST WiFi
 */

#include <WiFi.h>
#include <WiFiClient.h>
#include <WiFiClientSecure.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include <Wire.h>
#include <LiquidCrystal_I2C.h>
#include <DHT.h>
#include <string.h>

// ==== Cấu hình WiFi & Tier 2 Backend Server ====
const char* WIFI_SSID     = "Wokwi-GUEST";
const char* WIFI_PASS     = "";
const char* BACKEND_URL   = "https://smartswapev-server-production.up.railway.app";
const char* STATION_CODE  = "STN-HUST-01";
const char* STATION_KEY   = "KEY-HUST-01";

const char* RFID_CARD_1   = "A1B2C3D4";
const char* RFID_CARD_2   = "E5F60718";

// ==== Định nghĩa chân GPIO ESP32 (khớp 100% diagram.json) ====
#define PIN_LCD_SDA       21
#define PIN_LCD_SCL       22

#define PIN_SR_DATA       23
#define PIN_SR_CLK        18
#define PIN_SR_LATCH      5

#define PIN_DHT           4
#define PIN_MQ2_AO        34
#define PIN_FAN_LED       25
#define PIN_FIRE_LED      26
#define PIN_BUZZER        27

#define PIN_BTN_RFID1     19
#define PIN_BTN_RFID2     17
#define PIN_BTN_RESET     16

#define PIN_SW_WIFI       39   // VN (LOW = WiFi ON, HIGH = WiFi OFF)
#define PIN_SW_BMS        15   // LOW = BMS OK, HIGH = Inject BMS Fault

const int DOOR_SW_PINS[6] = {32, 33, 14, 13, 35, 36}; // GPIO 36 = VP

LiquidCrystal_I2C lcd(0x27, 20, 4);
DHT dht(PIN_DHT, DHT22);

struct SlotState {
  int slotNumber;
  char batteryUid[20];
  char status[16];
  char bmsStatus[20];
  float soc;
  float soh;
  float voltageV;
  float currentA;
  float tempC;
  float cellDeltaMv;
  bool lockEngaged;
  bool doorClosed;
  bool chargerOn;
};

struct ActiveSwapInfo {
  bool active;
  char sessionCode[20];
  char state[24];
  int returnSlot;
  int dispenseSlot;
  char returnBatUid[20];
  char dispenseBatUid[20];
};

SlotState slots[6];
ActiveSwapInfo activeSwap = {false, "", "", 0, 0, "", ""};

bool fanOn = false;
bool fireSuppressionOn = false;
bool buzzerOn = false;
bool prevBuzzerTone = false;
bool maintenanceMode = false;
bool edgeFailSafe = false;
bool wifiSwitchOn = true;
bool bmsFaultSwitch = false;
bool lastSyncOk = false;
float maxChargeCurrentA = 14.0f;

// Ngưỡng Edge Fail-Safe (được đồng bộ động từ safety_rule trên Tier 2 Server)
float edgeMaxTempWarn = 48.0f;
float edgeMaxTempCrit = 60.0f;
float edgeMaxSmokeWarn = 200.0f;
float edgeMaxSmokeCrit = 380.0f;
float minSocReady = 80.0f;

float cachedCabTemp = 28.8f;
float cachedSmokePpm = 16.0f;

bool prevDoorClosed[6] = {true, true, true, true, true, true};
bool prevBtnRfid1 = HIGH;
bool prevBtnRfid2 = HIGH;
bool prevBtnReset = HIGH;
unsigned long lastInputMs = 0;
unsigned long lastSensorMs = 0;
unsigned long lastFailSafeMs = 0;
unsigned long lastTelemetryMs = 0;
unsigned long lastLcdMs = 0;
unsigned long lastWifiTryMs = 0;
unsigned long bannerUntilMs = 0;
String bannerLine1 = "";
String bannerLine2 = "";
String serialCmdBuffer = "";

// ==== Tiện ích HTTPS/HTTP ====
bool beginHttpRequest(HTTPClient& http, WiFiClient& plainClient, WiFiClientSecure& tlsClient, const String& url) {
  http.setTimeout(5000);
  http.setUserAgent("SmartSwapEV-ESP32/2.0");
  if (url.startsWith("https://")) {
    tlsClient.setInsecure();
    return http.begin(tlsClient, url);
  }
  return http.begin(plainClient, url);
}

void showBanner(const String& l1, const String& l2, unsigned long durationMs = 2800) {
  bannerLine1 = l1;
  bannerLine2 = l2;
  bannerUntilMs = millis() + durationMs;
}

void playToneFeedback(int freq, int durMs) {
  if (buzzerOn) return; // Đừng cắt còi khẩn cấp đang hú
  tone(PIN_BUZZER, freq, durMs);
}

void updateActuatorPins() {
  digitalWrite(PIN_FAN_LED, fanOn ? HIGH : LOW);
  digitalWrite(PIN_FIRE_LED, fireSuppressionOn ? HIGH : LOW);
  if (buzzerOn) {
    tone(PIN_BUZZER, 1800);
    prevBuzzerTone = true;
  } else if (prevBuzzerTone) {
    noTone(PIN_BUZZER);
    prevBuzzerTone = false;
  }
}

void updateShiftRegisters() {
  byte solMask = 0; // Q0..Q5 -> LED Xanh M1..M6 (Sáng khi Khóa MỞ)
  byte chgMask = 0; // Q0..Q5 -> LED Vàng C1..C6 (Sáng khi đang SẠC)
  bool blinkPhase = ((millis() / 350) % 2) == 0;

  for (int i = 0; i < 6; i++) {
    bool showUnlocked = !slots[i].lockEngaged;
    if (activeSwap.active) {
      int target = 0;
      if (strcmp(activeSwap.state, "AWAITING_RETURN") == 0) target = activeSwap.returnSlot;
      else if (strcmp(activeSwap.state, "DISPENSING") == 0) target = activeSwap.dispenseSlot;
      if (slots[i].slotNumber == target && blinkPhase) {
        showUnlocked = true;
      }
    }
    if (showUnlocked) solMask |= (1 << i);
    if (slots[i].chargerOn && !edgeFailSafe && !maintenanceMode) chgMask |= (1 << i);
  }

  digitalWrite(PIN_SR_LATCH, LOW);
  // 2x 74HC595 nối tầng: byte đẩy trước đi qua Q7S sang sr_chg, byte đẩy sau nằm ở sr_sol
  shiftOut(PIN_SR_DATA, PIN_SR_CLK, MSBFIRST, chgMask);
  shiftOut(PIN_SR_DATA, PIN_SR_CLK, MSBFIRST, solMask);
  digitalWrite(PIN_SR_LATCH, HIGH);
}

void initSlots() {
  const char* uids[6]     = {"BAT-LFP-001", "BAT-LFP-002", "BAT-LFP-003", "BAT-LFP-004", "", "BAT-LFP-005"};
  const char* statuses[6] = {"READY", "READY", "READY", "CHARGING", "EMPTY", "CHARGING"};
  const float socs[6]     = {98.0f, 95.0f, 92.0f, 74.0f, 0.0f, 66.0f};
  const float temps[6]    = {29.0f, 29.4f, 30.1f, 34.2f, 27.5f, 35.0f};
  const bool chargers[6]  = {false, false, false, true, false, true};

  for (int i = 0; i < 6; i++) {
    slots[i].slotNumber = i + 1;
    strncpy(slots[i].batteryUid, uids[i], sizeof(slots[i].batteryUid) - 1);
    strncpy(slots[i].status, statuses[i], sizeof(slots[i].status) - 1);
    strncpy(slots[i].bmsStatus, "OK", sizeof(slots[i].bmsStatus) - 1);
    slots[i].soc = socs[i];
    slots[i].soh = 97.0f;
    slots[i].voltageV = (strlen(uids[i]) > 0) ? (60.0f + (socs[i] / 100.0f) * 7.2f) : 0.0f;
    slots[i].currentA = chargers[i] ? 14.0f : 0.0f;
    slots[i].tempC = temps[i];
    slots[i].cellDeltaMv = 12.0f;
    slots[i].lockEngaged = true;
    slots[i].doorClosed = true;
    slots[i].chargerOn = chargers[i];

    pinMode(DOOR_SW_PINS[i], INPUT);
    prevDoorClosed[i] = (digitalRead(DOOR_SW_PINS[i]) == LOW);
    slots[i].doorClosed = prevDoorClosed[i];
  }
}

String pad20(const String& s) {
  if (s.length() >= 20) return s.substring(0, 20);
  String out = s;
  while (out.length() < 20) out += ' ';
  return out;
}

void updateLcd() {
  String l0, l1, l2, l3;

  // Dòng 0: Tên trạm + Trạng thái mạng / Fail-Safe
  if (edgeFailSafe) {
    l0 = pad20("STN-HUST  KHAN CAP!");
  } else if (!wifiSwitchOn) {
    l0 = pad20("STN-HUST  WiFi:TAT");
  } else if (WiFi.status() == WL_CONNECTED && lastSyncOk) {
    l0 = pad20("STN-HUST  ONLINE:OK");
  } else if (WiFi.status() == WL_CONNECTED) {
    l0 = pad20("STN-HUST  SYNC...");
  } else {
    l0 = pad20("STN-HUST  NO-NET");
  }

  // Dòng 1: Thông báo tạm hoặc Trạng thái phiên / Chế độ
  if (millis() < bannerUntilMs && bannerLine1.length() > 0) {
    l1 = pad20(bannerLine1);
  } else if (edgeFailSafe) {
    l1 = pad20("NGAT SAC + XA CHAY!");
  } else if (activeSwap.active) {
    if (strcmp(activeSwap.state, "AWAITING_RETURN") == 0) {
      l1 = pad20("DUT PIN->N" + String(activeSwap.returnSlot) + " ROI DONG");
    } else if (strcmp(activeSwap.state, "DISPENSING") == 0) {
      l1 = pad20("LAY PIN<-N" + String(activeSwap.dispenseSlot) + " ROI DONG");
    } else {
      l1 = pad20(String("PHIEN:") + activeSwap.sessionCode);
    }
  } else if (maintenanceMode) {
    l1 = pad20("CHE DO BAO TRI");
  } else {
    int readyCnt = 0;
    for (int i = 0; i < 6; i++) {
      if (strcmp(slots[i].status, "READY") == 0) readyCnt++;
    }
    l1 = pad20("SAN:" + String(readyCnt) + "/6 SAC:" + String((int)maxChargeCurrentA) + "A");
  }

  // Dòng 2: Trạng thái công tắc cửa 6 ngăn
  if (millis() < bannerUntilMs && bannerLine2.length() > 0) {
    l2 = pad20(bannerLine2);
  } else {
    String d = "";
    for (int i = 0; i < 6; i++) {
      d += String(i + 1) + (slots[i].doorClosed ? "D " : "M ");
    }
    l2 = pad20("C:" + d);
  }

  // Dòng 3: Cảm biến nhiệt/khói + công tắc BMS
  char buf[24];
  snprintf(buf, sizeof(buf), "T:%4.1fC S:%3.0f BMS:%s",
           cachedCabTemp, cachedSmokePpm, bmsFaultSwitch ? "LOI" : "OK");
  l3 = pad20(String(buf));

  lcd.setCursor(0, 0); lcd.print(l0);
  lcd.setCursor(0, 1); lcd.print(l1);
  lcd.setCursor(0, 2); lcd.print(l2);
  lcd.setCursor(0, 3); lcd.print(l3);
}

float mq2AdcToPpm(int raw) {
  raw = constrain(raw, 0, 4095);
  // Wokwi wokwi-gas-sensor khoi dong o muc 400 (ADC ~3623); <=3660 la khong khi sach (15-95ppm)
  if (raw <= 3660) return (float)map(raw, 0, 3660, 15, 95);
  if (raw <= 3850) return (float)map(raw, 3660, 3850, 95, 340);
  return (float)map(raw, 3850, 4095, 340, 600);
}

void readSensorsAndPhysics() {
  float t = dht.readTemperature();
  if (!isnan(t)) cachedCabTemp = t;
  cachedSmokePpm = mq2AdcToPpm(analogRead(PIN_MQ2_AO));

  for (int i = 0; i < 6; i++) {
    if (strlen(slots[i].batteryUid) > 0) {
      if (slots[i].chargerOn && !edgeFailSafe && !maintenanceMode) {
        float stepA = (slots[i].soc < 95.0f) ? maxChargeCurrentA : 4.0f;
        slots[i].currentA = stepA;
        slots[i].soc = min(100.0f, slots[i].soc + 0.25f * (stepA / 14.0f));
        slots[i].voltageV = 60.0f + (slots[i].soc / 100.0f) * 7.2f;
        if (slots[i].soc >= 98.0f) {
          slots[i].chargerOn = false;
          slots[i].currentA = 0.0f;
        }
      } else {
        slots[i].currentA = 0.0f;
      }
      slots[i].tempC = max(cachedCabTemp + 0.5f, slots[i].chargerOn ? (cachedCabTemp + 4.5f) : (cachedCabTemp + 0.4f));
    } else {
      slots[i].currentA = 0.0f;
      slots[i].tempC = cachedCabTemp;
    }
  }
}

void runEdgeFailSafe() {
  float maxTemp = cachedCabTemp;
  for (int i = 0; i < 6; i++) {
    if (slots[i].tempC > maxTemp) maxTemp = slots[i].tempC;
  }

  if (maxTemp >= edgeMaxTempCrit || cachedSmokePpm >= edgeMaxSmokeCrit) {
    if (!edgeFailSafe) {
      Serial.printf("[EDGE FAIL-SAFE] CRITICAL T=%.1fC Smoke=%.0fppm -> Cutting ALL chargers, Fan ON, Fire ON!\n",
                    maxTemp, cachedSmokePpm);
    }
    edgeFailSafe = true;
    fanOn = true;
    fireSuppressionOn = true;
    buzzerOn = true;
    for (int i = 0; i < 6; i++) {
      slots[i].chargerOn = false;
      slots[i].currentA = 0.0f;
    }
    updateActuatorPins();
    updateShiftRegisters();
  } else if ((maxTemp >= edgeMaxTempWarn || cachedSmokePpm >= edgeMaxSmokeWarn) && !fanOn) {
    fanOn = true;
    Serial.printf("[EDGE WARN] T=%.1fC Smoke=%.0fppm -> Cooling Fan ON\n", maxTemp, cachedSmokePpm);
    updateActuatorPins();
  }
}

bool ackCommand(long cmdId, const String& detail) {
  if (!wifiSwitchOn || WiFi.status() != WL_CONNECTED) return false;
  WiFiClient plainClient;
  WiFiClientSecure tlsClient;
  HTTPClient http;
  String url = String(BACKEND_URL) + "/api/iot/commands/" + String(cmdId) + "/ack";
  if (!beginHttpRequest(http, plainClient, tlsClient, url)) return false;
  http.addHeader("Content-Type", "application/json");
  http.addHeader("X-Station-Key", STATION_KEY);

  JsonDocument doc;
  doc["station_code"] = STATION_CODE;
  doc["status"] = "ACKED";
  doc["detail"] = detail;
  String body;
  serializeJson(doc, body);
  int code = http.POST(body);
  http.end();
  return code == 200;
}

void executeCommand(JsonObject cmd) {
  long cmdId = cmd["id"] | 0L;
  const char* ctype = cmd["command_type"] | "";
  int slotNum = cmd["slot_number"] | 0;
  JsonObject payload = cmd["payload"].as<JsonObject>();

  if (strcmp(ctype, "UNLOCK_SLOT") == 0 && slotNum >= 1 && slotNum <= 6) {
    slots[slotNum - 1].lockEngaged = false;
    Serial.printf("[CMD] UNLOCK_SLOT #%d\n", slotNum);
    playToneFeedback(1500, 90);
  } else if (strcmp(ctype, "LOCK_SLOT") == 0 && slotNum >= 1 && slotNum <= 6) {
    slots[slotNum - 1].lockEngaged = true;
    if (payload["charger_on"].is<bool>()) {
      slots[slotNum - 1].chargerOn = payload["charger_on"].as<bool>();
    }
    Serial.printf("[CMD] LOCK_SLOT #%d\n", slotNum);
  } else if (strcmp(ctype, "SET_CHARGER") == 0) {
    bool chg = payload["charger_on"] | false;
    if (payload["all_slots"] | false) {
      for (int i = 0; i < 6; i++) slots[i].chargerOn = chg;
      Serial.printf("[CMD] SET_CHARGER ALL -> %s\n", chg ? "ON" : "OFF");
    } else if (slotNum >= 1 && slotNum <= 6) {
      slots[slotNum - 1].chargerOn = chg;
      Serial.printf("[CMD] SET_CHARGER #%d -> %s\n", slotNum, chg ? "ON" : "OFF");
    }
  } else if (strcmp(ctype, "SET_FAN") == 0) {
    fanOn = payload["fan_on"] | true;
    Serial.printf("[CMD] SET_FAN -> %s\n", fanOn ? "ON" : "OFF");
  } else if (strcmp(ctype, "SET_BUZZER") == 0) {
    buzzerOn = payload["buzzer_on"] | false;
    Serial.printf("[CMD] SET_BUZZER -> %s\n", buzzerOn ? "ON" : "OFF");
  } else if (strcmp(ctype, "SET_CHARGE_CURRENT") == 0) {
    maxChargeCurrentA = payload["current_a"] | 14.0f;
    Serial.printf("[CMD] SET_CHARGE_CURRENT -> %.1fA\n", maxChargeCurrentA);
  } else if (strcmp(ctype, "TRIGGER_FIRE_SUPPRESSION") == 0) {
    bool active = payload["active"] | true;
    fireSuppressionOn = active;
    buzzerOn = active;
    if (active) {
      fanOn = true;
      edgeFailSafe = true;
      for (int i = 0; i < 6; i++) { slots[i].chargerOn = false; slots[i].currentA = 0.0f; }
    } else {
      fanOn = false;
      edgeFailSafe = false;
    }
    Serial.printf("[CMD] TRIGGER_FIRE_SUPPRESSION -> %s\n", active ? "ACTIVE" : "OFF");
  } else if (strcmp(ctype, "QUARANTINE_SLOT") == 0 && slotNum >= 1 && slotNum <= 6) {
    strncpy(slots[slotNum - 1].status, "QUARANTINE", 15);
    slots[slotNum - 1].chargerOn = false;
    slots[slotNum - 1].currentA = 0.0f;
    slots[slotNum - 1].lockEngaged = true;
    Serial.printf("[CMD] QUARANTINE_SLOT #%d\n", slotNum);
  } else if (strcmp(ctype, "REPAIR_SLOT") == 0 && slotNum >= 1 && slotNum <= 6) {
    SlotState& rs = slots[slotNum - 1];
    strncpy(rs.bmsStatus, "OK", 19);
    rs.cellDeltaMv = 14.0f;
    rs.soh = max(rs.soh, 92.0f);
    rs.tempC = 29.0f;
    rs.lockEngaged = true;
    if (strlen(rs.batteryUid) > 0) {
      strncpy(rs.status, (rs.soc >= minSocReady) ? "READY" : "CHARGING", 15);
      rs.chargerOn = (rs.soc < 98.0f);
    } else {
      strncpy(rs.status, "EMPTY", 15);
      rs.chargerOn = false;
    }
    Serial.printf("[CMD] REPAIR_SLOT #%d\n", slotNum);
  } else if (strcmp(ctype, "SET_MAINTENANCE") == 0) {
    maintenanceMode = payload["active"] | true;
    if (maintenanceMode) {
      for (int i = 0; i < 6; i++) slots[i].chargerOn = false;
    }
    Serial.printf("[CMD] SET_MAINTENANCE -> %s\n", maintenanceMode ? "ON" : "OFF");
  } else if (strcmp(ctype, "RESET_ALARM") == 0) {
    edgeFailSafe = false;
    fireSuppressionOn = false;
    buzzerOn = false;
    fanOn = false;
    maintenanceMode = false;
    maxChargeCurrentA = 14.0f;
    for (int i = 0; i < 6; i++) {
      slots[i].tempC = 29.0f;
      slots[i].cellDeltaMv = 14.0f;
      strncpy(slots[i].bmsStatus, "OK", 19);
      slots[i].soh = max(slots[i].soh, 92.0f);
      slots[i].lockEngaged = true;
      if (strlen(slots[i].batteryUid) > 0) {
        strncpy(slots[i].status, (slots[i].soc >= minSocReady) ? "READY" : "CHARGING", 15);
        slots[i].chargerOn = (slots[i].soc < 98.0f);
      } else {
        strncpy(slots[i].status, "EMPTY", 15);
        slots[i].chargerOn = false;
      }
    }
    showBanner("HE THONG ON DINH", "DA RESET BAO DONG");
    playToneFeedback(2000, 120);
    Serial.println("[CMD] RESET_ALARM executed");
  }

  updateActuatorPins();
  updateShiftRegisters();
  if (cmdId > 0) ackCommand(cmdId, String("ESP32 executed ") + ctype);
}

void reconcileFromResponse(JsonDocument& resDoc) {
  JsonObject st = resDoc["station"];
  if (!st.isNull()) {
    maxChargeCurrentA = st["max_charge_current_a"] | maxChargeCurrentA;
    const char* stStr = st["status"] | "ONLINE";
    maintenanceMode = (strcmp(stStr, "MAINTENANCE") == 0);
    if (!edgeFailSafe) {
      fanOn = st["fan_on"] | fanOn;
      fireSuppressionOn = st["fire_suppression_on"] | fireSuppressionOn;
      buzzerOn = st["buzzer_on"] | buzzerOn;
      if (strcmp(stStr, "EMERGENCY") == 0 || fireSuppressionOn) edgeFailSafe = true;
    }

    JsonObject sr = st["safety_rule"];
    if (!sr.isNull()) {
      edgeMaxTempWarn = sr["max_temp_warn"] | edgeMaxTempWarn;
      edgeMaxTempCrit = sr["max_temp_crit"] | edgeMaxTempCrit;
      edgeMaxSmokeWarn = sr["max_smoke_warn"] | edgeMaxSmokeWarn;
      edgeMaxSmokeCrit = sr["max_smoke_crit"] | edgeMaxSmokeCrit;
      minSocReady = sr["min_soc_ready"] | minSocReady;
    }

    JsonArray rslots = st["slots"].as<JsonArray>();
    for (JsonObject rs : rslots) {
      int num = rs["slot_number"] | 0;
      if (num < 1 || num > 6) continue;
      SlotState& ls = slots[num - 1];
      const char* buid = rs["battery_uid"] | "";
      strncpy(ls.batteryUid, buid, sizeof(ls.batteryUid) - 1);
      strncpy(ls.status, rs["status"] | ls.status, sizeof(ls.status) - 1);
      ls.lockEngaged = rs["lock_engaged"] | ls.lockEngaged;
      ls.chargerOn = rs["charger_on"] | ls.chargerOn;
      if (strlen(buid) > 0) {
        ls.soc = rs["soc"] | ls.soc;
        ls.soh = rs["soh"] | ls.soh;
        ls.cellDeltaMv = rs["cell_delta_mv"] | ls.cellDeltaMv;
        strncpy(ls.bmsStatus, rs["bms_status"] | "OK", sizeof(ls.bmsStatus) - 1);
      } else {
        ls.soc = 0.0f;
        ls.currentA = 0.0f;
      }
    }
  }

  JsonObject sw = resDoc["active_swap"];
  if (!sw.isNull() && sw["session_code"].is<const char*>()) {
    activeSwap.active = true;
    strncpy(activeSwap.sessionCode, sw["session_code"] | "", sizeof(activeSwap.sessionCode) - 1);
    strncpy(activeSwap.state, sw["state"] | "", sizeof(activeSwap.state) - 1);
    activeSwap.returnSlot = sw["return_slot_number"] | 0;
    activeSwap.dispenseSlot = sw["dispense_slot_number"] | 0;
    strncpy(activeSwap.returnBatUid, sw["returned_battery_uid"] | "", sizeof(activeSwap.returnBatUid) - 1);
    strncpy(activeSwap.dispenseBatUid, sw["dispensed_battery_uid"] | "", sizeof(activeSwap.dispenseBatUid) - 1);
  } else {
    activeSwap.active = false;
  }

  JsonArray cmds = resDoc["commands"].as<JsonArray>();
  for (JsonObject c : cmds) {
    executeCommand(c);
  }
}

void sendTelemetry() {
  if (!wifiSwitchOn || WiFi.status() != WL_CONNECTED) {
    lastSyncOk = false;
    return;
  }

  WiFiClient plainClient;
  WiFiClientSecure tlsClient;
  HTTPClient http;
  String url = String(BACKEND_URL) + "/api/iot/telemetry";
  if (!beginHttpRequest(http, plainClient, tlsClient, url)) {
    lastSyncOk = false;
    return;
  }
  http.addHeader("Content-Type", "application/json");
  http.addHeader("X-Station-Key", STATION_KEY);

  JsonDocument doc;
  doc["station_code"] = STATION_CODE;
  doc["cabinet_temp_c"] = cachedCabTemp;
  doc["smoke_ppm"] = cachedSmokePpm;
  doc["fan_on"] = fanOn;
  doc["fire_suppression_on"] = fireSuppressionOn;
  doc["buzzer_on"] = buzzerOn;

  JsonArray arr = doc["slots"].to<JsonArray>();
  for (int i = 0; i < 6; i++) {
    JsonObject s = arr.add<JsonObject>();
    s["slot_number"] = slots[i].slotNumber;
    s["slot_temp_c"] = slots[i].tempC;
    s["lock_engaged"] = slots[i].lockEngaged;
    s["door_closed"] = slots[i].doorClosed;
    s["charger_on"] = slots[i].chargerOn;
    s["soc"] = slots[i].soc;
    s["soh"] = slots[i].soh;
    s["voltage_v"] = slots[i].voltageV;
    s["current_a"] = slots[i].currentA;
    s["cell_delta_mv"] = slots[i].cellDeltaMv;
    s["bms_status"] = slots[i].bmsStatus;
  }

  String body;
  serializeJson(doc, body);
  int code = http.POST(body);
  if (code == 200) {
    String resp = http.getString();
    lastSyncOk = true;
    JsonDocument resDoc;
    if (!deserializeJson(resDoc, resp)) {
      reconcileFromResponse(resDoc);
    }
  } else {
    lastSyncOk = false;
    Serial.printf("[TELEMETRY] HTTP %d\n", code);
  }
  http.end();
  updateActuatorPins();
  updateShiftRegisters();
}

void sendRfidTap(const char* uid) {
  if (!wifiSwitchOn || WiFi.status() != WL_CONNECTED) {
    Serial.println("[RFID] WiFi OFF — Khong the mo phien doi pin!");
    showBanner("MAT WIFI/4G!", "KHONG THE QUET THE");
    playToneFeedback(500, 180);
    return;
  }

  WiFiClient plainClient;
  WiFiClientSecure tlsClient;
  HTTPClient http;
  String url = String(BACKEND_URL) + "/api/iot/rfid-tap";
  if (!beginHttpRequest(http, plainClient, tlsClient, url)) return;
  http.addHeader("Content-Type", "application/json");
  http.addHeader("X-Station-Key", STATION_KEY);

  JsonDocument doc;
  doc["station_code"] = STATION_CODE;
  doc["rfid_uid"] = uid;
  String body;
  serializeJson(doc, body);

  int code = http.POST(body);
  String resp = http.getString();
  http.end();

  JsonDocument resDoc;
  if (code == 201 && !deserializeJson(resDoc, resp)) {
    JsonObject sw = resDoc["swap"];
    activeSwap.active = true;
    strncpy(activeSwap.sessionCode, sw["session_code"] | "", sizeof(activeSwap.sessionCode) - 1);
    strncpy(activeSwap.state, sw["state"] | "AWAITING_RETURN", sizeof(activeSwap.state) - 1);
    activeSwap.returnSlot = sw["return_slot_number"] | 0;
    activeSwap.dispenseSlot = sw["dispense_slot_number"] | 0;
    if (activeSwap.returnSlot >= 1 && activeSwap.returnSlot <= 6) {
      slots[activeSwap.returnSlot - 1].lockEngaged = false;
    }
    Serial.printf("[RFID] OK %s -> Mo Ngan #%d (Lay Ngan #%d)\n",
                  activeSwap.sessionCode, activeSwap.returnSlot, activeSwap.dispenseSlot);
    showBanner(String("MO KHOA NGAN #") + activeSwap.returnSlot, "GAT CUA MO ROI DONG");
    playToneFeedback(1800, 110);
    updateShiftRegisters();
  } else {
    Serial.printf("[RFID] Failed (%d): %s\n", code, resp.c_str());
    String errLine = String("HTTP ") + code;
    if (!deserializeJson(resDoc, resp)) {
      const char* errCode = resDoc["code"] | "";
      if (strcmp(errCode, "ACTIVE_SWAP_EXISTS") == 0) errLine = "DANG CO PHIEN DO!";
      else if (strcmp(errCode, "INSUFFICIENT_BALANCE") == 0) errLine = "KHONG DU SO DU!";
      else if (strcmp(errCode, "STATION_EMERGENCY") == 0) errLine = "TRAM DANG KHAN CAP!";
      else if (strcmp(errCode, "STATION_MAINTENANCE") == 0) errLine = "TRAM DANG BAO TRI!";
      else if (strcmp(errCode, "NO_READY_BATTERY") == 0) errLine = "HET PIN DAY SAN!";
      else if (strcmp(errCode, "NO_EMPTY_SLOT") == 0) errLine = "HET NGAN TRONG!";
    }
    showBanner("LOI QUET THE RFID", errLine);
    playToneFeedback(500, 200);
  }
}

void sendSwapEvent(const char* action) {
  if (!wifiSwitchOn || WiFi.status() != WL_CONNECTED) {
    showBanner("MAT WIFI/4G!", "CHO KET NOI LAI");
    return;
  }

  WiFiClient plainClient;
  WiFiClientSecure tlsClient;
  HTTPClient http;
  String url = String(BACKEND_URL) + "/api/iot/swap-event";
  if (!beginHttpRequest(http, plainClient, tlsClient, url)) return;
  http.addHeader("Content-Type", "application/json");
  http.addHeader("X-Station-Key", STATION_KEY);

  JsonDocument doc;
  doc["station_code"] = STATION_CODE;
  doc["action"] = action;
  if (activeSwap.active) doc["session_code"] = activeSwap.sessionCode;

  if (strcmp(action, "BATTERY_INSERTED") == 0 && bmsFaultSwitch) {
    JsonObject bms = doc["measured_bms"].to<JsonObject>();
    bms["soc"] = 18.0f;
    bms["soh"] = 72.0f;
    bms["temp_c"] = 39.0f;
    bms["cell_delta_mv"] = 185.0f;
  }

  String body;
  serializeJson(doc, body);
  int code = http.POST(body);
  String resp = http.getString();
  http.end();

  JsonDocument resDoc;
  if (code == 200 && !deserializeJson(resDoc, resp)) {
    const char* nextState = resDoc["state"] | "";
    if (strcmp(action, "BATTERY_INSERTED") == 0) {
      if (strcmp(nextState, "REJECTED") == 0) {
        activeSwap.active = false;
        showBanner("LOI BMS! TRA PIN", "HOAN TIEN 100%");
        playToneFeedback(450, 260);
        Serial.printf("[SWAP] REJECTED (%s) -> Refunded!\n", resDoc["rejection_reason"] | "BMS");
      } else {
        strncpy(activeSwap.state, "DISPENSING", sizeof(activeSwap.state) - 1);
        if (activeSwap.dispenseSlot >= 1 && activeSwap.dispenseSlot <= 6) {
          slots[activeSwap.dispenseSlot - 1].lockEngaged = false;
        }
        showBanner(String("BMS OK -> MO NGAN #") + activeSwap.dispenseSlot, "MO/DONG DE LAY PIN");
        playToneFeedback(2100, 120);
        Serial.printf("[SWAP] BMS OK -> Dispense Slot #%d unlocked\n", activeSwap.dispenseSlot);
      }
    } else if (strcmp(action, "BATTERY_TAKEN") == 0) {
      activeSwap.active = false;
      showBanner("DOI PIN THANH CONG!", "CAM ON QUY KHACH");
      playToneFeedback(2400, 160);
      Serial.println("[SWAP] COMPLETED & Paid!");
    }
  } else {
    showBanner("LOI XU LY DOI PIN", String("HTTP ") + code);
    playToneFeedback(500, 180);
  }
  sendTelemetry();
}

void triggerLocalReset() {
  if (cachedCabTemp >= 50.0f || cachedSmokePpm >= 250.0f) {
    Serial.printf("[RESET] Tu choi reset vi van con nong/khoi (T=%.1fC, S=%.0fppm)\n",
                  cachedCabTemp, cachedSmokePpm);
    showBanner("CHUA AN TOAN RESET!", "CHO T<50C VA KHOI<250");
    playToneFeedback(500, 220);
    return;
  }

  edgeFailSafe = false;
  fireSuppressionOn = false;
  buzzerOn = false;
  fanOn = false;
  maintenanceMode = false;
  maxChargeCurrentA = 14.0f;
  for (int i = 0; i < 6; i++) {
    slots[i].lockEngaged = true;
    slots[i].bmsStatus[0] = 'O'; slots[i].bmsStatus[1] = 'K'; slots[i].bmsStatus[2] = '\0';
    slots[i].cellDeltaMv = 14.0f;
    if (strlen(slots[i].batteryUid) > 0) {
      strncpy(slots[i].status, (slots[i].soc >= minSocReady) ? "READY" : "CHARGING", 15);
      slots[i].chargerOn = (slots[i].soc < 98.0f);
    }
  }
  updateActuatorPins();
  updateShiftRegisters();

  if (wifiSwitchOn && WiFi.status() == WL_CONNECTED) {
    WiFiClient plainClient;
    WiFiClientSecure tlsClient;
    HTTPClient http;
    String url = String(BACKEND_URL) + "/api/iot/local-reset";
    if (beginHttpRequest(http, plainClient, tlsClient, url)) {
      http.addHeader("Content-Type", "application/json");
      http.addHeader("X-Station-Key", STATION_KEY);
      JsonDocument doc;
      doc["station_code"] = STATION_CODE;
      String body;
      serializeJson(doc, body);
      int code = http.POST(body);
      http.end();
      Serial.printf("[RESET] Local + Server Reset -> HTTP %d\n", code);
    }
  } else {
    Serial.println("[RESET] Local Edge Reset done (Offline)");
  }
  showBanner("DA RESET TU PIN", "SAN SANG HOAT DONG");
  playToneFeedback(2000, 120);
}

void readInputsAndSwitches() {
  // 1. Công tắc WiFi (GPIO 39 VN)
  bool nextWifi = (digitalRead(PIN_SW_WIFI) == LOW);
  if (nextWifi != wifiSwitchOn) {
    wifiSwitchOn = nextWifi;
    if (!wifiSwitchOn) {
      WiFi.disconnect(true);
      lastSyncOk = false;
      Serial.println("[SWITCH] WiFi OFF -> Edge Autonomous Mode");
      showBanner("NGAT WIFI (EDGE)", "TU BAO VE DOC LAP");
    } else {
      Serial.println("[SWITCH] WiFi ON -> Reconnecting...");
      WiFi.begin(WIFI_SSID, WIFI_PASS);
      showBanner("BAT WIFI/4G", "DANG KET NOI SERVER");
    }
  }

  // 2. Công tắc Lỗi BMS (GPIO 15)
  bool nextBms = (digitalRead(PIN_SW_BMS) == HIGH);
  if (nextBms != bmsFaultSwitch) {
    bmsFaultSwitch = nextBms;
    Serial.printf("[SWITCH] BMS Fault Switch -> %s\n", bmsFaultSwitch ? "LOI dV=185mV" : "BINH THUONG");
    showBanner(bmsFaultSwitch ? "BAT GIA LAP LOI BMS" : "TAT GIA LAP LOI BMS",
               bmsFaultSwitch ? "PIN TRA SE BI TU CHOI" : "BMS DAT CHUAN OK");
  }

  // 3. 3 nút bấm (INPUT_PULLUP, nhấn = LOW)
  bool b1 = digitalRead(PIN_BTN_RFID1);
  if (prevBtnRfid1 == HIGH && b1 == LOW) sendRfidTap(RFID_CARD_1);
  prevBtnRfid1 = b1;

  bool b2 = digitalRead(PIN_BTN_RFID2);
  if (prevBtnRfid2 == HIGH && b2 == LOW) sendRfidTap(RFID_CARD_2);
  prevBtnRfid2 = b2;

  bool br = digitalRead(PIN_BTN_RESET);
  if (prevBtnReset == HIGH && br == LOW) triggerLocalReset();
  prevBtnReset = br;

  // 4. 6 công tắc cửa ngăn (LOW = ĐÓNG, HIGH = MỞ)
  for (int i = 0; i < 6; i++) {
    bool curClosed = (digitalRead(DOOR_SW_PINS[i]) == LOW);
    if (curClosed != prevDoorClosed[i]) {
      prevDoorClosed[i] = curClosed;
      slots[i].doorClosed = curClosed;
      int sn = i + 1;
      if (!curClosed) {
        Serial.printf("[DOOR] Ngan #%d MO\n", sn);
        bool expected = activeSwap.active && (sn == activeSwap.returnSlot || sn == activeSwap.dispenseSlot);
        if (!expected && slots[i].lockEngaged) {
          showBanner(String("! CANH BAO NGAN #") + sn, "MO CUA TRAI PHEP!");
          playToneFeedback(600, 180);
        }
      } else {
        Serial.printf("[DOOR] Ngan #%d DONG\n", sn);
        if (activeSwap.active && strcmp(activeSwap.state, "AWAITING_RETURN") == 0 && sn == activeSwap.returnSlot) {
          sendSwapEvent("BATTERY_INSERTED");
        } else if (activeSwap.active && strcmp(activeSwap.state, "DISPENSING") == 0 && sn == activeSwap.dispenseSlot) {
          sendSwapEvent("BATTERY_TAKEN");
        } else if (!slots[i].lockEngaged) {
          slots[i].lockEngaged = true;
          Serial.printf("[LOCK] Ngan #%d tu khoa lai sau khi dong cua\n", sn);
        }
      }
      updateShiftRegisters();
    }
  }
}

void processSerialCli() {
  while (Serial.available() > 0) {
    char c = (char)Serial.read();
    if (c == '\r') continue;
    if (c != '\n') {
      serialCmdBuffer += c;
      continue;
    }
    String cmd = serialCmdBuffer;
    serialCmdBuffer = "";
    cmd.trim();
    cmd.toUpperCase();
    if (cmd.length() == 0) continue;

    if (cmd == "HELP") {
      Serial.println("Commands: STATUS | RFID 1 | RFID 2 | INSERT | TAKE | RESET");
    } else if (cmd == "STATUS") {
      Serial.printf("Station=%s WiFi=%d Sync=%d EdgeFS=%d Fan=%d Fire=%d T=%.1fC S=%.0fppm BMS_SW=%d\n",
                    STATION_CODE, (int)wifiSwitchOn, (int)lastSyncOk, (int)edgeFailSafe,
                    (int)fanOn, (int)fireSuppressionOn, cachedCabTemp, cachedSmokePpm, (int)bmsFaultSwitch);
    } else if (cmd == "RFID 1") {
      sendRfidTap(RFID_CARD_1);
    } else if (cmd == "RFID 2") {
      sendRfidTap(RFID_CARD_2);
    } else if (cmd == "INSERT") {
      sendSwapEvent("BATTERY_INSERTED");
    } else if (cmd == "TAKE") {
      sendSwapEvent("BATTERY_TAKEN");
    } else if (cmd == "RESET") {
      triggerLocalReset();
    } else {
      Serial.println("Unknown cmd. Type HELP");
    }
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_SR_DATA, OUTPUT);
  pinMode(PIN_SR_CLK, OUTPUT);
  pinMode(PIN_SR_LATCH, OUTPUT);
  pinMode(PIN_FAN_LED, OUTPUT);
  pinMode(PIN_FIRE_LED, OUTPUT);
  pinMode(PIN_BUZZER, OUTPUT);

  pinMode(PIN_BTN_RFID1, INPUT_PULLUP);
  pinMode(PIN_BTN_RFID2, INPUT_PULLUP);
  pinMode(PIN_BTN_RESET, INPUT_PULLUP);
  pinMode(PIN_SW_WIFI, INPUT);
  pinMode(PIN_SW_BMS, INPUT);

  initSlots();
  Wire.begin(PIN_LCD_SDA, PIN_LCD_SCL);
  lcd.init();
  lcd.backlight();
  dht.begin();

  wifiSwitchOn = (digitalRead(PIN_SW_WIFI) == LOW);
  bmsFaultSwitch = (digitalRead(PIN_SW_BMS) == HIGH);

  updateActuatorPins();
  updateShiftRegisters();

  lcd.setCursor(0, 0); lcd.print(pad20("SmartSwapEV IoT v2"));
  lcd.setCursor(0, 1); lcd.print(pad20("Khoi dong ESP32..."));
  lcd.setCursor(0, 2); lcd.print(pad20(wifiSwitchOn ? "Ket noi WiFi..." : "Che do OFFLINE Edge"));
  lcd.setCursor(0, 3); lcd.print(pad20(STATION_CODE));

  if (wifiSwitchOn) {
    WiFi.begin(WIFI_SSID, WIFI_PASS);
    unsigned long startWait = millis();
    Serial.print("[WiFi] Connecting");
    while (WiFi.status() != WL_CONNECTED && millis() - startWait < 4500 && digitalRead(PIN_SW_WIFI) == LOW) {
      delay(250);
      Serial.print(".");
    }
    Serial.println();
  }
  Serial.println("[BOOT] SmartSwapEV ESP32 Ready! Type HELP for Serial CLI.");
  readSensorsAndPhysics();
  updateLcd();
}

void loop() {
  unsigned long now = millis();
  processSerialCli();

  if (now - lastInputMs >= 60) {
    lastInputMs = now;
    readInputsAndSwitches();
  }

  if (wifiSwitchOn && WiFi.status() != WL_CONNECTED && now - lastWifiTryMs >= 8000) {
    lastWifiTryMs = now;
    WiFi.begin(WIFI_SSID, WIFI_PASS);
  }

  if (now - lastSensorMs >= 800) {
    lastSensorMs = now;
    readSensorsAndPhysics();
  }

  if (now - lastFailSafeMs >= 150) {
    lastFailSafeMs = now;
    runEdgeFailSafe();
  }

  if (now - lastTelemetryMs >= 2000) {
    lastTelemetryMs = now;
    sendTelemetry();
  }

  if (now - lastLcdMs >= 350) {
    lastLcdMs = now;
    updateShiftRegisters();
    updateLcd();
  }
}
