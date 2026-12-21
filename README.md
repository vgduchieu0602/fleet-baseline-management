# Fleet Baseline Management · PoC

Đọc [runbook demo](DEMO.md) trước khi thao tác. Repo không chứa danh sách máy được cấp quyền. Chỉ dùng inventory lab riêng đã được chủ máy phê duyệt. Không dùng inventory giả cho các playbook triển khai.

| Thành phần | Điểm bắt đầu | Giới hạn |
|---|---|---|
| Discovery | [Playbook](discovery/discovery.yml) và [schema](discovery/schema.md) | Chỉ đọc trường chọn lọc bằng Python trên máy đích. Không dùng gather_facts mặc định. |
| Baseline | [Flake và phiên bản](nix/README.md) | Ubuntu, Debian và Amazon Linux 2023 giữ OS native. Hai slot A/B cố định cho demo. |
| Điều phối | [Roles và điều kiện lab](ansible/README.md) | Chỉ quản lý fleet-nginx tại 127.0.0.1:18080. Không thay NGINX hệ thống. |
| Docker | [Phương án B](docker/README.md) | CLI qua Nix. Engine, containerd và runc do native package manager quản lý. Không tự cài hay nâng cấp daemon. |
| Verification | [Kịch bản lab](tests/lab.py) | Mỗi lần một alias. Có restart service lab. Không có Business Application. |

## Kiểm tra thêm trên controller

Từ thư mục gốc, dùng Ansible với inventory tổng hợp. Playbook verify.yml nạp tĩnh các role để kiểm tra cú pháp. Các tác vụ của role bị vô hiệu hóa. Chỉ render template và chạy assert trên controller.

```bash
ansible-playbook -i synthetic.yml verify.yml --tags offline -e fleet_confirm=approved-lab
ansible-playbook -i synthetic.yml verify.yml --tags offline -e fleet_confirm=approved-lab -e fleet_environment=production --limit lab
```

- Lệnh đầu dùng `-i` để chọn fixture, `--tags offline` để chọn kiểm tra ngoại tuyến và `-e` để mô phỏng xác nhận. Kỳ vọng cả hai template render đúng, guard chấp nhận fixture và changed=0.
- Lệnh sau giới hạn vào nhóm lab bằng `--limit`, gán nhãn production giả để kiểm tra từ chối. Kỳ vọng lỗi assertion tại guard và changed=0. Không có máy production nào trong fixture.

## Cách đọc kết quả

Xem coverage trước khi so sánh snapshot. Bản PoC lấy nhãn output Nix qua các thư mục bin đã chỉ định, không suy ra version từ tên. Chỉ khảo sát công cụ ngoài package manager trong /usr/local/bin và /usr/local/sbin. Dữ liệu disk giới hạn ở thiết bị chính và filesystem gốc. Dependency mới là khai báo, chưa giải toàn bộ quan hệ. Dùng [mẫu ownership](discovery/ownership.csv) và [mẫu migration](discovery/migration.csv) để xác nhận thủ công với owner. Các hàng mẫu không phải dữ liệu đo.

Khi có lỗi sau kích hoạt, kiểm tra lại release trước trên máy bị ảnh hưởng. Các máy đã thành công ở đợt trước giữ nguyên. Không tự phục hồi bootstrap, package native hoặc dữ liệu volume. Xem [brief](PROJECT-BRIEF.md) và [kế hoạch ban đầu](PHASE-PLAN.md) để đối chiếu phạm vi dài hạn.
