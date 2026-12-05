<div align="center">

**ĐẠI HỌC BÁCH KHOA HÀ NỘI**  
**TRƯỜNG ĐIỆN – ĐIỆN TỬ**

### BÁO CÁO BÀI TẬP LỚN: KỸ THUẬT PHẦN MỀM ỨNG DỤNG (ET3260)

## ĐỀ TÀI: XÂY DỰNG PHẦN MỀM QUẢN LÝ MẠNG LƯỚI TRẠM ĐỔI PIN XE MÁY ĐIỆN SMARTSWAPEV SỬ DỤNG C#, ASP.NET CORE VÀ SQLITE

</div>

- Mã lớp: [Điền Mã lớp]
- Nhóm: [Điền Tên nhóm]
- Sinh viên thực hiện:
  - [Điền Họ và Tên Sinh viên 1 – MSSV]
  - [Điền Họ và Tên Sinh viên 2 – MSSV]
  - [Điền Họ và Tên Sinh viên 3 – MSSV]
  - [Điền Họ và Tên Sinh viên 4 – MSSV]
  - [Điền Họ và Tên Sinh viên 5 – MSSV]
- Giảng viên hướng dẫn: [Điền Giảng viên hướng dẫn]
- Thời gian: Hà Nội, tháng 12/2026

---

## MỤC LỤC

- CHƯƠNG 1. TỔNG QUAN VỀ ĐỀ TÀI
  - 1.1. Đặt vấn đề
  - 1.2. Lý do chọn đề tài
  - 1.3. Mục tiêu của đề tài
  - 1.4. Đối tượng và phạm vi nghiên cứu
  - 1.5. Đặc tả yêu cầu phần mềm
    - 1.5.1. Yêu cầu chức năng
    - 1.5.2. Yêu cầu phi chức năng
  - 1.6. Phương pháp nghiên cứu và công cụ sử dụng
    - 1.6.1. Phương pháp nghiên cứu
    - 1.6.2. Công cụ sử dụng
- CHƯƠNG 2. KHẢO SÁT VÀ PHÂN TÍCH HỆ THỐNG
  - 2.1. Khảo sát nghiệp vụ quản lý và đổi pin hiện tại
  - 2.2. Các vấn đề của hệ thống hiện tại
  - 2.3. Xác định yêu cầu hệ thống
    - 2.3.1. Yêu cầu chức năng
    - 2.3.2. Yêu cầu phi chức năng
- CHƯƠNG 3. PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG
  - 3.1. Tổng quan hệ thống đề xuất
  - 3.2. Biểu đồ Use Case
    - 3.2.1. Phân rã chức năng: Xác thực, Tài khoản và Bảo mật đa kênh
    - 3.2.2. Phân rã chức năng: Tìm trạm và Đổi pin tự động (QR/RFID)
    - 3.2.3. Phân rã chức năng: Ví điện tử, Thanh toán, Ưu đãi và Đánh giá
    - 3.2.4. Phân rã chức năng: Quản lý Trạm, Ngăn tủ, Đội pin và BMS
    - 3.2.5. Phân rã chức năng: Giám sát An toàn, Xử lý Sự cố và Báo cáo NOC
  - 3.3. Đặc tả Use Case
    - 3.3.1. Đặc tả Use Case: Đăng nhập bằng Mật khẩu
    - 3.3.2. Đặc tả Use Case: Đăng nhập bằng Mã OTP SMS
    - 3.3.3. Đặc tả Use Case: Đăng nhập và Quản lý Sinh trắc học
    - 3.3.4. Đặc tả Use Case: Đăng ký tài khoản mới và Dùng thử nhanh
    - 3.3.5. Đặc tả Use Case: Cập nhật hồ sơ cá nhân và Đổi mật khẩu
    - 3.3.6. Đặc tả Use Case: Cấp mã QR đổi pin động
    - 3.3.7. Đặc tả Use Case: Tìm trạm đổi pin và Giám sát lưới 6 ngăn
    - 3.3.8. Đặc tả Use Case: Khởi tạo phiên đổi pin qua QR / RFID
    - 3.3.9. Đặc tả Use Case: Trả pin cũ vào tủ và Kiểm định BMS tự động
    - 3.3.10. Đặc tả Use Case: Nhận pin đầy và Thanh toán tự động theo kWh
    - 3.3.11. Đặc tả Use Case: Hủy phiên đổi pin và Tự động hủy phiên quá hạn
    - 3.3.12. Đặc tả Use Case: Nạp tiền vào Ví điện tử
    - 3.3.13. Đặc tả Use Case: Xem thống kê cá nhân và Tác động xanh
    - 3.3.14. Đặc tả Use Case: Điểm danh, Hộp quà bí mật, Đổi điểm và Giới thiệu
    - 3.3.15. Đặc tả Use Case: Gửi đánh giá trải nghiệm 1 lần và Nhận thưởng
    - 3.3.16. Đặc tả Use Case: Thu nhận Telemetry định kỳ và Chống cháy nổ 2 lớp
    - 3.3.17. Đặc tả Use Case: Điều khiển ngăn tủ, Sạc, Quạt, Còi từ xa và Khóa liên động
    - 3.3.18. Đặc tả Use Case: Điều chỉnh dòng sạc 2–25A và Cách ly/Sửa chữa ngăn
    - 3.3.19. Đặc tả Use Case: Chế độ Bảo trì, Dập cháy và Đặt lại báo động
    - 3.3.20. Đặc tả Use Case: Quản lý vòng đời Cảnh báo an toàn
    - 3.3.21. Đặc tả Use Case: Theo dõi tiến trình xử lý sự cố và Kiểm tra khôi phục
    - 3.3.22. Đặc tả Use Case: Cấu hình Ngưỡng an toàn và Đơn giá cước trạm
    - 3.3.23. Đặc tả Use Case: Phát và Kết thúc Thông báo toàn trạm
    - 3.3.24. Đặc tả Use Case: Quản lý Mã ưu đãi khuyến mãi
    - 3.3.25. Đặc tả Use Case: Thống kê Doanh thu NOC và Cộng/Hoàn tiền ví
    - 3.3.26. Đặc tả Use Case: Tra cứu Nhật ký hoạt động (Audit Log) và Xuất dữ liệu CSV
  - 3.4. Biểu đồ Activity
    - 3.4.1. Quy trình Xác thực đa kênh (Mật khẩu, OTP SMS, Sinh trắc học, Guest)
    - 3.4.2. Quy trình Đổi pin tự động QR / RFID và Kiểm định BMS pin trả lại
    - 3.4.3. Quy trình Nạp ví, Áp mã ưu đãi và Thanh toán tự động theo kWh
    - 3.4.4. Quy trình Thu nhận Telemetry và Chống cháy nổ 2 lớp (Edge Fail-Safe + Cloud BMS)
    - 3.4.5. Quy trình Xử lý Cảnh báo và Bảo trì Trạm
    - 3.4.6. Quy trình Điều khiển từ xa, Khóa liên động an toàn và Đặt lại báo động
  - 3.5. Biểu đồ Sequence
    - 3.5.1. Biểu đồ Sequence: Chức năng Đăng nhập, OTP SMS và Xác thực sinh trắc học
    - 3.5.2. Biểu đồ Sequence: Chức năng Đổi pin tự động QR / RFID và Thanh toán theo kWh
    - 3.5.3. Biểu đồ Sequence: Thu nhận Telemetry và Kích hoạt chống cháy nổ 2 lớp
    - 3.5.4. Biểu đồ Sequence: Điều khiển phần cứng từ xa và Khóa liên động an toàn
    - 3.5.5. Biểu đồ Sequence: Quản lý Cảnh báo, Bảo trì và Tự động kiểm tra khôi phục
    - 3.5.6. Biểu đồ Sequence: Nạp ví, Quản lý Ưu đãi và Thống kê Doanh thu NOC
  - 3.6. Biểu đồ Class
    - 3.6.1. Biểu đồ lớp các Thực thể dữ liệu và Miền nghiệp vụ
    - 3.6.2. Biểu đồ lớp Kiến trúc phân lớp 3 tầng (.NET 10)
    - 3.6.3. Biểu đồ quan hệ kiến trúc các lớp chức năng chi tiết
- CHƯƠNG 4. THIẾT KẾ CƠ SỞ DỮ LIỆU
  - 4.1. Mô hình dữ liệu (ERD - Entity Relationship Diagram)
    - 4.1.1. Các thực thể chính
    - 4.1.2. Sơ đồ thực thể liên kết
    - 4.1.3. Mô tả các mối quan hệ quan trọng
  - 4.2. Thiết kế các bảng dữ liệu
    - 4.2.1. Chuyển mô hình thực thể liên kết sang mô hình quan hệ
    - 4.2.2. Chuẩn hóa dữ liệu về dạng chuẩn 3NF
  - 4.3. Từ điển dữ liệu
    - 1. Bảng users (Người dùng)
    - 2. Bảng stations (Trạm đổi pin)
    - 3. Bảng batteries (Đội pin LFP)
    - 4. Bảng slots (Ngăn tủ đổi pin)
    - 5. Bảng bms_telemetry (Lịch sử Telemetry)
    - 6. Bảng swap_sessions (Phiên đổi pin)
    - 7. Bảng transactions (Giao dịch ví điện tử)
    - 8. Bảng safety_rules (Quy tắc an toàn & Đơn giá)
    - 9. Bảng alerts (Cảnh báo an toàn)
    - 10. Bảng commands (Hàng đợi lệnh phần cứng)
    - 11. Bảng incidents (Hồ sơ xử lý sự cố)
    - 12. Bảng feedback (Đánh giá người dùng)
    - 13. Bảng notices (Thông báo toàn trạm)
    - 14. Bảng app_settings (Cấu hình hệ thống)
    - 15. Bảng biometric_credentials (Thiết bị sinh trắc học)
    - 16. Bảng audit_logs (Nhật ký kiểm vết)
    - 17. Bảng promos (Mã ưu đãi khuyến mãi)
    - 18. Bảng user_loyalty (Điểm thưởng & Tri ân)
- CHƯƠNG 5. THIẾT KẾ VÀ TRIỂN KHAI HỆ THỐNG
  - 5.1. Kiến trúc hệ thống (Mô hình IoT 3 tầng)
  - 5.2. Thiết kế giao diện
  - 5.3. Công nghệ sử dụng
  - 5.4. Kết quả chạy thử và Kiểm thử
- CHƯƠNG 6. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN
  - 6.1. Kết quả đạt được
  - 6.2. Hạn chế của đề tài
  - 6.3. Hướng phát triển
- KẾT LUẬN

## DANH MỤC HÌNH VẼ

