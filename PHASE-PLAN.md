# Kế hoạch Fleet Baseline Management

[Project brief](PROJECT-BRIEF.md) · Bản đề xuất để review. Tất cả phase đều chưa thực hiện. **Proof** mô tả bằng chứng cần thu sau này.

Phase 1–3 xác định phạm vi và thiết kế. Phase 4 kiểm tra Nix trong lab. Phase 5 và 6 có thể thực hiện độc lập sau Phase 4. Phase 7 tích hợp các phương án đã đạt. Phase 8 kiểm chứng lại và bàn giao.

Mỗi báo cáo thử nghiệm cần ghi nhóm OS, phiên bản, kiến trúc, mã máy lab, bản baseline, thời điểm, kết quả mong đợi và thực tế. Loại bỏ bí mật khỏi log. Chỉ thực hiện thử nghiệm khi có phạm vi lab và quyền thao tác được duyệt riêng.

## Phase 1. Infrastructure Discovery

**Goal** Xác định những máy thuộc phạm vi và cách chia nhóm thử nghiệm.

**Scope** Đối chiếu danh sách VM được cung cấp với dữ liệu hệ điều hành, kiến trúc, môi trường, vai trò, chủ quản, dung lượng, kết nối tới nguồn gói và điều kiện chạy Ansible. Ưu tiên bản xuất có sẵn.

**Deliverables** Danh mục VM theo mã định danh, bảng nhóm OS × phiên bản × kiến trúc, danh sách thông tin thiếu và đề xuất máy lab đại diện.

**Acceptance Criteria** Mỗi bản ghi nguồn được ánh xạ tới một máy duy nhất hoặc có lý do loại trừ, trùng lặp hay chưa xác định. Tách rõ production khỏi lab. Cả ba dòng OS đều có trạng thái hiện diện hoặc thiếu dữ liệu.

**Dependencies** Danh sách nguồn có ngày chốt và người xác nhận phạm vi. Nếu chưa có nguồn đối chiếu thì chưa thể kết luận độ bao phủ.

**Proof** Lưu bảng đối soát số bản ghi theo trạng thái, danh sách mã trùng và một mẫu đã ẩn thông tin nhạy cảm cho từng nhóm có dữ liệu.

## Phase 2. Software Inventory and Assessment

**Goal** Biết phần mềm nào đang dùng, do đâu cung cấp và có thể chuẩn hóa bằng cách nào.

**Scope** Xem danh sách gói APT/DNF, Nix nếu có, binary cài thủ công, đường dẫn thực thi, dịch vụ, phiên bản, nguồn kho và phụ thuộc. Ghi riêng NGINX, Docker và runtime liên quan. Chỉ ghi nhận ràng buộc của ứng dụng hiện hữu.

**Deliverables** Inventory phần mềm theo máy, bảng chênh lệch phiên bản và danh sách ứng viên giữ native, chuyển sang Nix hoặc cần điều tra.

**Acceptance Criteria** Mỗi máy Phase 1 có trạng thái khảo sát. Mỗi thành phần phát hiện được có phân loại, nguồn và phiên bản hoặc ghi rõ phần chưa biết. Mọi trường hợp trùng binary hay nhiều nguồn quản lý đều có hướng xử lý trước khi chuyển đổi.

**Dependencies** Danh mục Phase 1 và dữ liệu gói, dịch vụ, đường dẫn được phép sử dụng.

**Proof** Đối chiếu báo cáo với dữ liệu gốc theo mã máy. Truy vết từ dịch vụ tới binary và nguồn cài đặt cho NGINX, Docker nếu hiện diện. Phân biệt vắng mặt với chưa khảo sát.

## Phase 3. Server Baseline Design

**Goal** Định nghĩa trạng thái mong muốn có thể kiểm tra cho từng nhóm máy.

**Scope** Tách OS Foundation, common packages dùng chung và platform packages theo vai trò. Quy định nguồn phiên bản, ưu tiên PATH, cấu hình, tài khoản dịch vụ, thời điểm restart, xử lý sai lệch và ngoại lệ.

**Deliverables** Ma trận trách nhiệm theo nhóm, đặc tả baseline có phiên bản, chính sách cập nhật và bảng khôi phục cho từng loại thay đổi.

