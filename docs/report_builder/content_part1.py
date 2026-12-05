"""Chapters 1, 2, and 3 (3.1, 3.2, 3.4, 3.5, 3.6) written in natural HUST student report style."""

from __future__ import annotations

META = {
    "university": "ĐẠI HỌC BÁCH KHOA HÀ NỘI",
    "school": "TRƯỜNG ĐIỆN – ĐIỆN TỬ",
    "course": "BÁO CÁO BÀI TẬP LỚN: KỸ THUẬT PHẦN MỀM ỨNG DỤNG (ET3260)",
    "topic": (
        "ĐỀ TÀI: XÂY DỰNG PHẦN MỀM QUẢN LÝ MẠNG LƯỚI TRẠM ĐỔI PIN XE MÁY ĐIỆN "
        "SMARTSWAPEV SỬ DỤNG C#, ASP.NET CORE VÀ SQLITE"
    ),
    "class_code": "[Điền Mã lớp]",
    "group_name": "[Điền Tên nhóm]",
    "members": [
        "[Điền Họ và Tên Sinh viên 1 – MSSV]",
        "[Điền Họ và Tên Sinh viên 2 – MSSV]",
        "[Điền Họ và Tên Sinh viên 3 – MSSV]",
        "[Điền Họ và Tên Sinh viên 4 – MSSV]",
        "[Điền Họ và Tên Sinh viên 5 – MSSV]",
    ],
    "instructor": "[Điền Giảng viên hướng dẫn]",
    "date_place": "Hà Nội, tháng 12/2026",
}

