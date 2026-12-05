"""Chapters 5, 6, Kết luận, and Mermaid blocks in natural HUST student style."""

from __future__ import annotations

CH5 = {
    "title": "CHƯƠNG 5. THIẾT KẾ VÀ TRIỂN KHAI HỆ THỐNG",
    "5.1_intro": (
        "Hệ thống SmartSwapEV được cài đặt theo mô hình IoT 3 tầng trong bộ giải pháp C# SmartSwapEV.sln "
        "(gồm bốn dự án SmartSwapEV.Core, SmartSwapEV.HardwareSim, SmartSwapEV.Web và SmartSwapEV.Tests). "
        "Khi khởi chạy, máy chủ phục vụ ứng dụng web và API mặc định tại cổng 3000."
    ),
    "5.1_tiers": [
        (
            "Tầng 1 (Thiết bị biên và mô phỏng tủ đổi pin): Lớp mô phỏng viết bằng C# quản lý đồng thời hai trạm "
            "STN-HUST-01 và STN-CG-02 (mỗi trạm 6 ngăn tủ). Tại mỗi chu kỳ hoạt động, thiết bị đọc cảm biến nhiệt độ khoang tủ, "
            "cảm biến khói MQ-2, thông số pin qua chuẩn CAN-Bus và gửi về máy chủ; đồng thời tự ngắt nguồn sạc, bật quạt "
            "và còi báo tại chỗ nếu nhiệt độ từ 60°C hoặc khói từ 380 ppm trở lên. Thư mục esp32-wokwi cũng cung cấp "
            "mã nguồn C++/Arduino tương thích với vi điều khiển ESP32 DevKitC V4."
        ),
        (
            "Tầng 2 (Máy chủ xử lý nghiệp vụ và cơ sở dữ liệu): Tầng tiếp nhận API sử dụng ASP.NET Core Minimal API "
            "với 6 tệp định tuyến nhóm chức năng; tầng nghiệp vụ gồm các dịch vụ xử lý đăng nhập, đổi pin và tính phí, "
            "đánh giá ngưỡng an toàn BMS, đồng bộ thiết bị IoT, xử lý sự cố và phát cập nhật thời gian thực qua SSE; "
            "tầng dữ liệu sử dụng các lớp truy xuất làm việc với SQLite chế độ WAL gồm 18 bảng chuẩn 3NF, kết hợp 3 tiến trình "
            "chạy nền kiểm tra kết nối trạm (mỗi 4 giây), theo dõi khôi phục (mỗi 3 giây) và đồng bộ tủ pin (mỗi 1,5 giây)."
        ),
        (
            "Tầng 3 (Giao diện người dùng): Ứng dụng web SPA nằm trong thư mục wwwroot, xây dựng bằng HTML5, CSS3 "
            "và JavaScript thuần (không dùng framework nặng), cung cấp 9 màn hình phục vụ khách hàng đổi pin "
            "và 8 màn hình điều hành cho quản trị viên."
        ),
    ],
    "esp32_pin_headers": ["Chân ESP32 (GPIO)", "Linh kiện / Ngoại vi", "Chuẩn giao tiếp", "Vai trò trong tủ đổi pin"],
    "esp32_pin_rows": [
        ["GPIO 5 / GPIO 17", "Đầu đọc thẻ RFID MFRC522", "SPI (SS / RST)", "Đọc mã thẻ khách hàng khi quẹt trực tiếp tại tủ để bắt đầu đổi pin."],
        ["GPIO 4", "Cảm biến nhiệt độ DHT22", "1-Wire (3.3V)", "Đo nhiệt độ bên trong khoang tủ theo chu kỳ phục vụ giám sát an toàn."],
        ["GPIO 34", "Cảm biến khói MQ-2", "Analog ADC (0..4095)", "Quy đổi giá trị điện áp sang nồng độ khói (ppm) cảnh báo sớm nguy cơ cháy."],
        ["GPIO 12, 13, 14, 15, 16, 32", "6 Khóa Solenoid 12V (Ngăn 1-6)", "Digital Output", "Đóng hoặc mở chốt cửa từng ngăn theo lệnh điều khiển từ máy chủ."],
        ["GPIO 18, 19, 21, 22, 23, 33", "6 Relay điều khiển sạc (Ngăn 1-6)", "Digital Output", "Đóng/ngắt dòng sạc riêng từng ngăn; ngắt toàn bộ nếu vượt ngưỡng khẩn cấp."],
        ["GPIO 25 / 26 / 27", "Quạt hút / Van dập cháy / Còi", "Digital Output", "Điều khiển cơ cấu tản nhiệt và báo động khi tủ xảy ra quá nhiệt."],
        ["CAN TX/RX (SN65HVD230)", "Giao tiếp BMS khối pin LFP", "CAN-Bus", "Đọc SoC, SoH, điện áp, dòng sạc, nhiệt độ và độ lệch cell (mV)."],
    ],
    "5.2": [
        (
            "Giao diện đăng nhập và đăng ký tài khoản: Màn hình chia hai cột gồm khung giới thiệu thông số mạng lưới "
            "bên trái và khung thao tác bên phải với ba thẻ Đăng nhập mật khẩu, Mã OTP và Đăng ký tài khoản mới, "
            "cùng nút Dùng thử nhanh cho người dùng trải nghiệm ngay."
        ),
        (
            "Giao diện dành cho khách hàng: Hỗ trợ thanh điều hướng bên trái trên màn hình máy tính và thanh menu dưới cùng "
            "trên màn hình điện thoại. Khách hàng có thể xem nhanh pin đang sử dụng, số dư ví, tìm trạm trên bản đồ, "
            "tạo mã QR đổi pin, nạp tiền vào ví, xem thông số BMS, điểm danh nhận ưu đãi và gửi đánh giá dịch vụ."
        ),
        (
            "Giao diện dành cho quản trị viên: Cung cấp trang tổng quan doanh thu và trạng thái 12 ngăn tủ, danh sách trạm "
            "kèm biểu đồ cảm biến theo thời gian thực, bảng thông số toàn bộ đội pin LFP, màn hình theo dõi chỉ số an toàn, "
            "bảng điều khiển mở khóa và chỉnh dòng sạc từ xa (2-25 A), cấu hình ngưỡng cảnh báo, quản lý khách hàng và mã ưu đãi."
        ),
    ],
    "5.3": [
        "Ngôn ngữ C# và nền tảng ASP.NET Core (.NET 10.0 Minimal API): Tổ chức mã nguồn gọn gàng theo kiến trúc phân lớp, xử lý bất đồng bộ mượt mà cho cả API REST thông thường lẫn luồng truyền dữ liệu SSE.",
        "Cơ sở dữ liệu SQLite 3 chế độ WAL (Microsoft.Data.Sqlite 10.0.0): Lưu trữ dữ liệu cục bộ dạng tệp đơn gọn nhẹ, cho phép đọc và ghi đồng thời từ nhiều luồng mà không bị khóa bảng khi nhiều yêu cầu gửi về cùng lúc.",
        "Thuật toán mật mã chuẩn (System.Security.Cryptography): Sử dụng PBKDF2-HMAC-SHA256 (120.000 vòng) để băm mật khẩu và HMAC-SHA256 với phép so sánh thời gian cố định để ký token phiên làm việc và mã QR.",
        "Giao diện web HTML5 / CSS3 / JavaScript thuần kết hợp Canvas 2D và SVG: Giảm thời gian tải trang, tự vẽ bản đồ vị trí trạm, biểu đồ chi tiêu, biểu đồ doanh thu, biểu đồ cảm biến nhiệt độ và mã QR mà không cần thư viện ngoài.",
        "Vi điều khiển ESP32 DevKitC V4 mô phỏng trên Wokwi và bộ kiểm thử xUnit: Giúp kiểm chứng phần cứng biên gần sát thực tế và chạy kiểm thử tự động các quy tắc nghiệp vụ cốt lõi trong giải pháp .NET.",
    ],
    "5.4_test_intro": (
        "Sau khi hoàn thành việc viết mã, nhóm tiến hành chạy toàn bộ bộ kiểm thử tự động xUnit trong dự án SmartSwapEV.Tests "
        "bằng lệnh dotnet test SmartSwapEV-CSharp/SmartSwapEV.sln --no-restore --verbosity normal. "
        "Kết quả ghi nhận 10/10 ca kiểm thử đều đạt (Passed) trong tổng thời gian 1,5448 giây, chi tiết như Bảng 27 dưới đây:"
    ),
    "test_headers": ["STT", "Tên ca kiểm thử (xUnit)", "Nội dung kiểm tra", "Thời gian", "Kết quả"],
    "test_rows": [
        ["1", "PythonPbkdf2HashAndHmacTokenAreCompatible", "Kiểm tra hàm băm PBKDF2-SHA256 và token HMAC khớp đúng với chuẩn dữ liệu quy ước.", "184 ms", "Đạt (Passed)"],
        ["2", "AuthLoginPhoneEmailRegisterAndRbacWork", "Kiểm tra đăng nhập admin, chuẩn hóa SĐT +84, đăng ký tặng 50.000đ và kiểm tra đúng mã trạm khi đổi pin.", "113 ms", "Đạt (Passed)"],
        ["3", "SmsOtpAndBiometricFlowWork", "Kiểm tra luồng gửi/xác thực mã OTP SMS, đăng ký vân tay, đăng nhập nhanh và thu hồi thiết bị.", "69 ms", "Đạt (Passed)"],
        ["4", "FullQrSwapEnergyBillingAndInsufficientBalanceWork", "Kiểm tra trọn vẹn một lượt đổi pin QR áp mã CHAOBAN, trừ tiền ví, đổi chủ pin và chặn khi thiếu số dư.", "74 ms", "Đạt (Passed)"],
        ["5", "BmsDegradationThermalRunawayAndPendingResetGuardsWork", "Kiểm tra phát hiện lỗi lệch cell pin, cảnh báo quá nhiệt và bảo vệ dữ liệu cũ khi đang đặt lại báo động.", "96 ms", "Đạt (Passed)"],
        ["6", "PromosLoyaltyFeedbackOneTimeAndTelemetryPruningWork", "Kiểm tra thêm/xóa mã ưu đãi, lưu điểm thưởng, chặn gửi đánh giá lần hai và giới hạn kích thước bảng telemetry.", "144 ms", "Đạt (Passed)"],
        ["7", "StalePendingSwapAutoExpiresAndFreesStationSlots", "Kiểm tra cơ chế tự động hủy phiên đổi pin bỏ dở quá 10 phút và trả lại trạng thái cho 2 ngăn tủ.", "99 ms", "Đạt (Passed)"],
        ["8", "HealthStaticCorsAndFeedbackOneTimeWork", "Kiểm thử tích hợp kiểm tra API health, tải giao diện web, cấu hình CORS và quy tắc đánh giá một lần.", "553 ms", "Đạt (Passed)"],
        ["9", "EndToEndQrSwapPromosLoyaltyAndSimulatorResetWork", "Kiểm thử tích hợp toàn trình từ đổi pin QR, ưu đãi, điểm thưởng đến chu trình giám sát và đặt lại ngưỡng an toàn.", "234 ms", "Đạt (Passed)"],
        ["10", "SseStreamEmitsConnectedEventAndHeaders", "Kiểm tra luồng cập nhật thời gian thực /api/stream trả về mã 200 cùng sự kiện khởi tạo kết nối.", "140 ms", "Đạt (Passed)"],
    ],
    "screenshots": [
        (
            "fig23_ui_login.png",
            "Giao diện Đăng nhập hệ thống (Mật khẩu, OTP SMS, Đăng ký)",
            "Khi truy cập vào địa chỉ hệ thống, người dùng gặp màn hình đăng nhập gồm phần giới thiệu tổng quan mạng lưới trạm đổi pin bên trái và khung nhập thông tin bên phải. Tại đây hỗ trợ đăng nhập bằng số điện thoại/Gmail, nhận mã OTP SMS, dùng thử nhanh hoặc chọn nhanh tài khoản mẫu để kiểm thử.",
        ),
        (
            "fig24_ui_register.png",
            "Giao diện Đăng ký tài khoản khách hàng mới",
            "Khi chuyển sang thẻ Đăng ký, khách hàng điền họ tên, số điện thoại 10 chữ số, địa chỉ Gmail, biển số xe máy điện và mật khẩu. Ngay sau khi đăng ký thành công, tài khoản mới được cộng sẵn 50.000đ vào ví cùng một viên pin LFP mặc định trên xe để có thể trải nghiệm đổi pin ngay.",
        ),
        (
            "fig25_rider_home.png",
            "Giao diện Trang chủ của khách hàng (Pin trên xe, Ví điện tử, Tác động xanh)",
            "Sau khi đăng nhập với vai trò khách hàng, trang chủ hiển thị trực quan phần trăm pin hiện tại trên xe, số dư ví điện tử, trạm đổi pin gần nhất và thống kê lượng khí thải CO2 đã tiết kiệm được nhờ sử dụng xe máy điện.",
        ),
        (
            "fig26_rider_stations.png",
            "Giao diện Bản đồ trạm đổi pin và lưới 6 ngăn tủ",
            "Ở mục Trạm đổi pin, người dùng quan sát được bản đồ bố trí hai trạm tại khu vực Bách Khoa và Cầu Giấy, khoảng cách ước tính từ vị trí hiện tại, số lượng pin đầy sẵn sàng cũng như trạng thái chi tiết từng ngăn tủ trong lưới 6 ngăn.",
        ),
        (
            "fig27_rider_swap_qr.png",
            "Giao diện Đổi pin với mã QR động và các bước đổi pin",
            "Khi muốn đổi pin, khách hàng vào màn hình Đổi pin để hệ thống sinh mã QR định danh cá nhân kèm đồng hồ đếm ngược 5 phút và chọn mã ưu đãi áp dụng. Thanh tiến trình phía dưới hướng dẫn cụ thể từng bước từ giữ chỗ, mở ngăn trả pin cũ đến khi nhận pin đầy.",
        ),
        (
            "fig28_rider_swap_active.png",
            "Giao diện Phiên đổi pin đang thực hiện và lịch sử đổi pin",
            "Trong quá trình thao tác tại tủ, màn hình cập nhật theo thời gian thực bước hiện tại của phiên đổi pin để người dùng dễ theo dõi (đã mở ngăn nào, pin cũ đã đưa vào hay chưa). Danh sách bên dưới đồng thời lưu lại đầy đủ các lượt đổi pin đã hoàn tất kèm số tiền thực trả.",
        ),
        (
            "fig29_rider_wallet.png",
            "Giao diện Ví điện tử, nạp tiền và biểu đồ chi tiêu 7 ngày",
            "Trang Ví và Thanh toán cho phép khách hàng kiểm tra số dư hiện tại, chọn phương thức và số tiền cần nạp thêm vào ví, theo dõi biểu đồ chi tiêu trong 7 ngày gần nhất và xuất lịch sử giao dịch ra tệp CSV khi cần đối soát.",
        ),
        (
            "fig30_rider_battery.png",
            "Giao diện Theo dõi thông số pin đang sử dụng (SoC, SoH, điện áp, nhiệt độ)",
            "Tại mục Pin của tôi, người dùng xem được vòng tròn mức sạc hiện tại, độ khỏe pin (SoH), điện áp khối pin, nhiệt độ hoạt động, chu kỳ sạc và độ lệch điện áp giữa các cell pin để yên tâm về chất lượng viên pin đang gắn trên xe.",
        ),
        (
            "fig31_rider_rewards.png",
            "Giao diện Ưu đãi, điểm danh 7 ngày và tính tiết kiệm xe điện",
            "Màn hình Ưu đãi hỗ trợ chuỗi điểm danh nhận điểm thưởng hàng ngày, danh sách mã giảm giá đang áp dụng, thông tin hạng thành viên (từ Đồng đến Kim cương) và công cụ ước tính chi phí tiết kiệm được so với xe chạy xăng.",
        ),
        (
            "fig32_rider_feedback.png",
            "Giao diện Gửi đánh giá trải nghiệm dịch vụ",
            "Sau khi trải nghiệm đổi pin tại trạm, khách hàng có thể chọn mức đánh giá từ 1 đến 5 sao, lựa chọn nhóm nội dung góp ý và nhập nhận xét gửi về bộ phận quản trị (mỗi tài khoản thực hiện đánh giá một lần để nhận thưởng điểm tích lũy).",
        ),
        (
            "fig33_rider_profile.png",
            "Giao diện Hồ sơ cá nhân và cài đặt bảo mật tài khoản",
            "Trang Tài khoản cho phép khách hàng chỉnh sửa thông tin cá nhân, cập nhật biển số xe, xem mã thẻ RFID đã gán, đổi mật khẩu đăng nhập và bật hoặc tắt tính năng đăng nhập nhanh bằng sinh trắc học trên thiết bị hiện tại.",
        ),
        (
            "fig34_rider_mobile.png",
            "Giao diện Ứng dụng khách hàng trên màn hình điện thoại (Responsive)",
            "Để thuận tiện cho người đi xe máy điện thao tác trực tiếp ngay trước tủ đổi pin, toàn bộ giao diện khách hàng được thiết kế co giãn tự động theo kích thước màn hình điện thoại với thanh điều hướng phía dưới và nút quét QR đặt ở chính giữa.",
        ),
        (
            "fig35_admin_noc_home.png",
            "Giao diện Trang tổng quan quản trị (Doanh thu 7 ngày và tình trạng 12 ngăn pin)",
            "Khi đăng nhập bằng tài khoản quản trị viên, trang Tổng quan trình bày các chỉ số doanh thu tổng hợp, số lượt đổi pin hoàn tất, tổng lượng điện năng tiêu thụ, biểu đồ doanh thu 7 ngày gần nhất và biểu đồ tỷ lệ trạng thái của 12 ngăn tủ trên toàn mạng lưới.",
        ),
        (
            "fig36_admin_stations.png",
            "Giao diện Quản lý mạng lưới trạm và thông số kỹ thuật tủ pin",
            "Trang Mạng lưới trạm cung cấp thông số vận hành chi tiết của từng trạm gồm nhiệt độ khoang tủ, nồng độ khói, dòng sạc hiện tại, danh sách 6 ngăn kèm nút xem nhanh trạng thái và biểu đồ đường ghi nhận chuỗi dữ liệu cảm biến theo thời gian.",
        ),
        (
            "fig37_admin_fleet_bms.png",
            "Giao diện Quản lý đội pin và thông số BMS toàn mạng lưới",
            "Tại mục Đội pin và BMS, người quản trị có thể theo dõi tập trung toàn bộ các viên pin LFP đang nằm trong hai trạm hoặc đang gắn trên xe của khách hàng với đầy đủ các cột SoC, SoH, điện áp, nhiệt độ và độ lệch điện áp giữa các cell.",
        ),
        (
            "fig38_admin_safety_matrix.png",
            "Giao diện Giám sát chỉ số an toàn tủ pin ở trạng thái hoạt động bình thường",
            "Trang Giám sát hiển thị bảng chỉ số an toàn của từng trạm trong trạng thái vận hành bình thường: nhiệt độ khoang tủ, nồng độ khói, nhiệt độ ngăn cao nhất, độ lệch cell lớn nhất, độ khỏe pin thấp nhất và trạng thái đồng bộ với ngưỡng quy chuẩn.",
        ),
        (
            "fig39_admin_control_rules.png",
            "Giao diện Điều khiển ngăn tủ, cấu hình ngưỡng an toàn và nhật ký hoạt động",
            "Ngay tại khu vực điều hành, quản trị viên có thể mở khóa ngăn tủ, bật/tắt sạc từng ngăn, điều chỉnh giới hạn dòng sạc từ 2,0 A đến 25,0 A, chuyển chế độ bảo trì, cập nhật bảng ngưỡng an toàn hoặc đơn giá điện năng và kiểm tra nhật ký các thao tác vừa thực hiện.",
        ),
        (
            "fig40_admin_customers.png",
            "Giao diện Quản lý khách hàng, doanh thu, hỗ trợ ví và danh sách đánh giá",
            "Mục Khách hàng và Doanh thu liệt kê thông tin tài khoản, số dư ví và tổng số lượt đổi của từng khách hàng, hỗ trợ cộng tiền hoặc hoàn tiền khi cần xử lý giao dịch, đồng thời tổng hợp danh sách phản hồi đánh giá kèm nút xuất báo cáo CSV.",
        ),
        (
            "fig41_admin_rewards.png",
            "Giao diện Quản lý chương trình ưu đãi và hạng thành viên (Quản trị viên)",
            "Cuối cùng, trang Quản lý ưu đãi giúp người quản trị tạo mới mã giảm giá khuyến mãi theo số tiền cố định hoặc theo phần trăm, xóa các mã tùy chỉnh khi hết chiến dịch và theo dõi cấu hình các mức chiết khấu theo hạng thành viên.",
        ),
    ],
}

