# Vận hành lab

Dùng controller Linux, ansible-core 2.16+ và checkout LF. Lab cần systemd, Python 3, sudo, runuser, tài khoản nobody, SSH đã xác thực host key và quyền ghi trong /opt. Dành riêng /opt/fleet, /run/fleet-nginx, các profile fleet-*, unit fleet-nginx (không có drop-in) và cổng 18080. Không chạy đồng thời. Không chỉnh policy SELinux hoặc thay đổi dịch vụ đang có để vượt lỗi. Chụp snapshot lab trước bootstrap.

Sao chép lab.example.yml thành lab.yml bên ngoài quản lý mã nguồn. Thay cả hai mapping rỗng bằng danh sách đã duyệt, đặt canary đầu tiên. Chỉ dùng inventory tĩnh tin cậy, không override biến kết nối, biến đường dẫn hoặc bỏ qua guard. Allowlist là chốt chống chọn nhầm, không xác minh quyền sở hữu máy. Inventory rỗng có thể khiến Ansible bỏ qua play, bắt buộc đối chiếu số host trong recap. Mọi lượt cần fleet_confirm=approved-lab.

| fleet_action | fleet_release và điều kiện |
|---|---|
| bootstrap | Kiểm tra daemon. Nếu chưa cài, cấp fleet_installer là đường dẫn tuyệt đối trên controller tới bộ cài Nix multi-user tự chứa chạy không tham số bằng root, và fleet_installer_sha256 đã xác thực độc lập cho đúng kiến trúc. Không dùng script tải trực tuyến hoặc tarball trực tiếp. |
| deploy | A trên máy sạch. Chuẩn bị ba profile, kiểm tra nginx -t rồi khởi động service, kiểm tra endpoint và inode. |
| update | B trên máy đã triển khai A. Cần có quyền truy cập nguồn và cache Nix được duyệt hoặc đã nạp đủ store. fleet_fail_health=true giả lập lỗi sau đổi release để kiểm thử rescue. |
| health | Chỉ định A hoặc B đúng với release mong muốn. |
| rollback | Chỉ định rõ A hoặc B đã từng qua kiểm tra. Dùng lại output links và cấu hình đã lưu, không cần build. |

[Build với Nix](https://nix.dev/manual/nix/latest/command-ref/new-cli/nix3-build) tạo profile riêng theo thành phần và release, cùng output link tương ứng trong /opt/fleet/releases/A hoặc B. /opt/fleet/current chuyển nguyên bộ qua rename. Dùng đường dẫn tuyệt đối trong current, không sửa PATH toàn hệ thống. Không thay đổi profile hoặc dọn GC roots trong demo. Hai slot cố định, không tái build slot đã ready. Khi đổi lock mới, dùng lab sạch. Không sửa đổi gói native.

[Rescue](https://docs.ansible.com/projects/ansible/latest/playbook_guide/playbooks_blocks.html) xử lý lỗi task lúc chuyển release và kiểm tra sức khỏe, sau đó dừng cả rollout. Lỗi trước khi đổi giữ nguyên release cũ. Khi mất SSH hoặc controller dừng giữa chừng, cô lập máy, kiểm tra pointer, service và health trước khi rollback thủ công về slot đã xác minh. Không tự rollback máy đã hoàn thành trước đó. Bootstrap, thư mục staging và unit còn lại không nằm trong phạm vi rollback. Khôi phục snapshot lab nếu cần xóa hoàn toàn PoC.
