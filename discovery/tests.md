# Nghiệm thu và kế hoạch kiểm thử

Chưa có kết quả chạy thực tế. Tầng A dùng dữ liệu giả lập ngoại tuyến. Tầng B cần lab và phê duyệt riêng. Không thử trên production.

| ID | Tầng và tình huống | Điều kiện đạt | Bằng chứng cần lưu |
|---|---|---|---|
| 01 | A · Inventory rỗng, trùng ID, có production hoặc máy lạ | Từ chối toàn lượt trước kết nối, số kết nối bằng 0 | Kết quả kiểm tra danh sách |
| 02 | A · Gói đa kiến trúc, nhiều kernel, epoch, tên có dấu phẩy, ô bắt đầu bằng ký tự công thức | JSON → CSV → dữ liệu chuẩn giữ nguyên tập bản ghi, kiểu, null và phiên bản. Không trùng khóa hoặc tham chiếu hỏng | So sánh từng bảng sau nhập lại |
| 03 | A · Hai VM cùng nhóm có version lệch, nguồn khác, một máy thiếu quyền | Báo đúng sai lệch đã cài sẵn trong mẫu. Không báo thiếu trên nguồn denied hoặc partial | Diff kỳ vọng và thực tế |
| 04 | A · Dependency thay thế, virtual provider, vòng phụ thuộc, tham chiếu Nix chưa rõ | Đảo đúng cạnh trực tiếp đã giải, không tự chọn provider hoặc suy ra ứng dụng | Đồ thị mẫu và danh sách unresolved |
| 05 | A · Bộ dữ liệu giả đặt chuỗi đánh dấu ở env, argv, URL, stderr, tên instance và đường dẫn | Không truy cập nguồn cấm. Không có chuỗi đánh dấu trong dữ liệu truyền, log, cache, JSON và CSV kể cả nhánh lỗi | Nhật ký truy cập giả lập và số lần khớp bằng 0 |
| 06 | A · Bốn lớp phần mềm, thiếu owner, một binary có hai ứng viên | Mọi hàng có lớp hoặc lý do chờ duyệt. Không tự xác nhận owner hoặc cho phép migration. Business Application luôn ngoài phạm vi triển khai | Hai ma trận đã đối chiếu |
| 07 | B · Ubuntu, Debian và Amazon Linux 2023, mỗi dòng ít nhất một VM lab | OS, kernel, CPU, RAM và kích thước disk khớp nguồn tham chiếu cùng đơn vị. Đối soát đầy đủ tập tên, phiên bản và kiến trúc gói native tại cùng thời điểm | Bảng chênh lệch với bản xuất độc lập của owner |
| 08 | B · Máy có và không có Nix, profile cũ, công cụ cài riêng, thiếu binding, thiếu Python, máy mất kết nối | Mỗi máy có kết quả và coverage từng nguồn. Phân biệt rỗng đã xác minh với không thể đọc. Không tự cài công cụ | Bảng coverage và đối chiếu manifest mẫu |
| 09 | A/B · Service active, disabled nhưng đang chạy, inactive, failed, oneshot, interpreter, PID đổi, file deleted và denied | Phân biệt trạng thái bật lúc boot với trạng thái chạy. Đúng executable cho mọi ca có bằng chứng. Không gán nhầm ở ca chưa rõ | So sánh unit, exe_state và ownership với mẫu đã biết. Mô phỏng ca đua PID ngoại tuyến |
| 10 | B · Chạy hai lần trên lab ổn định | Không có thay đổi package DB, profile, cấu hình, unit enablement hoặc restart do discovery. Không có truy vấn repo hay lệnh thay đổi. Hai bản kiểm kê tĩnh khớp sau loại trường thời gian, ID lượt và số liệu biến động | Snapshot trước/sau do lab cung cấp, dấu thời gian khởi động service và audit thao tác đã lọc |

## Điều kiện bàn giao

Tất cả ca áp dụng phải đạt. Thiếu hệ điều hành hoặc thiếu bằng chứng thì ghi chưa kiểm chứng cho nhóm tương ứng. Bất kỳ truy cập nguồn cấm, lộ dữ liệu hoặc thay đổi phần mềm và cấu hình nào đều chặn nghiệm thu. Trường hợp thiếu quyền được xử lý đúng có thể đạt ca kiểm thử xử lý lỗi nhưng không chứng minh kiểm kê đầy đủ.

Đội vận hành ký đối soát số máy và nguồn. Server owner xác nhận các hàng disputed hoặc pending trước khi dùng chúng để quyết định migration. Lưu phiên bản schema, phiên bản Ansible, phạm vi và mã bằng chứng đã lọc cùng biên bản.