CH6 = {
    "title": "CHƯƠNG 6. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN",
    "6.1_tech": [
        "Xây dựng hoàn chỉnh phần mềm quản lý trạm đổi pin SmartSwapEV trên nền tảng C# / ASP.NET Core (.NET 10) với cấu trúc phân lớp rõ ràng giữa tầng API, tầng xử lý nghiệp vụ và tầng truy cập dữ liệu.",
        "Thiết kế và chuẩn hóa thành công cơ sở dữ liệu quan hệ gồm 18 bảng đạt dạng chuẩn 3NF trên SQLite chế độ WAL, hỗ trợ ràng buộc khóa ngoại và giao dịch an toàn khi nhiều người dùng thao tác đồng thời.",
        "Cài đặt cơ chế cập nhật thời gian thực bằng Server-Sent Events (/api/stream), các dịch vụ chạy nền kiểm tra kết nối trạm định kỳ và vượt qua 10/10 ca kiểm thử tự động trong SmartSwapEV.Tests.",
    ],
    "6.1_func": [
        "Đáp ứng đầy đủ quy trình đổi pin tự động qua mã QR động và thẻ RFID, kiểm tra tình trạng pin trả về dựa trên các thông số BMS và tính phí minh bạch theo điện năng tiêu thụ thực tế.",
        "Tích hợp quy trình giám sát ngưỡng nhiệt độ, khói và độ lệch cell pin kết hợp cơ chế tự ngắt sạc tại thiết bị biên và khóa liên động từ chối bật sạc trên các ngăn chưa đạt điều kiện an toàn.",
        "Hoàn thiện hệ thống giao diện tiếng Việt trực quan cho cả khách hàng (máy tính và điện thoại) lẫn quản trị viên vận hành mạng lưới trạm.",
    ],
    "6.2": [
        "Dữ liệu phần cứng và cảm biến chạy ở mức mô phỏng: Tầng thiết bị biên hiện chủ yếu hoạt động qua lớp mô phỏng C# và mạch Wokwi ESP32, chưa kết nối với tủ đổi pin công nghiệp thật sử dụng module CAN-Bus và khóa điện 12V ngoài thực tế.",
        "Thanh toán ví và gửi mã OTP dừng ở mức thử nghiệm nội bộ: Mã OTP hiện trả về phục vụ quá trình kiểm thử và việc nạp tiền ví chưa tích hợp trực tiếp qua cổng thanh toán ngân hàng hay nhà mạng SMS.",
        "Giới hạn mở rộng của SQLite khi triển khai quy mô lớn: Cơ sở dữ liệu SQLite WAL hoạt động tốt với quy mô thử nghiệm vài trạm, tuy nhiên nếu mở rộng thành hàng trăm trạm trên nhiều tỉnh thành cần nâng cấp lên hệ quản trị cơ sở dữ liệu phân tán.",
    ],
    "6.3": [
        "Kết nối tủ đổi pin phần cứng thực tế qua giao thức MQTT bảo mật TLS để truyền nhận dữ liệu cảm biến và lệnh điều khiển ổn định ở quy mô lớn.",
        "Tích hợp cổng thanh toán trực tuyến như VietQR, MoMo API và dịch vụ gửi tin nhắn OTP SMS thật nhằm phục vụ người dùng thực tế.",
        "Chuyển đổi cơ sở dữ liệu sang PostgreSQL kết hợp lưu trữ chuỗi thời gian cho bảng bms_telemetry và áp dụng mô hình học máy dự đoán sớm tuổi thọ pin LFP.",
        "Phát triển thêm ứng dụng di động riêng trên Android và iOS để quét camera QR trực tiếp và gửi thông báo đẩy khi có giao dịch hoàn tất.",
    ],
    "conclusion": [
        (
            "Thông qua bài tập lớn môn Kỹ thuật phần mềm ứng dụng (ET3260), nhóm đã áp dụng từng bước quy trình phát triển "
            "phần mềm từ khâu tìm hiểu bài toán thực tế, đặc tả yêu cầu với 26 ca sử dụng và bảng quyết định, phân tích thiết kế "
            "bằng các biểu đồ UML, chuẩn hóa cơ sở dữ liệu 18 bảng đạt chuẩn 3NF cho tới cài đặt hoàn chỉnh bằng C# (.NET 10) "
            "và kiểm thử tự động bằng xUnit."
        ),
        (
            "Hệ thống SmartSwapEV cơ bản đã giải quyết được bài toán tự động hóa quá trình đổi pin xe máy điện, tính phí minh bạch "
            "theo điện năng tiêu thụ qua ví điện tử và nâng cao độ an toàn trong quá trình sạc thông qua việc theo dõi liên tục nhiệt độ, "
            "khói và thông số BMS của từng viên pin. Đây là nền tảng thực tế giúp nhóm rèn luyện tư duy phân tích thiết kế kiến trúc phần mềm "
            "cũng như kỹ năng làm việc nhóm."
        ),
        (
            "Do thời gian thực hiện và điều kiện thiết bị phần cứng còn hạn chế, báo cáo và sản phẩm vẫn còn một số điểm cần tiếp tục hoàn thiện. "
            "Nhóm xin chân thành cảm ơn sự hướng dẫn của giảng viên bộ môn Kỹ thuật phần mềm ứng dụng cùng các thầy cô Trường Điện - Điện tử, "
            "Đại học Bách khoa Hà Nội đã định hướng để nhóm hoàn thành đề tài này."
        ),
    ],
}

