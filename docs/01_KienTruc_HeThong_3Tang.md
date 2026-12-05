# Tài liệu Kiến trúc & Đặc tả Hệ thống 3 Tầng — SmartSwapEV IoT (C# / .NET 10)

## 1. Sơ đồ Kiến trúc 3 Tầng (`SmartSwapEV.sln`)

```text
+-------------------------------------------------------------------+
| TẦNG 3: ỨNG DỤNG NGƯỜI DÙNG (SmartSwapEV.Web/wwwroot - Port 3000) |
|  - Web Dashboard & Mobile App Preview (HTML/CSS/JS)               |
|  - Trạm mô phỏng trực quan (/sim/) & Realtime SSE (/api/stream)   |
+---------------------------------+---------------------------------+
                                  | HTTP REST JSON + SSE
                                  v
+-------------------------------------------------------------------+
| TẦNG 2: MÁY CHỦ NGHIỆP VỤ & CSDL (SmartSwapEV.Web + Core - C#)    |
|  - Minimal API Endpoints, SSE Broker, Hosted Watchdogs            |
|  - Services: AuthService, SwapPaymentService, BmsSafetyEngine,    |
|    IoTService, IncidentService                                    |
|  - Repositories & SQLite WAL (17 bảng chuẩn quan hệ)              |
+---------------------------------+---------------------------------+
                                  ^ In-Process Gateway / HTTP REST
                                  | Telemetry / Commands / RFID
+---------------------------------+---------------------------------+
| TẦNG 1: PHẦN CỨNG & MÔ PHỎNG BIÊN (SmartSwapEV.HardwareSim - C#)  |
|  - VirtualStation Cabinets (STN-HUST-01, STN-CG-02), 6 ngăn       |
|  - RFID MFRC522, CAN-Bus BMS, Khóa Solenoid, MQ-2 & Edge FailSafe |
|  - Firmware C++/Wokwi (esp32-wokwi/sketch.ino + diagram.json)     |
+-------------------------------------------------------------------+
```

## 2. Cơ sở dữ liệu Quan hệ (17 bảng SQLite)
1. `users`: Tài khoản `ADMIN`/`RIDER`, mật khẩu băm `PBKDF2-SHA256`, `rfid_uid`, số dư ví `wallet_balance_vnd`.
2. `stations`: Thông tin trạm đổi pin, trạng thái (`ONLINE`/`OFFLINE`/`EMERGENCY`), nhiệt độ tủ, khói, quạt, dập cháy, còi.
3. `slots`: 6 ngăn mỗi trạm, trạng thái khóa solenoid (`lock_engaged`), cửa (`door_closed`), relay sạc (`charger_on`), nhiệt độ ngăn.
4. `batteries`: Mã pin (`BAT-LFP-001`..`012`), dung lượng `1800 Wh`, `soc`, `soh`, `voltage_v`, `current_a`, `cell_delta_mv`, `bms_status`, vị trí hiện tại (`SLOT`/`USER`/`STOCK`).
5. `bms_telemetry`: Chuỗi thời gian thông số tủ và BMS từng ngăn.
6. `swap_sessions`: Vòng đời đổi pin (`AWAITING_RETURN` → `DISPENSING` → `COMPLETED` / `CANCELLED`).
7. `transactions`: Giao dịch nạp ví (`TOPUP`), hoàn/cộng thưởng (`BONUS`) và thanh toán tự động (`SWAP_PAYMENT`).
8. `safety_rules`: Ngưỡng nhiệt/khói cảnh báo & khẩn cấp, ngưỡng SoH, lệch cell, và đơn giá phí đổi pin theo trạm.
9. `alerts`: Cảnh báo cháy nổ, lỗi BMS, mất kết nối trạm (`OPEN` → `ACKNOWLEDGED` → `RESOLVED`).
10. `commands`: Hàng đợi lệnh điều khiển phần cứng (`UNLOCK_SLOT`, `LOCK_SLOT`, `SET_CHARGER`, `SET_FAN`, `TRIGGER_FIRE_SUPPRESSION`, `QUARANTINE_SLOT`, `RESET_ALARM`, `REPAIR_SLOT`, ...).
11. `audit_logs`: Nhật ký kiểm vết mọi thao tác đổi pin, thanh toán, cấu hình và điều khiển từ xa.
12. `incidents`, `notices`, `promos`, `user_loyalty`, `user_feedback`, `system_settings`: Quản lý sự cố kỹ thuật, thông báo, mã ưu đãi, điểm thưởng tri ân, đánh giá 1 lần/tài khoản và cấu hình hệ thống.

## 3. Luồng Quy trình Đổi Pin Tự động (QR / RFID)
1. **Xác thực**: Khách hàng tạo mã QR động (`SWAPQR-...`) trên App Tầng 3 hoặc quẹt thẻ RFID (`A1B2C3D4`) trực tiếp trên Tầng 1.
2. **Mở ngăn trả pin**: Tầng 2 kiểm tra số dư ví ≥ phí mở tủ, chọn ngăn trống (`EMPTY`) và ngăn pin đầy có SoC cao nhất đạt chuẩn BMS (`READY`, `SoH ≥ 75%`, `bms_status = OK`), khóa đặt chỗ (`RESERVED`) cả 2 ngăn và gửi lệnh `UNLOCK_SLOT` mở ngăn nhận pin cũ.
3. **Kiểm tra BMS pin trả lại**: Khi khách đặt pin cũ vào và đóng cửa, Tầng 1 đọc thông số BMS gửi lên Tầng 2. Nếu đạt chuẩn, Tầng 2 chuyển ngăn đó sang sạc (`CHARGING`); nếu lỗi (lệch áp cell, SoH thấp, quá nhiệt), Tầng 2 tự động cách ly (`FAULT`/`QUARANTINE`), ngắt sạc và sinh cảnh báo.
4. **Cấp pin đầy & Thanh toán**: Tầng 2 mở khóa ngăn pin đầy. Khi khách lấy pin mới và đóng cửa, Tầng 2 chuyển quyền sở hữu pin mới cho khách, giải phóng ngăn về `EMPTY`, tính tiền điện năng chênh lệch và tự động trừ ví + phát sự kiện `payment` qua SSE.

## 4. Cơ chế Chống Cháy nổ 2 Lớp (Cloud + Edge Fail-Safe)
- **Lớp Edge (Tầng 1 ESP32)**: Kiểm tra cục bộ mỗi chu kỳ vật lý. Ngay cả khi đứt kết nối WiFi/Server, nếu nhiệt độ ngăn hoặc tủ `≥ 60°C` hoặc khói `≥ 380 ppm`, ESP32 lập tức ngắt toàn bộ relay sạc, bật quạt hút, kích hoạt van xả dập cháy, bật còi và cách ly ngăn lỗi.
- **Lớp Server (Tầng 2 BMSSafetyEngine)**: Ghi nhận cảnh báo `CRITICAL` (chống trùng lặp), chuyển trạm sang `EMERGENCY`, khóa liên động ngăn không cho khởi tạo phiên đổi pin mới và đẩy cảnh báo real-time tới App Tầng 3.
