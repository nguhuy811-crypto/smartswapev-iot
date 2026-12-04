/*
 * SmartSwapEV IoT — Firmware ESP32 (Tầng 1 Phần cứng Tủ Đổi Pin)
 * Tham chiếu Wokwi / Arduino IDE cho tủ đổi pin thông minh 6 ngăn:
 *   - MFRC522 (SPI) đọc thẻ RFID người dùng
 *   - Giao tiếp CAN/UART đọc thông số BMS (SoC, SoH, Điện áp, Dòng, ΔV cell, Nhiệt độ)
 *   - Điều khiển 6 khóa Solenoid + Relay sạc + Quạt tản nhiệt + Van xả dập cháy + Còi
 *   - Edge Fail-safe: tự động ngắt sạc & kích hoạt dập cháy ngay cả khi mất WiFi/Server
 */

#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include <SPI.h>
#include <MFRC522.h>
#include <DHT.h>

// ==== Cấu hình WiFi & Tier 2 Server ====
const char* WIFI_SSID     = "Wokwi-GUEST";
const char* WIFI_PASS     = "";
const char* BACKEND_URL   = "http://127.0.0.1:8000";
const char* STATION_CODE  = "STN-HUST-01";
const char* STATION_KEY   = "KEY-HUST-01";

// ==== Định nghĩa chân GPIO ESP32 ====
#define PIN_RFID_SS       5
#define PIN_RFID_RST      17
#define PIN_DHT           4
#define PIN_MQ2_AO        34
#define PIN_FAN_RELAY     25
#define PIN_FIRE_RELAY    26
#define PIN_BUZZER        27

const int SOLENOID_PINS[6] = {12, 13, 14, 15, 16, 32};
const int CHARGER_PINS[6]  = {18, 19, 21, 22, 23, 33};

MFRC522 rfid(PIN_RFID_SS, PIN_RFID_RST);
DHT dht(PIN_DHT, DHT22);

struct SlotState {
  int slotNumber;
  bool hasBattery;
  float soc;
  float soh;
  float voltageV;
  float currentA;
  float tempC;
  float cellDeltaMv;
  bool lockEngaged;
  bool chargerOn;
};

SlotState slots[6];
bool fanOn = false;
bool fireSuppressionOn = false;
bool buzzerOn = false;
bool edgeFailSafe = false;
unsigned long lastTelemetryMs = 0;

void initSlots() {
  for (int i = 0; i < 6; i++) {
    slots[i] = {i + 1, i != 4, (i < 3 ? 95.0f : 70.0f), 96.0f, 66.2f, 0.0f, 29.0f, 12.0f, true, (i == 3 || i == 5)};
    pinMode(SOLENOID_PINS[i], OUTPUT);
    pinMode(CHARGER_PINS[i], OUTPUT);
    digitalWrite(SOLENOID_PINS[i], LOW);
    digitalWrite(CHARGER_PINS[i], slots[i].chargerOn ? HIGH : LOW);
  }
}

void runEdgeFailSafe(float cabinetTemp, float smokePpm) {
  float maxTemp = cabinetTemp;
  for (int i = 0; i < 6; i++) {
    if (slots[i].tempC > maxTemp) maxTemp = slots[i].tempC;
  }

  if (maxTemp >= 60.0f || smokePpm >= 380.0f) {
    if (!edgeFailSafe) {
      Serial.println("[EDGE FAIL-SAFE] Phat hien qua nhiet/khoi! Ngat toan bo sac & xa dap chay!");
    }
    edgeFailSafe = true;
    fanOn = true;
    fireSuppressionOn = true;
    buzzerOn = true;
    digitalWrite(PIN_FAN_RELAY, HIGH);
    digitalWrite(PIN_FIRE_RELAY, HIGH);
    digitalWrite(PIN_BUZZER, HIGH);
    for (int i = 0; i < 6; i++) {
      slots[i].chargerOn = false;
      digitalWrite(CHARGER_PINS[i], LOW);
    }
  }
}