MERMAID_BLOCKS = {
    "fig01_uc_auth.png": """```mermaid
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
```""",
    "fig02_uc_swap.png": """```mermaid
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
```""",
    "fig03_uc_wallet_rewards.png": """```mermaid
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
```""",
    "fig04_uc_station_bms.png": """```mermaid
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
```""",
    "fig05_uc_safety_noc.png": """```mermaid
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
```""",
    "fig06_act_auth.png": """```mermaid
flowchart TD
  S((Bắt đầu)) --> C{Chọn kênh xác thực?}
  C -->|Mật khẩu| P[Kiểm tra PBKDF2-SHA256]
  C -->|OTP SMS| O[Xác thực OTP 6 số TTL 300s]
  C -->|Vân tay| B[Đối chiếu SHA-256 secret]
  C -->|Đăng ký / Guest| R[Tạo RIDER +50.000đ + 1 Pin]
  P & O & B & R --> V{Hợp lệ?}
  V -->|Không| E[Trả 400/401/409/429] --> C
  V -->|Có| T[Ký HMAC-SHA256 Token 24h] --> SSE[Mở SSE /api/stream] --> End((Kết thúc))
```""",
    "fig07_act_swap.png": """```mermaid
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
```""",
    "fig08_act_billing.png": """```mermaid
flowchart TD
  S((Bắt đầu)) --> C{Loại giao dịch?}
  C -->|Nạp ví| T1[Kiểm tra 1..50.000.000đ] --> T2[Cộng ví + ghi TOPUP] --> End((Kết thúc))
  C -->|Đổi pin| P1[Tính ΔWh & Phí gốc làm tròn 100đ]
  P1 --> P2[Trừ Voucher + Hạng 0..15%]
  P2 --> BAL{Ví >= phí cuối?}
  BAL -->|Không| E1[400 INSUFFICIENT_BALANCE] --> T1
  BAL -->|Đủ| P3[Trừ ví nguyên tử + SWAP_PAYMENT + Điểm] --> End
```""",
    "fig09_act_safety_2layer.png": """```mermaid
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
```""",
    "fig10_act_incident.png": """```mermaid
flowchart TD
  S((Bắt đầu)) --> A[Quản trị viên mở hồ sơ bảo trì / xử lý cảnh báo]
  A --> B[Ghi nhận bước kiểm tra + Phát thông báo trạm]
  B --> M{Chế độ theo dõi?}
  M -->|Thủ công| M1[Xác nhận từng bước kiểm tra]
  M -->|Tự động| A1[Tiến trình nền kiểm tra mỗi 3s]
  M1 & A1 --> G{Nhiệt độ, khói và kết nối đạt chuẩn?}
  G -->|Chưa đạt| W[Tiếp tục chờ hoặc báo 409] --> M
  G -->|Đạt| D[Đóng hồ sơ RESOLVED & Khôi phục trạm] --> N[Kết thúc thông báo & Phát SSE] --> End((Kết thúc))
```""",
    "fig11_act_control_reset.png": """```mermaid
flowchart TD
  S((Bắt đầu)) --> C[Admin gửi /api/stations/code/control]
  C --> T{Nhóm lệnh?}
  T -->|Bật sạc| CHK{EMERGENCY hoặc ngăn trống/lỗi?}
  CHK -->|Vi phạm| BLK[Chặn 409 SAFETY_INTERLOCK] --> End((Kết thúc))
  CHK -->|An toàn| EXE
  T -->|Chỉnh dòng / Quạt / Còi / Sửa| EXE[Ghi commands PENDING + DB + Audit]
  T -->|RESET_ALARM| EXE
  EXE --> ACK[Tầng 1 thực thi & ACKED] --> End
```""",
    "fig12_seq_auth.png": """```mermaid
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
```""",
    "fig13_seq_swap.png": """```mermaid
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
```""",
    "fig14_seq_telemetry_fire.png": """```mermaid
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
```""",
    "fig15_seq_remote_control.png": """```mermaid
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
```""",
    "fig16_seq_incident.png": """```mermaid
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
```""",
    "fig17_seq_wallet_noc.png": """```mermaid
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
```""",
    "fig18_class_entities.png": """```mermaid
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
```""",
    "fig19_class_layered.png": """```mermaid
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
```""",
    "fig20_class_modules.png": """```mermaid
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
```""",
    "fig21_erd_full.png": """```mermaid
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
```""",
    "fig22_arch_3tier.png": """```mermaid
flowchart TB
  T3["TẦNG 3: Ứng dụng Web SPA (9 màn hình Khách hàng + 8 màn hình Quản trị) - Cổng 3000"]
  T2["TẦNG 2: Máy chủ ASP.NET Core .NET 10 (6 Endpoints, 6 Services, 6 Repositories, 3 HostedServices, SQLite WAL 18 bảng)"]
  T1["TẦNG 1: Thiết bị biên HardwareSim (1,5s) & ESP32 Wokwi (DHT22, MQ-2, MFRC522, tự bảo vệ ngưỡng an toàn)"]
  T3 <-->|REST JSON + SSE /api/stream| T2
  T2 <-->|IStationGateway / HTTP X-Station-Key| T1
```""",
}
