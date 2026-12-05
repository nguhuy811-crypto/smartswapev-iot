# Phần cứng ESP32 & Mô phỏng Wokwi — SmartSwapEV IoT (Tầng 1)

Thư mục này chứa mã nguồn firmware nhúng C++/Arduino (`sketch.ino`) và sơ đồ đấu nối phần cứng (`diagram.json`) cho bộ điều khiển trung tâm của một tủ đổi pin xe máy điện 6 ngăn.

## Thành phần phần cứng
| Khối chức năng | Linh kiện / Giao tiếp | Vai trò |
|---|---|---|
| Vi điều khiển trung tâm | ESP32 DevKitC V4 (WiFi + Dual-core) | Thu thập BMS, điều khiển 6 ngăn tủ, đồng bộ HTTP REST với Tầng 2 |
| Xác thực thẻ từ | Module RFID MFRC522 (SPI) | Đọc UID thẻ thành viên (VD: `A1B2C3D4`), gửi `POST /api/iot/rfid-tap` |
| Giao tiếp pin | CAN Bus Transceiver SN65HVD230 | Đọc thông số BMS: SoC, SoH, Điện áp, Dòng sạc, Lệch áp cell ΔV |
| Chấp hành ngăn tủ | 6x Khóa Solenoid 12V + 6x Relay Sạc + Công tắc hành trình cửa | Đóng/mở từng ngăn độc lập, ngắt sạc khi đầy hoặc quá nhiệt |
| Chống cháy nổ | DHT22 + Cảm biến khói MQ-2 + Quạt hút + Van xả Aerosol + Còi | Edge Fail-safe tự ngắt sạc và xả dập cháy ngay khi `T ≥ 60°C` hoặc `Khói ≥ 380ppm` |
