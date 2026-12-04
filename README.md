# SmartSwapEV IoT — Mạng lưới tủ đổi pin xe máy điện thông minh (kiến trúc 3 tầng)

> Đồ án: *Hệ thống quản lý mạng lưới tủ đổi pin tự động cho xe máy điện tích hợp xác thực QR/RFID, quản lý pin (BMS) và thanh toán tự động qua IoT.*
> Chỉ dùng **Python 3.10+ thuần** (không cần cài thư viện) + HTML/CSS/JS thuần.

### 🌐 Dùng thử ngay trên trình duyệt (mở là chạy, không cần cài đặt)
👉 **https://nguhuy811-crypto.github.io/smartswapev/**

*(Bản dùng thử nhanh chạy trực tiếp trong trình duyệt của từng người dùng — dữ liệu lưu tại máy bạn. Nếu cần đồng bộ giữa nhiều người dùng và thu dữ liệu tập trung, hãy triển khai server thật bằng nút Render bên dưới.)*

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/nguhuy811-crypto/smartswapev-iot)

👆 **Bấm nút trên để triển khai miễn phí và nhận 1 link app công khai** (đăng nhập Render bằng GitHub → Apply → chờ vài phút).

## 1. Dùng thử nhanh (1 lệnh)

```bash
python run_cloud.py          # chạy cả 3 tầng, mở http://127.0.0.1:3000
```
Hoặc trên Windows nháy đúp `start_all.bat` (mở 3 cửa sổ riêng cho 3 tầng).

| Tầng | Vai trò | Địa chỉ |
|---|---|---|
| 3 | App web/mobile cho **khách hàng** & **admin** | http://127.0.0.1:3000 |
| 2 | Backend REST + SSE + SQLite | http://127.0.0.1:8000/api/docs |
| 1 | Phần cứng ESP32 mô phỏng (bàn thí nghiệm) | http://127.0.0.1:8081 |

## 2. Tài khoản

| Vai trò | Đăng nhập | Mật khẩu |
|---|---|---|
| **Admin** | `admin@gmail.com` (hoặc `admin`) | `admin` |
| Khách mẫu | `0912345678` hoặc `khoa.nguyen@gmail.com` | `rider123` |
| **Khách dùng thử** | bấm nút **"🚀 Dùng thử ngay"** trên màn hình đăng nhập — tự tạo tài khoản riêng (tặng 50.000đ + 1 pin) và vào luôn | — |

Cũng có thể **Đăng ký** bằng SĐT/Gmail, hoặc đăng nhập bằng **OTP SMS** (demo hiển thị mã trên màn hình) và **vân tay / Touch ID** (bật trong Tài khoản → Bảo mật, mặc định tắt). Đăng nhập được trên mọi thiết bị khi nhập đúng tài khoản/mật khẩu.

## 3. Tính năng chính
- **Khách hàng:** trạm gần nhất + bản đồ, đổi pin bằng QR động/RFID, ví & thanh toán tự động theo kWh, theo dõi pin/BMS, tác động xanh, thông báo realtime từ admin.
- **Admin (NOC):** tổng quan doanh thu, **ma trận an toàn** (ngưỡng ↔ thực tế + đề xuất tăng/giảm), điều chỉnh dòng sạc 2–25A, còi/quạt/khóa/ngắt dòng/dập cháy, **6 kịch bản sự cố bấm 1 phát** (tự cài đặt + báo động + thông báo khách), **Trung tâm xử lý sự cố** (tự xử lý từng bước hoặc bật **Tự động giải quyết**), gửi thông báo tới khách, quản lý khách hàng & hoàn tiền, nhật ký kiểm vết.
- Mọi thay đổi của admin (trạng thái trạm, thông báo, bảo trì…) **đồng bộ realtime** sang app khách hàng qua SSE.

## 4. Cấu trúc
```
tier1-hardware-sim/   Phần cứng mô phỏng + firmware ESP32/Wokwi (esp32-wokwi/)
tier2-backend-server/ Backend (Presentation → Services → Repositories → SQLite)
tier3-client-app/     App web/mobile (public/index.html, css/style.css, js/app.js)
tests/                Unit + E2E 3 tầng      →  python -m unittest discover -s tests -v
run_cloud.py          Chạy cả 3 tầng, 1 cổng công khai (dùng cho Docker/cloud)
```
Mở thư mục này bằng **VS Code**: nhấn **F5 → "▶ Chạy cả 3 tầng"** (đã cấu hình sẵn trong `.vscode/`).

## 5. Chia sẻ cho người khác dùng thử

GitHub chỉ lưu mã nguồn — muốn người khác mở được app bằng đường link cần **chạy server ở đâu đó**:

**Cách A — Render.com (miễn phí, có link công khai):**
1. Đưa mã lên GitHub (chạy `push_to_github.bat`, xem mục 6).
2. Vào https://render.com → *New → Blueprint* → chọn repo này. Render đọc `render.yaml` + `Dockerfile` và tự triển khai.
3. Nhận link dạng `https://smartswapev-iot.onrender.com` → gửi cho người dùng thử.
   *(Gói free tự ngủ khi không ai dùng và dữ liệu SQLite làm mới mỗi lần khởi động lại — phù hợp demo.)*

**Cách B — Cùng mạng WiFi/LAN:** chạy `python run_cloud.py` rồi gửi `http://<IP-máy-bạn>:3000`.

**Cách C — Link tạm từ máy bạn:** dùng Cloudflare Tunnel / ngrok trỏ tới cổng `3000`.

### Bảo mật khi công khai ⚠️
- Tài khoản admin `admin@gmail.com / admin` **ai cũng đoán được** — chỉ phù hợp demo. Đổi bằng biến môi trường `SMARTSWAP_ADMIN_PASSWORD` (đã có sẵn trong `render.yaml`).
- Đặt `SMARTSWAP_SECRET` (Render tự sinh) để token không bị giả mạo; không dùng khóa mặc định trong mã nguồn.
- Khi chạy bằng `run_cloud.py`, endpoint phần cứng `/api/iot/*` bị chặn khỏi Internet; Tầng 1 chỉ nghe `127.0.0.1`.
- OTP SMS, thanh toán và QR hiển thị là **mô phỏng** cho đồ án.

## 6. Đưa lên GitHub
1. Cài Git: https://git-scm.com/download/win
2. Tạo repo rỗng tại https://github.com/new
3. Nháy đúp `push_to_github.bat`, dán URL repo → xong.

## 7. Kiểm thử
```bash
python -m unittest discover -s tests -v    # 19 test: unit + E2E 3 tầng
```