**Acceptance Criteria** Mỗi thành phần trong baseline có một nguồn quản lý phiên bản, lý do lựa chọn, phép kiểm tra và cách khôi phục hoặc điều kiện chặn cập nhật. Không để Nix thay thế công cụ OS thiết yếu qua PATH. Mỗi ngoại lệ có chủ quản và ngày xem xét.

**Dependencies** Phase 1–2, yêu cầu vận hành về gián đoạn dịch vụ và bảo toàn dữ liệu.

**Proof** Duyệt trên giấy một tình huống nâng cấp và một lỗi cho mỗi lớp. Đối chiếu inventory với baseline để liệt kê mục thiếu, thừa, sai phiên bản và xung đột.

## Phase 4. Nix Standalone PoC

**Goal** Xác minh Nix hoạt động song song với APT/DNF trên từng cấu hình lab mục tiêu.

**Scope** Thử bootstrap Nix standalone bằng Ansible, chọn chế độ cài, khóa đầu vào Nixpkgs, quản lý profile và giữ thế hệ trước. Thử một common package đã chọn qua chu trình A → B → A.

**Deliverables** Quy trình bootstrap và gỡ thử nghiệm, khai báo gói có khóa phiên bản, ma trận tương thích và báo cáo tài nguyên sử dụng.

**Acceptance Criteria** Với mỗi nhóm đạt, hai lần áp dụng cùng đầu vào cho cùng đường dẫn store trên cùng hệ thống và lần sau không đổi trạng thái quản lý. Sau rollback, binary chạy đúng bản A. Nguồn và đường dẫn công cụ OS đã chọn không đổi. Ghi riêng nhóm chưa thử hoặc thất bại.

**Dependencies** Phase 3 và lab đại diện có quyền, dung lượng, nguồn gói phù hợp cho cả ba dòng OS.

**Proof** So sánh phiên bản, đường dẫn thực, thế hệ profile, danh sách gói native và dung lượng trước, sau cập nhật và sau rollback. Lưu kết quả chạy lại Ansible.

## Phase 5. NGINX Lifecycle Management

**Goal** Kiểm chứng việc nâng cấp NGINX và phục hồi dịch vụ khi bản mới lỗi.

**Scope** Đánh giá binary Nix với module cần dùng và phương án native nếu không tương thích. Ansible quản lý cấu hình, quyền, dịch vụ và kiểm tra HTTP bằng nội dung tĩnh trong lab. Phân biệt reload cấu hình với thay tiến trình khi đổi binary.

**Deliverables** Quyết định nguồn NGINX theo nhóm, quy trình cài đặt, kiểm tra cấu hình, cập nhật, khôi phục và bộ ca kiểm thử.

**Acceptance Criteria** Cấu hình sai bị chặn trước khi kích hoạt và endpoint cũ vẫn trả HTTP 200 với nội dung dự kiến. Bản B hợp lệ chạy đúng binary. Khi kiểm tra sau cập nhật thất bại, phục hồi cả binary và cấu hình A, sau đó kiểm tra lại HTTP thành công.

**Dependencies** Phase 3–4, danh sách module, cổng lab và ngưỡng gián đoạn được duyệt.

**Proof** Lưu kết quả `nginx -t` với đúng binary và cấu hình đích, đường dẫn executable của tiến trình đang chạy, mã băm cấu hình, log dịch vụ và chuỗi phản hồi HTTP có thời gian.

## Phase 6. Docker Hybrid Management

**Goal** Xác định ranh giới giữa Docker phụ thuộc OS và công cụ có thể quản lý bằng Nix.

**Scope** Đề xuất giữ Engine, containerd và runc trong bộ gói native tương thích. Thử CLI hoặc Compose qua Nix nếu phù hợp. Kiểm tra socket, quyền, mạng, lưu trữ và tương thích client–daemon bằng container thử nghiệm.

**Deliverables** Ma trận phiên bản client–daemon–runtime, sơ đồ nguồn gói, quy trình nâng cấp và phục hồi dữ liệu lab.