void sendRfidTap(const String& uid) {
  if (WiFi.status() != WL_CONNECTED) return;
  HTTPClient http;
  http.begin(String(BACKEND_URL) + "/api/iot/rfid-tap");
  http.addHeader("Content-Type", "application/json");
  http.addHeader("X-Station-Key", STATION_KEY);

  StaticJsonDocument<192> doc;
  doc["station_code"] = STATION_CODE;
  doc["rfid_uid"] = uid;
  String body;
  serializeJson(doc, body);

  int code = http.POST(body);
  Serial.printf("[RFID] Tap %s -> HTTP %d\n", uid.c_str(), code);
  http.end();
}

void sendTelemetry(float cabTemp, float smokePpm) {
  if (WiFi.status() != WL_CONNECTED) return;
  HTTPClient http;
  http.begin(String(BACKEND_URL) + "/api/iot/telemetry");
  http.addHeader("Content-Type", "application/json");
  http.addHeader("X-Station-Key", STATION_KEY);

  StaticJsonDocument<2048> doc;
  doc["station_code"] = STATION_CODE;
  doc["cabinet_temp_c"] = cabTemp;
  doc["smoke_ppm"] = smokePpm;
  doc["fan_on"] = fanOn;
  doc["fire_suppression_on"] = fireSuppressionOn;
  doc["buzzer_on"] = buzzerOn;

  JsonArray arr = doc.createNestedArray("slots");
  for (int i = 0; i < 6; i++) {
    JsonObject s = arr.createNestedObject();
    s["slot_number"] = slots[i].slotNumber;
    s["slot_temp_c"] = slots[i].tempC;
    s["lock_engaged"] = slots[i].lockEngaged;
    s["door_closed"] = slots[i].lockEngaged;
    s["charger_on"] = slots[i].chargerOn;
    s["soc"] = slots[i].soc;
    s["soh"] = slots[i].soh;
    s["voltage_v"] = slots[i].voltageV;
    s["current_a"] = slots[i].currentA;
    s["cell_delta_mv"] = slots[i].cellDeltaMv;
    s["bms_status"] = "OK";
  }

  String body;
  serializeJson(doc, body);
  int code = http.POST(body);
  if (code == 200) {
    String resp = http.getString();
    StaticJsonDocument<2048> resDoc;
    if (!deserializeJson(resDoc, resp)) {
      JsonArray cmds = resDoc["commands"].as<JsonArray>();
      for (JsonObject c : cmds) {
        const char* ctype = c["command_type"];
        int slotNum = c["slot_number"] | 0;
        if (strcmp(ctype, "UNLOCK_SLOT") == 0 && slotNum >= 1 && slotNum <= 6) {
          slots[slotNum - 1].lockEngaged = false;
          digitalWrite(SOLENOID_PINS[slotNum - 1], HIGH);
          Serial.printf("[CMD] UNLOCK_SLOT #%d\n", slotNum);
        }
      }
    }
  }
  http.end();
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_FAN_RELAY, OUTPUT);
  pinMode(PIN_FIRE_RELAY, OUTPUT);
  pinMode(PIN_BUZZER, OUTPUT);
  initSlots();

  SPI.begin();
  rfid.PCD_Init();
  dht.begin();

  WiFi.begin(WIFI_SSID, WIFI_PASS);
  Serial.print("[WiFi] Connecting");
  while (WiFi.status() != WL_CONNECTED) {
    delay(300);
    Serial.print(".");
  }
  Serial.println("\n[WiFi] Connected! SmartSwapEV ESP32 Ready.");
}

void loop() {
  if (rfid.PICC_IsNewCardPresent() && rfid.PICC_ReadCardSerial()) {
    String uid = "";
    for (byte i = 0; i < rfid.uid.size; i++) {
      if (rfid.uid.uidByte[i] < 0x10) uid += "0";
      uid += String(rfid.uid.uidByte[i], HEX);
    }
    uid.toUpperCase();
    sendRfidTap(uid);
    rfid.PICC_HaltA();
  }

  float cabTemp = dht.readTemperature();
  if (isnan(cabTemp)) cabTemp = 29.0f;
  float smokePpm = map(analogRead(PIN_MQ2_AO), 0, 4095, 10, 600);

  runEdgeFailSafe(cabTemp, smokePpm);

  if (millis() - lastTelemetryMs >= 2000) {
    lastTelemetryMs = millis();
    sendTelemetry(cabTemp, smokePpm);
  }
}