CH1 = {
    "title": "CHƯƠNG 1. TỔNG QUAN VỀ ĐỀ TÀI",
    "1.1": [
        (
            "Hiện nay, số lượng người dân và sinh viên sử dụng xe máy điện tại các thành phố lớn như Hà Nội ngày càng tăng nhanh. "
            "Tuy nhiên, việc sạc pin tại nhà hoặc tại các khu nhà trọ, chung cư mini thường mất nhiều thời gian (từ 4 đến 8 giờ) "
            "và tiềm ẩn nguy cơ mất an toàn về điện nếu sạc qua đêm. Mô hình trạm đổi pin tự động ra đời giúp người dùng đổi nhanh "
            "viên pin đã cạn lấy viên pin đầy chỉ trong khoảng một phút."
        ),
        (
            "Mặc dù vậy, nếu một hệ thống trạm đổi pin chỉ hoạt động rời rạc hoặc thiếu phần mềm quản lý tập trung thì quá trình vận hành "
            "vẫn gặp nhiều bất cập trong thực tế như sau:"
        ),
    ],
    "1.1_bullets": [
        "Thông tin về số lượng pin sẵn sàng, mức dung lượng pin (SoC), độ chai pin (SoH) và nhiệt độ trong từng ngăn tủ không được cập nhật liên tục, khiến việc kiểm soát chất lượng pin gặp khó khăn.",
        "Việc theo dõi an toàn nhiệt độ, khói và độ lệch điện áp giữa các cell pin chưa được tự động hóa, dễ dẫn đến chậm trễ khi xử lý các ngăn tủ có dấu hiệu quá nhiệt hoặc suy giảm chất lượng pin.",
        "Quy trình xác thực người dùng, tính tiền điện năng chênh lệch và đối soát lịch sử giao dịch nếu thực hiện thủ công sẽ tốn nhân lực trực trạm, dễ sai sót số liệu và không phục vụ được liên tục 24/7.",
    ],
    "1.2_bullets": [
        "Tính thực tế: Đề tài giải quyết bài toán quản lý trạm đổi pin xe máy điện đang được quan tâm tại các khu vực đông sinh viên và người đi làm như quanh Đại học Bách khoa Hà Nội và khu vực Cầu Giấy.",
        "Nâng cao hiệu quả quản lý: Phần mềm giúp tự động hóa quy trình đổi pin bằng mã QR và thẻ RFID, tính phí minh bạch theo điện năng tiêu thụ thực tế và hỗ trợ người quản trị theo dõi nhiều trạm trên cùng một màn hình.",
        "Ứng dụng kiến thức môn học: Thông qua đề tài, nhóm được thực hành đầy đủ các bước trong quy trình kỹ thuật phần mềm từ khảo sát, đặc tả yêu cầu, vẽ biểu đồ UML, thiết kế cơ sở dữ liệu chuẩn 3NF đến lập trình bằng C# (.NET 10) và kiểm thử hệ thống.",
    ],
    "1.3_bullets": [
        "Xây dựng phần mềm quản lý trạm đổi pin SmartSwapEV hoạt động theo mô hình ứng dụng web kết hợp máy chủ xử lý nghiệp vụ trên nền tảng C# / ASP.NET Core (.NET 10) và cơ sở dữ liệu SQLite.",
        "Số hóa quy trình đổi pin cho khách hàng từ bước đăng nhập, tìm trạm gần nhất, tạo mã QR hoặc quẹt thẻ RFID, kiểm tra tình trạng pin trả lại cho đến thanh toán tự động qua ví điện tử.",
        "Cung cấp trang quản trị giúp theo dõi doanh thu, tình trạng từng ngăn tủ, điều khiển đóng mở khóa ngăn, điều chỉnh dòng sạc và quản lý cảnh báo an toàn.",
        "Tổ chức mã nguồn theo kiến trúc phân lớp rõ ràng và xây dựng bộ kiểm thử tự động xUnit để đảm bảo các chức năng cốt lõi hoạt động ổn định.",
    ],
    "1.4_domain_bullets": [
        "Nghiệp vụ quản lý tài khoản và xác thực người dùng (đăng nhập mật khẩu, mã OTP, sinh trắc học, phân quyền khách hàng và quản trị viên).",
        "Nghiệp vụ quản lý mạng lưới trạm đổi pin, trạng thái 6 ngăn tủ mỗi trạm và thông số kỹ thuật của các viên pin LFP.",
        "Nghiệp vụ đổi pin tự động và tính phí theo lượng điện năng chênh lệch thông qua ví điện tử.",
        "Nghiệp vụ giám sát an toàn nhiệt độ, khói, thông số BMS, điều khiển thiết bị từ xa và lưu vết thao tác hệ thống.",
        "Nghiệp vụ chăm sóc khách hàng gồm quản lý mã ưu đãi, tích điểm thành viên, gửi thông báo và thu nhận đánh giá.",
    ],
    "1.4_scope": [
        "Phạm vi không gian: Xây dựng mô hình thử nghiệm cho 2 trạm đổi pin đặt tại Hà Nội là Trạm Bách Khoa - Cổng Parabol (STN-HUST-01) và Trạm Cầu Giấy - Xuân Thủy (STN-CG-02), mỗi trạm có 6 ngăn chứa pin cùng 12 viên pin LFP tiêu chuẩn.",
        "Phạm vi chức năng: Hệ thống gồm 8 nhóm chức năng chính: xác thực và quản lý tài khoản; tìm trạm và xem lưới ngăn tủ; đổi pin qua QR hoặc RFID; ví điện tử và thanh toán; theo dõi đội pin BMS; giám sát an toàn và cảnh báo; điều khiển thiết bị và cấu hình ngưỡng; quản lý ưu đãi, thông báo và đánh giá.",
        "Phạm vi công nghệ: Backend và lớp mô phỏng phần cứng viết bằng C# trên .NET 10, lưu trữ dữ liệu bằng SQLite chế độ WAL, giao diện người dùng dùng HTML, CSS, JavaScript thuần và phần cứng biên kết nối tương thích với mạch ESP32 trên Wokwi.",
        "Phạm vi dữ liệu: Quản lý tập trung toàn bộ dữ liệu tài khoản, trạm, ngăn tủ, chuỗi dữ liệu cảm biến, phiên đổi pin, lịch sử giao dịch và nhật ký hoạt động.",
    ],
    "1.5.1": [
        "Quản lý xác thực và hồ sơ: Cho phép đăng nhập bằng số điện thoại, Gmail hoặc tên đăng nhập; hỗ trợ mã OTP SMS 6 số, đăng nhập sinh trắc học, đăng ký tài khoản mới, dùng thử nhanh và cấp mã QR đổi pin có thời hạn 5 phút.",
        "Quản lý trạm và ngăn tủ: Hiển thị danh sách trạm theo khoảng cách từ gần đến xa, bản đồ vị trí trạm và trạng thái chi tiết của từng ngăn tủ (trống, đang sạc, sẵn sàng, đang giữ chỗ, lỗi BMS hoặc cách ly).",
        "Quản lý đổi pin QR và RFID: Hỗ trợ khởi tạo phiên đổi pin bằng quét mã QR trên ứng dụng hoặc quẹt thẻ RFID tại tủ, tự động chọn ngăn trống để nhận pin cũ, kiểm tra điều kiện an toàn của pin trả về, mở khóa ngăn cấp pin đầy và hỗ trợ hủy phiên khi chưa đưa pin vào.",
        "Quản lý ví điện tử và thanh toán: Hỗ trợ nạp tiền vào ví qua các phương thức phổ biến, tính phí đổi pin theo công thức phí mở tủ cộng đơn giá điện năng tiêu thụ, áp dụng mã giảm giá và chiết khấu theo hạng thành viên, đồng thời thống kê chi tiêu 7 ngày gần nhất.",
        "Quản lý đội pin và thông số BMS: Theo dõi dung lượng (1800 Wh), mức sạc (SoC), độ khỏe pin (SoH), điện áp, dòng sạc, nhiệt độ và độ lệch điện áp giữa các cell của từng viên pin.",
        "Giám sát an toàn và cảnh báo: Tiếp nhận dữ liệu cảm biến nhiệt độ, khói và BMS theo chu kỳ; phát hiện vượt ngưỡng cảnh báo hoặc khẩn cấp; chống tạo trùng lặp cảnh báo đang mở; hỗ trợ cơ chế tự bảo vệ tại tủ khi quá nhiệt hoặc mất mạng.",
        "Điều khiển thiết bị và cấu hình: Cho phép quản trị viên mở/khóa ngăn, bật/tắt sạc từng ngăn kèm khóa liên động an toàn, chỉnh dòng sạc từ 2,0 A đến 25,0 A, bật/tắt quạt, còi, chuyển chế độ bảo trì và chỉnh sửa bảng ngưỡng an toàn cũng như đơn giá.",
        "Ưu đãi, thông báo và đánh giá: Quản lý các chương trình khuyến mãi, điểm danh nhận điểm thưởng, tính toán quãng đường xanh, gửi thông báo tới khách hàng, lưu nhận xét đánh giá (mỗi tài khoản một lần) và ghi nhật ký kiểm vết.",
    ],
    "1.5.2": [
        "Giao diện dễ sử dụng: Thiết kế bằng tiếng Việt rõ ràng, có chế độ giao diện sáng/tối và tự động co giãn phù hợp cả trên máy tính lẫn điện thoại.",
        "Toàn vẹn dữ liệu: Các thao tác đổi pin và trừ tiền ví được xử lý trong giao dịch cơ sở dữ liệu chặt chẽ, tránh tình trạng trừ nhầm tiền hoặc cấp trùng ngăn tủ.",
        "Bảo mật thông tin: Mật khẩu người dùng được băm bằng PBKDF2-SHA256 kèm salt ngẫu nhiên; token xác thực và mã QR được ký bằng HMAC-SHA256; phân tách rõ quyền hạn giữa khách hàng và quản trị viên.",
        "Hoạt động ổn định: Cơ sở dữ liệu SQLite bật chế độ WAL cho phép đọc và ghi đồng thời mượt mà; có tiến trình kiểm tra mất kết nối trạm định kỳ mỗi 4 giây và tự động hủy phiên đổi pin bỏ dở quá 10 phút.",
        "Dễ bảo trì và mở rộng: Mã nguồn chia tách theo mô hình phân lớp, giúp dễ dàng bổ sung thêm trạm mới hoặc nâng cấp hệ quản trị cơ sở dữ liệu về sau.",
    ],
    "1.6.1": [
        "Phương pháp tìm hiểu và phân tích nghiệp vụ: Nhóm tham khảo quy trình hoạt động thực tế của các mô hình trạm đổi pin xe máy điện để xác định các bước giao dịch, thông số cần giám sát của pin LFP và các yêu cầu đảm bảo an toàn khi sạc.",
        "Phương pháp phân tích thiết kế hướng đối tượng (UML): Sử dụng ngôn ngữ mô hình hóa UML để xây dựng biểu đồ Use Case, đặc tả chi tiết kèm bảng quyết định, biểu đồ Activity, biểu đồ Sequence và biểu đồ Class.",
        "Phương pháp thiết kế cơ sở dữ liệu: Xây dựng sơ đồ thực thể liên kết (ERD), chuyển đổi sang các bảng quan hệ và chuẩn hóa dữ liệu đạt chuẩn 3NF trước khi viết mã tạo bảng trên SQLite.",
        "Phương pháp lập trình và kiểm thử: Cài đặt mã nguồn theo kiến trúc 3 tầng bằng C#, kết hợp viết các bài kiểm thử đơn vị và kiểm thử tích hợp API bằng xUnit để kiểm tra lại toàn bộ chức năng.",
    ],
    "1.6.2": [
        "Ngôn ngữ và nền tảng phát triển: Ngôn ngữ C# trên .NET 10.0 với ASP.NET Core Minimal API cho máy chủ backend và dịch vụ chạy nền.",
        "Hệ quản trị cơ sở dữ liệu: SQLite 3 (thư viện Microsoft.Data.Sqlite 10.0.0) cấu hình chế độ WAL.",
        "Giao diện phía người dùng: HTML5, CSS3 và JavaScript thuần, sử dụng Canvas 2D và SVG để vẽ bản đồ trạm, biểu đồ doanh thu, biểu đồ cảm biến và mã QR.",
        "Mô phỏng phần cứng và mạch nhúng: Lớp mô phỏng tủ đổi pin viết bằng C# kết hợp chương trình mẫu cho vi điều khiển ESP32 DevKitC V4 mô phỏng trên Wokwi.",
        "Công cụ hỗ trợ: Visual Studio Code, .NET SDK, xUnit 2.9.3 và Git để quản lý phiên bản mã nguồn.",
    ],
}