**Acceptance Criteria** Không có daemon hoặc runtime trùng quyền quản lý. Client kết nối được tới daemon dự kiến. Container thử chạy được và dữ liệu mẫu trên volume còn nguyên sau cập nhật và phục hồi. Chặn nâng cấp Engine nếu chưa chứng minh được đường phục hồi an toàn.

**Dependencies** Phase 3–4, nguồn gói native phù hợp từng OS, image thử đã duyệt và dữ liệu lab có thể phục hồi.

**Proof** Đối chiếu `docker version`, `docker info`, nguồn binary và mã băm dữ liệu mẫu qua từng bước. Thử lỗi client riêng với lỗi daemon. Ghi kết quả phục hồi từ bản sao lab nếu không thể hạ phiên bản tại chỗ.

## Phase 7. Ansible + Nix Fleet Orchestration

**Goal** Điều phối nhiều VM theo đợt và ngăn lỗi lan sang nhóm kế tiếp.

**Scope** Thiết kế inventory cho lab, kiểm tra trước khi chạy, bootstrap, áp baseline, cập nhật native và Nix theo từng bước, kiểm tra sức khỏe, dừng đợt và rollback. Chạy trước trên máy đại diện của từng nhóm rồi mới mở rộng.

**Deliverables** Inventory mẫu không chứa bí mật, roles và playbooks, quy tắc chia đợt, báo cáo theo máy và hướng dẫn xử lý lỗi.

**Acceptance Criteria** Danh sách đích chỉ gồm máy lab đã duyệt. Lần áp lại ổn định có `changed=0` và `failed=0`. Khi cố ý gây lỗi trên máy đại diện, đợt tiếp theo không chạy. Máy lỗi được khôi phục và kiểm tra lại hoặc bị cô lập để xử lý thủ công nếu khôi phục thất bại.

**Dependencies** Phase 4–6 có kết luận theo từng nhóm, có ít nhất hai đợt lab để kiểm tra cơ chế dừng và ngưỡng sức khỏe đã duyệt.

**Proof** So sánh danh sách đích dự kiến với log thực thi, lưu Ansible recap của hai lần chạy và dòng thời gian gây lỗi. Đối chiếu trạng thái đợt chưa chạy với ảnh chụp trước thử nghiệm.

## Phase 8. Verification and Documentation

**Goal** Cho phép người vận hành khác kiểm chứng kết quả và quyết định nhóm nào đủ điều kiện cho bước tiếp theo.

**Scope** Kiểm tra lại trên lab từ trạng thái ban đầu, rà soát sai lệch, cập nhật, lỗi, rollback và giới hạn hỗ trợ. Tổng hợp cách vận hành và xử lý sự cố.

**Deliverables** Ma trận nghiệm thu, bộ bằng chứng đã lọc bí mật, hướng dẫn bootstrap, update, health check, rollback và danh sách rủi ro còn mở.

**Acceptance Criteria** Mọi tiêu chí Phase 1–7 có bằng chứng hoặc lý do chưa đạt. Cả ba dòng OS có kết luận theo nhóm. Người vận hành thứ hai tái hiện được chu trình cập nhật và phục hồi cho từng nhóm đề xuất hỗ trợ bằng tài liệu bàn giao. Không đánh dấu đạt cho ca chưa chạy.

**Dependencies** Kết quả Phase 1–7, lab có thể đặt lại và người kiểm chứng độc lập.

**Proof** Lưu biên bản chạy lại, liên kết từng tiêu chí với log và bản baseline, ghi rõ kết luận đạt, không đạt hoặc chưa kiểm chứng. Kết luận này không cấp quyền triển khai production.

## Các quyết định cần review

1. **Trước khảo sát** — Chọn nguồn danh sách VM làm mốc đối soát và người xác nhận phạm vi.
2. **Trước PoC** — Chốt nhóm lab theo phiên bản OS và CPU, common package thử nghiệm, chế độ cài Nix và thời gian giữ bản cũ.
3. **Trước kiểm thử dịch vụ** — Duyệt phương án nguồn gói NGINX và Docker, ngưỡng gián đoạn, thời gian phục hồi và yêu cầu bảo toàn dữ liệu.
4. **Trước điều phối** — Chốt kích thước từng đợt, điều kiện dừng và người xử lý khi rollback thất bại.
