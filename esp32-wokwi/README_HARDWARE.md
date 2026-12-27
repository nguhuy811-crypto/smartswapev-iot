# Phần cứng ESP32 & Mô phỏng Wokwi — SmartSwapEV IoT (Tầng 1)

Thư mục này chứa mạch mô phỏng Wokwi đầy đủ (`diagram.json`), firmware C++/Arduino (`sketch.ino`), danh sách thư viện (`libraries.txt`) và cấu hình PlatformIO (`platformio.ini`) cho **Tủ đổi pin 6 ngăn SmartSwapEV** kết nối trực tiếp Cloud Backend tại `https://smartswapev-server-production.up.railway.app` (yêu cầu biến môi trường `BLOCK_IOT_PROXY=0` — đã cấu hình sẵn trong `Dockerfile` và Railway).

> **Tài liệu Word cho nhóm:**
> - **Bản README nhanh (1 trang chuẩn nhóm):** [`../docs/README_SmartSwapEV.docx`](../docs/README_SmartSwapEV.docx)
> - **Tài liệu kỹ thuật chi tiết (9 trang, gồm ảnh chụp Wokwi & `/sim/`, sơ đồ chân và 6 kịch bản bảo vệ):** [`../docs/HuongDan_SuDung_PhanCung_MoPhong_SmartSwapEV.docx`](../docs/HuongDan_SuDung_PhanCung_MoPhong_SmartSwapEV.docx)

---

## 1. Bảng phân chân GPIO ESP32 (21 chân — 0 xung đột)

| Linh kiện | Ký hiệu | Chân ESP32 | Chức năng |
|---|---|---|---|
| LCD I2C 20×4 (`0x27`) | `lcd1` | `GPIO 21` (SDA), `GPIO 22` (SCL) | Hiển thị WiFi, phiên đổi pin, cửa 6 ngăn, nhiệt & khói |
| 2× IC dịch 74HC595 | `sr_sol`, `sr_chg` | `GPIO 23` (DS), `GPIO 18` (SHCP), `GPIO 5` (STCP) | Xuất song song 6 LED khóa `M1..M6` (xanh lá) & 6 LED sạc `C1..C6` (vàng) |
| Cảm biến nhiệt tủ DHT22 | `dht1` | `GPIO 4` | Đọc nhiệt độ tủ thời gian thực |
| Cảm biến khói MQ-2 | `mq2` | `GPIO 34` (ADC input-only) | Đã hiệu chuẩn `mq2AdcToPpm()` (ADC ≤ 3660 tương ứng ~15–95 ppm sạch với mức khởi tạo 400 của Wokwi; > 3850 đạt 340–600 ppm) |
| Quạt tản nhiệt | `led_fan` | `GPIO 25` (+ 220 Ω) | Bật tự động khi nóng/khói hoặc lệnh Admin |
| Van xả dập cháy Aerosol | `led_fire` | `GPIO 26` (+ 220 Ω) | Tự kích hoạt Edge Fail-Safe khi `T ≥ 60°C` hoặc `Khói ≥ 380ppm` |
| Còi báo động | `bz1` | `GPIO 27` | Kêu khi sự cố, thao tác đúng/sai hoặc cảnh báo mở cửa |
| 6× Công tắc cửa ngăn 1–6 | `sw_s1`..`sw_s6` | `GPIO 32, 33, 14, 13, 35, VP(36)` | Trái (`GND`) = ĐÓNG, Phải (`3V3`) = MỞ |
| Công tắc WiFi/4G | `sw_wifi` | `VN(GPIO 39)` | Trái (`GND`) = WiFi BẬT, Phải (`3V3`) = Mất mạng (Test Edge Fail-Safe) |
| Công tắc giả lập lỗi BMS | `sw_bms` | `GPIO 15` | Trái (`GND`) = Pin OK, Phải (`3V3`) = Lỗi ΔV=185mV (Từ chối & hoàn tiền) |
| 3× Nút bấm vật lý | `RFID1`, `RFID2`, `RESET` | `GPIO 19`, `GPIO 17`, `GPIO 16` | Quẹt thẻ `A1B2C3D4`, `E5F60718` và Reset báo động tủ |

---

## 2. Cách chạy nhanh trên Wokwi Web

1. **Chạy trực tiếp trên mạch đã lưu sẵn:** Mở https://wokwi.com/projects/484569112219097089 (toàn bộ 46 linh kiện, firmware và thư viện đã được lưu công khai) rồi bấm nút **Play (Start Simulation)**.
2. **Hoặc tự tạo dự phòng từ 3 tệp local:** Nếu cần dựng lại từ đầu, mở https://wokwi.com/projects/new/esp32 và copy lần lượt nội dung **3 tệp** vào 3 tab tương ứng:
   - Tab `sketch.ino` ← [sketch.ino](sketch.ino)
   - Tab `diagram.json` ← [diagram.json](diagram.json)
   - Tab `libraries.txt` ← [libraries.txt](libraries.txt)
3. Chờ kết nối `Wokwi-GUEST`, ESP32 sẽ tự đồng bộ thẳng lên Server Railway thật!

*(Có thể dùng đồng thời **Bàn Mô phỏng Phần cứng trực tuyến** tại `https://smartswapev-server-production.up.railway.app/sim/` — khi ESP32 trên Wokwi gửi telemetry, bảng `/sim/` sẽ tự hiển thị trạng thái **ESP32 WOKWI TRỰC TIẾP**).*

---

## 3. Kịch bản thử nghiệm với công tắc vật lý

1. **Đổi pin vật lý qua công tắc ngăn:**
   - Bấm nút xanh dương **RFID1** (`A1B2C3D4`) → LCD báo mở khóa Ngăn #5, LED `M5` nhấp nháy.
   - Gạt công tắc cửa **Ngăn #5** (`sw_s5`) sang phải (**MỞ**) rồi gạt lại sang trái (**ĐÓNG**) → Firmware gửi `BATTERY_INSERTED` → nếu đạt BMS, Ngăn #1 (`M1`) mở khóa.
   - Gạt công tắc **Ngăn #1** (`sw_s1`) MỞ → ĐÓNG → Hoàn tất đổi pin & trừ tiền tự động!
2. **Thử từ chối pin lỗi BMS:** Gạt công tắc `sw_bms` sang phải (`LOI`), bấm RFID1 và đóng mở ngăn trả → Server từ chối, mở trả pin & hoàn tiền 100%.
3. **Thử Edge Fail-Safe khi mất mạng:** Gạt `sw_wifi` sang phải (**TẮT WiFi**), kéo thanh trượt nhiệt độ trên `dht1` lên `> 60°C` hoặc `mq2` lên `> 380ppm` → Đèn `FIRE` & `FAN` sáng, còi hú, toàn bộ LED sạc `C1..C6` tắt ngay dù mất kết nối Server. Kéo nhiệt xuống & bấm **RESET** (`GPIO 16`) để khôi phục.
4. **Serial Monitor CLI (115200 baud):** Hỗ trợ gõ lệnh `HELP`, `STATUS`, `RFID 1`, `RFID 2`, `INSERT`, `TAKE`, `RESET`.
