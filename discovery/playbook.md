# Thiết kế Ansible Discovery

Đây là thiết kế luồng xử lý, chưa có playbook chạy được. Mặc định chỉ nhận bản xuất đã lọc. Sau khi được duyệt riêng cho lab, dùng các bước sau.

## 1. Kiểm tra trên controller

Đối chiếu inventory tĩnh với danh sách ID lab được duyệt. Dừng trước kết nối nếu danh sách rỗng, có production, máy ngoài phạm vi hoặc ID trùng. Không tự tìm máy, không kiểm tra kho qua mạng. Khóa phiên bản ansible-core đã kiểm thử. Tắt gather_facts mặc định, become, cache facts bền vững, debug và callback ghi dữ liệu thô. Không dùng handler. Không coi check mode hay changed_when=false là bằng chứng chỉ đọc.

## 2. Thu thập theo danh sách cho phép

| Nguồn | Cách đọc dự kiến | Khi không đủ điều kiện |
|---|---|---|
| OS | [ansible.builtin.setup](https://docs.ansible.com/projects/ansible/latest/collections/ansible/builtin/setup_module.html) với !all, !min rồi thêm distribution, kernel, architecture đã kiểm thử. Không dùng env, local, all. | Nếu collector kéo theo dữ liệu ngoài phạm vi thì thay bằng truy vấn chọn trường OS và uname. |
| CPU, RAM, disk | Chọn trường model và CPU online từ lscpu, MemTotal từ proc, chỉ lấy loại và kích thước từ lsblk, statvfs trên mount cục bộ được duyệt. | Không lấy serial, UUID, tên volume tùy ý hoặc mount options. Thiếu công cụ ghi partial. |
| Native | [package_facts](https://docs.ansible.com/projects/ansible/latest/collections/ansible/builtin/package_facts_module.html) với manager apt hoặc rpm khi binding có sẵn và đầu ra an toàn. Nếu không, truy vấn dpkg-query hoặc rpm -qa với định dạng trường cố định, chỉ giữ gói installed. | Không cài binding, không chạy apt update hay dnf makecache. Nếu backend có thể ghi cache hoặc trả trường nhạy cảm, bỏ qua. |
| Nix | Đọc liên kết profile hiện hành trong phạm vi duyệt. Với manifest JSON hỗ trợ, chỉ trích tên an toàn và output path tại nguồn. Liên kết với output đã xác minh. | Không đọc URL nguồn, không evaluate manifest dạng mã, không gọi daemon để tải hay tạo store. Legacy profile thiếu metadata ghi partial. |
| Khác | Chỉ đọc tên và phiên bản từ metadata đã chọn trong thư mục được duyệt. Liệt kê tên file an toàn tại thư mục bin đã chốt, loại trùng qua package ownership. | Không chạy pip, npm, script hoặc binary lạ, không theo symlink ra ngoài phạm vi để đọc file. |
| systemd | Dùng [service_facts](https://docs.ansible.com/projects/ansible/latest/collections/ansible/builtin/service_facts_module.html) khi đã kiểm tra phạm vi backend. Đối chiếu danh sách unit file và unit nạp kể cả inactive. Truy vấn systemctl show chỉ với LoadState, UnitFileState, ActiveState, SubState, MainPID cho unit đã nạp. | Unit chưa nạp giữ trạng thái chưa biết ở trường không quan sát được. Không gọi status, cat hoặc lấy ExecStart. |

Với mỗi nguồn, chỉ dùng module đã chứng minh không đọc dữ liệu cấm. Nếu không đạt, dùng bộ đọc chọn trường tại nguồn hoặc đánh dấu skipped. Không chuyển toàn bộ manifest, unit, metadata hay stderr về controller. Không đọc environ, cmdline, file credentials, log dịch vụ hoặc biến môi trường. Chỉ cho phép mã định danh và đường dẫn theo mẫu đã duyệt, ẩn tên instance tùy ý. Dùng argv cố định, không nội suy qua shell. no_log chỉ là lớp bổ sung. Nếu thiếu Python, không bootstrap, ghi unavailable và yêu cầu bản xuất đã lọc.

## 3. Ghép runtime và dependency

- Với MainPID dương, đọc đích [proc/PID/exe](https://man7.org/linux/man-pages/man5/proc_pid_exe.5.html), đối chiếu PID và thời điểm bắt đầu tiến trình trước/sau. Nếu đổi, ghi raced. PID 0 ghi no_pid. Bị từ chối ghi denied. File đã xóa ghi deleted, không gán cho gói mới cùng đường dẫn.
- Đối chiếu device/inode với file tại đường dẫn hiện tại trước khi tra dpkg-query -S hoặc rpm -qf. Nếu namespace khác hoặc không khớp, giữ unknown. Đường dẫn trùng chỉ chứng minh quyền sở hữu theo DB, không xác nhận nội dung file. Với Nix ghép đúng output đã xác minh. Với wrapper, Java hoặc Python chỉ ghi executable thực tế, chuyển danh tính ứng dụng cho owner.
- Lấy Depends và Pre-Depends hoặc RPM Requires từ DB cục bộ. Giữ nhóm lựa chọn, capability và ràng buộc. Chỉ nối nếu khớp duy nhất theo quy tắc phiên bản native và provider đã biết. Nix store_ref chỉ lấy từ bản xuất an toàn đã có. Không dùng ldd. Đảo cạnh đã giải được để tìm consumer trực tiếp. Không suy ra phụ thuộc nghiệp vụ từ đồ thị package.

## 4. Tổng hợp

Controller hợp nhất theo host_id, ghi kết quả từng nguồn kể cả host unreachable, kiểm tra schema và khóa ngoại rồi xuất JSON và CSV vào vùng truy cập hạn chế. Không ghi báo cáo lên VM. Lỗi một nguồn không chặn nguồn độc lập. Nếu phát hiện dữ liệu ngoài danh sách cho phép thì dừng nguồn và không xuất payload. Ansible có thể tạo file tạm vận chuyển hoặc phát sinh audit log. Phải kiểm tra riêng các tác động này trong lab. Nếu cần tuyệt đối không ghi lên máy thì chỉ dùng bản xuất sẵn.
