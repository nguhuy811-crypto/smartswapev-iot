# SmartSwapEV-IoT — Hệ thống Quản lý Trạm Đổi Pin Thông Minh (C# / ASP.NET Core .NET 10)

Giải pháp phần mềm IoT 3 tầng viết hoàn toàn bằng **C# (.NET 10)**:

- **`src/SmartSwapEV.Core`**: Cấu hình, thực thể miền, bảo mật PBKDF2-SHA256 & HMAC-SHA256, quản lý CSDL SQLite WAL (`Microsoft.Data.Sqlite`), 6 Repository và 6 Service nghiệp vụ (`AuthService`, `BmsSafetyEngine`, `SwapPaymentService`, `IoTService`, `IncidentService`, `SseBroker`).
- **`src/SmartSwapEV.HardwareSim`**: Mô phỏng tủ đổi pin ESP32 6 ngăn (`VirtualStation`), cảm biến nhiệt/khói, Edge Fail-Safe tự động độc lập khi mất WiFi và trình tiêm kịch bản lỗi (`Scenarios`).
- **`src/SmartSwapEV.Web`**: ASP.NET Core Web API, Server-Sent Events (`/api/stream`), 3 `BackgroundService` chạy ngầm, bàn mô phỏng phần cứng (`/sim/`) và giao diện Web App (`wwwroot/`).
- **`tests/SmartSwapEV.Tests`**: Bộ kiểm thử tự động xUnit (Unit Tests + Integration Tests bằng `WebApplicationFactory<Program>`).

## Cách mở và chạy trên Visual Studio / VS Code / StudyCode
1. Mở file **`SmartSwapEV.sln`**.
2. Chọn Startup Project là **`SmartSwapEV.Web`**.
3. Nhấn **F5** (hoặc chạy lệnh `dotnet run --project src/SmartSwapEV.Web/SmartSwapEV.Web.csproj`).
4. Trình duyệt tự mở **`http://localhost:3000/`** (và Bàn mô phỏng Tầng 1 tại `http://localhost:3000/sim/`).
5. Chạy toàn bộ test bằng lệnh:
   ```powershell
   dotnet test SmartSwapEV.sln --verbosity normal
   ```

## Tài khoản kiểm thử
- **Admin NOC:** `admin@gmail.com` / `admin`
- **Khách hàng mẫu:** `0912345678` / `rider123` (Khoa) · `0987654321` / `rider123` (Hà)
- Hoặc tự đăng ký tài khoản khách hàng mới (kèm nhập mã pin xe 1 lần ban đầu).
- **Mạch Wokwi ESP32 công khai:** https://wokwi.com/projects/484569112219097089 (`esp32-wokwi/`)
