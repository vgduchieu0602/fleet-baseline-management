# Infrastructure Discovery & Software Assessment · v0.1

**Chờ duyệt** · [Phase 1–2](../PHASE-PLAN.md). Người vận hành dùng báo cáo để so sánh các VM. Server owner xác nhận mục đích và trách nhiệm trước khi nhóm thiết kế baseline chọn ứng viên PoC.

## Mục tiêu và phạm vi

Trả lời cho từng VM ba câu hỏi. Máy có gì, dịch vụ thực sự chạy gì, và thay đổi phần mềm nào cần được xem xét thêm? Ưu tiên dữ liệu xuất sẵn đã lọc tại nguồn. Thiết kế thu thập trực tiếp chỉ dùng trong lab được duyệt sau này.

| Đối tượng | Quan sát | Giới hạn |
|---|---|---|
| VM | ID do inventory cấp, Ubuntu/Debian/AL2023, phiên bản, kernel, kiến trúc, model CPU, vCPU online, RAM tổng | Không suy ra tài nguyên host vật lý |
| Disk | Thiết bị khối, kích thước, phân vùng, filesystem cục bộ và dung lượng khả dụng | Tách lớp thiết bị và filesystem, tránh cộng trùng LVM, bỏ đường dẫn mount nhạy cảm |
| Native | Gói đã cài qua cơ sở dữ liệu dpkg hoặc RPM, phiên bản đầy đủ, kiến trúc, quan hệ phụ thuộc | Không suy ra đã dùng apt/dnf để cài hoặc kho lịch sử |
| Nix | Profile được duyệt, phần tử đang hoạt động, output và tham chiếu nếu có bằng chứng | Store path đơn lẻ không chứng minh đã cài trực tiếp |
| Khác | Metadata pip, npm, Snap hoặc manifest vendor được duyệt, file thực thi trong thư mục được phép | Không quét toàn đĩa, không chạy binary để hỏi phiên bản |
| systemd | System service đã cài và đã nạp, trạng thái, MainPID và executable quan sát được | Không bao phủ user units, mọi worker hay nội dung container |

Chỉ đọc trạng thái phần mềm và cấu hình. Không cài, gỡ, nâng cấp, refresh cache, restart, reload, bootstrap, gọi AWS hoặc kết nối production. Business Application chỉ được phân loại. Không lấy secrets, credentials, biến môi trường, đối số tiến trình hoặc nội dung cấu hình dịch vụ.

## Quy trình và đầu ra

1. Kiểm tra [schema](schema.md) với dữ liệu giả lập, đối soát JSON và CSV.
2. Sau phê duyệt riêng, kiểm thử từng nguồn trong [thiết kế Ansible](playbook.md) và đối chiếu số lượng theo nguồn.
3. Ghép executable với gói, dựng đồ thị phụ thuộc và so sánh nhóm máy ngoại tuyến.
4. Server owner duyệt [ma trận sở hữu](ownership.csv). Đội nền tảng dùng [ma trận migration](migration.csv) để đề xuất phương án Phase 3.
5. Hoàn thành khi đạt [tiêu chí và kế hoạch kiểm thử](tests.md). Hai CSV là mẫu có dòng minh họa, không phải kết quả khảo sát.

## Quy tắc review

Phân loại theo vai trò trên từng nhóm máy. OS Foundation duy trì OS và tác vụ khởi động. Common Tools phục vụ nhiều vai trò. Platform Middleware cung cấp dịch vụ nền tảng dùng chung. Business Application thực hiện nghiệp vụ. Khi một runtime phục vụ nhiều mục đích, ghi các bên sử dụng riêng và để lớp chính chờ duyệt.

Package owner kỹ thuật là gói khai báo sở hữu file. Server owner xác nhận nhóm chịu trách nhiệm vận hành, người duyệt thay đổi, nguồn cài thực tế, vai trò, phụ thuộc ngoài máy, bản vá riêng, yêu cầu hỗ trợ, downtime và rollback. Không suy từ tên package, tài khoản chạy service hoặc đường dẫn. Ghi mã nhóm thay cho thông tin cá nhân.

Ưu tiên giữ native cho nền tảng OS. Chỉ đề xuất PoC Nix khi đã xác minh phiên bản trên kiến trúc đích, phụ thuộc ngược, tích hợp systemd, quyền, dữ liệu và đường khôi phục. Thiếu bằng chứng thì giữ trạng thái review. Owner duyệt phân loại không đồng nghĩa với cấp quyền migration.

## Giả định chờ duyệt

Chỉ profile hệ thống và thư mục được owner cho phép. Thiếu quyền thì ghi nhận khoảng trống. Phân tích phụ thuộc trực tiếp và quan hệ ngược trong tập đã thu. Cần chốt danh sách máy, đường dẫn an toàn, người nhận và thời hạn lưu trước khi thu thật.