CH2 = {
    "title": "CHƯƠNG 2. KHẢO SÁT VÀ PHÂN TÍCH HỆ THỐNG",
    "2.1": [
        "Quy trình nhận và trả pin truyền thống: Nếu chưa có phần mềm tự động, việc kiểm tra thẻ thành viên hoặc xác nhận lượt đổi pin phải thực hiện thủ công qua nhân viên trực trạm, hạn chế thời gian phục vụ và khó mở rộng nhiều điểm đổi pin.",
        "Quy trình kiểm tra tình trạng pin: Các thông số như phần trăm dung lượng còn lại, độ chai pin, nhiệt độ cell hay độ lệch điện áp giữa các cell thường không được ghi nhận tự động mỗi lần khách trả pin vào tủ, dẫn đến nguy cơ cấp nhầm viên pin yếu cho khách kế tiếp.",
        "Quy trình giám sát an toàn tủ sạc: Tủ sạc thông thường thiếu cảm biến nhiệt độ từng ngăn và cảm biến khói kết nối về trung tâm điều hành, nên khi có dấu hiệu tăng nhiệt bất thường khó kịp thời hạ dòng sạc hoặc ngắt nguồn riêng từng ngăn.",
        "Quy trình thanh toán và thống kê doanh thu: Việc thu tiền mặt hoặc tính đồng giá theo lượt không phản ánh đúng lượng điện năng khách hàng đã sử dụng, đồng thời gây khó khăn khi tổng hợp doanh thu và đối soát giao dịch cuối ngày.",
    ],
    "2.2_bullets": [
        "Thao tác thủ công, chưa tự phục vụ 24/7: Người dùng chưa thể tự quét mã QR hoặc quẹt thẻ RFID để đổi pin nhanh vào ban đêm hoặc tại các trạm không có nhân viên trực.",
        "Khó phát hiện sớm rủi ro mất an toàn pin: Thiếu cơ chế đối chiếu thông số BMS tự động khi nhận pin trả về và thiếu cơ chế khóa liên động ngăn không cho bật sạc ở những ngăn đang có lỗi.",
        "Thiếu công cụ quản lý tập trung nhiều trạm: Người quản trị chưa theo dõi được trạng thái tất cả các ngăn tủ, lịch sử dòng sạc và doanh thu theo thời gian thực trên cùng một hệ thống.",
    ],
    "2.3.1": [
        "Yêu cầu chức năng phía Khách hàng: Đăng nhập đa dạng phương thức, tìm kiếm trạm đổi pin và xem trạng thái 6 ngăn, thực hiện đổi pin bằng QR/RFID, nạp tiền và thanh toán tự động qua ví, theo dõi thông số pin đang gắn trên xe, xem điểm thưởng ưu đãi và gửi đánh giá dịch vụ.",
        "Yêu cầu chức năng phía Tủ phần cứng: Gửi dữ liệu nhiệt độ, khói và thông số BMS 6 ngăn định kỳ về máy chủ; tiếp nhận và xác nhận các lệnh mở/khóa ngăn, bật/tắt sạc, chỉnh dòng sạc; tự động ngắt sạc bảo vệ tại chỗ khi vượt ngưỡng nguy hiểm.",
        "Yêu cầu chức năng phía Quản trị viên: Xem báo cáo doanh thu và tình trạng 12 ngăn toàn mạng lưới, giám sát bảng chỉ số an toàn và cảnh báo, điều khiển từ xa thiết bị từng ngăn, cấu hình ngưỡng an toàn và đơn giá cước, quản lý khách hàng, mã ưu đãi, thông báo và nhật ký kiểm vết.",
    ],
    "2.3_table_headers": ["Tiêu chí", "Mô tả yêu cầu phi chức năng"],
    "2.3_table_rows": [
        ["Hoạt động", "Hệ thống kết nối tập trung qua mạng HTTP, phục vụ người dùng 24/7; tủ phần cứng vẫn duy trì tự bảo vệ tại chỗ nếu tạm mất kết nối mạng."],
        ["Hiệu suất", "Đồng bộ dữ liệu phần cứng mỗi 1,5 giây; cập nhật trạng thái lên giao diện quản trị và khách hàng qua kết nối SSE gần như tức thì."],
        ["Ngôn ngữ và đơn vị", "Giao diện hiển thị hoàn toàn bằng tiếng Việt; sử dụng đơn vị tiền tệ VNĐ (làm tròn bậc 100 đồng), kWh, °C, ppm, mV và km."],
        ["Bảo mật", "Mật khẩu băm PBKDF2-SHA256; token phiên và mã QR ký HMAC-SHA256; phân quyền chặt chẽ giữa khách hàng và quản trị viên; trạm IoT xác thực bằng X-Station-Key."],
        ["Độ tin cậy", "CSDL SQLite WAL bật kiểm tra khóa ngoại và khóa đồng bộ luồng; có tiến trình kiểm tra mất kết nối trạm (quá 18 giây) và tự hủy phiên đổi pin treo quá 10 phút."],
        ["Khả năng sử dụng", "Giao diện đơn giản, trực quan cho cả người không chuyên về kỹ thuật, hỗ trợ chế độ Sáng/Tối và hiển thị tốt trên màn hình điện thoại."],
    ],
}