- Hình 1. Biểu đồ Use Case phân hệ Xác thực, Tài khoản và Bảo mật đa kênh
- Hình 2. Biểu đồ Use Case phân hệ Tìm trạm và Đổi pin tự động (QR/RFID)
- Hình 3. Biểu đồ Use Case phân hệ Ví điện tử, Thanh toán, Ưu đãi và Đánh giá
- Hình 4. Biểu đồ Use Case phân hệ Quản lý Trạm, Ngăn tủ, Đội pin và BMS
- Hình 5. Biểu đồ Use Case phân hệ Giám sát An toàn, Xử lý Sự cố và Báo cáo NOC
- Hình 6. Biểu đồ Activity quy trình Xác thực đa kênh (Mật khẩu, OTP SMS, Sinh trắc học, Dùng thử)
- Hình 7. Biểu đồ Activity quy trình Đổi pin tự động QR/RFID và Kiểm định BMS pin trả lại
- Hình 8. Biểu đồ Activity quy trình Nạp ví, Áp mã ưu đãi và Thanh toán tự động theo kWh
- Hình 9. Biểu đồ Activity quy trình Thu nhận Telemetry và Chống cháy nổ 2 lớp (Edge Fail-Safe + Cloud BMS)
- Hình 10. Biểu đồ Activity quy trình Xử lý Cảnh báo và Bảo trì Trạm
- Hình 11. Biểu đồ Activity quy trình Điều khiển từ xa, Khóa liên động an toàn và Đặt lại báo động
- Hình 12. Biểu đồ Sequence chức năng Đăng nhập, OTP SMS và Xác thực sinh trắc học
- Hình 13. Biểu đồ Sequence chức năng Đổi pin tự động QR/RFID và Thanh toán theo kWh
- Hình 14. Biểu đồ Sequence chức năng Thu nhận Telemetry và Kích hoạt chống cháy nổ 2 lớp
- Hình 15. Biểu đồ Sequence chức năng Điều khiển phần cứng từ xa và Khóa liên động an toàn
- Hình 16. Biểu đồ Sequence chức năng Quản lý Cảnh báo, Bảo trì và Tự động kiểm tra khôi phục
- Hình 17. Biểu đồ Sequence chức năng Nạp ví, Quản lý Ưu đãi và Thống kê Doanh thu NOC
- Hình 18. Biểu đồ lớp các Thực thể dữ liệu và Miền nghiệp vụ SmartSwapEV
- Hình 19. Biểu đồ lớp Kiến trúc phân lớp 3 tầng và Clean Layering (.NET 10)
- Hình 20. Biểu đồ quan hệ kiến trúc các lớp Endpoint – Service – Repository – HostedService
- Hình 21. Sơ đồ thực thể liên kết (ERD) đầy đủ 18 bảng của hệ thống SmartSwapEV
- Hình 22. Kiến trúc tổng thể hệ thống IoT 3 tầng SmartSwapEV (C# .NET 10 + ESP32 Wokwi)
- Hình 23. Giao diện Đăng nhập hệ thống (Mật khẩu, OTP SMS, Đăng ký)
- Hình 24. Giao diện Đăng ký tài khoản khách hàng mới
- Hình 25. Giao diện Trang chủ của khách hàng (Pin trên xe, Ví điện tử, Tác động xanh)
- Hình 26. Giao diện Bản đồ trạm đổi pin và lưới 6 ngăn tủ
- Hình 27. Giao diện Đổi pin với mã QR động và các bước đổi pin
- Hình 28. Giao diện Phiên đổi pin đang thực hiện và lịch sử đổi pin
- Hình 29. Giao diện Ví điện tử, nạp tiền và biểu đồ chi tiêu 7 ngày
- Hình 30. Giao diện Theo dõi thông số pin đang sử dụng (SoC, SoH, điện áp, nhiệt độ)
- Hình 31. Giao diện Ưu đãi, điểm danh 7 ngày và tính tiết kiệm xe điện
- Hình 32. Giao diện Gửi đánh giá trải nghiệm dịch vụ
- Hình 33. Giao diện Hồ sơ cá nhân và cài đặt bảo mật tài khoản
- Hình 34. Giao diện Ứng dụng khách hàng trên màn hình điện thoại (Responsive)
- Hình 35. Giao diện Trang tổng quan quản trị (Doanh thu 7 ngày và tình trạng 12 ngăn pin)
- Hình 36. Giao diện Quản lý mạng lưới trạm và thông số kỹ thuật tủ pin
- Hình 37. Giao diện Quản lý đội pin và thông số BMS toàn mạng lưới
- Hình 38. Giao diện Giám sát chỉ số an toàn tủ pin ở trạng thái hoạt động bình thường
- Hình 39. Giao diện Điều khiển ngăn tủ, cấu hình ngưỡng an toàn và nhật ký hoạt động
- Hình 40. Giao diện Quản lý khách hàng, doanh thu, hỗ trợ ví và danh sách đánh giá
- Hình 41. Giao diện Quản lý chương trình ưu đãi và hạng thành viên (Quản trị viên)

## DANH MỤC BẢNG BIỂU

- Bảng 1. Yêu cầu phi chức năng của hệ thống SmartSwapEV-CSharp
- Bảng 2. Bảng phân rã chức năng Xác thực, Tài khoản và Bảo mật đa kênh
- Bảng 3. Bảng phân rã chức năng Tìm trạm và Đổi pin tự động
- Bảng 4. Bảng phân rã chức năng Ví điện tử, Thanh toán, Ưu đãi và Đánh giá
- Bảng 5. Bảng phân rã chức năng Quản lý Trạm, Ngăn tủ, Đội pin và BMS
- Bảng 6. Bảng phân rã chức năng Giám sát An toàn, Xử lý Sự cố và Báo cáo NOC
- Bảng 7. Chuyển mô hình thực thể liên kết sang mô hình quan hệ (18 bảng)
- Bảng 8. Chuẩn hóa quan hệ users (Người dùng)
- Bảng 9. Chuẩn hóa quan hệ stations (Trạm đổi pin)
- Bảng 10. Chuẩn hóa quan hệ batteries (Đội pin LFP)
- Bảng 11. Chuẩn hóa quan hệ slots (Ngăn tủ đổi pin)
- Bảng 12. Chuẩn hóa quan hệ bms_telemetry (Chuỗi thời gian Telemetry)
- Bảng 13. Chuẩn hóa quan hệ swap_sessions (Phiên đổi pin)
- Bảng 14. Chuẩn hóa quan hệ transactions (Giao dịch ví điện tử)
- Bảng 15. Chuẩn hóa quan hệ safety_rules (Ngưỡng an toàn & Giá cước)
- Bảng 16. Chuẩn hóa quan hệ alerts (Cảnh báo an toàn)
- Bảng 17. Chuẩn hóa quan hệ commands (Hàng đợi lệnh điều khiển)
- Bảng 18. Chuẩn hóa quan hệ incidents (Hồ sơ xử lý sự cố)
- Bảng 19. Chuẩn hóa quan hệ feedback (Đánh giá người dùng)
- Bảng 20. Chuẩn hóa quan hệ notices (Thông báo toàn trạm)
- Bảng 21. Chuẩn hóa quan hệ app_settings (Cấu hình hệ thống)
- Bảng 22. Chuẩn hóa quan hệ biometric_credentials (Thiết bị sinh trắc học)
- Bảng 23. Chuẩn hóa quan hệ audit_logs (Nhật ký kiểm vết)
- Bảng 24. Chuẩn hóa quan hệ promos (Mã ưu đãi khuyến mãi)
- Bảng 25. Chuẩn hóa quan hệ user_loyalty (Điểm thưởng & Tri ân)
- Bảng 26. Sơ đồ kết nối GPIO phần cứng ESP32 DevKitC V4 (Tủ đổi pin 6 ngăn)
- Bảng 27. Kết quả thực thi bộ kiểm thử tự động xUnit trên SmartSwapEV-CSharp (10/10 Passed)

---


# CHƯƠNG 1. TỔNG QUAN VỀ ĐỀ TÀI


## 1.1. Đặt vấn đề

Hiện nay, số lượng người dân và sinh viên sử dụng xe máy điện tại các thành phố lớn như Hà Nội ngày càng tăng nhanh. Tuy nhiên, việc sạc pin tại nhà hoặc tại các khu nhà trọ, chung cư mini thường mất nhiều thời gian (từ 4 đến 8 giờ) và tiềm ẩn nguy cơ mất an toàn về điện nếu sạc qua đêm. Mô hình trạm đổi pin tự động ra đời giúp người dùng đổi nhanh viên pin đã cạn lấy viên pin đầy chỉ trong khoảng một phút.

Mặc dù vậy, nếu một hệ thống trạm đổi pin chỉ hoạt động rời rạc hoặc thiếu phần mềm quản lý tập trung thì quá trình vận hành vẫn gặp nhiều bất cập trong thực tế như sau:

- Thông tin về số lượng pin sẵn sàng, mức dung lượng pin (SoC), độ chai pin (SoH) và nhiệt độ trong từng ngăn tủ không được cập nhật liên tục, khiến việc kiểm soát chất lượng pin gặp khó khăn.
- Việc theo dõi an toàn nhiệt độ, khói và độ lệch điện áp giữa các cell pin chưa được tự động hóa, dễ dẫn đến chậm trễ khi xử lý các ngăn tủ có dấu hiệu quá nhiệt hoặc suy giảm chất lượng pin.
- Quy trình xác thực người dùng, tính tiền điện năng chênh lệch và đối soát lịch sử giao dịch nếu thực hiện thủ công sẽ tốn nhân lực trực trạm, dễ sai sót số liệu và không phục vụ được liên tục 24/7.


## 1.2. Lý do chọn đề tài

- Tính thực tế: Đề tài giải quyết bài toán quản lý trạm đổi pin xe máy điện đang được quan tâm tại các khu vực đông sinh viên và người đi làm như quanh Đại học Bách khoa Hà Nội và khu vực Cầu Giấy.
- Nâng cao hiệu quả quản lý: Phần mềm giúp tự động hóa quy trình đổi pin bằng mã QR và thẻ RFID, tính phí minh bạch theo điện năng tiêu thụ thực tế và hỗ trợ người quản trị theo dõi nhiều trạm trên cùng một màn hình.
- Ứng dụng kiến thức môn học: Thông qua đề tài, nhóm được thực hành đầy đủ các bước trong quy trình kỹ thuật phần mềm từ khảo sát, đặc tả yêu cầu, vẽ biểu đồ UML, thiết kế cơ sở dữ liệu chuẩn 3NF đến lập trình bằng C# (.NET 10) và kiểm thử hệ thống.


## 1.3. Mục tiêu của đề tài

- Xây dựng phần mềm quản lý trạm đổi pin SmartSwapEV hoạt động theo mô hình ứng dụng web kết hợp máy chủ xử lý nghiệp vụ trên nền tảng C# / ASP.NET Core (.NET 10) và cơ sở dữ liệu SQLite.
- Số hóa quy trình đổi pin cho khách hàng từ bước đăng nhập, tìm trạm gần nhất, tạo mã QR hoặc quẹt thẻ RFID, kiểm tra tình trạng pin trả lại cho đến thanh toán tự động qua ví điện tử.
- Cung cấp trang quản trị giúp theo dõi doanh thu, tình trạng từng ngăn tủ, điều khiển đóng mở khóa ngăn, điều chỉnh dòng sạc và quản lý cảnh báo an toàn.
- Tổ chức mã nguồn theo kiến trúc phân lớp rõ ràng và xây dựng bộ kiểm thử tự động xUnit để đảm bảo các chức năng cốt lõi hoạt động ổn định.


## 1.4. Đối tượng và phạm vi nghiên cứu

Đối tượng nghiên cứu tập trung vào 5 nhóm nghiệp vụ chính tại một mạng lưới trạm đổi pin xe máy điện:

- Nghiệp vụ quản lý tài khoản và xác thực người dùng (đăng nhập mật khẩu, mã OTP, sinh trắc học, phân quyền khách hàng và quản trị viên).
- Nghiệp vụ quản lý mạng lưới trạm đổi pin, trạng thái 6 ngăn tủ mỗi trạm và thông số kỹ thuật của các viên pin LFP.
- Nghiệp vụ đổi pin tự động và tính phí theo lượng điện năng chênh lệch thông qua ví điện tử.
- Nghiệp vụ giám sát an toàn nhiệt độ, khói, thông số BMS, điều khiển thiết bị từ xa và lưu vết thao tác hệ thống.
- Nghiệp vụ chăm sóc khách hàng gồm quản lý mã ưu đãi, tích điểm thành viên, gửi thông báo và thu nhận đánh giá.

Phạm vi nghiên cứu của đề tài được xác định theo 4 khía cạnh sau:

- Phạm vi không gian: Xây dựng mô hình thử nghiệm cho 2 trạm đổi pin đặt tại Hà Nội là Trạm Bách Khoa - Cổng Parabol (STN-HUST-01) và Trạm Cầu Giấy - Xuân Thủy (STN-CG-02), mỗi trạm có 6 ngăn chứa pin cùng 12 viên pin LFP tiêu chuẩn.
- Phạm vi chức năng: Hệ thống gồm 8 nhóm chức năng chính: xác thực và quản lý tài khoản; tìm trạm và xem lưới ngăn tủ; đổi pin qua QR hoặc RFID; ví điện tử và thanh toán; theo dõi đội pin BMS; giám sát an toàn và cảnh báo; điều khiển thiết bị và cấu hình ngưỡng; quản lý ưu đãi, thông báo và đánh giá.
- Phạm vi công nghệ: Backend và lớp mô phỏng phần cứng viết bằng C# trên .NET 10, lưu trữ dữ liệu bằng SQLite chế độ WAL, giao diện người dùng dùng HTML, CSS, JavaScript thuần và phần cứng biên kết nối tương thích với mạch ESP32 trên Wokwi.
- Phạm vi dữ liệu: Quản lý tập trung toàn bộ dữ liệu tài khoản, trạm, ngăn tủ, chuỗi dữ liệu cảm biến, phiên đổi pin, lịch sử giao dịch và nhật ký hoạt động.


## 1.5. Đặc tả yêu cầu phần mềm


### 1.5.1. Yêu cầu chức năng

- Quản lý xác thực và hồ sơ: Cho phép đăng nhập bằng số điện thoại, Gmail hoặc tên đăng nhập; hỗ trợ mã OTP SMS 6 số, đăng nhập sinh trắc học, đăng ký tài khoản mới, dùng thử nhanh và cấp mã QR đổi pin có thời hạn 5 phút.
- Quản lý trạm và ngăn tủ: Hiển thị danh sách trạm theo khoảng cách từ gần đến xa, bản đồ vị trí trạm và trạng thái chi tiết của từng ngăn tủ (trống, đang sạc, sẵn sàng, đang giữ chỗ, lỗi BMS hoặc cách ly).
- Quản lý đổi pin QR và RFID: Hỗ trợ khởi tạo phiên đổi pin bằng quét mã QR trên ứng dụng hoặc quẹt thẻ RFID tại tủ, tự động chọn ngăn trống để nhận pin cũ, kiểm tra điều kiện an toàn của pin trả về, mở khóa ngăn cấp pin đầy và hỗ trợ hủy phiên khi chưa đưa pin vào.
- Quản lý ví điện tử và thanh toán: Hỗ trợ nạp tiền vào ví qua các phương thức phổ biến, tính phí đổi pin theo công thức phí mở tủ cộng đơn giá điện năng tiêu thụ, áp dụng mã giảm giá và chiết khấu theo hạng thành viên, đồng thời thống kê chi tiêu 7 ngày gần nhất.
- Quản lý đội pin và thông số BMS: Theo dõi dung lượng (1800 Wh), mức sạc (SoC), độ khỏe pin (SoH), điện áp, dòng sạc, nhiệt độ và độ lệch điện áp giữa các cell của từng viên pin.
- Giám sát an toàn và cảnh báo: Tiếp nhận dữ liệu cảm biến nhiệt độ, khói và BMS theo chu kỳ; phát hiện vượt ngưỡng cảnh báo hoặc khẩn cấp; chống tạo trùng lặp cảnh báo đang mở; hỗ trợ cơ chế tự bảo vệ tại tủ khi quá nhiệt hoặc mất mạng.
- Điều khiển thiết bị và cấu hình: Cho phép quản trị viên mở/khóa ngăn, bật/tắt sạc từng ngăn kèm khóa liên động an toàn, chỉnh dòng sạc từ 2,0 A đến 25,0 A, bật/tắt quạt, còi, chuyển chế độ bảo trì và chỉnh sửa bảng ngưỡng an toàn cũng như đơn giá.
- Ưu đãi, thông báo và đánh giá: Quản lý các chương trình khuyến mãi, điểm danh nhận điểm thưởng, tính toán quãng đường xanh, gửi thông báo tới khách hàng, lưu nhận xét đánh giá (mỗi tài khoản một lần) và ghi nhật ký kiểm vết.


### 1.5.2. Yêu cầu phi chức năng

- Giao diện dễ sử dụng: Thiết kế bằng tiếng Việt rõ ràng, có chế độ giao diện sáng/tối và tự động co giãn phù hợp cả trên máy tính lẫn điện thoại.
- Toàn vẹn dữ liệu: Các thao tác đổi pin và trừ tiền ví được xử lý trong giao dịch cơ sở dữ liệu chặt chẽ, tránh tình trạng trừ nhầm tiền hoặc cấp trùng ngăn tủ.
- Bảo mật thông tin: Mật khẩu người dùng được băm bằng PBKDF2-SHA256 kèm salt ngẫu nhiên; token xác thực và mã QR được ký bằng HMAC-SHA256; phân tách rõ quyền hạn giữa khách hàng và quản trị viên.
- Hoạt động ổn định: Cơ sở dữ liệu SQLite bật chế độ WAL cho phép đọc và ghi đồng thời mượt mà; có tiến trình kiểm tra mất kết nối trạm định kỳ mỗi 4 giây và tự động hủy phiên đổi pin bỏ dở quá 10 phút.
- Dễ bảo trì và mở rộng: Mã nguồn chia tách theo mô hình phân lớp, giúp dễ dàng bổ sung thêm trạm mới hoặc nâng cấp hệ quản trị cơ sở dữ liệu về sau.


## 1.6. Phương pháp nghiên cứu và công cụ sử dụng


### 1.6.1. Phương pháp nghiên cứu

- Phương pháp tìm hiểu và phân tích nghiệp vụ: Nhóm tham khảo quy trình hoạt động thực tế của các mô hình trạm đổi pin xe máy điện để xác định các bước giao dịch, thông số cần giám sát của pin LFP và các yêu cầu đảm bảo an toàn khi sạc.
- Phương pháp phân tích thiết kế hướng đối tượng (UML): Sử dụng ngôn ngữ mô hình hóa UML để xây dựng biểu đồ Use Case, đặc tả chi tiết kèm bảng quyết định, biểu đồ Activity, biểu đồ Sequence và biểu đồ Class.
- Phương pháp thiết kế cơ sở dữ liệu: Xây dựng sơ đồ thực thể liên kết (ERD), chuyển đổi sang các bảng quan hệ và chuẩn hóa dữ liệu đạt chuẩn 3NF trước khi viết mã tạo bảng trên SQLite.
- Phương pháp lập trình và kiểm thử: Cài đặt mã nguồn theo kiến trúc 3 tầng bằng C#, kết hợp viết các bài kiểm thử đơn vị và kiểm thử tích hợp API bằng xUnit để kiểm tra lại toàn bộ chức năng.


### 1.6.2. Công cụ sử dụng

- Ngôn ngữ và nền tảng phát triển: Ngôn ngữ C# trên .NET 10.0 với ASP.NET Core Minimal API cho máy chủ backend và dịch vụ chạy nền.
- Hệ quản trị cơ sở dữ liệu: SQLite 3 (thư viện Microsoft.Data.Sqlite 10.0.0) cấu hình chế độ WAL.
- Giao diện phía người dùng: HTML5, CSS3 và JavaScript thuần, sử dụng Canvas 2D và SVG để vẽ bản đồ trạm, biểu đồ doanh thu, biểu đồ cảm biến và mã QR.
- Mô phỏng phần cứng và mạch nhúng: Lớp mô phỏng tủ đổi pin viết bằng C# kết hợp chương trình mẫu cho vi điều khiển ESP32 DevKitC V4 mô phỏng trên Wokwi.
- Công cụ hỗ trợ: Visual Studio Code, .NET SDK, xUnit 2.9.3 và Git để quản lý phiên bản mã nguồn.


# CHƯƠNG 2. KHẢO SÁT VÀ PHÂN TÍCH HỆ THỐNG


## 2.1. Khảo sát nghiệp vụ quản lý và đổi pin hiện tại

- Quy trình nhận và trả pin truyền thống: Nếu chưa có phần mềm tự động, việc kiểm tra thẻ thành viên hoặc xác nhận lượt đổi pin phải thực hiện thủ công qua nhân viên trực trạm, hạn chế thời gian phục vụ và khó mở rộng nhiều điểm đổi pin.
- Quy trình kiểm tra tình trạng pin: Các thông số như phần trăm dung lượng còn lại, độ chai pin, nhiệt độ cell hay độ lệch điện áp giữa các cell thường không được ghi nhận tự động mỗi lần khách trả pin vào tủ, dẫn đến nguy cơ cấp nhầm viên pin yếu cho khách kế tiếp.
- Quy trình giám sát an toàn tủ sạc: Tủ sạc thông thường thiếu cảm biến nhiệt độ từng ngăn và cảm biến khói kết nối về trung tâm điều hành, nên khi có dấu hiệu tăng nhiệt bất thường khó kịp thời hạ dòng sạc hoặc ngắt nguồn riêng từng ngăn.
- Quy trình thanh toán và thống kê doanh thu: Việc thu tiền mặt hoặc tính đồng giá theo lượt không phản ánh đúng lượng điện năng khách hàng đã sử dụng, đồng thời gây khó khăn khi tổng hợp doanh thu và đối soát giao dịch cuối ngày.


## 2.2. Các vấn đề của hệ thống hiện tại

- Thao tác thủ công, chưa tự phục vụ 24/7: Người dùng chưa thể tự quét mã QR hoặc quẹt thẻ RFID để đổi pin nhanh vào ban đêm hoặc tại các trạm không có nhân viên trực.
- Khó phát hiện sớm rủi ro mất an toàn pin: Thiếu cơ chế đối chiếu thông số BMS tự động khi nhận pin trả về và thiếu cơ chế khóa liên động ngăn không cho bật sạc ở những ngăn đang có lỗi.
- Thiếu công cụ quản lý tập trung nhiều trạm: Người quản trị chưa theo dõi được trạng thái tất cả các ngăn tủ, lịch sử dòng sạc và doanh thu theo thời gian thực trên cùng một hệ thống.


## 2.3. Xác định yêu cầu hệ thống


### 2.3.1. Yêu cầu chức năng

- Yêu cầu chức năng phía Khách hàng: Đăng nhập đa dạng phương thức, tìm kiếm trạm đổi pin và xem trạng thái 6 ngăn, thực hiện đổi pin bằng QR/RFID, nạp tiền và thanh toán tự động qua ví, theo dõi thông số pin đang gắn trên xe, xem điểm thưởng ưu đãi và gửi đánh giá dịch vụ.
- Yêu cầu chức năng phía Tủ phần cứng: Gửi dữ liệu nhiệt độ, khói và thông số BMS 6 ngăn định kỳ về máy chủ; tiếp nhận và xác nhận các lệnh mở/khóa ngăn, bật/tắt sạc, chỉnh dòng sạc; tự động ngắt sạc bảo vệ tại chỗ khi vượt ngưỡng nguy hiểm.
- Yêu cầu chức năng phía Quản trị viên: Xem báo cáo doanh thu và tình trạng 12 ngăn toàn mạng lưới, giám sát bảng chỉ số an toàn và cảnh báo, điều khiển từ xa thiết bị từng ngăn, cấu hình ngưỡng an toàn và đơn giá cước, quản lý khách hàng, mã ưu đãi, thông báo và nhật ký kiểm vết.


### 2.3.2. Yêu cầu phi chức năng

| Tiêu chí | Mô tả yêu cầu phi chức năng |
| --- | --- |
| Hoạt động | Hệ thống kết nối tập trung qua mạng HTTP, phục vụ người dùng 24/7; tủ phần cứng vẫn duy trì tự bảo vệ tại chỗ nếu tạm mất kết nối mạng. |
| Hiệu suất | Đồng bộ dữ liệu phần cứng mỗi 1,5 giây; cập nhật trạng thái lên giao diện quản trị và khách hàng qua kết nối SSE gần như tức thì. |
| Ngôn ngữ và đơn vị | Giao diện hiển thị hoàn toàn bằng tiếng Việt; sử dụng đơn vị tiền tệ VNĐ (làm tròn bậc 100 đồng), kWh, °C, ppm, mV và km. |
| Bảo mật | Mật khẩu băm PBKDF2-SHA256; token phiên và mã QR ký HMAC-SHA256; phân quyền chặt chẽ giữa khách hàng và quản trị viên; trạm IoT xác thực bằng X-Station-Key. |
| Độ tin cậy | CSDL SQLite WAL bật kiểm tra khóa ngoại và khóa đồng bộ luồng; có tiến trình kiểm tra mất kết nối trạm (quá 18 giây) và tự hủy phiên đổi pin treo quá 10 phút. |
| Khả năng sử dụng | Giao diện đơn giản, trực quan cho cả người không chuyên về kỹ thuật, hỗ trợ chế độ Sáng/Tối và hiển thị tốt trên màn hình điện thoại. |

*Bảng 1. Yêu cầu phi chức năng của hệ thống SmartSwapEV-CSharp*


# CHƯƠNG 3. PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG


## 3.1. Tổng quan hệ thống đề xuất

Để giải quyết các vấn đề đã phân tích ở Chương 2, hệ thống SmartSwapEV được thiết kế dựa trên các định hướng chính sau:

- Số hóa toàn bộ quy trình nghiệp vụ từ khâu xác thực khách hàng, kiểm tra pin BMS, đóng mở ngăn tủ, tính tiền theo điện năng tiêu thụ cho đến thống kê doanh thu và chăm sóc khách hàng.
- Xây dựng phần mềm theo kiến trúc phân lớp rõ ràng gồm tầng trình diễn (API Endpoints và giao diện web), tầng xử lý nghiệp vụ (Services), tầng truy cập dữ liệu (Repositories) và tầng thiết bị biên (HardwareSim / ESP32).
- Quản lý dữ liệu tập trung trên SQLite chế độ WAL nhằm đảm bảo tính nhất quán khi nhiều người dùng và nhiều tủ đổi pin truy cập cùng lúc.
- Tích hợp cơ chế giám sát an toàn nhiều lớp kết hợp khóa liên động để chặn bật sạc trên các ngăn có lỗi BMS hoặc khi trạm đang cảnh báo khẩn cấp.
- Thiết kế giao diện thân thiện bằng HTML/CSS/JavaScript thuần, tự động cập nhật trạng thái qua Server-Sent Events mà không cần tải lại trang.


## 3.2. Biểu đồ Use Case


### 3.2.1. Phân rã chức năng: Xác thực, Tài khoản và Bảo mật đa kênh

![Hình 1. Biểu đồ Use Case phân hệ Xác thực, Tài khoản và Bảo mật đa kênh](report_assets/diagrams/fig01_uc_auth.png)

*Hình 1. Biểu đồ Use Case phân hệ Xác thực, Tài khoản và Bảo mật đa kênh*

```mermaid
flowchart LR
  R((Khách hàng RIDER))
  A((Quản trị viên ADMIN))
  subgraph Auth["Hệ thống SmartSwapEV - Xác thực & Hồ sơ"]
    UC1([Đăng nhập mật khẩu SĐT/Gmail])
    UC2([Đăng nhập OTP SMS])
    UC3([Đăng nhập Sinh trắc học])
    UC4([Dùng thử nhanh Guest])
    UC5([Đăng ký +50.000đ & Pin])
    UC6([Cập nhật hồ sơ & Đổi MK])
    UC7([Quản lý vân tay & Cấp QR])
  end
  R --- UC1 & UC2 & UC3 & UC4 & UC5 & UC6 & UC7
  A --- UC1 & UC6
```

| Tên chức năng (Use Case) | Tác nhân (Actor) |
| --- | --- |
| Đăng nhập mật khẩu (SĐT/Gmail/Username) | Khách hàng, Quản trị viên |
| Đăng nhập bằng mã OTP SMS (6 số) | Khách hàng, Quản trị viên |
| Đăng nhập và Quản lý thiết bị Sinh trắc học | Khách hàng, Quản trị viên |
| Dùng thử nhanh (Guest) và Đăng ký tài khoản mới | Khách hàng |
| Cập nhật hồ sơ cá nhân và Đổi mật khẩu | Khách hàng, Quản trị viên |
| Cấp mã QR đổi pin động | Khách hàng |

*Bảng 2. Bảng phân rã chức năng Xác thực, Tài khoản và Bảo mật đa kênh*


### 3.2.2. Phân rã chức năng: Tìm trạm và Đổi pin tự động (QR/RFID)

![Hình 2. Biểu đồ Use Case phân hệ Tìm trạm và Đổi pin tự động (QR/RFID)](report_assets/diagrams/fig02_uc_swap.png)

*Hình 2. Biểu đồ Use Case phân hệ Tìm trạm và Đổi pin tự động (QR/RFID)*

```mermaid
flowchart LR
  R((Khách hàng RIDER))
  HW((Tủ đổi pin ESP32))
  subgraph Swap["Hệ thống SmartSwapEV - Đổi pin tự động"]
    UC1([Tìm trạm & Lưới 6 ngăn])
    UC2([Khởi tạo đổi pin qua QR])
    UC3([Quẹt thẻ RFID MFRC522])
    UC4([Đặt pin cũ & Kiểm định BMS])
    UC5([Nhận pin đầy & Khóa ngăn])
    UC6([Hủy phiên đổi pin])
    UC7([Theo dõi Pin & Lịch sử])
  end
  R --- UC1 & UC2 & UC4 & UC5 & UC6 & UC7
  HW --- UC3 & UC4 & UC5
```

| Tên chức năng (Use Case) | Tác nhân (Actor) |
| --- | --- |
| Tìm trạm đổi pin và xem chi tiết lưới 6 ngăn | Khách hàng |
| Khởi tạo phiên đổi pin qua mã QR động | Khách hàng |
| Quẹt thẻ RFID mở phiên đổi pin | Khách hàng, Tủ đổi pin ESP32 |
| Đặt pin cũ vào tủ và kiểm định thông số BMS | Khách hàng, Tủ đổi pin ESP32 |
| Nhận pin đầy, đóng cửa và khóa ngăn tự động | Khách hàng, Tủ đổi pin ESP32 |
| Hủy phiên đổi pin và theo dõi lịch sử / pin cá nhân | Khách hàng |

*Bảng 3. Bảng phân rã chức năng Tìm trạm và Đổi pin tự động*


### 3.2.3. Phân rã chức năng: Ví điện tử, Thanh toán, Ưu đãi và Đánh giá

![Hình 3. Biểu đồ Use Case phân hệ Ví điện tử, Thanh toán, Ưu đãi và Đánh giá](report_assets/diagrams/fig03_uc_wallet_rewards.png)

*Hình 3. Biểu đồ Use Case phân hệ Ví điện tử, Thanh toán, Ưu đãi và Đánh giá*

```mermaid
flowchart LR
  R((Khách hàng RIDER))
  A((Quản trị viên ADMIN))
  subgraph Wallet["Hệ thống SmartSwapEV - Ví, Ưu đãi & Đánh giá"]
    UC1([Nạp tiền ví điện tử])
    UC2([Thanh toán tự động ΔkWh])
    UC3([Thống kê 7 ngày & CO2])
    UC4([Điểm danh, Hộp quà, Đổi điểm])
    UC5([Gửi đánh giá 1 lần])
    UC6([Quản lý mã ưu đãi])
    UC7([Cộng/Hoàn tiền ví khách])
    UC8([Xem phản hồi & Xuất CSV])
  end
  R --- UC1 & UC2 & UC3 & UC4 & UC5
  A --- UC6 & UC7 & UC8
```

| Tên chức năng (Use Case) | Tác nhân (Actor) |
| --- | --- |
| Nạp tiền vào ví điện tử | Khách hàng |
| Thanh toán tự động theo kWh, mã ưu đãi và hạng thành viên | Khách hàng |
| Xem thống kê chi tiêu 7 ngày, tác động xanh và xuất CSV | Khách hàng |
| Điểm danh 7 ngày, hộp quà bí mật, đổi điểm và giới thiệu | Khách hàng |
| Gửi đánh giá dịch vụ một lần | Khách hàng |
| Quản lý mã ưu đãi, hỗ trợ nạp/hoàn tiền ví và xem phản hồi | Quản trị viên |

*Bảng 4. Bảng phân rã chức năng Ví điện tử, Thanh toán, Ưu đãi và Đánh giá*


### 3.2.4. Phân rã chức năng: Quản lý Trạm, Ngăn tủ, Đội pin và BMS

![Hình 4. Biểu đồ Use Case phân hệ Quản lý Trạm, Ngăn tủ, Đội pin và BMS](report_assets/diagrams/fig04_uc_station_bms.png)

*Hình 4. Biểu đồ Use Case phân hệ Quản lý Trạm, Ngăn tủ, Đội pin và BMS*

```mermaid
flowchart LR
  A((Quản trị viên ADMIN))
  HW((Tủ đổi pin ESP32))
  WD((Watchdog 4s))
  subgraph Infra["Hệ thống SmartSwapEV - Hạ tầng & BMS"]
    UC1([Gửi Telemetry định kỳ])
    UC2([Giám sát Trạm & 12 Pin])
    UC3([Mở/Khóa ngăn & Dòng sạc 2-25A])
    UC4([Bật/Tắt Sạc, Quạt, Còi])
    UC5([Cách ly & Sửa ngăn lỗi])
    UC6([Chế độ Bảo trì trạm])
    UC7([Heartbeat OFFLINE & Hủy phiên 10p])
  end
  A --- UC2 & UC3 & UC4 & UC5 & UC6
  HW --- UC1 & UC3 & UC4
  WD --- UC7
```

| Tên chức năng (Use Case) | Tác nhân (Actor) |
| --- | --- |
| Gửi gói tin Telemetry cảm biến và BMS định kỳ | Tủ đổi pin ESP32 |
| Giám sát mạng lưới trạm và toàn bộ đội pin LFP | Quản trị viên |
| Mở/khóa ngăn tủ và điều chỉnh dòng sạc (2–25 A) | Quản trị viên, Tủ đổi pin ESP32 |
| Bật/tắt relay sạc, quạt thông gió và còi báo | Quản trị viên, Tủ đổi pin ESP32 |
| Cách ly, sửa chữa ngăn lỗi và chuyển chế độ bảo trì | Quản trị viên |
| Kiểm tra mất kết nối trạm và hủy phiên treo quá hạn | Watchdog nền (4s) |

*Bảng 5. Bảng phân rã chức năng Quản lý Trạm, Ngăn tủ, Đội pin và BMS*


### 3.2.5. Phân rã chức năng: Giám sát An toàn, Xử lý Sự cố và Báo cáo NOC

![Hình 5. Biểu đồ Use Case phân hệ Giám sát An toàn, Xử lý Sự cố và Báo cáo NOC](report_assets/diagrams/fig05_uc_safety_noc.png)

*Hình 5. Biểu đồ Use Case phân hệ Giám sát An toàn, Xử lý Sự cố và Báo cáo NOC*

```mermaid
flowchart LR
  A((Quản trị viên ADMIN))
  HW((Tủ đổi pin ESP32))
  BG((Tiến trình nền 3s))
  subgraph Safety["Hệ thống SmartSwapEV - An toàn & Điều hành"]
    UC1([Tự bảo vệ tại thiết bị biên])
    UC2([Đánh giá luật an toàn BMS])
    UC3([Xác nhận/Đóng cảnh báo & Đặt lại])
    UC4([Ghi nhận sự cố & Bảo trì trạm])
    UC5([Theo dõi bước xử lý sự cố])
    UC6([Cấu hình ngưỡng & Đơn giá])
    UC7([Phát thông báo & Nhật ký Audit])
    UC8([Thống kê doanh thu điều hành])
  end
  HW --- UC1 & UC2
  BG --- UC5
  A --- UC3 & UC4 & UC5 & UC6 & UC7 & UC8
```

| Tên chức năng (Use Case) | Tác nhân (Actor) |
| --- | --- |
| Tự bảo vệ Edge Fail-Safe tại biên khi vượt ngưỡng nguy hiểm | Tủ đổi pin ESP32 |
| Đánh giá luật an toàn BMS và chống trùng lặp cảnh báo | Tủ đổi pin ESP32 |
| Xác nhận/đóng cảnh báo và đặt lại báo động | Quản trị viên |
| Quản lý sự cố và theo dõi tiến trình khắc phục | Quản trị viên, Auto-Resolver (3s) |
| Cấu hình ngưỡng an toàn và đơn giá cước trạm | Quản trị viên |
| Phát thông báo toàn trạm, xem doanh thu và nhật ký kiểm vết | Quản trị viên |

*Bảng 6. Bảng phân rã chức năng Giám sát An toàn, Xử lý Sự cố và Báo cáo NOC*


## 3.3. Đặc tả Use Case


### 3.3.1. Đặc tả Use Case: Đăng nhập bằng Mật khẩu

**Phần đầu:**

- **Tên chức năng: **Đăng nhập hệ thống bằng mật khẩu (Số điện thoại, Gmail hoặc tên đăng nhập)
- **Tiền điều kiện: **Người dùng đã mở màn hình đăng nhập và chọn tab Mật khẩu.
- **Hậu điều kiện: **Hệ thống trả về Access Token ký bằng HMAC-SHA256 (có hiệu lực 24 giờ) cùng thông tin tài khoản và chuyển vào giao diện theo đúng vai trò.
- **Dữ liệu vào:**
  - identifier (chuỗi, bắt buộc): Số điện thoại, địa chỉ Gmail/email hoặc tên đăng nhập.
  - password (chuỗi, bắt buộc): Mật khẩu đăng nhập của người dùng.
- **Dữ liệu ra:**
  - **Thành công:** Mã HTTP 200; trả về token, thông tin người dùng (đã ẩn trường password_hash) và thiết lập kết nối cập nhật dữ liệu SSE.
  - **Lỗi:** Mã HTTP 401 (INVALID_CREDENTIALS): "Sai số điện thoại/Gmail hoặc mật khẩu".

**Phần thân - **Bảng quyết định:

| Điều kiện | Hành động |
| --- | --- |
| Không nhập thông tin hoặc tài khoản không tồn tại trong cơ sở dữ liệu | Hiển thị thông báo lỗi 401: "Sai số điện thoại/Gmail hoặc mật khẩu". |
| Tài khoản tồn tại nhưng kiểm tra mật khẩu băm PBKDF2-SHA256 không khớp | Hiển thị thông báo lỗi 401: "Sai số điện thoại/Gmail hoặc mật khẩu". |
| Nhập đúng SĐT (+84 hoặc 0...), Gmail hoặc username và đúng mật khẩu | Cấp token đăng nhập, lưu phiên làm việc và chuyển vào trang chủ tương ứng. |


### 3.3.2. Đặc tả Use Case: Đăng nhập bằng Mã OTP SMS

**Phần đầu:**

- **Tên chức năng: **Yêu cầu và xác thực mã OTP SMS gồm 6 chữ số
- **Tiền điều kiện: **Người dùng chọn tab Mã OTP trên màn hình đăng nhập; số điện thoại đã đăng ký tài khoản.
- **Hậu điều kiện: **Mã OTP được xác thực một lần duy nhất, hệ thống cấp token phiên và cho phép truy cập ứng dụng.
- **Dữ liệu vào:**
  - phone (chuỗi, bắt buộc): Số điện thoại 10 chữ số bắt đầu bằng số 0.
  - otp (chuỗi, bắt buộc ở bước xác thực): Mã xác nhận 6 chữ số.
- **Dữ liệu ra:**
  - **Thành công:** Bước gửi mã trả về 200 kèm số điện thoại đã che một phần; bước xác thực trả về 200 kèm token và hồ sơ người dùng.
  - **Lỗi:** 400 INVALID_PHONE, 404 PHONE_NOT_FOUND, 429 OTP_COOLDOWN, 400 OTP_EXPIRED, 429 OTP_LOCKED, 400 OTP_INVALID.

**Phần thân - **Bảng quyết định:

| Điều kiện | Hành động |
| --- | --- |
| Số điện thoại sai định dạng (không đủ 10 số hoặc không bắt đầu bằng 0) | Hiển thị lỗi 400: "Số điện thoại không hợp lệ". |
| Số điện thoại chưa đăng ký trong hệ thống | Hiển thị lỗi 404: "Số điện thoại chưa đăng ký tài khoản". |
| Yêu cầu gửi lại mã khi chưa hết thời gian chờ 30 giây | Hiển thị lỗi 429: "Vui lòng đợi {wait} giây để gửi lại mã". |
| Nhập mã OTP sau khi hết hạn 300 giây hoặc chưa gửi yêu cầu | Hiển thị lỗi 400: "Mã OTP đã hết hạn, vui lòng gửi lại". |
| Nhập sai mã OTP quá 5 lần liên tiếp | Hủy mã OTP hiện tại, báo lỗi 429: "Nhập sai quá nhiều lần, vui lòng gửi lại mã". |
| Nhập sai mã OTP khi số lần thử từ 5 trở xuống | Tăng bộ đếm nhập sai và báo lỗi 400: "Mã OTP không đúng". |
| Nhập đúng mã OTP 6 chữ số trong thời hạn 300 giây | Xóa mã OTP đã dùng, cấp token phiên làm việc và đăng nhập thành công. |


### 3.3.3. Đặc tả Use Case: Đăng nhập và Quản lý Sinh trắc học

**Phần đầu:**

- **Tên chức năng: **Kích hoạt, đăng nhập nhanh và thu hồi thiết bị sinh trắc học
- **Tiền điều kiện: **Khi bật hoặc thu hồi: người dùng đã đăng nhập. Khi đăng nhập nhanh: trình duyệt đã lưu mã thiết bị và khóa bí mật.
- **Hậu điều kiện: **Thông tin thiết bị được lưu vào bảng biometric_credentials dưới dạng mã băm SHA-256 và ghi nhật ký kiểm vết.
- **Dữ liệu vào:**
  - credential_id (chuỗi, tối thiểu 8 ký tự, bắt buộc): Mã định danh thiết bị.
  - device_name (chuỗi, tùy chọn): Tên thiết bị hiển thị trong mục bảo mật.
  - method (chuỗi, tùy chọn): Nhận giá trị WEBAUTHN hoặc SIMULATED.
  - device_secret (chuỗi, bắt buộc khi đăng nhập): Khóa bí mật xác nhận thiết bị.
- **Dữ liệu ra:**
  - **Thành công:** 201 khi đăng ký thiết bị mới; 200 khi đăng nhập hoặc thu hồi thiết bị thành công.
  - **Lỗi:** 400 INVALID_CREDENTIAL, 400 INVALID_METHOD, 401 BIOMETRIC_REVOKED.

**Phần thân - **Bảng quyết định:

| Điều kiện | Hành động |
| --- | --- |
| Độ dài credential_id nhỏ hơn 8 ký tự | Trả về lỗi 400: "Mã thiết bị sinh trắc học không hợp lệ". |
| Phương thức gửi lên khác WEBAUTHN và SIMULATED | Trả về lỗi 400: "Phương thức sinh trắc học không hợp lệ". |
| Thiết bị chưa kích hoạt, đã thu hồi hoặc sai khóa bí mật khi đăng nhập | Trả về lỗi 401: "Thiết bị chưa được bật đăng nhập vân tay hoặc đã bị thu hồi. Vui lòng đăng nhập bằng mật khẩu.". |
| Kích hoạt, đăng nhập hoặc thu hồi hợp lệ | Lưu hoặc xóa bản ghi thiết bị trong cơ sở dữ liệu, ghi nhật ký kiểm vết và cấp token nếu là thao tác đăng nhập. |


### 3.3.4. Đặc tả Use Case: Đăng ký tài khoản mới và Dùng thử nhanh

**Phần đầu:**

- **Tên chức năng: **Đăng ký tài khoản khách hàng mới hoặc tạo tài khoản dùng thử
- **Tiền điều kiện: **Người dùng chưa đăng nhập, mở tab Đăng ký hoặc nhấn nút Dùng thử.
- **Hậu điều kiện: **Hệ thống tạo tài khoản RIDER mới kèm mã thẻ RFID ngẫu nhiên, tặng 50.000 đồng vào ví và cấp sẵn một viên pin LFP (SoC 35%).
- **Dữ liệu vào:**
  - full_name (chuỗi, tối thiểu 2 ký tự, bắt buộc khi đăng ký): Họ và tên khách hàng.
  - phone (chuỗi, bắt buộc): Số điện thoại 10 số hợp lệ, chưa đăng ký.
  - email (chuỗi, bắt buộc): Địa chỉ Gmail/email hợp lệ, chưa đăng ký.
  - password (chuỗi, tối thiểu 6 ký tự, bắt buộc): Mật khẩu bảo mật.
  - vehicle_plate (chuỗi, tùy chọn): Biển số xe máy điện.
- **Dữ liệu ra:**
  - **Thành công:** 201 Created; trả về token, hồ sơ khách hàng, pin gắn xe mặc định và số dư ví 50.000đ.
  - **Lỗi:** 400 INVALID_NAME, 400 INVALID_PHONE, 400 INVALID_EMAIL, 400 WEAK_PASSWORD, 409 PHONE_TAKEN, 409 EMAIL_TAKEN.

**Phần thân - **Bảng quyết định:

| Điều kiện | Hành động |
| --- | --- |
| Họ tên sau khi cắt khoảng trắng có độ dài dưới 2 ký tự | Hiển thị lỗi 400: "Vui lòng nhập họ tên". |
| Số điện thoại không đúng 10 số bắt đầu bằng 0 | Hiển thị lỗi 400: "Số điện thoại không hợp lệ (10 số, bắt đầu bằng 0)". |
| Địa chỉ email không đúng định dạng chuẩn | Hiển thị lỗi 400: "Địa chỉ Gmail/email không hợp lệ". |
| Mật khẩu có độ dài dưới 6 ký tự | Hiển thị lỗi 400: "Mật khẩu phải có ít nhất 6 ký tự". |
| Số điện thoại hoặc email đã tồn tại trong bảng users | Hiển thị lỗi 409: "Số điện thoại đã được đăng ký" hoặc "Gmail/email đã được đăng ký". |
| Thông tin hợp lệ hoặc chọn chức năng Dùng thử | Tạo tài khoản mới, cấp pin mặc định, cộng 50.000đ khuyến mãi chào mừng và tự động đăng nhập. |


### 3.3.5. Đặc tả Use Case: Cập nhật hồ sơ cá nhân và Đổi mật khẩu

**Phần đầu:**

- **Tên chức năng: **Cập nhật thông tin cá nhân và đổi mật khẩu tài khoản
- **Tiền điều kiện: **Người dùng đã đăng nhập hợp lệ với token xác thực.
- **Hậu điều kiện: **Thông tin họ tên, số điện thoại, email, biển số xe hoặc mật khẩu mới được cập nhật trong bảng users.
- **Dữ liệu vào:**
  - full_name, phone, email, vehicle_plate: Các trường cập nhật hồ sơ.
  - old_password, new_password: Mật khẩu hiện tại và mật khẩu mới khi đổi mật khẩu.
- **Dữ liệu ra:**
  - **Thành công:** 200 OK; trả về thông tin tài khoản sau khi cập nhật hoặc xác nhận đổi mật khẩu thành công.
  - **Lỗi:** 400 INVALID_NAME/INVALID_PHONE/INVALID_EMAIL/INVALID_PASSWORD/WEAK_PASSWORD; 409 PHONE_TAKEN/EMAIL_TAKEN.

**Phần thân - **Bảng quyết định:

| Điều kiện | Hành động |
| --- | --- |
| Hồ sơ nhập họ tên dưới 2 ký tự hoặc SĐT/email sai định dạng | Hiển thị lỗi 400 tương ứng theo trường bị sai. |
| SĐT hoặc email mới trùng với tài khoản khác | Hiển thị lỗi 409: "Số điện thoại đã thuộc về tài khoản khác" hoặc lỗi trùng email. |
| Mật khẩu hiện tại nhập sai khi đổi mật khẩu | Hiển thị lỗi 400: "Mật khẩu hiện tại không đúng". |
| Mật khẩu mới có dưới 6 ký tự | Hiển thị lỗi 400: "Mật khẩu mới phải có ít nhất 6 ký tự". |
| Các thông tin nhập đều hợp lệ | Lưu thay đổi vào cơ sở dữ liệu và thông báo cập nhật thành công. |


### 3.3.6. Đặc tả Use Case: Cấp mã QR đổi pin động

**Phần đầu:**

- **Tên chức năng: **Tạo mã QR đổi pin động có chữ ký xác thực
- **Tiền điều kiện: **Khách hàng đã đăng nhập và chọn trạm dự kiến đổi pin trên giao diện Đổi pin.
- **Hậu điều kiện: **Hệ thống cấp mã SWAPQR có hiệu lực 300 giây, hiển thị hình mã QR 25×25 cùng đồng hồ đếm ngược.
- **Dữ liệu vào:**
  - station_code (chuỗi, bắt buộc): Mã trạm đổi pin được chọn (STN-HUST-01 hoặc STN-CG-02).
- **Dữ liệu ra:**
  - **Thành công:** 200 OK; trả về chuỗi qr_token, mã trạm và mốc thời gian hết hạn.
  - **Lỗi:** 404 STATION_NOT_FOUND ("Không tìm thấy trạm {code}").

**Phần thân - **Bảng quyết định:

| Điều kiện | Hành động |
| --- | --- |
| Chưa đăng nhập hoặc token hết hạn | Trả về lỗi 401: "Token đã hết hạn". |
| Mã trạm không tồn tại trong hệ thống | Hiển thị lỗi 404: "Không tìm thấy trạm {code}". |
| Mã trạm hợp lệ | Tạo và ký HMAC-SHA256 chuỗi SWAPQR có thời hạn 300 giây rồi vẽ mã QR trên màn hình. |


### 3.3.7. Đặc tả Use Case: Tìm trạm đổi pin và Giám sát lưới 6 ngăn

**Phần đầu:**

- **Tên chức năng: **Tra cứu vị trí trạm đổi pin và trạng thái 6 ngăn tủ
- **Tiền điều kiện: **Người dùng truy cập trang Trạm đổi pin.
- **Hậu điều kiện: **Hiển thị danh sách trạm sắp xếp từ gần đến xa, bản đồ vị trí và lưới chi tiết 6 ngăn của trạm đang chọn.
- **Dữ liệu vào:**
  - station_code (chuỗi, tùy chọn): Mã trạm cần xem chi tiết.
  - Tọa độ GPS trình duyệt (tùy chọn): Mặc định khu vực Hồ Gươm nếu không bật định vị.
- **Dữ liệu ra:**
  - **Thành công:** 200 OK; trả về danh sách trạm kèm trạng thái 6 ngăn và đơn giá đổi pin.
  - **Lỗi:** 404 STATION_NOT_FOUND nếu truy vấn mã trạm không tồn tại.

**Phần thân - **Bảng quyết định:

| Điều kiện | Hành động |
| --- | --- |
| Gọi API lấy danh sách trạm | Trả về các trạm cùng số ngăn sẵn sàng, đang sạc, ngăn trống và khoảng cách tính theo công thức Haversine. |
| Truy vấn chi tiết một mã trạm không có trong bảng stations | Trả về lỗi 404: "Không tìm thấy trạm {code}". |
| Người dùng bấm chọn trạm trên bản đồ hoặc danh sách | Cập nhật lưới 6 ngăn tương ứng, đơn giá mở tủ/kWh và nút chuyển nhanh sang trang Đổi pin. |


### 3.3.8. Đặc tả Use Case: Khởi tạo phiên đổi pin qua QR / RFID

**Phần đầu:**

- **Tên chức năng: **Khởi tạo phiên đổi pin tự động và giữ chỗ 2 ngăn tủ
- **Tiền điều kiện: **Khách hàng quét mã QR trên app hoặc quẹt thẻ RFID tại tủ phần cứng. Hệ thống tự hủy các phiên bỏ dở quá 10 phút trước khi tạo phiên mới.
- **Hậu điều kiện: **Tạo phiên đổi pin ở trạng thái AWAITING_RETURN, giữ chỗ ngăn trống và ngăn pin đầy (RESERVED), đồng thời phát lệnh mở khóa ngăn trả.
- **Dữ liệu vào:**
  - station_code (chuỗi, bắt buộc): Mã trạm thực hiện.
  - auth_method (chuỗi, bắt buộc): Nhận giá trị QR hoặc RFID.
  - qr_token (bắt buộc nếu dùng QR) hoặc rfid_uid (bắt buộc nếu quẹt thẻ tại tủ).
- **Dữ liệu ra:**
  - **Thành công:** 201 Created; trả về mã phiên, số ngăn trả pin, số ngăn nhận pin và đồng bộ ngay qua SSE.
  - **Lỗi:** 400 INVALID_AUTH_METHOD / INVALID_QR_TOKEN / INSUFFICIENT_BALANCE / NO_USER_BATTERY; 403 QR_USER_MISMATCH; 404 RFID_NOT_FOUND; 409 ACTIVE_SWAP_EXISTS / STATION_EMERGENCY / MAINTENANCE / OFFLINE / NO_EMPTY_SLOT / NO_READY_BATTERY.

**Phần thân - **Bảng quyết định:

| Điều kiện | Hành động |
| --- | --- |
| Phương thức xác thực không phải QR hoặc RFID | Trả về lỗi 400: "Phương thức xác thực phải là QR hoặc RFID". |
| Mã QR sai định dạng, hết hạn, không khớp người dùng hoặc sai trạm | Trả về lỗi 400 hoặc 403 tương ứng theo nguyên nhân kiểm tra token QR. |
| Khách hàng đang có phiên đổi pin khác chưa hoàn tất | Trả về lỗi 409: "Bạn đang có phiên đổi pin chưa hoàn tất ({code})". |
| Trạm đang trong chế độ khẩn cấp, bảo trì hoặc mất kết nối | Trả về lỗi 409 chặn giao dịch để đảm bảo an toàn. |
| Số dư ví nhỏ hơn phí mở tủ (10.000đ) hoặc tài khoản chưa có pin gắn xe | Trả về lỗi 400 INSUFFICIENT_BALANCE hoặc NO_USER_BATTERY. |
| Trạm hết ngăn trống hoặc không có viên pin đầy đạt chuẩn BMS | Trả về lỗi 409 NO_EMPTY_SLOT hoặc NO_READY_BATTERY. |
| Đáp ứng đầy đủ điều kiện trạm, ví và ngăn tủ | Giữ chỗ ngăn trống và ngăn pin đầy có SoC cao nhất, gửi lệnh mở khóa ngăn trả và trả về mã phiên mới. |


### 3.3.9. Đặc tả Use Case: Trả pin cũ vào tủ và Kiểm định BMS tự động

**Phần đầu:**

- **Tên chức năng: **Xác nhận đưa pin cũ vào ngăn và kiểm định thông số BMS
- **Tiền điều kiện: **Phiên đổi pin đang ở trạng thái chờ trả pin (AWAITING_RETURN).
- **Hậu điều kiện: **Viên pin trả lại được ghi nhận vào ngăn tủ và tăng số chu kỳ sạc; ngăn trả bị cách ly/báo lỗi nếu không đạt chuẩn BMS hoặc chuyển sang sạc nếu đạt chuẩn. Sau đó hệ thống khóa ngăn trả và mở ngăn cấp pin mới.
- **Dữ liệu vào:**
  - session_code (bắt buộc): Mã phiên đổi pin hiện tại.
  - soc, soh, temp_c, cell_delta_mv, voltage_v (tùy chọn): Thông số BMS đọc từ pin trả lại.
- **Dữ liệu ra:**
  - **Thành công:** 200 OK; phiên chuyển sang trạng thái DISPENSING kèm kết quả kiểm tra BMS và số ngăn pin đầy.
  - **Lỗi:** 403 FORBIDDEN; 404 SWAP_NOT_FOUND; 409 INVALID_SWAP_STATE.

**Phần thân - **Bảng quyết định:

| Điều kiện | Hành động |
| --- | --- |
| Không tìm thấy phiên đổi pin hoặc người dùng không phải chủ phiên | Trả về lỗi 404 SWAP_NOT_FOUND hoặc 403 FORBIDDEN. |
| Trạng thái phiên khác INITIATED và AWAITING_RETURN | Trả về lỗi 409: "Phiên {code} đang ở trạng thái {state}, không thể xác nhận trả pin". |
| Nhiệt độ pin trả từ 60°C trở lên | Gán trạng thái pin OVERTEMP, cách ly ngăn trả (QUARANTINE), ngắt sạc và sinh cảnh báo nghiêm trọng. |
| Độ lệch cell > 120 mV hoặc SoH < 75% | Gán trạng thái CELL_IMBALANCE hoặc DEGRADED, đánh dấu ngăn lỗi (FAULT), ngắt sạc và sinh cảnh báo. |
| Các thông số nhiệt độ, lệch áp và SoH đều đạt chuẩn | Gán BMS trạng thái OK, đặt ngăn sang CHARGING hoặc READY và bật sạc nếu SoC < 98%. |
| Kết thúc bước kiểm định pin trả lại | Phát lệnh khóa ngăn trả (LOCK_SLOT), mở khóa ngăn cấp pin mới (UNLOCK_SLOT) và chuyển sang DISPENSING. |


### 3.3.10. Đặc tả Use Case: Nhận pin đầy và Thanh toán tự động theo kWh

**Phần đầu:**

- **Tên chức năng: **Xác nhận lấy pin đầy, tính cước điện năng và trừ ví điện tử
- **Tiền điều kiện: **Phiên đổi pin đang ở trạng thái chờ lấy pin (DISPENSING); cửa ngăn cấp pin đầy đang mở.
- **Hậu điều kiện: **Viên pin đầy chuyển quyền nắm giữ sang khách hàng, ngăn cấp pin trở về trạng thái trống và khóa lại, ví khách hàng trừ đúng số tiền sau giảm giá và hoàn tất phiên.
- **Dữ liệu vào:**
  - session_code (bắt buộc): Mã phiên ở trạng thái DISPENSING.
  - discount_vnd (số nguyên, tùy chọn): Khoản giảm giá từ mã ưu đãi và hạng thành viên.
  - discount_label (chuỗi, tùy chọn): Tên chương trình ưu đãi áp dụng.
- **Dữ liệu ra:**
  - **Thành công:** 200 OK; trả về thông tin phiên COMPLETED, hóa đơn giao dịch SWAP_PAYMENT và số dư ví còn lại.
  - **Lỗi:** 400 INSUFFICIENT_BALANCE; 403 FORBIDDEN; 404 SWAP_NOT_FOUND; 409 INVALID_SWAP_STATE.

**Phần thân - **Bảng quyết định:

| Điều kiện | Hành động |
| --- | --- |
| Trạng thái phiên không phải DISPENSING | Trả về lỗi 409: "Phiên {code} đang ở trạng thái {state}, chưa sẵn sàng lấy pin". |
| Phí cần thanh toán sau ưu đãi lớn hơn số dư ví hiện tại | Trả về lỗi 400: "Số dư ví ({bal}đ) không đủ thanh toán hóa đơn {fee}đ. Hãy nạp thêm tiền rồi xác nhận lại!". |
| Số dư ví đủ chi trả hóa đơn | Thực hiện trong giao dịch CSDL: trừ tiền ví, ghi bản ghi SWAP_PAYMENT, chuyển pin mới sang khách, giải phóng ngăn về EMPTY và phát sự kiện SSE. |


### 3.3.11. Đặc tả Use Case: Hủy phiên đổi pin và Tự động hủy phiên quá hạn

**Phần đầu:**

- **Tên chức năng: **Hủy phiên đổi pin khi chưa trả pin và tự động thu hồi phiên treo
- **Tiền điều kiện: **Phiên đổi pin đang ở trạng thái INITIATED hoặc AWAITING_RETURN.
- **Hậu điều kiện: **Phiên chuyển sang CANCELLED, giải phóng hai ngăn đã giữ chỗ và đóng khóa ngăn.
- **Dữ liệu vào:**
  - session_code (bắt buộc khi khách hoặc quản trị viên bấm hủy thủ công).
  - Ngưỡng thời gian chờ tối đa 10 phút đối với dịch vụ kiểm tra tự động.
- **Dữ liệu ra:**
  - **Thành công:** 200 OK khi hủy thủ công; phiên quá hạn 10 phút được Watchdog tự hủy và ghi nhật ký SWAP_AUTO_EXPIRED.
  - **Lỗi:** 403 FORBIDDEN; 404 SWAP_NOT_FOUND; 409 CANNOT_CANCEL_SWAP.

**Phần thân - **Bảng quyết định:

| Điều kiện | Hành động |
| --- | --- |
| Người gọi không phải chủ phiên hoặc quản trị viên | Trả về lỗi 403: "Bạn không có quyền hủy phiên đổi pin này". |
| Phiên đã qua bước trả pin cũ vào tủ | Trả về lỗi 409: "Chỉ có thể hủy phiên khi chưa đưa pin cũ vào tủ". |
| Phiên chưa đưa pin vào tủ hoặc đã quá hạn 10 phút | Giải phóng ngăn trả về EMPTY, trả ngăn cấp về READY/CHARGING, khóa solenoid và cập nhật CANCELLED. |


### 3.3.12. Đặc tả Use Case: Nạp tiền vào Ví điện tử

**Phần đầu:**

- **Tên chức năng: **Nạp tiền vào ví SmartSwapEV
- **Tiền điều kiện: **Người dùng đã đăng nhập hợp lệ.
- **Hậu điều kiện: **Số dư ví tăng thêm đúng số tiền nạp, phát sinh một bản ghi TOPUP trong bảng transactions và một dòng Audit Log.
- **Dữ liệu vào:**
  - amount_vnd (số nguyên, bắt buộc): Số tiền nạp trong khoảng từ 1 đến 50.000.000 VNĐ.
  - payment_method (chuỗi, tùy chọn): MOMO_QR, ZALOPAY, BANK_TRANSFER hoặc VISA_CARD.
- **Dữ liệu ra:**
  - **Thành công:** 200 OK; trả về số dư ví mới và chi tiết giao dịch vừa tạo.
  - **Lỗi:** 400 INVALID_AMOUNT ("Số tiền không hợp lệ (1đ - 50,000,000đ)").

**Phần thân - **Bảng quyết định:

| Điều kiện | Hành động |
| --- | --- |
| Số tiền nạp nhỏ hơn hoặc bằng 0, hoặc lớn hơn 50.000.000đ | Trả về lỗi 400: "Số tiền không hợp lệ (1đ - 50,000,000đ)". |
| Số tiền nằm trong phạm vi hợp lệ | Cộng số dư ví, ghi nhận giao dịch TOPUP và cập nhật hiển thị trên trang Ví. |


### 3.3.13. Đặc tả Use Case: Xem thống kê cá nhân và Tác động xanh

**Phần đầu:**

- **Tên chức năng: **Thống kê lịch sử giao dịch, chi tiêu 7 ngày và quãng đường xanh
- **Tiền điều kiện: **Khách hàng đã đăng nhập hợp lệ.
- **Hậu điều kiện: **Hiển thị tổng số lượt đổi, tổng lượng điện đã nhận, quãng đường ước tính, lượng CO₂ tiết kiệm và biểu đồ chi tiêu 7 ngày.
- **Dữ liệu vào:**
  - Token xác thực người dùng hiện tại.
- **Dữ liệu ra:**
  - **Thành công:** 200 OK; trả về dữ liệu tổng hợp theo tài khoản và mảng chi tiêu 7 ngày gần nhất.
  - **Lỗi:** 401 UNAUTHORIZED nếu thiếu hoặc hết hạn token.

**Phần thân - **Bảng quyết định:

| Điều kiện | Hành động |
| --- | --- |
| Thiếu token hoặc token hết hạn | Trả về mã lỗi 401 yêu cầu đăng nhập lại. |
| Token hợp lệ | Tổng hợp dữ liệu từ bảng swap_sessions và transactions, quy đổi quãng đường (35 km/kWh) và lượng CO₂ giảm thải (0,8 kg/kWh). |


### 3.3.14. Đặc tả Use Case: Điểm danh, Hộp quà bí mật, Đổi điểm và Giới thiệu

**Phần đầu:**

- **Tên chức năng: **Quản lý điểm thưởng và ưu đãi khách hàng thân thiết
- **Tiền điều kiện: **Khách hàng đã đăng nhập và truy cập mục Ưu đãi.
- **Hậu điều kiện: **Trạng thái điểm danh 7 ngày, phần quà đã mở, mã giảm giá đổi từ điểm và lượt nhập mã giới thiệu được lưu trong bảng user_loyalty.
- **Dữ liệu vào:**
  - state_json (đối tượng JSON): Chứa điểm cộng/trừ, ngày điểm danh, chuỗi liên tiếp và danh sách voucher cá nhân.
- **Dữ liệu ra:**
  - **Thành công:** 200 OK; trả về trạng thái loyalty đã được kiểm tra giới hạn hợp lệ.
  - **Lỗi:** 401 UNAUTHORIZED nếu chưa đăng nhập.

**Phần thân - **Bảng quyết định:

| Điều kiện | Hành động |
| --- | --- |
| Khách hàng đã mở hộp quà trong ngày hiện tại | Không cho phép mở lại trong cùng ngày, hiển thị lại phần thưởng đã nhận. |
| Tổng điểm tích lũy chưa đủ mức đổi quà (120 / 180 / 220 / 300 điểm) | Vô hiệu hóa nút đổi quà và thông báo số điểm còn thiếu. |
| Nhập mã giới thiệu hợp lệ của tài khoản khác (chưa từng nhận thưởng giới thiệu) | Cộng thưởng 20.000đ vào ví, cộng thêm 20 điểm và đồng bộ trạng thái về máy chủ. |


### 3.3.15. Đặc tả Use Case: Gửi đánh giá trải nghiệm 1 lần và Nhận thưởng

**Phần đầu:**

- **Tên chức năng: **Gửi đánh giá chất lượng dịch vụ (mỗi tài khoản 1 lần)
- **Tiền điều kiện: **Người dùng đã đăng nhập và mở trang Đánh giá.
- **Hậu điều kiện: **Lưu đánh giá vào bảng feedback, cộng điểm/voucher/tiền thưởng tương ứng và đẩy thông báo tới trang quản trị.
- **Dữ liệu vào:**
  - rating (số nguyên 1..5, bắt buộc): Số sao đánh giá.
  - category (chuỗi, tùy chọn): Nhóm góp ý (chung, giao diện, đổi pin, ví, báo lỗi).
  - comment (chuỗi, tùy chọn): Nội dung nhận xét chi tiết.
- **Dữ liệu ra:**
  - **Thành công:** 201 Created; ghi nhận đánh giá và hiển thị phần thưởng tương ứng.
  - **Lỗi:** 400 INVALID_RATING ("Vui lòng chọn số sao từ 1 đến 5"); 409 FEEDBACK_ALREADY_SUBMITTED ("Mỗi tài khoản chỉ được gửi đánh giá 1 lần duy nhất").

**Phần thân - **Bảng quyết định:

| Điều kiện | Hành động |
| --- | --- |
| Chưa chọn số sao (ngoài khoảng 1 đến 5) | Trả về lỗi 400: "Vui lòng chọn số sao từ 1 đến 5". |
| Tài khoản đã từng gửi đánh giá trước đó | Trả về lỗi 409: "Mỗi tài khoản chỉ được gửi đánh giá 1 lần duy nhất". |
| Chọn từ 1 đến 5 sao trong lần gửi đầu tiên | Lưu bảng feedback, phát SSE tới Admin; tặng điểm/mã GOPY15 khi có nhận xét dài và cộng 10.000đ ví nếu từ 4 sao trở lên. |


### 3.3.16. Đặc tả Use Case: Thu nhận Telemetry định kỳ và Chống cháy nổ 2 lớp

**Phần đầu:**

- **Tên chức năng: **Đồng bộ dữ liệu cảm biến Tầng 1 và đánh giá an toàn BMS
- **Tiền điều kiện: **Tủ phần cứng gửi dữ liệu cảm biến định kỳ kèm khóa xác thực X-Station-Key.
- **Hậu điều kiện: **Ghi chuỗi thời gian vào bms_telemetry (giữ tối đa 1.200 bản ghi mới nhất mỗi trạm), cập nhật trạng thái tủ và 6 ngăn, sinh cảnh báo nếu vượt ngưỡng.
- **Dữ liệu vào:**
  - Header X-Station-Key (bắt buộc): Khóa xác thực riêng của trạm.
  - station_code, cabinet_temp_c, smoke_ppm, trạng thái quạt/dập cháy/còi và danh sách thông số 6 ngăn.
- **Dữ liệu ra:**
  - **Thành công:** 200 OK; trả về trạng thái trạm và danh sách lệnh PENDING cần tủ thực thi.
  - **Lỗi:** 401 INVALID_STATION_KEY; 403 FORBIDDEN; 404 STATION_NOT_FOUND.

**Phần thân - **Bảng quyết định:

| Điều kiện | Hành động |
| --- | --- |
| Thiếu hoặc sai mã khóa X-Station-Key | Trả về lỗi 401: "X-Station-Key không hợp lệ". |
| Trạm đang có lệnh đặt lại báo động (RESET_ALARM) chưa xác nhận xong | Chỉ cập nhật thời gian hoạt động cuối, bỏ qua dữ liệu cũ để tránh ghi đè trạng thái mới reset. |
| Nhiệt độ tủ/ngăn ≥ 60°C hoặc nồng độ khói ≥ 380 ppm | Tủ tự ngắt sạc và kích hoạt thiết bị bảo vệ tại chỗ; máy chủ chuyển trạm EMERGENCY, cách ly ngăn và tạo cảnh báo CRITICAL. |
| Ngăn có lệch áp > 120 mV, SoH < 75% hoặc nhiệt độ từ 48°C đến dưới 60°C | Đánh dấu ngăn FAULT, tắt sạc ngăn đó và tạo cảnh báo WARNING (gộp nếu đã có cảnh báo cùng loại đang mở). |


### 3.3.17. Đặc tả Use Case: Điều khiển ngăn tủ, Sạc, Quạt, Còi từ xa và Khóa liên động

**Phần đầu:**

- **Tên chức năng: **Điều khiển cơ cấu chấp hành từ xa kèm khóa liên động an toàn
- **Tiền điều kiện: **Quản trị viên đã đăng nhập với vai trò ADMIN.
- **Hậu điều kiện: **Trạng thái tủ/ngăn cập nhật vào cơ sở dữ liệu, lệnh PENDING được đẩy xuống hàng đợi phần cứng và ghi nhận Audit Log.
- **Dữ liệu vào:**
  - station_code: Mã trạm cần điều khiển.
  - action: UNLOCK_SLOT, LOCK_SLOT, SET_CHARGER, SET_FAN hoặc SET_BUZZER.
  - slot_number (1..6) và giá trị bật/tắt tương ứng.
- **Dữ liệu ra:**
  - **Thành công:** 200 OK; trả về trạng thái trạm mới nhất và lệnh đã khởi tạo.
  - **Lỗi:** 400 INVALID_SLOT / INVALID_CONTROL_ACTION; 403 FORBIDDEN; 404 STATION_NOT_FOUND; 409 SAFETY_INTERLOCK.

**Phần thân - **Bảng quyết định:

| Điều kiện | Hành động |
| --- | --- |
| Tài khoản không có quyền quản trị ADMIN | Trả về lỗi 403: "Tài khoản không có quyền thực hiện thao tác này". |
| Chỉ số ngăn nằm ngoài khoảng từ 1 đến 6 | Trả về lỗi 400: "Ngăn tủ không hợp lệ". |
| Gửi lệnh bật sạc khi trạm đang EMERGENCY hoặc ngăn đang EMPTY / FAULT / QUARANTINE | Bị chặn bởi khóa liên động 409: "Khóa liên động an toàn: không thể bật sạc khi ngăn trống, lỗi BMS hoặc tủ đang khẩn cấp". |
| Thông số và điều kiện an toàn đều hợp lệ | Cập nhật DB, phát lệnh xuống Tầng 1, ghi Audit Log và đồng bộ giao diện qua SSE. |


### 3.3.18. Đặc tả Use Case: Điều chỉnh dòng sạc 2–25A và Cách ly/Sửa chữa ngăn

**Phần đầu:**

- **Tên chức năng: **Điều chỉnh dòng sạc định mức và bảo trì ngăn tủ lỗi
- **Tiền điều kiện: **Quản trị viên thao tác trên trang Giám sát an toàn hoặc bảng Đội pin.
- **Hậu điều kiện: **Giới hạn dòng sạc của trạm được cập nhật cho các ngăn đang sạc, hoặc ngăn được cách ly / phục hồi về trạng thái sẵn sàng.
- **Dữ liệu vào:**
  - action: SET_CHARGE_CURRENT (kèm current_a), QUARANTINE_SLOT hoặc REPAIR_SLOT (kèm slot_number).
- **Dữ liệu ra:**
  - **Thành công:** 200 OK; cập nhật trạm, pin trong ngăn và đóng cảnh báo liên quan khi sửa ngăn.
  - **Lỗi:** 400 INVALID_CURRENT / INVALID_SLOT; 404 STATION_NOT_FOUND.

**Phần thân - **Bảng quyết định:

| Điều kiện | Hành động |
| --- | --- |
| Giá trị dòng sạc không hợp lệ hoặc ngoài khoảng 2,0 A đến 25,0 A | Trả về lỗi 400: "Dòng điện sạc phải nằm trong khoảng 2.0A – 25.0A". |
| Dòng sạc hợp lệ trong khoảng 2,0 A – 25,0 A | Làm tròn 1 chữ số thập phân, cập nhật toàn trạm và các pin đang sạc. |
| Thực hiện cách ly ngăn (QUARANTINE_SLOT) | Đóng khóa cửa, tắt sạc và đặt ngăn sang trạng thái QUARANTINE để không cấp cho khách. |
| Thực hiện sửa và khôi phục ngăn (REPAIR_SLOT) | Đưa thông số BMS về mức bình thường (ΔV 14 mV, SoH ≥ 92%, nhiệt 29°C), đặt READY/CHARGING và đóng cảnh báo của ngăn. |


### 3.3.19. Đặc tả Use Case: Chế độ Bảo trì, Dập cháy và Đặt lại báo động

**Phần đầu:**

- **Tên chức năng: **Bật/tắt chế độ bảo trì trạm, điều khiển dập cháy và đặt lại báo động
- **Tiền điều kiện: **Quản trị viên thao tác tại bảng điều khiển thiết bị trạm.
- **Hậu điều kiện: **Trạng thái trạm chuyển đổi giữa hoạt động, bảo trì hoặc khẩn cấp; lệnh đặt lại báo động khôi phục trạm về ONLINE và đóng các cảnh báo cũ.
- **Dữ liệu vào:**
  - action: SET_MAINTENANCE (active), TRIGGER_FIRE_SUPPRESSION (active) hoặc RESET_ALARM.
- **Dữ liệu ra:**
  - **Thành công:** 200 OK; cập nhật trạng thái trạm và ghi nhật ký kiểm vết.
  - **Lỗi:** 403 FORBIDDEN; 404 STATION_NOT_FOUND.

**Phần thân - **Bảng quyết định:

| Điều kiện | Hành động |
| --- | --- |
| Chuyển chế độ bảo trì (active=true) | Đặt trạm sang MAINTENANCE, tắt toàn bộ sạc và tạm chặn tạo phiên đổi pin mới. |
| Kích hoạt hệ thống dập cháy (active=true) | Đưa trạm sang EMERGENCY, bật quạt hút, van xả dập cháy, còi báo và ngắt hết relay sạc. |
| Đặt lại báo động (RESET_ALARM) | Đưa trạm về ONLINE (nhiệt 29°C, khói 16 ppm), tắt còi/quạt/dập cháy, phục hồi các ngăn và kết thúc thông báo sự cố. |


### 3.3.20. Đặc tả Use Case: Quản lý vòng đời Cảnh báo an toàn

**Phần đầu:**

- **Tên chức năng: **Tra cứu, xác nhận và đóng cảnh báo an toàn
- **Tiền điều kiện: **Hệ thống đã ghi nhận cảnh báo từ bộ kiểm tra BMS hoặc tiến trình Watchdog.
- **Hậu điều kiện: **Cảnh báo chuyển lần lượt qua các trạng thái OPEN → ACKNOWLEDGED → RESOLVED.
- **Dữ liệu vào:**
  - status (query lọc tùy chọn): OPEN, ACKNOWLEDGED hoặc RESOLVED.
  - id: Mã cảnh báo cần xác nhận hoặc đánh dấu đã xử lý.
- **Dữ liệu ra:**
  - **Thành công:** 200 OK; trả về danh sách hoặc chi tiết cảnh báo sau cập nhật.
  - **Lỗi:** 403 FORBIDDEN nếu không phải ADMIN; 404 ALERT_NOT_FOUND ("Không tìm thấy cảnh báo").

**Phần thân - **Bảng quyết định:

| Điều kiện | Hành động |
| --- | --- |
| Truy vấn danh sách cảnh báo | Trả tối đa 80 cảnh báo gần nhất kèm lọc theo trạng thái nếu có. |
| Mã cảnh báo không tồn tại khi xác nhận hoặc đóng | Trả về lỗi 404: "Không tìm thấy cảnh báo". |
| Quản trị viên bấm Xác nhận hoặc Đã xử lý | Lưu mã người xử lý, mốc thời gian và cập nhật giao diện qua SSE. |


### 3.3.21. Đặc tả Use Case: Theo dõi tiến trình xử lý sự cố và Kiểm tra khôi phục

**Phần đầu:**

- **Tên chức năng: **Quản lý hồ sơ xử lý sự cố theo từng bước hoặc tự động
- **Tiền điều kiện: **Quản trị viên có quyền ADMIN mở mục Trung tâm xử lý sự cố trên trang Giám sát.
- **Hậu điều kiện: **Hồ sơ sự cố được cập nhật từng bước hoặc tự động kiểm tra điều kiện an toàn vật lý mỗi 3 giây cho đến khi hoàn tất (RESOLVED).
- **Dữ liệu vào:**
  - incident_id: Mã hồ sơ sự cố.
  - step_index (khi xác nhận thủ công từng bước) hoặc enabled (bật/tắt chế độ tự động kiểm tra).
- **Dữ liệu ra:**
  - **Thành công:** 200 OK; trả về trạng thái các bước kiểm tra và nhật ký xử lý.
  - **Lỗi:** 400 INVALID_STEP; 404 INCIDENT_NOT_FOUND; 409 INCIDENT_CLOSED / CONDITION_NOT_MET.

**Phần thân - **Bảng quyết định:

| Điều kiện | Hành động |
| --- | --- |
| Không tìm thấy hồ sơ sự cố hoặc chỉ số bước không hợp lệ | Trả về lỗi 404 INCIDENT_NOT_FOUND hoặc 400 INVALID_STEP. |
| Thao tác trên sự cố đã đóng trước đó | Trả về lỗi 409: "Sự cố đã được đóng trước đó". |
| Điều kiện vật lý chưa đạt (nhiệt chưa hạ dưới 45°C, khói còn cao hoặc trạm chưa ONLINE) | Trả về 409 CONDITION_NOT_MET khi bấm tay; nếu bật tự động, dịch vụ nền chờ đến chu kỳ 3 giây tiếp theo. |
| Đạt điều kiện an toàn và hoàn thành các bước kiểm tra | Thực thi lệnh khôi phục tương ứng, đóng sự cố (RESOLVED) và kết thúc thông báo liên quan. |


### 3.3.22. Đặc tả Use Case: Cấu hình Ngưỡng an toàn và Đơn giá cước trạm

**Phần đầu:**

- **Tên chức năng: **Xem và cập nhật ngưỡng cảnh báo an toàn cùng đơn giá đổi pin
- **Tiền điều kiện: **Quản trị viên truy cập biểu mẫu Cấu hình ngưỡng và đơn giá tại trang Giám sát.
- **Hậu điều kiện: **Bảng safety_rules cập nhật thông số mới và áp dụng ngay cho các lần đo cảm biến và phiên đổi pin tiếp theo.
- **Dữ liệu vào:**
  - max_temp_warn, max_temp_crit, max_smoke_warn, max_smoke_crit, min_soh_healthy, max_cell_delta_mv, swap_base_fee_vnd, price_per_kwh_vnd.
- **Dữ liệu ra:**
  - **Thành công:** 200 OK; trả về cấu hình mới và ghi Audit Log UPDATE_SAFETY_RULE.
  - **Lỗi:** 403 FORBIDDEN nếu không phải ADMIN; 404 STATION_NOT_FOUND.

**Phần thân - **Bảng quyết định:

| Điều kiện | Hành động |
| --- | --- |
| Tài khoản khách hàng gọi API cập nhật cấu hình | Chặn truy cập với mã lỗi 403 FORBIDDEN. |
| Mã trạm không tồn tại | Trả về lỗi 404: "Không tìm thấy trạm {code}". |
| Quản trị viên lưu cấu hình hợp lệ | Cập nhật bảng safety_rules, ghi nhật ký kiểm vết và đồng bộ SSE. |


### 3.3.23. Đặc tả Use Case: Phát và Kết thúc Thông báo toàn trạm

**Phần đầu:**

- **Tên chức năng: **Gửi thông báo tới khách hàng và kết thúc thông báo khi hết hiệu lực
- **Tiền điều kiện: **Quản trị viên soạn tiêu đề, nội dung và cấp độ thông báo tại trang Giám sát.
- **Hậu điều kiện: **Thông báo lưu trong bảng notices và hiển thị ngay trên thanh thông báo của ứng dụng khách hàng.
- **Dữ liệu vào:**
  - title (chuỗi, bắt buộc), message (chuỗi, bắt buộc), level (info/warn/danger), station_code (tùy chọn).
- **Dữ liệu ra:**
  - **Thành công:** 201 Created khi tạo thông báo mới; 200 OK khi đánh dấu kết thúc thông báo.
  - **Lỗi:** 400 INVALID_NOTICE ("Vui lòng nhập tiêu đề và nội dung thông báo"); 404 NOTICE_NOT_FOUND.

**Phần thân - **Bảng quyết định:

| Điều kiện | Hành động |
| --- | --- |
| Để trống tiêu đề hoặc nội dung thông báo | Hiển thị lỗi 400: "Vui lòng nhập tiêu đề và nội dung thông báo". |
| Mã thông báo không tồn tại khi bấm kết thúc | Trả về lỗi 404: "Không tìm thấy thông báo". |
| Thông tin thông báo đầy đủ | Lưu vào bảng notices và phát sự kiện SSE để cập nhật đồng bộ tới khách hàng. |


### 3.3.24. Đặc tả Use Case: Quản lý Mã ưu đãi khuyến mãi

**Phần đầu:**

- **Tên chức năng: **Xem, thêm mới và xóa mã ưu đãi khuyến mãi
- **Tiền điều kiện: **Mọi người dùng xem danh sách mã hiện có; quản trị viên có quyền thêm hoặc xóa mã tùy chỉnh.
- **Hậu điều kiện: **Bảng promos cập nhật danh sách mã và đồng bộ sang trang Đổi pin cũng như trang Ưu đãi của khách hàng.
- **Dữ liệu vào:**
  - code (3..24 ký tự viết hoa), title (bắt buộc), description, promo_type (fixed hoặc pct), value (> 0), max_discount_vnd, tag.
- **Dữ liệu ra:**
  - **Thành công:** 201 Created khi lưu mã mới; 200 OK khi xóa mã tùy chỉnh.
  - **Lỗi:** 400 INVALID_PROMO / CANNOT_DELETE_BUILTIN_PROMO; 403 FORBIDDEN; 404 PROMO_NOT_FOUND.

**Phần thân - **Bảng quyết định:

| Điều kiện | Hành động |
| --- | --- |
| Mã code sai độ dài, thiếu tiêu đề, giá trị ≤ 0 hoặc sai loại giảm giá | Trả về lỗi 400 INVALID_PROMO. |
| Cố xóa một trong 4 mã mặc định của hệ thống (CHAOBAN, XANH2026, TRIAN50, GIOCAO) | Trả về lỗi 400: "Không thể xóa mã mặc định của hệ thống". |
| Thêm mã hợp lệ hoặc xóa mã tùy chỉnh | Cập nhật bảng promos và phát SSE đồng bộ danh sách ưu đãi. |


### 3.3.25. Đặc tả Use Case: Thống kê Doanh thu NOC và Cộng/Hoàn tiền ví

**Phần đầu:**

- **Tên chức năng: **Xem báo cáo doanh thu tổng hợp và hỗ trợ cộng/hoàn tiền ví khách hàng
- **Tiền điều kiện: **Quản trị viên mở trang Tổng quan hoặc trang Khách hàng & Doanh thu.
- **Hậu điều kiện: **Hiển thị tổng doanh thu, số lượt đổi hoàn tất, tổng kWh và danh sách khách hàng; cập nhật số dư ví khi quản trị viên cộng hoặc hoàn tiền.
- **Dữ liệu vào:**
  - user_id (trên đường dẫn), amount_vnd (1 đến 50.000.000đ), description (lý do cộng/hoàn tiền).
- **Dữ liệu ra:**
  - **Thành công:** 200 OK; trả về số liệu thống kê toàn hệ thống hoặc giao dịch REFUND mới tạo.
  - **Lỗi:** 400 INVALID_AMOUNT; 403 FORBIDDEN; 404 USER_NOT_FOUND.

**Phần thân - **Bảng quyết định:

| Điều kiện | Hành động |
| --- | --- |
| Khách hàng truy cập API thống kê quản trị hoặc cộng tiền ví | Từ chối truy cập với mã lỗi 403 FORBIDDEN. |
| Số tiền không hợp lệ hoặc không tìm thấy tài khoản khách hàng | Trả về lỗi 400 INVALID_AMOUNT hoặc 404 USER_NOT_FOUND. |
| Quản trị viên gửi yêu cầu cộng/hoàn tiền hợp lệ | Cộng số dư ví cho khách, ghi giao dịch REFUND (ADMIN_CREDIT) và lưu Audit Log. |


### 3.3.26. Đặc tả Use Case: Tra cứu Nhật ký hoạt động (Audit Log) và Xuất dữ liệu CSV

**Phần đầu:**

- **Tên chức năng: **Theo dõi nhật ký kiểm vết hệ thống và xuất dữ liệu báo cáo CSV
- **Tiền điều kiện: **Quản trị viên mở mục Nhật ký kiểm vết hoặc bấm nút xuất CSV ở danh sách khách hàng, phản hồi; khách hàng có thể xuất lịch sử giao dịch ví.
- **Hậu điều kiện: **Hiển thị tối đa 80 bản ghi thao tác gần nhất kèm thời gian, tác nhân, đối tượng và chi tiết; hoặc tải xuống tệp CSV chuẩn UTF-8.
- **Dữ liệu vào:**
  - Yêu cầu GET /api/audit-logs (quyền ADMIN) hoặc thao tác xuất tệp CSV trên giao diện.
- **Dữ liệu ra:**
  - **Thành công:** 200 OK; trả về danh sách bản ghi kiểm vết theo thứ tự mới nhất trước, hoặc xuất tệp CSV tương ứng.
  - **Lỗi:** 403 FORBIDDEN nếu tài khoản không có quyền ADMIN gọi /api/audit-logs.

**Phần thân - **Bảng quyết định:

| Điều kiện | Hành động |
| --- | --- |
| Tài khoản RIDER gọi API /api/audit-logs | Chặn truy cập và trả về lỗi 403 FORBIDDEN. |
| Quản trị viên truy vấn nhật ký kiểm vết | Trả về tối đa 80 bản ghi gần nhất gồm thời gian, tên tài khoản thực hiện, mã hành động và chi tiết JSON. |
| Người dùng bấm nút Xuất CSV (giao dịch ví, danh sách khách hàng hoặc góp ý) | Định dạng dữ liệu bảng hiện tại kèm UTF-8 BOM và tải tệp CSV về máy. |


## 3.4. Biểu đồ Activity

Các biểu đồ Activity dưới đây mô tả trình tự xử lý, các nhánh điều kiện và ngoại lệ của 6 quy trình nghiệp vụ chính trong hệ thống:


### 3.4.1. Quy trình Xác thực đa kênh (Mật khẩu, OTP SMS, Sinh trắc học, Guest)

Người dùng mở màn hình đăng nhập và lựa chọn một trong bốn hình thức: nhập mật khẩu theo số điện thoại hoặc Gmail, xác thực bằng mã OTP 6 chữ số có thời hạn 300 giây, mở khóa bằng sinh trắc học đã liên kết với thiết bị, hoặc đăng ký tài khoản mới và dùng thử nhanh. Khi thông tin hợp lệ, hệ thống tạo token xác thực và kết nối kênh dữ liệu thời gian thực để đưa người dùng vào giao diện chính.

![Hình 6. Biểu đồ Activity quy trình Xác thực đa kênh (Mật khẩu, OTP SMS, Sinh trắc học, Dùng thử)](report_assets/diagrams/fig06_act_auth.png)

*Hình 6. Biểu đồ Activity quy trình Xác thực đa kênh (Mật khẩu, OTP SMS, Sinh trắc học, Dùng thử)*

```mermaid
flowchart TD
  S((Bắt đầu)) --> C{Chọn kênh xác thực?}
  C -->|Mật khẩu| P[Kiểm tra PBKDF2-SHA256]
  C -->|OTP SMS| O[Xác thực OTP 6 số TTL 300s]
  C -->|Vân tay| B[Đối chiếu SHA-256 secret]
  C -->|Đăng ký / Guest| R[Tạo RIDER +50.000đ + 1 Pin]
  P & O & B & R --> V{Hợp lệ?}
  V -->|Không| E[Trả 400/401/409/429] --> C
  V -->|Có| T[Ký HMAC-SHA256 Token 24h] --> SSE[Mở SSE /api/stream] --> End((Kết thúc))
```


### 3.4.2. Quy trình Đổi pin tự động QR / RFID và Kiểm định BMS pin trả lại

Khách hàng tạo mã QR trên ứng dụng hoặc quẹt thẻ RFID tại tủ đổi pin. Hệ thống kiểm tra trạng thái hoạt động của trạm, số dư ví tối thiểu, viên pin đang gắn trên xe, ngăn trống để nhận pin cũ và ngăn có pin đầy đạt chuẩn. Nếu đủ điều kiện, hệ thống giữ chỗ hai ngăn và mở khóa ngăn trả pin. Sau khi khách đưa pin cũ vào và đóng cửa, máy chủ đọc thông số BMS để đánh giá: nếu pin đạt chuẩn sẽ chuyển sang sạc, nếu có lỗi nhiệt độ, lệch cell hoặc chai pin sẽ tự động cách ly hoặc đánh dấu lỗi trước khi mở khóa ngăn cấp pin mới.

![Hình 7. Biểu đồ Activity quy trình Đổi pin tự động QR/RFID và Kiểm định BMS pin trả lại](report_assets/diagrams/fig07_act_swap.png)

*Hình 7. Biểu đồ Activity quy trình Đổi pin tự động QR/RFID và Kiểm định BMS pin trả lại*

```mermaid
flowchart TD
  S((Bắt đầu)) --> I[Quét QR / Quẹt RFID]
  I --> C1{ONLINE, ví >= 10k, có EMPTY & READY?}
  C1 -->|Không| ERR[Trả lỗi 400/409] --> End((Kết thúc))
  C1 -->|Đủ điều kiện| RES[Giữ chỗ 2 ngăn RESERVED, UNLOCK ngăn trả]
  RES --> RET[Đặt pin cũ & đóng cửa]
  RET --> BMS{BMS đạt chuẩn T<60°C, ΔV<=120mV, SoH>=75%?}
  BMS -->|Lỗi BMS| Q[QUARANTINE / FAULT + Alert] --> DISP
  BMS -->|Đạt chuẩn| CHG[CHARGING / READY + Bật sạc] --> DISP
  DISP[LOCK ngăn trả, UNLOCK ngăn cấp] --> PAY[Tính ΔWh, trừ ví, COMPLETED] --> End
```


### 3.4.3. Quy trình Nạp ví, Áp mã ưu đãi và Thanh toán tự động theo kWh

Đối với thao tác nạp ví, người dùng chọn kênh thanh toán và nhập số tiền trong giới hạn từ 1 đồng đến 50.000.000 đồng để cộng vào số dư ví. Đối với thanh toán đổi pin, hệ thống tính lượng điện năng chênh lệch dựa trên phần trăm dung lượng pin nhận và pin trả, quy đổi sang phí dịch vụ làm tròn đến hàng trăm đồng, trừ tiếp ưu đãi từ mã giảm giá và mức chiết khấu hạng thành viên rồi thực hiện trừ tiền vào ví.

![Hình 8. Biểu đồ Activity quy trình Nạp ví, Áp mã ưu đãi và Thanh toán tự động theo kWh](report_assets/diagrams/fig08_act_billing.png)

*Hình 8. Biểu đồ Activity quy trình Nạp ví, Áp mã ưu đãi và Thanh toán tự động theo kWh*

```mermaid
flowchart TD
  S((Bắt đầu)) --> C{Loại giao dịch?}
  C -->|Nạp ví| T1[Kiểm tra 1..50.000.000đ] --> T2[Cộng ví + ghi TOPUP] --> End((Kết thúc))
  C -->|Đổi pin| P1[Tính ΔWh & Phí gốc làm tròn 100đ]
  P1 --> P2[Trừ Voucher + Hạng 0..15%]
  P2 --> BAL{Ví >= phí cuối?}
  BAL -->|Không| E1[400 INSUFFICIENT_BALANCE] --> T1
  BAL -->|Đủ| P3[Trừ ví nguyên tử + SWAP_PAYMENT + Điểm] --> End
```


### 3.4.4. Quy trình Thu nhận Telemetry và Chống cháy nổ 2 lớp (Edge Fail-Safe + Cloud BMS)

Quy trình giám sát an toàn được chia thành hai lớp độc lập. Ở lớp thiết bị biên, bộ điều khiển tủ đọc cảm biến nhiệt độ, khói và thông số BMS mỗi chu kỳ; nếu phát hiện nhiệt độ từ 60°C hoặc khói từ 380 ppm trở lên, tủ tự ngắt toàn bộ relay sạc và bật quạt, dập cháy, còi ngay cả khi mất WiFi. Khi có kết nối mạng, dữ liệu được gửi về máy chủ để tiếp tục đánh giá chi tiết từng ngăn, chống sinh trùng lặp cảnh báo và đồng bộ trạng thái lên màn hình quản trị.

![Hình 9. Biểu đồ Activity quy trình Thu nhận Telemetry và Chống cháy nổ 2 lớp (Edge Fail-Safe + Cloud BMS)](report_assets/diagrams/fig09_act_safety_2layer.png)

*Hình 9. Biểu đồ Activity quy trình Thu nhận Telemetry và Chống cháy nổ 2 lớp (Edge Fail-Safe + Cloud BMS)*

```mermaid
flowchart TD
  subgraph L1["Lớp 1 - Thiết bị biên ESP32"]
    S((Bắt đầu)) --> R1[Đọc DHT22, MQ-2, CAN BMS]
    R1 --> D1{T >= 60°C hoặc Khói >= 380ppm?}
    D1 -->|Nguy hiểm| EFS[Ngắt 6 sạc, Quạt+Dập cháy+Còi ON, QUARANTINE]
    D1 -->|An toàn| W{Có WiFi?}
    EFS --> W
    W -->|Mất mạng| LOC[Lưu Serial Log tại chỗ] --> End((Kết thúc))
  end
  subgraph L2["Lớp 2 - Server BMSSafetyEngine"]
    W -->|Có WiFi| T2[POST /api/iot/telemetry]
    T2 --> D2{Vượt ngưỡng / Lỗi BMS?}
    D2 -->|Có| AL[EMERGENCY/FAULT, Dedup Alert, Lệnh PENDING] --> SSE
    D2 -->|Không| SSE[Phát SSE telemetry & alert] --> End
  end
```


### 3.4.5. Quy trình Xử lý Cảnh báo và Bảo trì Trạm

Khi có cảnh báo vượt ngưỡng hoặc khi quản trị viên mở phiên bảo trì trạm, hệ thống lưu lại danh sách các bước cần kiểm tra và phát thông báo tới khách hàng nếu sự cố ảnh hưởng đến việc đổi pin. Quản trị viên có thể tự xác nhận hoàn thành từng bước theo trình tự hoặc bật chế độ tự động kiểm tra để tiến trình nền đối chiếu điều kiện an toàn vật lý định kỳ mỗi 3 giây cho đến khi trạm khôi phục bình thường.

![Hình 10. Biểu đồ Activity quy trình Xử lý Cảnh báo và Bảo trì Trạm](report_assets/diagrams/fig10_act_incident.png)

*Hình 10. Biểu đồ Activity quy trình Xử lý Cảnh báo và Bảo trì Trạm*

```mermaid
flowchart TD
  S((Bắt đầu)) --> A[Quản trị viên mở hồ sơ bảo trì / xử lý cảnh báo]
  A --> B[Ghi nhận bước kiểm tra + Phát thông báo trạm]
  B --> M{Chế độ theo dõi?}
  M -->|Thủ công| M1[Xác nhận từng bước kiểm tra]
  M -->|Tự động| A1[Tiến trình nền kiểm tra mỗi 3s]
  M1 & A1 --> G{Nhiệt độ, khói và kết nối đạt chuẩn?}
  G -->|Chưa đạt| W[Tiếp tục chờ hoặc báo 409] --> M
  G -->|Đạt| D[Đóng hồ sơ RESOLVED & Khôi phục trạm] --> N[Kết thúc thông báo & Phát SSE] --> End((Kết thúc))
```


### 3.4.6. Quy trình Điều khiển từ xa, Khóa liên động an toàn và Đặt lại báo động

Khi quản trị viên gửi lệnh điều khiển từ màn hình quản trị, dịch vụ xử lý sẽ kiểm tra tham số hợp lệ như số thứ tự ngăn từ 1 đến 6 hoặc dòng sạc từ 2,0 A đến 25,0 A. Riêng với thao tác bật sạc, hệ thống áp dụng khóa liên động an toàn để từ chối nếu ngăn đang trống, đang lỗi BMS hoặc tủ đang ở trạng thái khẩn cấp. Các lệnh hợp lệ được ghi vào hàng đợi để tủ phần cứng thực thi và phản hồi xác nhận.

![Hình 11. Biểu đồ Activity quy trình Điều khiển từ xa, Khóa liên động an toàn và Đặt lại báo động](report_assets/diagrams/fig11_act_control_reset.png)

*Hình 11. Biểu đồ Activity quy trình Điều khiển từ xa, Khóa liên động an toàn và Đặt lại báo động*

```mermaid
flowchart TD
  S((Bắt đầu)) --> C[Admin gửi /api/stations/code/control]
  C --> T{Nhóm lệnh?}
  T -->|Bật sạc| CHK{EMERGENCY hoặc ngăn trống/lỗi?}
  CHK -->|Vi phạm| BLK[Chặn 409 SAFETY_INTERLOCK] --> End((Kết thúc))
  CHK -->|An toàn| EXE
  T -->|Chỉnh dòng / Quạt / Còi / Sửa| EXE[Ghi commands PENDING + DB + Audit]
  T -->|RESET_ALARM| EXE
  EXE --> ACK[Tầng 1 thực thi & ACKED] --> End
```


## 3.5. Biểu đồ Sequence

Các biểu đồ Sequence minh họa trình tự trao đổi thông điệp giữa giao diện người dùng hoặc tủ phần cứng, tầng tiếp nhận API, các dịch vụ nghiệp vụ và tầng truy xuất dữ liệu:


### 3.5.1. Biểu đồ Sequence: Chức năng Đăng nhập, OTP SMS và Xác thực sinh trắc học

Biểu đồ minh họa trình tự trao đổi dữ liệu giữa giao diện người dùng, tầng tiếp nhận API xác thực, dịch vụ kiểm tra mật khẩu và mã băm, cùng tầng truy cập bảng tài khoản người dùng trên SQLite cho ba phương thức đăng nhập.

![Hình 12. Biểu đồ Sequence chức năng Đăng nhập, OTP SMS và Xác thực sinh trắc học](report_assets/diagrams/fig12_seq_auth.png)

*Hình 12. Biểu đồ Sequence chức năng Đăng nhập, OTP SMS và Xác thực sinh trắc học*

```mermaid
sequenceDiagram
  actor UI as Client SPA
  participant EP as AuthEndpoints
  participant SVC as AuthService
  participant SEC as CryptoHelper
  participant REPO as UserRepository
  UI->>EP: POST /api/auth/login (identifier, password)
  EP->>SVC: Login(identifier, password)
  SVC->>REPO: GetByIdentifier()
  REPO-->>SVC: UserRow (password_hash, role)
  SVC->>SEC: VerifyPassword(PBKDF2) & SignPayload(HMAC)
  alt Sai mật khẩu
    SVC-->>EP: 401 INVALID_CREDENTIALS
  else Hợp lệ
    EP-->>UI: 200 OK {token, user}
  end
  UI->>EP: POST /api/auth/otp/request & /verify
  EP-->>UI: 200 OK {token (amr=SMS_OTP)}
  UI->>EP: POST /api/auth/biometric/login
  EP-->>UI: 200 OK {token (amr=BIOMETRIC)}
```


### 3.5.2. Biểu đồ Sequence: Chức năng Đổi pin tự động QR / RFID và Thanh toán theo kWh

Biểu đồ mô tả sự phối hợp giữa ứng dụng hoặc tủ phần cứng với các lớp xử lý đổi pin phía máy chủ qua ba giai đoạn: khởi tạo và giữ chỗ hai ngăn, kiểm định BMS khi khách trả pin cũ, và mở ngăn cấp pin đầy kèm trừ tiền ví theo lượng điện năng chênh lệch.

![Hình 13. Biểu đồ Sequence chức năng Đổi pin tự động QR/RFID và Thanh toán theo kWh](report_assets/diagrams/fig13_seq_swap.png)

*Hình 13. Biểu đồ Sequence chức năng Đổi pin tự động QR/RFID và Thanh toán theo kWh*

```mermaid
sequenceDiagram
  participant UI as Client / ESP32
  participant EP as SwapEndpoints
  participant SVC as SwapPaymentService
  participant SREPO as StationSlotRepo
  participant TREPO as SwapPaymentRepo
  participant SSE as SseBroker
  UI->>EP: POST /api/swaps/initiate (QR/RFID)
  EP->>SVC: InitiateSwap()
  SVC->>SREPO: FindEmptySlot & FindBestReadySlot
  SVC->>TREPO: CreateSwapSession + Reserve 2 slots
  SVC->>SSE: Publish(swap_update, command)
  EP-->>UI: 201 Created {session}
  UI->>EP: POST /api/swaps/{id}/return (BMS)
  SVC->>SSE: Publish(DISPENSING)
  UI->>EP: POST /api/swaps/{id}/dispense
  SVC->>TREPO: RunInTransaction (trừ ví, SWAP_PAYMENT)
  SVC->>SSE: Publish(payment, COMPLETED)
  EP-->>UI: 200 OK {swap, fee_vnd}
```


### 3.5.3. Biểu đồ Sequence: Thu nhận Telemetry và Kích hoạt chống cháy nổ 2 lớp

Biểu đồ trình bày chu trình đồng bộ định kỳ từ tủ đổi pin về máy chủ, bao gồm bước tự bảo vệ tại chỗ, kiểm tra tránh ghi đè dữ liệu cũ khi đang đặt lại báo động, đánh giá luật an toàn BMS và trả danh sách lệnh điều khiển xuống lại thiết bị.

![Hình 14. Biểu đồ Sequence chức năng Thu nhận Telemetry và Kích hoạt chống cháy nổ 2 lớp](report_assets/diagrams/fig14_seq_telemetry_fire.png)

*Hình 14. Biểu đồ Sequence chức năng Thu nhận Telemetry và Kích hoạt chống cháy nổ 2 lớp*

```mermaid
sequenceDiagram
  participant HW as VirtualStation
  participant GW as DirectStationGateway
  participant IOT as IoTService
  participant BMS as BmsSafetyEngine
  participant AREPO as AlertCommandRepo
  participant SSE as SseBroker
  HW->>HW: StepPhysics (Edge Fail-Safe >=60C/380ppm)
  HW->>GW: SyncWithBackend()
  GW->>IOT: IngestTelemetry()
  IOT->>BMS: EvaluateStationTelemetry()
  alt Ngưỡng CRITICAL
    BMS->>AREPO: RaiseDedupAlert + QUARANTINE + Commands
  end
  IOT->>SSE: Publish(telemetry, alert)
  IOT-->>GW: commands [PENDING]
  GW-->>HW: ApplyCommands & ACK
```


### 3.5.4. Biểu đồ Sequence: Điều khiển phần cứng từ xa và Khóa liên động an toàn

Biểu đồ thể hiện luồng xử lý khi quản trị viên gửi lệnh điều khiển ngăn tủ hoặc dòng sạc, kiểm tra điều kiện khóa liên động, lưu lệnh xuống cơ sở dữ liệu kèm nhật ký kiểm vết và đồng bộ xuống phần cứng.

![Hình 15. Biểu đồ Sequence chức năng Điều khiển phần cứng từ xa và Khóa liên động an toàn](report_assets/diagrams/fig15_seq_remote_control.png)

*Hình 15. Biểu đồ Sequence chức năng Điều khiển phần cứng từ xa và Khóa liên động an toàn*

```mermaid
sequenceDiagram
  actor ADM as Admin NOC
  participant EP as StationSafetyEndpoints
  participant IOT as IoTService
  participant SREPO as StationSlotRepo
  participant AREPO as AlertCommandRepo
  participant SIM as HardwareSimCluster
  ADM->>EP: POST /api/stations/{code}/control
  EP->>IOT: AdminControlStation()
  IOT->>SREPO: Đọc trạng thái Station & Slot
  alt Vi phạm Safety Interlock
    IOT-->>EP: 409 SAFETY_INTERLOCK
  else Hợp lệ
    IOT->>SREPO: Cập nhật Station / Slot
    IOT->>AREPO: CreateCommand + AddAuditLog
    IOT->>SIM: Đồng bộ nhịp tiếp theo
    EP-->>ADM: 200 OK {station, command}
  end
```


### 3.5.5. Biểu đồ Sequence: Quản lý Cảnh báo, Bảo trì và Tự động kiểm tra khôi phục

Biểu đồ minh họa quá trình quản trị viên ghi nhận hồ sơ xử lý bảo trì hoặc sự cố và cách tiến trình nền theo dõi điều kiện nhiệt độ, khói và kết nối mạng mỗi 3 giây trước khi đóng thông báo cho khách hàng.

![Hình 16. Biểu đồ Sequence chức năng Quản lý Cảnh báo, Bảo trì và Tự động kiểm tra khôi phục](report_assets/diagrams/fig16_seq_incident.png)

*Hình 16. Biểu đồ Sequence chức năng Quản lý Cảnh báo, Bảo trì và Tự động kiểm tra khôi phục*

```mermaid
sequenceDiagram
  actor ADM as Admin
  participant EP as StationSafetyEndpoints
  participant INC as IncidentService
  participant IOT as IoTService
  participant IREPO as IncidentRepo
  participant BG as BackgroundChecker (3s)
  ADM->>EP: Ghi nhận bảo trì / xử lý cảnh báo trạm
  EP->>INC: StartIncidentOrMaintenance()
  INC->>IOT: Gửi lệnh bảo vệ ngăn / đặt bảo trì
  INC->>IREPO: Lưu Incident + Notice khách hàng
  EP-->>ADM: 200 OK {incident, notice}
  loop Mỗi 3 giây (nếu bật theo dõi tự động)
    BG->>INC: Tick()
    INC->>INC: Kiểm tra nhiệt độ, khói và kết nối
    INC->>IOT: Mở khóa / Đặt lại trạng thái bình thường
    INC->>IREPO: Đóng Incident RESOLVED + Kết thúc Notice
  end
```


### 3.5.6. Biểu đồ Sequence: Nạp ví, Quản lý Ưu đãi và Thống kê Doanh thu NOC

Biểu đồ trình bày các tương tác giao dịch nạp tiền ví điện tử, phát hành mã giảm giá mới, truy vấn thống kê quãng đường xanh của khách hàng và tổng hợp báo cáo doanh thu cho quản trị viên.

![Hình 17. Biểu đồ Sequence chức năng Nạp ví, Quản lý Ưu đãi và Thống kê Doanh thu NOC](report_assets/diagrams/fig17_seq_wallet_noc.png)

*Hình 17. Biểu đồ Sequence chức năng Nạp ví, Quản lý Ưu đãi và Thống kê Doanh thu NOC*

```mermaid
sequenceDiagram
  actor USR as Khách / Admin
  participant EP as SwapWallet & EngagementEP
  participant PSVC as SwapPaymentService
  participant PREPO as SwapPaymentRepo
  participant IREPO as IncidentRepo
  participant DB as SqliteDatabase
  USR->>EP: POST /api/wallet/topup
  EP->>PSVC: TopupWallet()
  PSVC->>DB: RunInTransaction (+balance, TOPUP)
  EP-->>USR: 200 OK {wallet_balance_vnd}
  USR->>EP: POST /api/promos
  EP->>IREPO: UpsertPromo() + SSE promos
  USR->>EP: GET /api/admin/overview
  EP->>PREPO: Tổng doanh thu + ListRidersWithStats
  EP-->>USR: 200 OK {total_revenue_vnd, riders}
```


## 3.6. Biểu đồ Class


### 3.6.1. Biểu đồ lớp các Thực thể dữ liệu và Miền nghiệp vụ

Biểu đồ thể hiện các lớp thực thể chính trong hệ thống gồm người dùng, trạm đổi pin, ngăn tủ, viên pin, phiên đổi pin, giao dịch ví, quy tắc an toàn, cảnh báo, lệnh điều khiển và thiết bị sinh trắc học cùng các thuộc tính và quan hệ kết nối.

![Hình 18. Biểu đồ lớp các Thực thể dữ liệu và Miền nghiệp vụ SmartSwapEV](report_assets/diagrams/fig18_class_entities.png)

*Hình 18. Biểu đồ lớp các Thực thể dữ liệu và Miền nghiệp vụ SmartSwapEV*

```mermaid
classDiagram
  User "1" -- "*" SwapSession
  SwapSession "1" -- "0..1" Transaction
  User "1" -- "*" BiometricCredential
  Station "1" *-- "6" Slot
  Slot "0..1" -- "0..1" Battery
  Station "1" -- "1" SafetyRule
  Station "1" -- "*" Alert
  Station "1" -- "*" DeviceCommand
  Station "1" -- "*" Incident
```


### 3.6.2. Biểu đồ lớp Kiến trúc phân lớp 3 tầng (.NET 10)

Biểu đồ mô tả cách phân tách phụ thuộc một chiều giữa giao diện ứng dụng và các endpoint API ở tầng trên, khối mô phỏng phần cứng giao tiếp qua cổng kết nối trung gian, tầng dịch vụ nghiệp vụ ở giữa và tầng truy cập cơ sở dữ liệu SQLite ở dưới cùng.

![Hình 19. Biểu đồ lớp Kiến trúc phân lớp 3 tầng và Clean Layering (.NET 10)](report_assets/diagrams/fig19_class_layered.png)

*Hình 19. Biểu đồ lớp Kiến trúc phân lớp 3 tầng và Clean Layering (.NET 10)*

```mermaid
classDiagram
  class EndpointsAndSPA
  class HardwareSimCluster
  class CoreServices
  class IStationGateway
  class Repositories
  class InfrastructureWAL
  EndpointsAndSPA ..> CoreServices
  HardwareSimCluster ..> IStationGateway
  IStationGateway ..> CoreServices
  CoreServices ..> Repositories
  Repositories ..> InfrastructureWAL
```


### 3.6.3. Biểu đồ quan hệ kiến trúc các lớp chức năng chi tiết

Biểu đồ trình bày mối liên kết cụ thể giữa từng nhóm endpoint xử lý yêu cầu HTTP, các dịch vụ chạy nền, năm dịch vụ nghiệp vụ chính kết hợp bộ kiểm tra an toàn BMS và sáu lớp truy xuất dữ liệu tương ứng.

![Hình 20. Biểu đồ quan hệ kiến trúc các lớp Endpoint – Service – Repository – HostedService](report_assets/diagrams/fig20_class_modules.png)

*Hình 20. Biểu đồ quan hệ kiến trúc các lớp Endpoint – Service – Repository – HostedService*

```mermaid
classDiagram
  AuthAndEngagementEP ..> AuthService
  SwapWalletEndpoints ..> SwapPaymentService
  StationSafetyEndpoints ..> IncidentService
  IoTAndStreamEndpoints ..> IoTService
  HostedServices ..> SwapPaymentService
  HostedServices ..> IncidentService
  HostedServices ..> IoTService
  IoTService ..> BmsSafetyEngine
  AuthService ..> UserRepository
  SwapPaymentService ..> SwapPaymentRepo
  IncidentService ..> IncidentRepository
  IoTService ..> StationSlotRepo
  BmsSafetyEngine ..> AlertCmdAndBatteryRepo
```


# CHƯƠNG 4. THIẾT KẾ CƠ SỞ DỮ LIỆU


## 4.1. Mô hình dữ liệu (ERD - Entity Relationship Diagram)


### 4.1.1. Các thực thể chính

- Người dùng (users): Lưu tài khoản Quản trị viên và Khách hàng, mật khẩu băm PBKDF2-SHA256, mã thẻ RFID, email, số điện thoại, biển số xe và số dư ví.
- Trạm đổi pin (stations): Lưu mã trạm, tên trạm, địa chỉ, tọa độ bản đồ, khóa xác thực Tầng 1, trạng thái hoạt động, nhiệt độ tủ, nồng độ khói, dòng sạc tối đa và trạng thái quạt, dập cháy, còi.
- Ngăn tủ (slots): Lưu thông tin 6 ngăn tại mỗi trạm gồm trạng thái ngăn, khóa chốt solenoid, cửa ngăn, trạng thái relay sạc, nhiệt độ ngăn và mã viên pin đang nằm trong ngăn.
- Đội pin (batteries): Lưu các khối pin LFP-60V30Ah (1800 Wh) với thông số BMS (SoC, SoH, điện áp, dòng điện, nhiệt độ, độ lệch cell, chu kỳ sạc) và nơi đang giữ pin.
- Lịch sử Telemetry (bms_telemetry): Lưu chuỗi dữ liệu đo từ cảm biến tủ và BMS từng ngăn theo thời gian (tự động giữ tối đa 1.200 bản ghi mới nhất cho mỗi trạm).
- Phiên đổi pin (swap_sessions): Ghi nhận vòng đời một lượt đổi pin từ lúc giữ chỗ, nhận pin cũ, kiểm tra BMS cho tới khi cấp pin đầy, tính điện năng chênh lệch và thu phí.
- Giao dịch ví (transactions): Lưu lịch sử nạp tiền, thanh toán đổi pin và hoàn tiền kèm số dư ngay sau mỗi giao dịch.
- Quy tắc an toàn và giá cước (safety_rules): Lưu các ngưỡng nhiệt độ, khói, thông số BMS và đơn giá đổi pin áp dụng riêng cho từng trạm.
- Cảnh báo và lệnh điều khiển (alerts, commands): Lưu danh sách cảnh báo an toàn từ lúc phát sinh đến khi xử lý xong, cùng hàng đợi lệnh gửi xuống tủ phần cứng.
- Sự cố và thông báo (incidents, notices): Lưu danh sách bước xử lý sự cố hoặc bảo trì trạm và các thông báo hiển thị trên ứng dụng khách hàng.
- Thiết bị sinh trắc học và nhật ký kiểm vết (biometric_credentials, audit_logs): Lưu mã băm khóa thiết bị đăng nhập vân tay và nhật ký các thao tác quan trọng.
- Đánh giá, ưu đãi, điểm thưởng và cấu hình (feedback, promos, user_loyalty, app_settings): Lưu góp ý khách hàng, mã giảm giá, điểm tích lũy cá nhân và cấu hình chung của hệ thống.


### 4.1.2. Sơ đồ thực thể liên kết

![Hình 21. Sơ đồ thực thể liên kết (ERD) đầy đủ 18 bảng của hệ thống SmartSwapEV](report_assets/diagrams/fig21_erd_full.png)

*Hình 21. Sơ đồ thực thể liên kết (ERD) đầy đủ 18 bảng của hệ thống SmartSwapEV*

```mermaid
erDiagram
  users ||--o{ swap_sessions : thuc_hien
  users ||--o{ transactions : so_huu
  users ||--o{ biometric_credentials : dang_ky
  users ||--o| user_loyalty : tich_diem
  users ||--o| feedback : danh_gia
  users ||--o{ audit_logs : thao_tac
  stations ||--|{ slots : gom_6_ngan
  stations ||--|| safety_rules : ap_dung
  stations ||--o{ bms_telemetry : ghi_nhan
  stations ||--o{ alerts : phat_sinh
  stations ||--o{ commands : nhan_lenh
  stations ||--o{ incidents : xu_ly
  slots ||--o| batteries : chua_pin
  swap_sessions ||--o{ transactions : thanh_toan
```


### 4.1.3. Mô tả các mối quan hệ quan trọng

**1. Quan hệ 1 - 1:** Mỗi trạm đổi pin (stations) liên kết với đúng một cấu hình ngưỡng an toàn và đơn giá (safety_rules). Mỗi người dùng (users) có tối đa một hồ sơ điểm thưởng (user_loyalty). Tại một thời điểm, mỗi ngăn tủ (slots) chứa tối đa một viên pin (batteries).

**2. Quan hệ 1 - N:** Một trạm quản lý 6 ngăn tủ, nhiều bản ghi cảm biến (bms_telemetry), nhiều cảnh báo (alerts), nhiều lệnh điều khiển (commands) và nhiều hồ sơ sự cố (incidents). Một tài khoản người dùng có thể thực hiện nhiều phiên đổi pin, nhiều giao dịch ví, nhiều thiết bị sinh trắc học và nhiều dòng nhật ký.

**3. Quan hệ thông qua thực thể trung gian:** Liên kết giữa người dùng, trạm, hai ngăn tủ và hai viên pin trong một lượt đổi được lưu thông qua bảng swap_sessions để dễ dàng truy vết lịch sử.

**4. Ràng buộc xóa tham chiếu:** Khi xóa người dùng hoặc trạm, các bảng phụ thuộc trực tiếp tự động xóa theo (ON DELETE CASCADE), còn các khóa ngoại phục vụ lưu vết lịch sử sử dụng ON DELETE SET NULL.


## 4.2. Thiết kế các bảng dữ liệu


### 4.2.1. Chuyển mô hình thực thể liên kết sang mô hình quan hệ

Từ sơ đồ thực thể liên kết ở mục 4.1, hệ thống cơ sở dữ liệu trên SQLite được ánh xạ thành 18 bảng quan hệ như trình bày tại Bảng 7:

**Bảng 7. Chuyển mô hình thực thể liên kết sang mô hình quan hệ (18 bảng)**

| Nhóm 1 | Nhóm 2 | Nhóm 3 |
| --- | --- | --- |
| **1. users:**<br>- id (PK)<br>- username (UK)<br>- password_hash<br>- full_name<br>- role<br>- rfid_uid (UK)<br>- email (UK)<br>- phone (UK)<br>- vehicle_plate<br>- wallet_balance_vnd<br>- created_at | **2. stations:**<br>- id (PK)<br>- station_code (UK)<br>- name<br>- address<br>- lat, lng<br>- api_key<br>- status<br>- cabinet_temp_c<br>- smoke_ppm<br>- fan_on, fire_suppression_on, buzzer_on<br>- max_charge_current_a<br>- last_seen_at, created_at | **3. batteries:**<br>- id (PK)<br>- battery_uid (UK)<br>- model_code<br>- capacity_wh<br>- nominal_voltage_v<br>- soc, soh<br>- voltage_v, current_a<br>- temp_c, cell_delta_mv<br>- cycle_count<br>- bms_status<br>- holder_type<br>- holder_user_id (FK)<br>- updated_at |
| **4. slots:**<br>- id (PK)<br>- station_id (FK)<br>- slot_number (1..6)<br>- status<br>- lock_engaged<br>- door_closed<br>- charger_on<br>- slot_temp_c<br>- battery_id (FK, UK)<br>- reserved_for_session_id<br>- updated_at | **5. bms_telemetry:**<br>- id (PK)<br>- station_id (FK)<br>- slot_id (FK)<br>- battery_id (FK)<br>- cabinet_temp_c<br>- smoke_ppm<br>- slot_temp_c<br>- soc, soh<br>- voltage_v, current_a<br>- cell_delta_mv<br>- recorded_at | **6. swap_sessions:**<br>- id (PK)<br>- session_code (UK)<br>- user_id (FK)<br>- station_id (FK)<br>- auth_method, qr_token<br>- state<br>- return_slot_id (FK)<br>- dispense_slot_id (FK)<br>- returned_battery_id (FK)<br>- dispensed_battery_id (FK)<br>- return_soc, dispense_soc<br>- energy_delta_wh, fee_vnd<br>- created_at, updated_at, completed_at |
| **7. transactions:**<br>- id (PK)<br>- tx_code (UK)<br>- user_id (FK)<br>- swap_session_id (FK)<br>- tx_type<br>- amount_vnd<br>- balance_after_vnd<br>- payment_method<br>- description<br>- created_at | **8. safety_rules:**<br>- id (PK)<br>- station_id (FK, UK)<br>- max_temp_warn<br>- max_temp_crit<br>- max_smoke_warn<br>- max_smoke_crit<br>- min_soh_healthy<br>- max_cell_delta_mv<br>- min_soc_ready<br>- swap_base_fee_vnd<br>- price_per_kwh_vnd<br>- updated_at | **9. alerts:**<br>- id (PK)<br>- station_id (FK)<br>- slot_id (FK)<br>- battery_id (FK)<br>- alert_type<br>- severity, status<br>- message<br>- metric_value, threshold_value<br>- acknowledged_by (FK), acknowledged_at<br>- resolved_by (FK), resolved_at<br>- created_at |
| **10. commands:**<br>- id (PK)<br>- station_id (FK)<br>- slot_number<br>- command_type<br>- payload_json<br>- status<br>- issued_by<br>- ack_detail<br>- created_at<br>- acked_at | **11. incidents:**<br>- id (PK)<br>- station_id (FK)<br>- playbook_id<br>- title, severity<br>- slot_number<br>- alert_id<br>- status, auto_mode<br>- steps_json<br>- log_json<br>- created_at, resolved_at | **12. feedback:**<br>- id (PK)<br>- user_id (FK)<br>- rating (1..5)<br>- category<br>- comment<br>- created_at |
| **13. notices:**<br>- id (PK)<br>- station_code<br>- level<br>- title<br>- message<br>- source<br>- incident_id<br>- active<br>- created_by<br>- created_at, ended_at | **14. app_settings:**<br>- key (PK)<br>- value | **15. biometric_credentials:**<br>- id (PK)<br>- user_id (FK)<br>- credential_id (UK)<br>- device_name<br>- method<br>- secret_hash<br>- created_at, last_used_at |
| **16. audit_logs:**<br>- id (PK)<br>- actor_user_id (FK)<br>- actor_username<br>- action<br>- target_type<br>- target_id<br>- detail_json<br>- created_at | **17. promos:**<br>- code (PK)<br>- title<br>- description<br>- promo_type<br>- value<br>- max_discount_vnd<br>- tag<br>- builtin<br>- created_at | **18. user_loyalty:**<br>- user_id (PK, FK)<br>- state_json<br>- updated_at |


### 4.2.2. Chuẩn hóa dữ liệu về dạng chuẩn 3NF

Tất cả 18 bảng đều được kiểm tra phụ thuộc hàm để loại bỏ phụ thuộc bộ phận và phụ thuộc bắc cầu, đảm bảo đạt dạng chuẩn 3NF (Bảng 8 đến Bảng 25):

**Bảng 8. Chuẩn hóa quan hệ users (Người dùng)**

| Quy tắc nghiệp vụ | Phụ thuộc hàm |
| --- | --- |
| - Mỗi người dùng được xác định duy nhất bởi khóa chính id.<br>- Các thuộc tính hồ sơ (họ tên, vai trò, biển số xe, số dư ví, mật khẩu băm) đều mang giá trị đơn trị và phụ thuộc trực tiếp vào khóa chính id. | `id → (username, password_hash, full_name, role, rfid_uid, email, phone, vehicle_plate, wallet_balance_vnd, created_at)` |

> **Kết luận:** Khóa chính là `id`. Quan hệ `users (Người dùng)` đã ở dạng chuẩn 3NF.

**Bảng 9. Chuẩn hóa quan hệ stations (Trạm đổi pin)**

| Quy tắc nghiệp vụ | Phụ thuộc hàm |
| --- | --- |
| - Mỗi trạm đổi pin được định danh duy nhất bởi khóa chính id và mã trạm station_code.<br>- Tên, địa chỉ, tọa độ và trạng thái vận hành của tủ chỉ phụ thuộc trực tiếp vào id của trạm đó. | `id → (station_code, name, address, lat, lng, api_key, status, cabinet_temp_c, smoke_ppm, fan_on, fire_suppression_on, buzzer_on, max_charge_current_a, last_seen_at, created_at)` |

> **Kết luận:** Khóa chính là `id`. Quan hệ `stations (Trạm đổi pin)` đã ở dạng chuẩn 3NF.

**Bảng 10. Chuẩn hóa quan hệ batteries (Đội pin LFP)**

| Quy tắc nghiệp vụ | Phụ thuộc hàm |
| --- | --- |
| - Mỗi khối pin có khóa chính id và mã định danh battery_uid duy nhất.<br>- Dung lượng, điện áp danh định, thông số BMS và nơi đang giữ pin đều phụ thuộc trực tiếp vào id viên pin. | `id → (battery_uid, model_code, capacity_wh, nominal_voltage_v, soc, soh, voltage_v, current_a, temp_c, cell_delta_mv, cycle_count, bms_status, holder_type, holder_user_id, updated_at)` |

> **Kết luận:** Khóa chính là `id`. Quan hệ `batteries (Đội pin LFP)` đã ở dạng chuẩn 3NF.

**Bảng 11. Chuẩn hóa quan hệ slots (Ngăn tủ đổi pin)**

| Quy tắc nghiệp vụ | Phụ thuộc hàm |
| --- | --- |
| - Mỗi ngăn tủ xác định bằng khóa chính id (kết hợp cặp duy nhất station_id và slot_number).<br>- Trạng thái cửa, khóa solenoid, relay sạc, nhiệt độ ngăn và khóa ngoại battery_id phụ thuộc hoàn toàn vào id ngăn tủ. | `id → (station_id, slot_number, status, lock_engaged, door_closed, charger_on, slot_temp_c, battery_id, reserved_for_session_id, updated_at)` |

> **Kết luận:** Khóa chính là `id`. Quan hệ `slots (Ngăn tủ đổi pin)` đã ở dạng chuẩn 3NF.

**Bảng 12. Chuẩn hóa quan hệ bms_telemetry (Chuỗi thời gian Telemetry)**

| Quy tắc nghiệp vụ | Phụ thuộc hàm |
| --- | --- |
| - Mỗi mẫu đo cảm biến tại một thời điểm có khóa chính tự tăng id.<br>- Các giá trị đo nhiệt độ tủ, khói, nhiệt độ ngăn và thông số pin tại thời điểm đo phụ thuộc trực tiếp vào id bản ghi. | `id → (station_id, slot_id, battery_id, cabinet_temp_c, smoke_ppm, slot_temp_c, soc, soh, voltage_v, current_a, cell_delta_mv, recorded_at)` |

> **Kết luận:** Khóa chính là `id`. Quan hệ `bms_telemetry (Chuỗi thời gian Telemetry)` đã ở dạng chuẩn 3NF.

**Bảng 13. Chuẩn hóa quan hệ swap_sessions (Phiên đổi pin)**

| Quy tắc nghiệp vụ | Phụ thuộc hàm |
| --- | --- |
| - Mỗi phiên đổi pin xác định duy nhất bởi khóa chính id và mã phiên session_code.<br>- Các tham chiếu tới khách hàng, trạm, ngăn tủ, pin và số liệu SoC, điện năng, phí thanh toán chỉ phụ thuộc vào id phiên. | `id → (session_code, user_id, station_id, auth_method, qr_token, state, return_slot_id, dispense_slot_id, returned_battery_id, dispensed_battery_id, return_soc, dispense_soc, energy_delta_wh, fee_vnd, created_at, updated_at, completed_at)` |

> **Kết luận:** Khóa chính là `id`. Quan hệ `swap_sessions (Phiên đổi pin)` đã ở dạng chuẩn 3NF.

**Bảng 14. Chuẩn hóa quan hệ transactions (Giao dịch ví điện tử)**

| Quy tắc nghiệp vụ | Phụ thuộc hàm |
| --- | --- |
| - Mỗi giao dịch có khóa chính id và mã giao dịch tx_code duy nhất.<br>- Loại giao dịch, số tiền, số dư sau giao dịch, kênh thanh toán và mô tả đều phụ thuộc hoàn toàn vào id. | `id → (tx_code, user_id, swap_session_id, tx_type, amount_vnd, balance_after_vnd, payment_method, description, created_at)` |

> **Kết luận:** Khóa chính là `id`. Quan hệ `transactions (Giao dịch ví điện tử)` đã ở dạng chuẩn 3NF.

**Bảng 15. Chuẩn hóa quan hệ safety_rules (Ngưỡng an toàn & Giá cước)**

| Quy tắc nghiệp vụ | Phụ thuộc hàm |
| --- | --- |
| - Mỗi trạm gắn với một bản ghi quy tắc an toàn và đơn giá qua khóa chính id.<br>- Các ngưỡng nhiệt độ, khói, độ khỏe pin, lệch cell và phí đổi pin đều phụ thuộc trực tiếp vào id. | `id → (station_id, max_temp_warn, max_temp_crit, max_smoke_warn, max_smoke_crit, min_soh_healthy, max_cell_delta_mv, min_soc_ready, swap_base_fee_vnd, price_per_kwh_vnd, updated_at)` |

> **Kết luận:** Khóa chính là `id`. Quan hệ `safety_rules (Ngưỡng an toàn & Giá cước)` đã ở dạng chuẩn 3NF.

**Bảng 16. Chuẩn hóa quan hệ alerts (Cảnh báo an toàn)**

| Quy tắc nghiệp vụ | Phụ thuộc hàm |
| --- | --- |
| - Mỗi cảnh báo có mã định danh id duy nhất.<br>- Loại cảnh báo, mức độ, trạng thái xử lý, thông điệp và người xác nhận/xử lý phụ thuộc hoàn toàn vào id. | `id → (station_id, slot_id, battery_id, alert_type, severity, status, message, metric_value, threshold_value, acknowledged_by, acknowledged_at, resolved_by, resolved_at, created_at)` |

> **Kết luận:** Khóa chính là `id`. Quan hệ `alerts (Cảnh báo an toàn)` đã ở dạng chuẩn 3NF.

**Bảng 17. Chuẩn hóa quan hệ commands (Hàng đợi lệnh điều khiển)**

| Quy tắc nghiệp vụ | Phụ thuộc hàm |
| --- | --- |
| - Mỗi lệnh gửi xuống tủ đổi pin được định danh bởi khóa chính id.<br>- Số ngăn, loại lệnh, tham số JSON, trạng thái thực thi và thời gian xác nhận chỉ phụ thuộc vào id. | `id → (station_id, slot_number, command_type, payload_json, status, issued_by, ack_detail, created_at, acked_at)` |

> **Kết luận:** Khóa chính là `id`. Quan hệ `commands (Hàng đợi lệnh điều khiển)` đã ở dạng chuẩn 3NF.

**Bảng 18. Chuẩn hóa quan hệ incidents (Hồ sơ xử lý sự cố)**

| Quy tắc nghiệp vụ | Phụ thuộc hàm |
| --- | --- |
| - Mỗi hồ sơ xử lý sự cố hoặc bảo trì có khóa chính id duy nhất.<br>- Mã kịch bản, tiêu đề, mức độ, trạng thái, các bước xử lý và nhật ký log phụ thuộc trực tiếp vào id. | `id → (station_id, playbook_id, title, severity, slot_number, alert_id, status, auto_mode, steps_json, log_json, created_at, resolved_at)` |

> **Kết luận:** Khóa chính là `id`. Quan hệ `incidents (Hồ sơ xử lý sự cố)` đã ở dạng chuẩn 3NF.

**Bảng 19. Chuẩn hóa quan hệ feedback (Đánh giá người dùng)**

| Quy tắc nghiệp vụ | Phụ thuộc hàm |
| --- | --- |
| - Mỗi lượt đánh giá của khách hàng được xác định duy nhất bằng khóa chính id.<br>- Khóa ngoại user_id, số sao, phân loại, nhận xét và thời gian gửi chỉ phụ thuộc vào id. | `id → (user_id, rating, category, comment, created_at)` |

> **Kết luận:** Khóa chính là `id`. Quan hệ `feedback (Đánh giá người dùng)` đã ở dạng chuẩn 3NF.

**Bảng 20. Chuẩn hóa quan hệ notices (Thông báo toàn trạm)**

| Quy tắc nghiệp vụ | Phụ thuộc hàm |
| --- | --- |
| - Mỗi thông báo phát tới khách hàng có khóa chính id.<br>- Phạm vi trạm, mức hiển thị, tiêu đề, nội dung, trạng thái hoạt động và mốc thời gian chỉ phụ thuộc vào id. | `id → (station_code, level, title, message, source, incident_id, active, created_by, created_at, ended_at)` |

> **Kết luận:** Khóa chính là `id`. Quan hệ `notices (Thông báo toàn trạm)` đã ở dạng chuẩn 3NF.

**Bảng 21. Chuẩn hóa quan hệ app_settings (Cấu hình hệ thống)**

| Quy tắc nghiệp vụ | Phụ thuộc hàm |
| --- | --- |
| - Mỗi tham số cấu hình lưu dưới dạng cặp khóa và giá trị.<br>- Thuộc tính value phụ thuộc trực tiếp vào khóa chính key. | `key → (value)` |

> **Kết luận:** Khóa chính là `key`. Quan hệ `app_settings (Cấu hình hệ thống)` đã ở dạng chuẩn 3NF.

**Bảng 22. Chuẩn hóa quan hệ biometric_credentials (Thiết bị sinh trắc học)**

| Quy tắc nghiệp vụ | Phụ thuộc hàm |
| --- | --- |
| - Mỗi thiết bị đăng nhập sinh trắc học có khóa chính id và credential_id duy nhất.<br>- Người dùng sở hữu, tên thiết bị, phương thức, mã băm khóa bí mật và mốc thời gian chỉ phụ thuộc vào id. | `id → (user_id, credential_id, device_name, method, secret_hash, created_at, last_used_at)` |

> **Kết luận:** Khóa chính là `id`. Quan hệ `biometric_credentials (Thiết bị sinh trắc học)` đã ở dạng chuẩn 3NF.

**Bảng 23. Chuẩn hóa quan hệ audit_logs (Nhật ký kiểm vết)**

| Quy tắc nghiệp vụ | Phụ thuộc hàm |
| --- | --- |
| - Mỗi dòng nhật ký thao tác hệ thống có khóa chính tự tăng id.<br>- Người thực hiện, tên hành động, đối tượng tác động, chi tiết JSON và thời điểm ghi chỉ phụ thuộc vào id. | `id → (actor_user_id, actor_username, action, target_type, target_id, detail_json, created_at)` |

> **Kết luận:** Khóa chính là `id`. Quan hệ `audit_logs (Nhật ký kiểm vết)` đã ở dạng chuẩn 3NF.

**Bảng 24. Chuẩn hóa quan hệ promos (Mã ưu đãi khuyến mãi)**

| Quy tắc nghiệp vụ | Phụ thuộc hàm |
| --- | --- |
| - Mỗi mã ưu đãi xác định duy nhất bằng khóa chính code.<br>- Tiêu đề, mô tả, loại giảm giá, giá trị giảm, hạn mức tối đa và cờ mặc định chỉ phụ thuộc vào code. | `code → (title, description, promo_type, value, max_discount_vnd, tag, builtin, created_at)` |

> **Kết luận:** Khóa chính là `code`. Quan hệ `promos (Mã ưu đãi khuyến mãi)` đã ở dạng chuẩn 3NF.

**Bảng 25. Chuẩn hóa quan hệ user_loyalty (Điểm thưởng & Tri ân)**

| Quy tắc nghiệp vụ | Phụ thuộc hàm |
| --- | --- |
| - Mỗi khách hàng có một bản ghi trạng thái tích điểm với khóa chính là user_id.<br>- Trạng thái state_json và thời điểm cập nhật phụ thuộc hoàn toàn vào user_id. | `user_id → (state_json, updated_at)` |

> **Kết luận:** Khóa chính là `user_id`. Quan hệ `user_loyalty (Điểm thưởng & Tri ân)` đã ở dạng chuẩn 3NF.


## 4.3. Từ điển dữ liệu

Phần từ điển dữ liệu dưới đây trình bày kiểu dữ liệu, miền giá trị, giá trị mẫu và ràng buộc toàn vẹn của toàn bộ 18 bảng trong hệ thống:


### 1. Bảng users (Người dùng)

| Tên thuộc tính | Kiểu dữ liệu | Chiều dài / Miền | Giá trị mẫu | Mô tả | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| id | INTEGER | 64-bit | 2 | Mã định danh người dùng tự tăng | PK, AUTOINCREMENT |
| username | TEXT | 3..40 ký tự | rider01 | Tên đăng nhập duy nhất | NOT NULL, UNIQUE |
| password_hash | TEXT | 110 ký tự | pbkdf2_sha256$... | Mật khẩu băm PBKDF2-SHA256 (120.000 vòng) | NOT NULL |
| full_name | TEXT | 2..100 ký tự | Nguyễn Minh Khoa | Họ tên đầy đủ của người dùng | NOT NULL |
| role | TEXT | 5 ký tự | RIDER | Vai trò phân quyền (ADMIN hoặc RIDER) | CHECK IN ('ADMIN','RIDER') |
| rfid_uid | TEXT | 8..16 ký tự | A1B2C3D4 | Mã thẻ RFID gắn với tài khoản | UNIQUE |
| email | TEXT | 6..100 ký tự | khoa.nguyen@gmail.com | Địa chỉ Gmail/email không trùng lặp | UNIQUE INDEX |
| phone | TEXT | 10 chữ số | 0912345678 | Số điện thoại chuẩn hóa 0xxxxxxxxx | NOT NULL, UNIQUE INDEX |
| vehicle_plate | TEXT | 0..20 ký tự | 29MD1-568.79 | Biển số xe máy điện | DEFAULT '' |
| wallet_balance_vnd | INTEGER | 0..10^9 | 250000 | Số dư ví điện tử hiện tại (VNĐ) | NOT NULL, DEFAULT 0 |
| created_at | TEXT | ISO-8601 UTC | 2026-12-05T10:00:00Z | Thời điểm tạo tài khoản | NOT NULL |


### 2. Bảng stations (Trạm đổi pin)

| Tên thuộc tính | Kiểu dữ liệu | Chiều dài / Miền | Giá trị mẫu | Mô tả | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| id | INTEGER | 64-bit | 1 | Mã định danh trạm tự tăng | PK, AUTOINCREMENT |
| station_code | TEXT | 10..20 ký tự | STN-HUST-01 | Mã trạm đổi pin | NOT NULL, UNIQUE |
| name | TEXT | 10..120 ký tự | Trạm Đổi Pin Bách Khoa — Cổng Parabol | Tên hiển thị của trạm | NOT NULL |
| address | TEXT | 10..200 ký tự | Số 1 Đại Cồ Việt, HBT, Hà Nội | Địa chỉ đặt tủ đổi pin | NOT NULL |
| lat | REAL | -90..90 | 21.0070 | Vĩ độ địa lý của trạm | DEFAULT 21.0 |
| lng | REAL | -180..180 | 105.8431 | Kinh độ địa lý của trạm | DEFAULT 105.8 |
| api_key | TEXT | 10..32 ký tự | KEY-HUST-01 | Khóa xác thực thiết bị gửi qua X-Station-Key | NOT NULL |
| status | TEXT | 6..11 ký tự | ONLINE | Trạng thái tủ (ONLINE/OFFLINE/EMERGENCY/MAINTENANCE) | DEFAULT 'ONLINE' |
| cabinet_temp_c | REAL | °C | 29.2 | Nhiệt độ khoang tủ đo bởi cảm biến DHT22 | DEFAULT 28.0 |
| smoke_ppm | REAL | ppm | 18.0 | Nồng độ khói đo bởi cảm biến MQ-2 | DEFAULT 18.0 |
| fan_on | INTEGER | 0 hoặc 1 | 0 | Trạng thái quạt thông gió tủ | DEFAULT 0 |
| fire_suppression_on | INTEGER | 0 hoặc 1 | 0 | Trạng thái van dập cháy tủ | DEFAULT 0 |
| buzzer_on | INTEGER | 0 hoặc 1 | 0 | Trạng thái còi báo động của tủ | DEFAULT 0 |
| max_charge_current_a | REAL | 2.0..25.0 A | 14.0 | Giới hạn dòng sạc tối đa | DEFAULT 14.0 |
| last_seen_at | TEXT | ISO-8601 UTC | 2026-12-05T11:50:00Z | Thời điểm nhận gói tin cuối cùng | NOT NULL |
| created_at | TEXT | ISO-8601 UTC | 2026-12-05T10:00:00Z | Thời điểm khởi tạo trạm | NOT NULL |


### 3. Bảng batteries (Đội pin LFP)

| Tên thuộc tính | Kiểu dữ liệu | Chiều dài / Miền | Giá trị mẫu | Mô tả | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| id | INTEGER | 64-bit | 1 | Mã định danh viên pin tự tăng | PK, AUTOINCREMENT |
| battery_uid | TEXT | 11 ký tự | BAT-LFP-001 | Mã định danh duy nhất của viên pin | NOT NULL, UNIQUE |
| model_code | TEXT | 11 ký tự | LFP-60V30Ah | Mã chủng loại pin tiêu chuẩn | DEFAULT 'LFP-60V30Ah' |
| capacity_wh | REAL | Wh | 1800.0 | Dung lượng danh định (1,8 kWh) | DEFAULT 1800.0 |
| nominal_voltage_v | REAL | V | 60.0 | Điện áp danh định | DEFAULT 60.0 |
| soc | REAL | 0..100 % | 98.0 | Mức dung lượng còn lại | DEFAULT 100.0 |
| soh | REAL | 0..100 % | 98.0 | Độ khỏe tuổi thọ pin | DEFAULT 98.0 |
| voltage_v | REAL | V | 67.1 | Điện áp đo tức thời từ BMS | DEFAULT 66.2 |
| current_a | REAL | A | 0.0 | Dòng điện sạc tức thời | DEFAULT 0.0 |
| temp_c | REAL | °C | 29.0 | Nhiệt độ khối cell pin | DEFAULT 29.0 |
| cell_delta_mv | REAL | mV | 10.0 | Độ lệch điện áp giữa các cell | DEFAULT 12.0 |
| cycle_count | INTEGER | ≥ 0 | 34 | Tổng số chu kỳ sạc xả đã qua | DEFAULT 42 |
| bms_status | TEXT | 2..15 ký tự | OK | Tình trạng BMS (OK/OVERTEMP/CELL_IMBALANCE/DEGRADED) | DEFAULT 'OK' |
| holder_type | TEXT | 4..5 ký tự | SLOT | Vị trí giữ pin (SLOT / USER / STOCK) | CHECK IN ('SLOT','USER','STOCK') |
| holder_user_id | INTEGER | 64-bit | 2 | Mã người dùng nếu pin đang gắn trên xe | FK → users(id) ON DELETE SET NULL |
| updated_at | TEXT | ISO-8601 UTC | 2026-12-05T11:50:00Z | Thời điểm cập nhật BMS gần nhất | NOT NULL |


### 4. Bảng slots (Ngăn tủ đổi pin)

| Tên thuộc tính | Kiểu dữ liệu | Chiều dài / Miền | Giá trị mẫu | Mô tả | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| id | INTEGER | 64-bit | 1 | Mã định danh ngăn tủ tự tăng | PK, AUTOINCREMENT |
| station_id | INTEGER | 64-bit | 1 | Mã trạm chứa ngăn tủ | FK → stations(id) ON DELETE CASCADE |
| slot_number | INTEGER | 1..6 | 1 | Số thứ tự ngăn vật lý trên tủ | UNIQUE(station_id, slot_number) |
| status | TEXT | 5..10 ký tự | READY | Trạng thái (EMPTY/CHARGING/READY/RESERVED/FAULT/QUARANTINE) | DEFAULT 'EMPTY' |
| lock_engaged | INTEGER | 0 hoặc 1 | 1 | Trạng thái khóa chốt Solenoid (1 là đang khóa) | DEFAULT 1 |
| door_closed | INTEGER | 0 hoặc 1 | 1 | Trạng thái cửa ngăn (1 là đóng) | DEFAULT 1 |
| charger_on | INTEGER | 0 hoặc 1 | 0 | Trạng thái bật/tắt relay sạc | DEFAULT 0 |
| slot_temp_c | REAL | °C | 29.0 | Nhiệt độ đo tại ngăn tủ | DEFAULT 28.0 |
| battery_id | INTEGER | 64-bit | 1 | Viên pin đang đặt trong ngăn | FK → batteries(id), UNIQUE |
| reserved_for_session_id | INTEGER | 64-bit | NULL | ID phiên đổi pin đang giữ chỗ ngăn | Nullable |
| updated_at | TEXT | ISO-8601 UTC | 2026-12-05T11:50:00Z | Thời điểm cập nhật ngăn | NOT NULL |


### 5. Bảng bms_telemetry (Lịch sử Telemetry)

| Tên thuộc tính | Kiểu dữ liệu | Chiều dài / Miền | Giá trị mẫu | Mô tả | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| id | INTEGER | 64-bit | 128 | Mã bản ghi tự tăng | PK, AUTOINCREMENT |
| station_id | INTEGER | 64-bit | 1 | Trạm gửi dữ liệu cảm biến | FK → stations(id) ON DELETE CASCADE |
| slot_id | INTEGER | 64-bit | 4 | Ngăn tủ tương ứng | FK → slots(id) ON DELETE SET NULL |
| battery_id | INTEGER | 64-bit | 4 | Viên pin tại thời điểm đo | FK → batteries(id) ON DELETE SET NULL |
| cabinet_temp_c | REAL | °C | 29.2 | Nhiệt độ tủ ghi nhận | NOT NULL |
| smoke_ppm | REAL | ppm | 18.0 | Nồng độ khói ghi nhận | NOT NULL |
| slot_temp_c | REAL | °C | 34.2 | Nhiệt độ ngăn tại nhịp đo | Nullable |
| soc | REAL | % | 74.0 | Mức SoC tại nhịp đo | Nullable |
| soh | REAL | % | 95.0 | Mức SoH tại nhịp đo | Nullable |
| voltage_v | REAL | V | 64.9 | Điện áp pin tại nhịp đo | Nullable |
| current_a | REAL | A | 12.5 | Dòng sạc tại nhịp đo | Nullable |
| cell_delta_mv | REAL | mV | 16.0 | Độ lệch cell tại nhịp đo | Nullable |
| recorded_at | TEXT | ISO-8601 UTC | 2026-12-05T11:50:00Z | Thời điểm lưu (đánh chỉ mục giảm dần) | IDX idx_bms_telemetry_station_time |


### 6. Bảng swap_sessions (Phiên đổi pin)

| Tên thuộc tính | Kiểu dữ liệu | Chiều dài / Miền | Giá trị mẫu | Mô tả | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| id | INTEGER | 64-bit | 1 | Mã định danh phiên tự tăng | PK, AUTOINCREMENT |
| session_code | TEXT | 10 ký tự | SWP-A1B2C3 | Mã phiên đổi pin hiển thị | NOT NULL, UNIQUE |
| user_id | INTEGER | 64-bit | 2 | Khách hàng thực hiện đổi pin | FK → users(id) ON DELETE CASCADE |
| station_id | INTEGER | 64-bit | 1 | Trạm thực hiện đổi pin | FK → stations(id) ON DELETE CASCADE |
| auth_method | TEXT | 2..4 ký tự | QR | Phương thức xác thực (QR hoặc RFID) | CHECK IN ('QR','RFID') |
| qr_token | TEXT | Chuỗi ký HMAC | SWAPQR-... | Mã QR đã sử dụng (nếu dùng QR) | Nullable |
| state | TEXT | 9..15 ký tự | COMPLETED | Trạng thái phiên (AWAITING_RETURN/DISPENSING/COMPLETED/CANCELLED) | NOT NULL |
| return_slot_id | INTEGER | 64-bit | 5 | Ngăn chỉ định trả pin cũ | FK → slots(id) ON DELETE SET NULL |
| dispense_slot_id | INTEGER | 64-bit | 1 | Ngăn cấp pin đầy cho khách | FK → slots(id) ON DELETE SET NULL |
| returned_battery_id | INTEGER | 64-bit | 11 | Viên pin cũ trả lại tủ | FK → batteries(id) ON DELETE SET NULL |
| dispensed_battery_id | INTEGER | 64-bit | 1 | Viên pin đầy khách nhận | FK → batteries(id) ON DELETE SET NULL |
| return_soc | REAL | 0..100 % | 18.0 | SoC của pin cũ lúc trả | Nullable |
| dispense_soc | REAL | 0..100 % | 98.0 | SoC của pin mới lúc nhận | Nullable |
| energy_delta_wh | REAL | ≥ 0 Wh | 1440.0 | Lượng điện năng chênh lệch được cấp | DEFAULT 0.0 |
| fee_vnd | INTEGER | ≥ 0 VNĐ | 7200 | Số tiền thanh toán sau giảm giá | DEFAULT 0 |
| created_at / updated_at / completed_at | TEXT | ISO-8601 UTC | 2026-12-05T11:45:00Z | Các mốc thời gian tạo, cập nhật và hoàn tất | completed_at Nullable |


### 7. Bảng transactions (Giao dịch ví điện tử)

| Tên thuộc tính | Kiểu dữ liệu | Chiều dài / Miền | Giá trị mẫu | Mô tả | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| id | INTEGER | 64-bit | 3 | Mã định danh giao dịch tự tăng | PK, AUTOINCREMENT |
| tx_code | TEXT | 11 ký tự | TX-9F3C1A2B | Mã giao dịch duy nhất | NOT NULL, UNIQUE |
| user_id | INTEGER | 64-bit | 2 | Chủ tài khoản ví phát sinh giao dịch | FK → users(id) ON DELETE CASCADE |
| swap_session_id | INTEGER | 64-bit | 1 | Liên kết phiên đổi pin nếu có | FK → swap_sessions(id) ON DELETE SET NULL |
| tx_type | TEXT | 5..12 ký tự | SWAP_PAYMENT | Loại giao dịch (SWAP_PAYMENT/TOPUP/REFUND) | CHECK IN ('SWAP_PAYMENT','TOPUP','REFUND') |
| amount_vnd | INTEGER | VNĐ | -7200 | Giá trị giao dịch (âm khi trừ tiền, dương khi nạp/hoàn) | NOT NULL |
| balance_after_vnd | INTEGER | ≥ 0 VNĐ | 342800 | Số dư ví ngay sau khi hoàn tất | NOT NULL |
| payment_method | TEXT | 6..20 ký tự | AUTO_WALLET_QR | Kênh thanh toán (MOMO_QR, AUTO_WALLET_QR...) | NOT NULL |
| description | TEXT | 200 ký tự | Đổi pin 1.44 kWh (trả 18% → nhận 98%) | Mô tả giao dịch hiển thị sao kê | NOT NULL |
| created_at | TEXT | ISO-8601 UTC | 2026-12-05T11:45:30Z | Thời điểm tạo giao dịch | NOT NULL |


### 8. Bảng safety_rules (Quy tắc an toàn & Đơn giá)

| Tên thuộc tính | Kiểu dữ liệu | Chiều dài / Miền | Giá trị mẫu | Mô tả | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| id | INTEGER | 64-bit | 1 | Mã quy tắc tự tăng | PK, AUTOINCREMENT |
| station_id | INTEGER | 64-bit | 1 | Mã trạm áp dụng quy tắc (1-1) | FK → stations(id), UNIQUE |
| max_temp_warn / max_temp_crit | REAL | °C | 48.0 / 60.0 | Ngưỡng nhiệt độ cảnh báo và khẩn cấp | DEFAULT 48.0 / 60.0 |
| max_smoke_warn / max_smoke_crit | REAL | ppm | 200.0 / 380.0 | Ngưỡng khói cảnh báo và dập cháy | DEFAULT 200.0 / 380.0 |
| min_soh_healthy | REAL | % | 75.0 | Ngưỡng độ khỏe SoH tối thiểu đạt chuẩn | DEFAULT 75.0 |
| max_cell_delta_mv | REAL | mV | 120.0 | Độ lệch điện áp cell tối đa cho phép | DEFAULT 120.0 |
| min_soc_ready | REAL | % | 80.0 | Mức SoC tối thiểu để cho phép cấp pin | DEFAULT 80.0 |
| swap_base_fee_vnd | INTEGER | VNĐ | 10000 | Phí mở tủ cơ bản mỗi lượt đổi | DEFAULT 10000 |
| price_per_kwh_vnd | INTEGER | VNĐ/kWh | 5000 | Đơn giá điện năng tính theo kWh | DEFAULT 5000 |
| updated_at | TEXT | ISO-8601 UTC | 2026-12-05T10:00:00Z | Thời điểm cập nhật cấu hình | NOT NULL |


### 9. Bảng alerts (Cảnh báo an toàn)

| Tên thuộc tính | Kiểu dữ liệu | Chiều dài / Miền | Giá trị mẫu | Mô tả | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| id | INTEGER | 64-bit | 1 | Mã cảnh báo tự tăng | PK, AUTOINCREMENT |
| station_id | INTEGER | 64-bit | 1 | Trạm phát sinh cảnh báo | FK → stations(id) ON DELETE CASCADE |
| slot_id / battery_id | INTEGER | 64-bit | 4 / 4 | Ngăn và viên pin liên quan nếu có | FK ON DELETE SET NULL |
| alert_type | TEXT | 10..30 ký tự | BMS_CELL_IMBALANCE | Mã phân loại cảnh báo | NOT NULL |
| severity | TEXT | 7..8 ký tự | WARNING | Mức độ nghiêm trọng (WARNING/CRITICAL) | CHECK IN ('WARNING','CRITICAL') |
| status | TEXT | 4..12 ký tự | OPEN | Trạng thái (OPEN/ACKNOWLEDGED/RESOLVED) | CHECK IN ('OPEN','ACKNOWLEDGED','RESOLVED') |
| message | TEXT | 200 ký tự | Ngăn #4 vượt ngưỡng nhiệt độ... | Nội dung cảnh báo chi tiết | NOT NULL |
| metric_value / threshold_value | REAL | Số thực | 50.2 / 48.0 | Giá trị đo được và ngưỡng cấu hình | Nullable |
| acknowledged_by / acknowledged_at | INT / TEXT | ID / ISO | 1 / 2026-12-05... | Quản trị viên xác nhận và thời điểm | FK → users(id) ON DELETE SET NULL |
| resolved_by / resolved_at / created_at | INT / TEXT | ID / ISO | 1 / 2026-12-05... | Quản trị viên đóng cảnh báo và mốc thời gian | created_at NOT NULL |


### 10. Bảng commands (Hàng đợi lệnh phần cứng)

| Tên thuộc tính | Kiểu dữ liệu | Chiều dài / Miền | Giá trị mẫu | Mô tả | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| id | INTEGER | 64-bit | 1 | Mã lệnh tự tăng | PK, AUTOINCREMENT |
| station_id | INTEGER | 64-bit | 1 | Trạm nhận lệnh | FK → stations(id) ON DELETE CASCADE |
| slot_number | INTEGER | 1..6 | 5 | Số ngăn tác động (NULL nếu lệnh toàn tủ) | Nullable |
| command_type | TEXT | 7..25 ký tự | UNLOCK_SLOT | Tên lệnh điều khiển phần cứng | NOT NULL |
| payload_json | TEXT | JSON | {"current_a": 14.0} | Tham số kèm theo dạng JSON | DEFAULT '{}' |
| status | TEXT | 6..7 ký tự | ACKED | Trạng thái (PENDING/ACKED/FAILED) | CHECK IN ('PENDING','ACKED','FAILED') |
| issued_by | TEXT | 30 ký tự | admin / SYSTEM | Nguồn phát lệnh | DEFAULT 'SYSTEM' |
| ack_detail / created_at / acked_at | TEXT | Chuỗi / ISO | Executed on Slot #5 | Phản hồi xác nhận từ Tầng 1 | acked_at Nullable |


### 11. Bảng incidents (Hồ sơ xử lý sự cố)

| Tên thuộc tính | Kiểu dữ liệu | Chiều dài / Miền | Giá trị mẫu | Mô tả | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| id | INTEGER | 64-bit | 1 | Mã sự cố tự tăng | PK, AUTOINCREMENT |
| station_id | INTEGER | 64-bit | 1 | Trạm ghi nhận xử lý | FK → stations(id) ON DELETE CASCADE |
| playbook_id | TEXT | 4..8 ký tự | offline | Mã quy trình xử lý sự cố/bảo trì | NOT NULL |
| title / severity | TEXT | 80 ký tự | Kiểm tra bảo trì / WARNING | Tiêu đề và mức độ | NOT NULL |
| slot_number / alert_id | INTEGER | 64-bit | 4 / 1 | Ngăn và cảnh báo liên quan nếu có | Nullable |
| status | TEXT | 4..8 ký tự | OPEN | Trạng thái (OPEN hoặc RESOLVED) | CHECK IN ('OPEN','RESOLVED') |
| auto_mode | INTEGER | 0 hoặc 1 | 0 | Cờ bật/tắt tự động kiểm tra khôi phục | DEFAULT 0 |
| steps_json | TEXT | JSON Array | [{"title":..., "kind":"wait"}] | Danh sách các bước kiểm tra xử lý | NOT NULL |
| log_json / created_at / resolved_at | TEXT | JSON / ISO | ["Đã ghi nhận..."] | Nhật ký xử lý và thời gian hoàn tất | resolved_at Nullable |


### 12. Bảng feedback (Đánh giá người dùng)

| Tên thuộc tính | Kiểu dữ liệu | Chiều dài / Miền | Giá trị mẫu | Mô tả | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| id | INTEGER | 64-bit | 1 | Mã đánh giá tự tăng | PK, AUTOINCREMENT |
| user_id | INTEGER | 64-bit | 3 | Khách hàng gửi đánh giá (1 lần/tài khoản) | FK → users(id) ON DELETE CASCADE |
| rating | INTEGER | 1..5 | 5 | Số sao đánh giá | CHECK (rating BETWEEN 1 AND 5) |
| category | TEXT | 20 ký tự | swap | Phân loại nội dung góp ý | DEFAULT 'general' |
| comment | TEXT | 500 ký tự | Đổi pin QR rất nhanh... | Nội dung nhận xét của khách hàng | DEFAULT '' |
| created_at | TEXT | ISO-8601 UTC | 2026-12-05T11:46:00Z | Thời điểm gửi đánh giá | NOT NULL |


### 13. Bảng notices (Thông báo toàn trạm)

| Tên thuộc tính | Kiểu dữ liệu | Chiều dài / Miền | Giá trị mẫu | Mô tả | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| id | INTEGER | 64-bit | 1 | Mã thông báo tự tăng | PK, AUTOINCREMENT |
| station_code | TEXT | 20 ký tự | STN-HUST-01 | Mã trạm áp dụng (NULL = toàn mạng lưới) | Nullable |
| level | TEXT | 4..6 ký tự | info | Mức hiển thị (info / warn / danger) | DEFAULT 'info' |
| title / message | TEXT | 200 ký tự | Ưu đãi sinh viên Bách Khoa | Tiêu đề và nội dung thông báo | NOT NULL |
| source / incident_id | TEXT / INT | 10 ký tự | ADMIN / NULL | Nguồn phát (ADMIN hoặc INCIDENT) | incident_id Nullable |
| active / created_by | INT / TEXT | 0..1 / 30 ký tự | 1 / admin | Cờ hiệu lực và người tạo | DEFAULT 1 / 'SYSTEM' |
| created_at / ended_at | TEXT | ISO-8601 UTC | 2026-12-05T11:46:00Z | Thời điểm phát và kết thúc thông báo | ended_at Nullable |


### 14. Bảng app_settings (Cấu hình hệ thống)

| Tên thuộc tính | Kiểu dữ liệu | Chiều dài / Miền | Giá trị mẫu | Mô tả | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| key | TEXT | 50 ký tự | auto_resolve_default | Tên khóa cấu hình hệ thống | PK |
| value | TEXT | 200 ký tự | 0 | Giá trị cấu hình tương ứng | NOT NULL |


### 15. Bảng biometric_credentials (Thiết bị sinh trắc học)

| Tên thuộc tính | Kiểu dữ liệu | Chiều dài / Miền | Giá trị mẫu | Mô tả | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| id | INTEGER | 64-bit | 1 | Mã bản ghi thiết bị tự tăng | PK, AUTOINCREMENT |
| user_id | INTEGER | 64-bit | 2 | Tài khoản sở hữu thiết bị | FK → users(id) ON DELETE CASCADE |
| credential_id | TEXT | 8..120 ký tự | webauthn-a91f... | Mã định danh thiết bị đăng ký | NOT NULL, UNIQUE |
| device_name | TEXT | 80 ký tự | Chrome trên Windows 11 | Tên thiết bị hiển thị | NOT NULL |
| method | TEXT | 8..9 ký tự | WEBAUTHN | Phương thức (WEBAUTHN hoặc SIMULATED) | CHECK IN ('WEBAUTHN','SIMULATED') |
| secret_hash | TEXT | 64 hex | 7d865e959b24... | Mã băm SHA-256 của khóa bí mật thiết bị | NOT NULL |
| created_at / last_used_at | TEXT | ISO-8601 UTC | 2026-12-05T11:47:00Z | Thời điểm kích hoạt và đăng nhập gần nhất | last_used_at Nullable |


### 16. Bảng audit_logs (Nhật ký kiểm vết)

| Tên thuộc tính | Kiểu dữ liệu | Chiều dài / Miền | Giá trị mẫu | Mô tả | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| id | INTEGER | 64-bit | 1 | Mã bản ghi tự tăng | PK, AUTOINCREMENT |
| actor_user_id | INTEGER | 64-bit | 1 | ID tài khoản thực hiện thao tác | FK → users(id) ON DELETE SET NULL |
| actor_username | TEXT | 40 ký tự | admin | Tên đăng nhập tác nhân | DEFAULT 'SYSTEM' |
| action | TEXT | 40 ký tự | SWAP_COMPLETED | Mã hành động trong hệ thống | NOT NULL |
| target_type / target_id | TEXT | 30 ký tự | SWAP_SESSION / SWP-... | Loại và mã đối tượng tác động | NOT NULL |
| detail_json / created_at | TEXT | JSON / ISO | {"fee_vnd": 7200} | Thông tin chi tiết và thời điểm ghi nhận | NOT NULL |


### 17. Bảng promos (Mã ưu đãi khuyến mãi)

| Tên thuộc tính | Kiểu dữ liệu | Chiều dài / Miền | Giá trị mẫu | Mô tả | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| code | TEXT | 3..24 ký tự | CHAOBAN | Mã giảm giá viết hoa | PK |
| title / description | TEXT | 150 ký tự | Chào bạn mới — Giảm 10.000đ | Tên và mô tả điều kiện ưu đãi | NOT NULL |
| promo_type | TEXT | 3..5 ký tự | fixed | Kiểu giảm trừ cố định (fixed) hoặc phần trăm (pct) | CHECK IN ('fixed','pct') |
| value / max_discount_vnd | INTEGER | VNĐ hoặc % | 10000 / 10000 | Giá trị giảm và trần giảm tối đa | NOT NULL |
| tag / builtin | TEXT / INT | 10 ký tự / 0..1 | Mới / 1 | Nhãn hiển thị và cờ mặc định hệ thống | DEFAULT 'Mới' / 0 |
| created_at | TEXT | ISO-8601 UTC | 2026-12-05T10:00:00Z | Thời điểm tạo mã ưu đãi | NOT NULL |


### 18. Bảng user_loyalty (Điểm thưởng & Tri ân)

| Tên thuộc tính | Kiểu dữ liệu | Chiều dài / Miền | Giá trị mẫu | Mô tả | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| user_id | INTEGER | 64-bit | 2 | Mã tài khoản khách hàng | PK, FK → users(id) ON DELETE CASCADE |
| state_json | TEXT | JSON | {"bonusPoints":25,"streak":3...} | Dữ liệu điểm thưởng, điểm danh 7 ngày và voucher | NOT NULL |
| updated_at | TEXT | ISO-8601 UTC | 2026-12-05T11:48:00Z | Thời điểm đồng bộ gần nhất | NOT NULL |


# CHƯƠNG 5. THIẾT KẾ VÀ TRIỂN KHAI HỆ THỐNG


## 5.1. Kiến trúc hệ thống (Mô hình IoT 3 tầng)

Hệ thống SmartSwapEV được cài đặt theo mô hình IoT 3 tầng trong bộ giải pháp C# SmartSwapEV.sln (gồm bốn dự án SmartSwapEV.Core, SmartSwapEV.HardwareSim, SmartSwapEV.Web và SmartSwapEV.Tests). Khi khởi chạy, máy chủ phục vụ ứng dụng web và API mặc định tại cổng 3000.

![Hình 22. Kiến trúc tổng thể hệ thống IoT 3 tầng SmartSwapEV (C# .NET 10 + ESP32 Wokwi)](report_assets/diagrams/fig22_arch_3tier.png)

*Hình 22. Kiến trúc tổng thể hệ thống IoT 3 tầng SmartSwapEV (C# .NET 10 + ESP32 Wokwi)*

```mermaid
flowchart TB
  T3["TẦNG 3: Ứng dụng Web SPA (9 màn hình Khách hàng + 8 màn hình Quản trị) - Cổng 3000"]
  T2["TẦNG 2: Máy chủ ASP.NET Core .NET 10 (6 Endpoints, 6 Services, 6 Repositories, 3 HostedServices, SQLite WAL 18 bảng)"]
  T1["TẦNG 1: Thiết bị biên HardwareSim (1,5s) & ESP32 Wokwi (DHT22, MQ-2, MFRC522, tự bảo vệ ngưỡng an toàn)"]
  T3 <-->|REST JSON + SSE /api/stream| T2
  T2 <-->|IStationGateway / HTTP X-Station-Key| T1
```

- Tầng 1 (Thiết bị biên và mô phỏng tủ đổi pin): Lớp mô phỏng viết bằng C# quản lý đồng thời hai trạm STN-HUST-01 và STN-CG-02 (mỗi trạm 6 ngăn tủ). Tại mỗi chu kỳ hoạt động, thiết bị đọc cảm biến nhiệt độ khoang tủ, cảm biến khói MQ-2, thông số pin qua chuẩn CAN-Bus và gửi về máy chủ; đồng thời tự ngắt nguồn sạc, bật quạt và còi báo tại chỗ nếu nhiệt độ từ 60°C hoặc khói từ 380 ppm trở lên. Thư mục esp32-wokwi cũng cung cấp mã nguồn C++/Arduino tương thích với vi điều khiển ESP32 DevKitC V4.
- Tầng 2 (Máy chủ xử lý nghiệp vụ và cơ sở dữ liệu): Tầng tiếp nhận API sử dụng ASP.NET Core Minimal API với 6 tệp định tuyến nhóm chức năng; tầng nghiệp vụ gồm các dịch vụ xử lý đăng nhập, đổi pin và tính phí, đánh giá ngưỡng an toàn BMS, đồng bộ thiết bị IoT, xử lý sự cố và phát cập nhật thời gian thực qua SSE; tầng dữ liệu sử dụng các lớp truy xuất làm việc với SQLite chế độ WAL gồm 18 bảng chuẩn 3NF, kết hợp 3 tiến trình chạy nền kiểm tra kết nối trạm (mỗi 4 giây), theo dõi khôi phục (mỗi 3 giây) và đồng bộ tủ pin (mỗi 1,5 giây).
- Tầng 3 (Giao diện người dùng): Ứng dụng web SPA nằm trong thư mục wwwroot, xây dựng bằng HTML5, CSS3 và JavaScript thuần (không dùng framework nặng), cung cấp 9 màn hình phục vụ khách hàng đổi pin và 8 màn hình điều hành cho quản trị viên.

Bảng 26 dưới đây tổng hợp sơ đồ nối chân phần cứng trên mạch ESP32 DevKitC V4 dùng cho mô hình tủ đổi pin:

| Chân ESP32 (GPIO) | Linh kiện / Ngoại vi | Chuẩn giao tiếp | Vai trò trong tủ đổi pin |
| --- | --- | --- | --- |
| GPIO 5 / GPIO 17 | Đầu đọc thẻ RFID MFRC522 | SPI (SS / RST) | Đọc mã thẻ khách hàng khi quẹt trực tiếp tại tủ để bắt đầu đổi pin. |
| GPIO 4 | Cảm biến nhiệt độ DHT22 | 1-Wire (3.3V) | Đo nhiệt độ bên trong khoang tủ theo chu kỳ phục vụ giám sát an toàn. |
| GPIO 34 | Cảm biến khói MQ-2 | Analog ADC (0..4095) | Quy đổi giá trị điện áp sang nồng độ khói (ppm) cảnh báo sớm nguy cơ cháy. |
| GPIO 12, 13, 14, 15, 16, 32 | 6 Khóa Solenoid 12V (Ngăn 1-6) | Digital Output | Đóng hoặc mở chốt cửa từng ngăn theo lệnh điều khiển từ máy chủ. |
| GPIO 18, 19, 21, 22, 23, 33 | 6 Relay điều khiển sạc (Ngăn 1-6) | Digital Output | Đóng/ngắt dòng sạc riêng từng ngăn; ngắt toàn bộ nếu vượt ngưỡng khẩn cấp. |
| GPIO 25 / 26 / 27 | Quạt hút / Van dập cháy / Còi | Digital Output | Điều khiển cơ cấu tản nhiệt và báo động khi tủ xảy ra quá nhiệt. |
| CAN TX/RX (SN65HVD230) | Giao tiếp BMS khối pin LFP | CAN-Bus | Đọc SoC, SoH, điện áp, dòng sạc, nhiệt độ và độ lệch cell (mV). |

*Bảng 26. Sơ đồ kết nối GPIO phần cứng ESP32 DevKitC V4 (Tủ đổi pin 6 ngăn)*


## 5.2. Thiết kế giao diện

- Giao diện đăng nhập và đăng ký tài khoản: Màn hình chia hai cột gồm khung giới thiệu thông số mạng lưới bên trái và khung thao tác bên phải với ba thẻ Đăng nhập mật khẩu, Mã OTP và Đăng ký tài khoản mới, cùng nút Dùng thử nhanh cho người dùng trải nghiệm ngay.
- Giao diện dành cho khách hàng: Hỗ trợ thanh điều hướng bên trái trên màn hình máy tính và thanh menu dưới cùng trên màn hình điện thoại. Khách hàng có thể xem nhanh pin đang sử dụng, số dư ví, tìm trạm trên bản đồ, tạo mã QR đổi pin, nạp tiền vào ví, xem thông số BMS, điểm danh nhận ưu đãi và gửi đánh giá dịch vụ.
- Giao diện dành cho quản trị viên: Cung cấp trang tổng quan doanh thu và trạng thái 12 ngăn tủ, danh sách trạm kèm biểu đồ cảm biến theo thời gian thực, bảng thông số toàn bộ đội pin LFP, màn hình theo dõi chỉ số an toàn, bảng điều khiển mở khóa và chỉnh dòng sạc từ xa (2-25 A), cấu hình ngưỡng cảnh báo, quản lý khách hàng và mã ưu đãi.


## 5.3. Công nghệ sử dụng

- Ngôn ngữ C# và nền tảng ASP.NET Core (.NET 10.0 Minimal API): Tổ chức mã nguồn gọn gàng theo kiến trúc phân lớp, xử lý bất đồng bộ mượt mà cho cả API REST thông thường lẫn luồng truyền dữ liệu SSE.
- Cơ sở dữ liệu SQLite 3 chế độ WAL (Microsoft.Data.Sqlite 10.0.0): Lưu trữ dữ liệu cục bộ dạng tệp đơn gọn nhẹ, cho phép đọc và ghi đồng thời từ nhiều luồng mà không bị khóa bảng khi nhiều yêu cầu gửi về cùng lúc.
- Thuật toán mật mã chuẩn (System.Security.Cryptography): Sử dụng PBKDF2-HMAC-SHA256 (120.000 vòng) để băm mật khẩu và HMAC-SHA256 với phép so sánh thời gian cố định để ký token phiên làm việc và mã QR.
- Giao diện web HTML5 / CSS3 / JavaScript thuần kết hợp Canvas 2D và SVG: Giảm thời gian tải trang, tự vẽ bản đồ vị trí trạm, biểu đồ chi tiêu, biểu đồ doanh thu, biểu đồ cảm biến nhiệt độ và mã QR mà không cần thư viện ngoài.
- Vi điều khiển ESP32 DevKitC V4 mô phỏng trên Wokwi và bộ kiểm thử xUnit: Giúp kiểm chứng phần cứng biên gần sát thực tế và chạy kiểm thử tự động các quy tắc nghiệp vụ cốt lõi trong giải pháp .NET.


## 5.4. Kết quả chạy thử và Kiểm thử

Sau khi hoàn thành việc viết mã, nhóm tiến hành chạy toàn bộ bộ kiểm thử tự động xUnit trong dự án SmartSwapEV.Tests bằng lệnh dotnet test SmartSwapEV-CSharp/SmartSwapEV.sln --no-restore --verbosity normal. Kết quả ghi nhận 10/10 ca kiểm thử đều đạt (Passed) trong tổng thời gian 1,5448 giây, chi tiết như Bảng 27 dưới đây:

| STT | Tên ca kiểm thử (xUnit) | Nội dung kiểm tra | Thời gian | Kết quả |
| --- | --- | --- | --- | --- |
| 1 | PythonPbkdf2HashAndHmacTokenAreCompatible | Kiểm tra hàm băm PBKDF2-SHA256 và token HMAC khớp đúng với chuẩn dữ liệu quy ước. | 184 ms | Đạt (Passed) |
| 2 | AuthLoginPhoneEmailRegisterAndRbacWork | Kiểm tra đăng nhập admin, chuẩn hóa SĐT +84, đăng ký tặng 50.000đ và kiểm tra đúng mã trạm khi đổi pin. | 113 ms | Đạt (Passed) |
| 3 | SmsOtpAndBiometricFlowWork | Kiểm tra luồng gửi/xác thực mã OTP SMS, đăng ký vân tay, đăng nhập nhanh và thu hồi thiết bị. | 69 ms | Đạt (Passed) |
| 4 | FullQrSwapEnergyBillingAndInsufficientBalanceWork | Kiểm tra trọn vẹn một lượt đổi pin QR áp mã CHAOBAN, trừ tiền ví, đổi chủ pin và chặn khi thiếu số dư. | 74 ms | Đạt (Passed) |
| 5 | BmsDegradationThermalRunawayAndPendingResetGuardsWork | Kiểm tra phát hiện lỗi lệch cell pin, cảnh báo quá nhiệt và bảo vệ dữ liệu cũ khi đang đặt lại báo động. | 96 ms | Đạt (Passed) |
| 6 | PromosLoyaltyFeedbackOneTimeAndTelemetryPruningWork | Kiểm tra thêm/xóa mã ưu đãi, lưu điểm thưởng, chặn gửi đánh giá lần hai và giới hạn kích thước bảng telemetry. | 144 ms | Đạt (Passed) |
| 7 | StalePendingSwapAutoExpiresAndFreesStationSlots | Kiểm tra cơ chế tự động hủy phiên đổi pin bỏ dở quá 10 phút và trả lại trạng thái cho 2 ngăn tủ. | 99 ms | Đạt (Passed) |
| 8 | HealthStaticCorsAndFeedbackOneTimeWork | Kiểm thử tích hợp kiểm tra API health, tải giao diện web, cấu hình CORS và quy tắc đánh giá một lần. | 553 ms | Đạt (Passed) |
| 9 | EndToEndQrSwapPromosLoyaltyAndSimulatorResetWork | Kiểm thử tích hợp toàn trình từ đổi pin QR, ưu đãi, điểm thưởng đến chu trình giám sát và đặt lại ngưỡng an toàn. | 234 ms | Đạt (Passed) |
| 10 | SseStreamEmitsConnectedEventAndHeaders | Kiểm tra luồng cập nhật thời gian thực /api/stream trả về mã 200 cùng sự kiện khởi tạo kết nối. | 140 ms | Đạt (Passed) |

*Bảng 27. Kết quả thực thi bộ kiểm thử tự động xUnit trên SmartSwapEV-CSharp (10/10 Passed)*

Dưới đây là 19 ảnh chụp giao diện thực tế khi chạy chương trình ở trạng thái hoạt động bình thường cho cả người dùng khách hàng và quản trị viên:

Khi truy cập vào địa chỉ hệ thống, người dùng gặp màn hình đăng nhập gồm phần giới thiệu tổng quan mạng lưới trạm đổi pin bên trái và khung nhập thông tin bên phải. Tại đây hỗ trợ đăng nhập bằng số điện thoại/Gmail, nhận mã OTP SMS, dùng thử nhanh hoặc chọn nhanh tài khoản mẫu để kiểm thử.

![Hình 23. Giao diện Đăng nhập hệ thống (Mật khẩu, OTP SMS, Đăng ký)](report_assets/screenshots/fig23_ui_login.png)

*Hình 23. Giao diện Đăng nhập hệ thống (Mật khẩu, OTP SMS, Đăng ký)*

Khi chuyển sang thẻ Đăng ký, khách hàng điền họ tên, số điện thoại 10 chữ số, địa chỉ Gmail, biển số xe máy điện và mật khẩu. Ngay sau khi đăng ký thành công, tài khoản mới được cộng sẵn 50.000đ vào ví cùng một viên pin LFP mặc định trên xe để có thể trải nghiệm đổi pin ngay.

![Hình 24. Giao diện Đăng ký tài khoản khách hàng mới](report_assets/screenshots/fig24_ui_register.png)

*Hình 24. Giao diện Đăng ký tài khoản khách hàng mới*

Sau khi đăng nhập với vai trò khách hàng, trang chủ hiển thị trực quan phần trăm pin hiện tại trên xe, số dư ví điện tử, trạm đổi pin gần nhất và thống kê lượng khí thải CO2 đã tiết kiệm được nhờ sử dụng xe máy điện.

![Hình 25. Giao diện Trang chủ của khách hàng (Pin trên xe, Ví điện tử, Tác động xanh)](report_assets/screenshots/fig25_rider_home.png)

*Hình 25. Giao diện Trang chủ của khách hàng (Pin trên xe, Ví điện tử, Tác động xanh)*

Ở mục Trạm đổi pin, người dùng quan sát được bản đồ bố trí hai trạm tại khu vực Bách Khoa và Cầu Giấy, khoảng cách ước tính từ vị trí hiện tại, số lượng pin đầy sẵn sàng cũng như trạng thái chi tiết từng ngăn tủ trong lưới 6 ngăn.

![Hình 26. Giao diện Bản đồ trạm đổi pin và lưới 6 ngăn tủ](report_assets/screenshots/fig26_rider_stations.png)

*Hình 26. Giao diện Bản đồ trạm đổi pin và lưới 6 ngăn tủ*

Khi muốn đổi pin, khách hàng vào màn hình Đổi pin để hệ thống sinh mã QR định danh cá nhân kèm đồng hồ đếm ngược 5 phút và chọn mã ưu đãi áp dụng. Thanh tiến trình phía dưới hướng dẫn cụ thể từng bước từ giữ chỗ, mở ngăn trả pin cũ đến khi nhận pin đầy.

![Hình 27. Giao diện Đổi pin với mã QR động và các bước đổi pin](report_assets/screenshots/fig27_rider_swap_qr.png)

*Hình 27. Giao diện Đổi pin với mã QR động và các bước đổi pin*

Trong quá trình thao tác tại tủ, màn hình cập nhật theo thời gian thực bước hiện tại của phiên đổi pin để người dùng dễ theo dõi (đã mở ngăn nào, pin cũ đã đưa vào hay chưa). Danh sách bên dưới đồng thời lưu lại đầy đủ các lượt đổi pin đã hoàn tất kèm số tiền thực trả.

![Hình 28. Giao diện Phiên đổi pin đang thực hiện và lịch sử đổi pin](report_assets/screenshots/fig28_rider_swap_active.png)

*Hình 28. Giao diện Phiên đổi pin đang thực hiện và lịch sử đổi pin*

Trang Ví và Thanh toán cho phép khách hàng kiểm tra số dư hiện tại, chọn phương thức và số tiền cần nạp thêm vào ví, theo dõi biểu đồ chi tiêu trong 7 ngày gần nhất và xuất lịch sử giao dịch ra tệp CSV khi cần đối soát.

![Hình 29. Giao diện Ví điện tử, nạp tiền và biểu đồ chi tiêu 7 ngày](report_assets/screenshots/fig29_rider_wallet.png)

*Hình 29. Giao diện Ví điện tử, nạp tiền và biểu đồ chi tiêu 7 ngày*

Tại mục Pin của tôi, người dùng xem được vòng tròn mức sạc hiện tại, độ khỏe pin (SoH), điện áp khối pin, nhiệt độ hoạt động, chu kỳ sạc và độ lệch điện áp giữa các cell pin để yên tâm về chất lượng viên pin đang gắn trên xe.

![Hình 30. Giao diện Theo dõi thông số pin đang sử dụng (SoC, SoH, điện áp, nhiệt độ)](report_assets/screenshots/fig30_rider_battery.png)

*Hình 30. Giao diện Theo dõi thông số pin đang sử dụng (SoC, SoH, điện áp, nhiệt độ)*

Màn hình Ưu đãi hỗ trợ chuỗi điểm danh nhận điểm thưởng hàng ngày, danh sách mã giảm giá đang áp dụng, thông tin hạng thành viên (từ Đồng đến Kim cương) và công cụ ước tính chi phí tiết kiệm được so với xe chạy xăng.

![Hình 31. Giao diện Ưu đãi, điểm danh 7 ngày và tính tiết kiệm xe điện](report_assets/screenshots/fig31_rider_rewards.png)

*Hình 31. Giao diện Ưu đãi, điểm danh 7 ngày và tính tiết kiệm xe điện*

Sau khi trải nghiệm đổi pin tại trạm, khách hàng có thể chọn mức đánh giá từ 1 đến 5 sao, lựa chọn nhóm nội dung góp ý và nhập nhận xét gửi về bộ phận quản trị (mỗi tài khoản thực hiện đánh giá một lần để nhận thưởng điểm tích lũy).

![Hình 32. Giao diện Gửi đánh giá trải nghiệm dịch vụ](report_assets/screenshots/fig32_rider_feedback.png)

*Hình 32. Giao diện Gửi đánh giá trải nghiệm dịch vụ*

Trang Tài khoản cho phép khách hàng chỉnh sửa thông tin cá nhân, cập nhật biển số xe, xem mã thẻ RFID đã gán, đổi mật khẩu đăng nhập và bật hoặc tắt tính năng đăng nhập nhanh bằng sinh trắc học trên thiết bị hiện tại.

![Hình 33. Giao diện Hồ sơ cá nhân và cài đặt bảo mật tài khoản](report_assets/screenshots/fig33_rider_profile.png)

*Hình 33. Giao diện Hồ sơ cá nhân và cài đặt bảo mật tài khoản*

Để thuận tiện cho người đi xe máy điện thao tác trực tiếp ngay trước tủ đổi pin, toàn bộ giao diện khách hàng được thiết kế co giãn tự động theo kích thước màn hình điện thoại với thanh điều hướng phía dưới và nút quét QR đặt ở chính giữa.

![Hình 34. Giao diện Ứng dụng khách hàng trên màn hình điện thoại (Responsive)](report_assets/screenshots/fig34_rider_mobile.png)

*Hình 34. Giao diện Ứng dụng khách hàng trên màn hình điện thoại (Responsive)*

Khi đăng nhập bằng tài khoản quản trị viên, trang Tổng quan trình bày các chỉ số doanh thu tổng hợp, số lượt đổi pin hoàn tất, tổng lượng điện năng tiêu thụ, biểu đồ doanh thu 7 ngày gần nhất và biểu đồ tỷ lệ trạng thái của 12 ngăn tủ trên toàn mạng lưới.

![Hình 35. Giao diện Trang tổng quan quản trị (Doanh thu 7 ngày và tình trạng 12 ngăn pin)](report_assets/screenshots/fig35_admin_noc_home.png)

*Hình 35. Giao diện Trang tổng quan quản trị (Doanh thu 7 ngày và tình trạng 12 ngăn pin)*

Trang Mạng lưới trạm cung cấp thông số vận hành chi tiết của từng trạm gồm nhiệt độ khoang tủ, nồng độ khói, dòng sạc hiện tại, danh sách 6 ngăn kèm nút xem nhanh trạng thái và biểu đồ đường ghi nhận chuỗi dữ liệu cảm biến theo thời gian.

![Hình 36. Giao diện Quản lý mạng lưới trạm và thông số kỹ thuật tủ pin](report_assets/screenshots/fig36_admin_stations.png)

*Hình 36. Giao diện Quản lý mạng lưới trạm và thông số kỹ thuật tủ pin*

Tại mục Đội pin và BMS, người quản trị có thể theo dõi tập trung toàn bộ các viên pin LFP đang nằm trong hai trạm hoặc đang gắn trên xe của khách hàng với đầy đủ các cột SoC, SoH, điện áp, nhiệt độ và độ lệch điện áp giữa các cell.

![Hình 37. Giao diện Quản lý đội pin và thông số BMS toàn mạng lưới](report_assets/screenshots/fig37_admin_fleet_bms.png)

*Hình 37. Giao diện Quản lý đội pin và thông số BMS toàn mạng lưới*

Trang Giám sát hiển thị bảng chỉ số an toàn của từng trạm trong trạng thái vận hành bình thường: nhiệt độ khoang tủ, nồng độ khói, nhiệt độ ngăn cao nhất, độ lệch cell lớn nhất, độ khỏe pin thấp nhất và trạng thái đồng bộ với ngưỡng quy chuẩn.

![Hình 38. Giao diện Giám sát chỉ số an toàn tủ pin ở trạng thái hoạt động bình thường](report_assets/screenshots/fig38_admin_safety_matrix.png)

*Hình 38. Giao diện Giám sát chỉ số an toàn tủ pin ở trạng thái hoạt động bình thường*

Ngay tại khu vực điều hành, quản trị viên có thể mở khóa ngăn tủ, bật/tắt sạc từng ngăn, điều chỉnh giới hạn dòng sạc từ 2,0 A đến 25,0 A, chuyển chế độ bảo trì, cập nhật bảng ngưỡng an toàn hoặc đơn giá điện năng và kiểm tra nhật ký các thao tác vừa thực hiện.

![Hình 39. Giao diện Điều khiển ngăn tủ, cấu hình ngưỡng an toàn và nhật ký hoạt động](report_assets/screenshots/fig39_admin_control_rules.png)

*Hình 39. Giao diện Điều khiển ngăn tủ, cấu hình ngưỡng an toàn và nhật ký hoạt động*

Mục Khách hàng và Doanh thu liệt kê thông tin tài khoản, số dư ví và tổng số lượt đổi của từng khách hàng, hỗ trợ cộng tiền hoặc hoàn tiền khi cần xử lý giao dịch, đồng thời tổng hợp danh sách phản hồi đánh giá kèm nút xuất báo cáo CSV.

![Hình 40. Giao diện Quản lý khách hàng, doanh thu, hỗ trợ ví và danh sách đánh giá](report_assets/screenshots/fig40_admin_customers.png)

*Hình 40. Giao diện Quản lý khách hàng, doanh thu, hỗ trợ ví và danh sách đánh giá*

Cuối cùng, trang Quản lý ưu đãi giúp người quản trị tạo mới mã giảm giá khuyến mãi theo số tiền cố định hoặc theo phần trăm, xóa các mã tùy chỉnh khi hết chiến dịch và theo dõi cấu hình các mức chiết khấu theo hạng thành viên.

![Hình 41. Giao diện Quản lý chương trình ưu đãi và hạng thành viên (Quản trị viên)](report_assets/screenshots/fig41_admin_rewards.png)

*Hình 41. Giao diện Quản lý chương trình ưu đãi và hạng thành viên (Quản trị viên)*


# CHƯƠNG 6. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN


## 6.1. Kết quả đạt được

**Về mặt kỹ thuật:**

- Xây dựng hoàn chỉnh phần mềm quản lý trạm đổi pin SmartSwapEV trên nền tảng C# / ASP.NET Core (.NET 10) với cấu trúc phân lớp rõ ràng giữa tầng API, tầng xử lý nghiệp vụ và tầng truy cập dữ liệu.
- Thiết kế và chuẩn hóa thành công cơ sở dữ liệu quan hệ gồm 18 bảng đạt dạng chuẩn 3NF trên SQLite chế độ WAL, hỗ trợ ràng buộc khóa ngoại và giao dịch an toàn khi nhiều người dùng thao tác đồng thời.
- Cài đặt cơ chế cập nhật thời gian thực bằng Server-Sent Events (/api/stream), các dịch vụ chạy nền kiểm tra kết nối trạm định kỳ và vượt qua 10/10 ca kiểm thử tự động trong SmartSwapEV.Tests.

**Về mặt chức năng:**

- Đáp ứng đầy đủ quy trình đổi pin tự động qua mã QR động và thẻ RFID, kiểm tra tình trạng pin trả về dựa trên các thông số BMS và tính phí minh bạch theo điện năng tiêu thụ thực tế.
- Tích hợp quy trình giám sát ngưỡng nhiệt độ, khói và độ lệch cell pin kết hợp cơ chế tự ngắt sạc tại thiết bị biên và khóa liên động từ chối bật sạc trên các ngăn chưa đạt điều kiện an toàn.
- Hoàn thiện hệ thống giao diện tiếng Việt trực quan cho cả khách hàng (máy tính và điện thoại) lẫn quản trị viên vận hành mạng lưới trạm.


## 6.2. Hạn chế của đề tài

- Dữ liệu phần cứng và cảm biến chạy ở mức mô phỏng: Tầng thiết bị biên hiện chủ yếu hoạt động qua lớp mô phỏng C# và mạch Wokwi ESP32, chưa kết nối với tủ đổi pin công nghiệp thật sử dụng module CAN-Bus và khóa điện 12V ngoài thực tế.
- Thanh toán ví và gửi mã OTP dừng ở mức thử nghiệm nội bộ: Mã OTP hiện trả về phục vụ quá trình kiểm thử và việc nạp tiền ví chưa tích hợp trực tiếp qua cổng thanh toán ngân hàng hay nhà mạng SMS.
- Giới hạn mở rộng của SQLite khi triển khai quy mô lớn: Cơ sở dữ liệu SQLite WAL hoạt động tốt với quy mô thử nghiệm vài trạm, tuy nhiên nếu mở rộng thành hàng trăm trạm trên nhiều tỉnh thành cần nâng cấp lên hệ quản trị cơ sở dữ liệu phân tán.


## 6.3. Hướng phát triển

- Kết nối tủ đổi pin phần cứng thực tế qua giao thức MQTT bảo mật TLS để truyền nhận dữ liệu cảm biến và lệnh điều khiển ổn định ở quy mô lớn.
- Tích hợp cổng thanh toán trực tuyến như VietQR, MoMo API và dịch vụ gửi tin nhắn OTP SMS thật nhằm phục vụ người dùng thực tế.
- Chuyển đổi cơ sở dữ liệu sang PostgreSQL kết hợp lưu trữ chuỗi thời gian cho bảng bms_telemetry và áp dụng mô hình học máy dự đoán sớm tuổi thọ pin LFP.
- Phát triển thêm ứng dụng di động riêng trên Android và iOS để quét camera QR trực tiếp và gửi thông báo đẩy khi có giao dịch hoàn tất.


# KẾT LUẬN

Thông qua bài tập lớn môn Kỹ thuật phần mềm ứng dụng (ET3260), nhóm đã áp dụng từng bước quy trình phát triển phần mềm từ khâu tìm hiểu bài toán thực tế, đặc tả yêu cầu với 26 ca sử dụng và bảng quyết định, phân tích thiết kế bằng các biểu đồ UML, chuẩn hóa cơ sở dữ liệu 18 bảng đạt chuẩn 3NF cho tới cài đặt hoàn chỉnh bằng C# (.NET 10) và kiểm thử tự động bằng xUnit.

Hệ thống SmartSwapEV cơ bản đã giải quyết được bài toán tự động hóa quá trình đổi pin xe máy điện, tính phí minh bạch theo điện năng tiêu thụ qua ví điện tử và nâng cao độ an toàn trong quá trình sạc thông qua việc theo dõi liên tục nhiệt độ, khói và thông số BMS của từng viên pin. Đây là nền tảng thực tế giúp nhóm rèn luyện tư duy phân tích thiết kế kiến trúc phần mềm cũng như kỹ năng làm việc nhóm.

Do thời gian thực hiện và điều kiện thiết bị phần cứng còn hạn chế, báo cáo và sản phẩm vẫn còn một số điểm cần tiếp tục hoàn thiện. Nhóm xin chân thành cảm ơn sự hướng dẫn của giảng viên bộ môn Kỹ thuật phần mềm ứng dụng cùng các thầy cô Trường Điện - Điện tử, Đại học Bách khoa Hà Nội đã định hướng để nhóm hoàn thành đề tài này.