CH3_INTRO = {
    "title": "CHƯƠNG 3. PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG",
    "3.1_intro": (
        "Để giải quyết các vấn đề đã phân tích ở Chương 2, hệ thống SmartSwapEV được thiết kế dựa trên các định hướng chính sau:"
    ),
    "3.1_pillars": [
        "Số hóa toàn bộ quy trình nghiệp vụ từ khâu xác thực khách hàng, kiểm tra pin BMS, đóng mở ngăn tủ, tính tiền theo điện năng tiêu thụ cho đến thống kê doanh thu và chăm sóc khách hàng.",
        "Xây dựng phần mềm theo kiến trúc phân lớp rõ ràng gồm tầng trình diễn (API Endpoints và giao diện web), tầng xử lý nghiệp vụ (Services), tầng truy cập dữ liệu (Repositories) và tầng thiết bị biên (HardwareSim / ESP32).",
        "Quản lý dữ liệu tập trung trên SQLite chế độ WAL nhằm đảm bảo tính nhất quán khi nhiều người dùng và nhiều tủ đổi pin truy cập cùng lúc.",
        "Tích hợp cơ chế giám sát an toàn nhiều lớp kết hợp khóa liên động để chặn bật sạc trên các ngăn có lỗi BMS hoặc khi trạm đang cảnh báo khẩn cấp.",
        "Thiết kế giao diện thân thiện bằng HTML/CSS/JavaScript thuần, tự động cập nhật trạng thái qua Server-Sent Events mà không cần tải lại trang.",
    ],
    "uc_groups": [
        {
            "sec": "3.2.1. Phân rã chức năng: Xác thực, Tài khoản và Bảo mật đa kênh",
            "fig_file": "fig01_uc_auth.png",
            "fig_cap": "Biểu đồ Use Case phân hệ Xác thực, Tài khoản và Bảo mật đa kênh",
            "tbl_cap": "Bảng phân rã chức năng Xác thực, Tài khoản và Bảo mật đa kênh",
            "rows": [
                ["Đăng nhập mật khẩu (SĐT/Gmail/Username)", "Khách hàng, Quản trị viên"],
                ["Đăng nhập bằng mã OTP SMS (6 số)", "Khách hàng, Quản trị viên"],
                ["Đăng nhập và Quản lý thiết bị Sinh trắc học", "Khách hàng, Quản trị viên"],
                ["Dùng thử nhanh (Guest) và Đăng ký tài khoản mới", "Khách hàng"],
                ["Cập nhật hồ sơ cá nhân và Đổi mật khẩu", "Khách hàng, Quản trị viên"],
                ["Cấp mã QR đổi pin động", "Khách hàng"],
            ],
        },
        {
            "sec": "3.2.2. Phân rã chức năng: Tìm trạm và Đổi pin tự động (QR/RFID)",
            "fig_file": "fig02_uc_swap.png",
            "fig_cap": "Biểu đồ Use Case phân hệ Tìm trạm và Đổi pin tự động (QR/RFID)",
            "tbl_cap": "Bảng phân rã chức năng Tìm trạm và Đổi pin tự động",
            "rows": [
                ["Tìm trạm đổi pin và xem chi tiết lưới 6 ngăn", "Khách hàng"],
                ["Khởi tạo phiên đổi pin qua mã QR động", "Khách hàng"],
                ["Quẹt thẻ RFID mở phiên đổi pin", "Khách hàng, Tủ đổi pin ESP32"],
                ["Đặt pin cũ vào tủ và kiểm định thông số BMS", "Khách hàng, Tủ đổi pin ESP32"],
                ["Nhận pin đầy, đóng cửa và khóa ngăn tự động", "Khách hàng, Tủ đổi pin ESP32"],
                ["Hủy phiên đổi pin và theo dõi lịch sử / pin cá nhân", "Khách hàng"],
            ],
        },
        {
            "sec": "3.2.3. Phân rã chức năng: Ví điện tử, Thanh toán, Ưu đãi và Đánh giá",
            "fig_file": "fig03_uc_wallet_rewards.png",
            "fig_cap": "Biểu đồ Use Case phân hệ Ví điện tử, Thanh toán, Ưu đãi và Đánh giá",
            "tbl_cap": "Bảng phân rã chức năng Ví điện tử, Thanh toán, Ưu đãi và Đánh giá",
            "rows": [
                ["Nạp tiền vào ví điện tử", "Khách hàng"],
                ["Thanh toán tự động theo kWh, mã ưu đãi và hạng thành viên", "Khách hàng"],
                ["Xem thống kê chi tiêu 7 ngày, tác động xanh và xuất CSV", "Khách hàng"],
                ["Điểm danh 7 ngày, hộp quà bí mật, đổi điểm và giới thiệu", "Khách hàng"],
                ["Gửi đánh giá dịch vụ một lần", "Khách hàng"],
                ["Quản lý mã ưu đãi, hỗ trợ nạp/hoàn tiền ví và xem phản hồi", "Quản trị viên"],
            ],
        },
        {
            "sec": "3.2.4. Phân rã chức năng: Quản lý Trạm, Ngăn tủ, Đội pin và BMS",
            "fig_file": "fig04_uc_station_bms.png",
            "fig_cap": "Biểu đồ Use Case phân hệ Quản lý Trạm, Ngăn tủ, Đội pin và BMS",
            "tbl_cap": "Bảng phân rã chức năng Quản lý Trạm, Ngăn tủ, Đội pin và BMS",
            "rows": [
                ["Gửi gói tin Telemetry cảm biến và BMS định kỳ", "Tủ đổi pin ESP32"],
                ["Giám sát mạng lưới trạm và toàn bộ đội pin LFP", "Quản trị viên"],
                ["Mở/khóa ngăn tủ và điều chỉnh dòng sạc (2–25 A)", "Quản trị viên, Tủ đổi pin ESP32"],
                ["Bật/tắt relay sạc, quạt thông gió và còi báo", "Quản trị viên, Tủ đổi pin ESP32"],
                ["Cách ly, sửa chữa ngăn lỗi và chuyển chế độ bảo trì", "Quản trị viên"],
                ["Kiểm tra mất kết nối trạm và hủy phiên treo quá hạn", "Watchdog nền (4s)"],
            ],
        },
        {
            "sec": "3.2.5. Phân rã chức năng: Giám sát An toàn, Xử lý Sự cố và Báo cáo NOC",
            "fig_file": "fig05_uc_safety_noc.png",
            "fig_cap": "Biểu đồ Use Case phân hệ Giám sát An toàn, Xử lý Sự cố và Báo cáo NOC",
            "tbl_cap": "Bảng phân rã chức năng Giám sát An toàn, Xử lý Sự cố và Báo cáo NOC",
            "rows": [
                ["Tự bảo vệ Edge Fail-Safe tại biên khi vượt ngưỡng nguy hiểm", "Tủ đổi pin ESP32"],
                ["Đánh giá luật an toàn BMS và chống trùng lặp cảnh báo", "Tủ đổi pin ESP32"],
                ["Xác nhận/đóng cảnh báo và đặt lại báo động", "Quản trị viên"],
                ["Quản lý sự cố và theo dõi tiến trình khắc phục", "Quản trị viên, Auto-Resolver (3s)"],
                ["Cấu hình ngưỡng an toàn và đơn giá cước trạm", "Quản trị viên"],
                ["Phát thông báo toàn trạm, xem doanh thu và nhật ký kiểm vết", "Quản trị viên"],
            ],
        },
    ],
    "activities": [
        (
            "3.4.1. Quy trình Xác thực đa kênh (Mật khẩu, OTP SMS, Sinh trắc học, Guest)",
            "Người dùng mở màn hình đăng nhập và lựa chọn một trong bốn hình thức: nhập mật khẩu theo số điện thoại hoặc Gmail, xác thực bằng mã OTP 6 chữ số có thời hạn 300 giây, mở khóa bằng sinh trắc học đã liên kết với thiết bị, hoặc đăng ký tài khoản mới và dùng thử nhanh. Khi thông tin hợp lệ, hệ thống tạo token xác thực và kết nối kênh dữ liệu thời gian thực để đưa người dùng vào giao diện chính.",
            "fig06_act_auth.png",
            "Biểu đồ Activity quy trình Xác thực đa kênh (Mật khẩu, OTP SMS, Sinh trắc học, Dùng thử)",
        ),
        (
            "3.4.2. Quy trình Đổi pin tự động QR / RFID và Kiểm định BMS pin trả lại",
            "Khách hàng tạo mã QR trên ứng dụng hoặc quẹt thẻ RFID tại tủ đổi pin. Hệ thống kiểm tra trạng thái hoạt động của trạm, số dư ví tối thiểu, viên pin đang gắn trên xe, ngăn trống để nhận pin cũ và ngăn có pin đầy đạt chuẩn. Nếu đủ điều kiện, hệ thống giữ chỗ hai ngăn và mở khóa ngăn trả pin. Sau khi khách đưa pin cũ vào và đóng cửa, máy chủ đọc thông số BMS để đánh giá: nếu pin đạt chuẩn sẽ chuyển sang sạc, nếu có lỗi nhiệt độ, lệch cell hoặc chai pin sẽ tự động cách ly hoặc đánh dấu lỗi trước khi mở khóa ngăn cấp pin mới.",
            "fig07_act_swap.png",
            "Biểu đồ Activity quy trình Đổi pin tự động QR/RFID và Kiểm định BMS pin trả lại",
        ),
        (
            "3.4.3. Quy trình Nạp ví, Áp mã ưu đãi và Thanh toán tự động theo kWh",
            "Đối với thao tác nạp ví, người dùng chọn kênh thanh toán và nhập số tiền trong giới hạn từ 1 đồng đến 50.000.000 đồng để cộng vào số dư ví. Đối với thanh toán đổi pin, hệ thống tính lượng điện năng chênh lệch dựa trên phần trăm dung lượng pin nhận và pin trả, quy đổi sang phí dịch vụ làm tròn đến hàng trăm đồng, trừ tiếp ưu đãi từ mã giảm giá và mức chiết khấu hạng thành viên rồi thực hiện trừ tiền vào ví.",
            "fig08_act_billing.png",
            "Biểu đồ Activity quy trình Nạp ví, Áp mã ưu đãi và Thanh toán tự động theo kWh",
        ),
        (
            "3.4.4. Quy trình Thu nhận Telemetry và Chống cháy nổ 2 lớp (Edge Fail-Safe + Cloud BMS)",
            "Quy trình giám sát an toàn được chia thành hai lớp độc lập. Ở lớp thiết bị biên, bộ điều khiển tủ đọc cảm biến nhiệt độ, khói và thông số BMS mỗi chu kỳ; nếu phát hiện nhiệt độ từ 60°C hoặc khói từ 380 ppm trở lên, tủ tự ngắt toàn bộ relay sạc và bật quạt, dập cháy, còi ngay cả khi mất WiFi. Khi có kết nối mạng, dữ liệu được gửi về máy chủ để tiếp tục đánh giá chi tiết từng ngăn, chống sinh trùng lặp cảnh báo và đồng bộ trạng thái lên màn hình quản trị.",
            "fig09_act_safety_2layer.png",
            "Biểu đồ Activity quy trình Thu nhận Telemetry và Chống cháy nổ 2 lớp (Edge Fail-Safe + Cloud BMS)",
        ),
        (
            "3.4.5. Quy trình Xử lý Cảnh báo và Bảo trì Trạm",
            "Khi có cảnh báo vượt ngưỡng hoặc khi quản trị viên mở phiên bảo trì trạm, hệ thống lưu lại danh sách các bước cần kiểm tra và phát thông báo tới khách hàng nếu sự cố ảnh hưởng đến việc đổi pin. Quản trị viên có thể tự xác nhận hoàn thành từng bước theo trình tự hoặc bật chế độ tự động kiểm tra để tiến trình nền đối chiếu điều kiện an toàn vật lý định kỳ mỗi 3 giây cho đến khi trạm khôi phục bình thường.",
            "fig10_act_incident.png",
            "Biểu đồ Activity quy trình Xử lý Cảnh báo và Bảo trì Trạm",
        ),
        (
            "3.4.6. Quy trình Điều khiển từ xa, Khóa liên động an toàn và Đặt lại báo động",
            "Khi quản trị viên gửi lệnh điều khiển từ màn hình quản trị, dịch vụ xử lý sẽ kiểm tra tham số hợp lệ như số thứ tự ngăn từ 1 đến 6 hoặc dòng sạc từ 2,0 A đến 25,0 A. Riêng với thao tác bật sạc, hệ thống áp dụng khóa liên động an toàn để từ chối nếu ngăn đang trống, đang lỗi BMS hoặc tủ đang ở trạng thái khẩn cấp. Các lệnh hợp lệ được ghi vào hàng đợi để tủ phần cứng thực thi và phản hồi xác nhận.",
            "fig11_act_control_reset.png",
            "Biểu đồ Activity quy trình Điều khiển từ xa, Khóa liên động an toàn và Đặt lại báo động",
        ),
    ],
    "sequences": [
        (
            "3.5.1. Biểu đồ Sequence: Chức năng Đăng nhập, OTP SMS và Xác thực sinh trắc học",
            "Biểu đồ minh họa trình tự trao đổi dữ liệu giữa giao diện người dùng, tầng tiếp nhận API xác thực, dịch vụ kiểm tra mật khẩu và mã băm, cùng tầng truy cập bảng tài khoản người dùng trên SQLite cho ba phương thức đăng nhập.",
            "fig12_seq_auth.png",
            "Biểu đồ Sequence chức năng Đăng nhập, OTP SMS và Xác thực sinh trắc học",
        ),
        (
            "3.5.2. Biểu đồ Sequence: Chức năng Đổi pin tự động QR / RFID và Thanh toán theo kWh",
            "Biểu đồ mô tả sự phối hợp giữa ứng dụng hoặc tủ phần cứng với các lớp xử lý đổi pin phía máy chủ qua ba giai đoạn: khởi tạo và giữ chỗ hai ngăn, kiểm định BMS khi khách trả pin cũ, và mở ngăn cấp pin đầy kèm trừ tiền ví theo lượng điện năng chênh lệch.",
            "fig13_seq_swap.png",
            "Biểu đồ Sequence chức năng Đổi pin tự động QR/RFID và Thanh toán theo kWh",
        ),
        (
            "3.5.3. Biểu đồ Sequence: Thu nhận Telemetry và Kích hoạt chống cháy nổ 2 lớp",
            "Biểu đồ trình bày chu trình đồng bộ định kỳ từ tủ đổi pin về máy chủ, bao gồm bước tự bảo vệ tại chỗ, kiểm tra tránh ghi đè dữ liệu cũ khi đang đặt lại báo động, đánh giá luật an toàn BMS và trả danh sách lệnh điều khiển xuống lại thiết bị.",
            "fig14_seq_telemetry_fire.png",
            "Biểu đồ Sequence chức năng Thu nhận Telemetry và Kích hoạt chống cháy nổ 2 lớp",
        ),
        (
            "3.5.4. Biểu đồ Sequence: Điều khiển phần cứng từ xa và Khóa liên động an toàn",
            "Biểu đồ thể hiện luồng xử lý khi quản trị viên gửi lệnh điều khiển ngăn tủ hoặc dòng sạc, kiểm tra điều kiện khóa liên động, lưu lệnh xuống cơ sở dữ liệu kèm nhật ký kiểm vết và đồng bộ xuống phần cứng.",
            "fig15_seq_remote_control.png",
            "Biểu đồ Sequence chức năng Điều khiển phần cứng từ xa và Khóa liên động an toàn",
        ),
        (
            "3.5.5. Biểu đồ Sequence: Quản lý Cảnh báo, Bảo trì và Tự động kiểm tra khôi phục",
            "Biểu đồ minh họa quá trình quản trị viên ghi nhận hồ sơ xử lý bảo trì hoặc sự cố và cách tiến trình nền theo dõi điều kiện nhiệt độ, khói và kết nối mạng mỗi 3 giây trước khi đóng thông báo cho khách hàng.",
            "fig16_seq_incident.png",
            "Biểu đồ Sequence chức năng Quản lý Cảnh báo, Bảo trì và Tự động kiểm tra khôi phục",
        ),
        (
            "3.5.6. Biểu đồ Sequence: Nạp ví, Quản lý Ưu đãi và Thống kê Doanh thu NOC",
            "Biểu đồ trình bày các tương tác giao dịch nạp tiền ví điện tử, phát hành mã giảm giá mới, truy vấn thống kê quãng đường xanh của khách hàng và tổng hợp báo cáo doanh thu cho quản trị viên.",
            "fig17_seq_wallet_noc.png",
            "Biểu đồ Sequence chức năng Nạp ví, Quản lý Ưu đãi và Thống kê Doanh thu NOC",
        ),
    ],
    "classes": [
        (
            "3.6.1. Biểu đồ lớp các Thực thể dữ liệu và Miền nghiệp vụ",
            "Biểu đồ thể hiện các lớp thực thể chính trong hệ thống gồm người dùng, trạm đổi pin, ngăn tủ, viên pin, phiên đổi pin, giao dịch ví, quy tắc an toàn, cảnh báo, lệnh điều khiển và thiết bị sinh trắc học cùng các thuộc tính và quan hệ kết nối.",
            "fig18_class_entities.png",
            "Biểu đồ lớp các Thực thể dữ liệu và Miền nghiệp vụ SmartSwapEV",
        ),
        (
            "3.6.2. Biểu đồ lớp Kiến trúc phân lớp 3 tầng (.NET 10)",
            "Biểu đồ mô tả cách phân tách phụ thuộc một chiều giữa giao diện ứng dụng và các endpoint API ở tầng trên, khối mô phỏng phần cứng giao tiếp qua cổng kết nối trung gian, tầng dịch vụ nghiệp vụ ở giữa và tầng truy cập cơ sở dữ liệu SQLite ở dưới cùng.",
            "fig19_class_layered.png",
            "Biểu đồ lớp Kiến trúc phân lớp 3 tầng và Clean Layering (.NET 10)",
        ),
        (
            "3.6.3. Biểu đồ quan hệ kiến trúc các lớp chức năng chi tiết",
            "Biểu đồ trình bày mối liên kết cụ thể giữa từng nhóm endpoint xử lý yêu cầu HTTP, các dịch vụ chạy nền, năm dịch vụ nghiệp vụ chính kết hợp bộ kiểm tra an toàn BMS và sáu lớp truy xuất dữ liệu tương ứng.",
            "fig20_class_modules.png",
            "Biểu đồ quan hệ kiến trúc các lớp Endpoint – Service – Repository – HostedService",
        ),
    ],
}
