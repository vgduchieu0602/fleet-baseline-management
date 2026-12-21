# Demo Fleet Baseline Management

Mục tiêu là chứng minh VM vẫn dùng OS native, chạy NGINX từ profile Nix và có thể quay lại A sau cập nhật. Không triển khai ứng dụng. Các kết quả dưới đây là kỳ vọng để đối chiếu khi chạy.

## 1. Kiểm tra trước khi dùng lab

Tại thư mục gốc trên controller Linux dùng Bash, Python 3, ansible-core và Nix. Cần nguồn/cache Nix đã được phép hoặc store đủ dữ liệu. Dừng khi lệnh trả lỗi ngoài tình huống mô phỏng.

```bash
python3 -B -m unittest discover -s discovery
python3 -B -m unittest discover -s docker
python3 -B -m unittest discover -s tests
ansible-playbook -i ansible/lab.example.yml discovery/discovery.yml --syntax-check
ansible-playbook -i ansible/lab.example.yml ansible/site.yml --syntax-check
nix --extra-experimental-features 'nix-command flakes' flake check --no-write-lock-file "path:$PWD/nix"
```

- Ba lệnh Python chạy lần lượt bộ mẫu inventory, Docker và logic đọc kết quả rollback. `-B` tránh tạo bytecode, `-m unittest discover` tìm bài kiểm thử và `-s` chỉ thư mục. Mong đợi số test và OK. Đây chỉ là kiểm tra cục bộ.
- Hai lệnh Ansible đọc inventory mẫu rỗng qua `-i`, kiểm tra cú pháp playbook được chỉ định qua `--syntax-check`. Không kết nối máy. Cảnh báo thiếu host là bình thường với mẫu rỗng. Role nạp động vẫn cần được thử trên lab.
- Nix bật hai tính năng cho riêng lệnh, dùng flake theo đường dẫn tuyệt đối tại thư mục hiện tại. `flake check` đánh giá và build checks của kiến trúc controller, `--no-write-lock-file` tránh ghi lock. Mong đợi mã 0 khi binary A/B đúng, CLI Docker không kèm daemon. Có thể tải gói và ghi store cục bộ.

## 2. Chọn đúng máy và khảo sát

Chỉ tiếp tục với lab đã được cấp quyền thay đổi và snapshot khôi phục. Xem [điều kiện lab](ansible/README.md). Tạo riêng ansible/lab.yml từ mẫu, điền alias và IP đã duyệt vào cả hosts và fleet_allowlist. Ví dụ dưới đây dùng alias lab01. Dùng SSH agent và khóa máy chủ đã xác minh, không lưu khóa trong repo. Yêu cầu sudo không tương tác cho bước thay đổi. Chạy tuần tự, không có phiên triển khai song song.

```bash
lab=( -i ansible/lab.yml --limit lab01 -e fleet_confirm=approved-lab )
ansible-playbook "${lab[@]}" ansible/site.yml --list-hosts
ansible-playbook "${lab[@]}" discovery/discovery.yml -e run_id=before01
```

Mảng Bash lưu tham số dùng chung trong phiên, không tạo kết nối. `-i` chọn inventory, `--limit` giới hạn một alias, `-e` truyền biến xác nhận. `--list-hosts` phải liệt kê đúng một máy lab01. So IP với phê duyệt trước khi tiếp tục. Discovery lấy thông tin không sudo. `run_id` đặt mã duy nhất cho thư mục discovery/reports/before01. Kiểm tra hosts/lab01.json và coverage.csv trước khi dùng packages.csv và services.csv. Ghi nhận nguồn thiếu quyền. Task ghi báo cáo trên controller có thể hiện changed.

## 3. Bootstrap và kiểm thử tự động

```bash
ansible-playbook "${lab[@]}" ansible/site.yml -e fleet_action=bootstrap
python3 -B tests/lab.py --approved-lab lab01
```

Bootstrap kiểm tra daemon Nix. Nếu máy chưa có Nix, trước khi chạy cần khai báo trong inventory hai biến riêng cho host, fleet_installer là đường dẫn tuyệt đối đến bộ cài offline tự chứa được duyệt và fleet_installer_sha256 là SHA-256 đã xác minh độc lập. Bộ cài do owner cung cấp. Sai hash phải dừng. Mong đợi daemon phản hồi và recap không lỗi.

Lệnh Python **thay đổi lab và restart fleet-nginx**. Tham số duy nhất xác nhận alias cụ thể trong ansible/lab.yml. Chạy trên lab sạch vừa bootstrap hoặc đang ở A. Script thực hiện tuần tự các bước sau.

1. Deploy A hai lần, lần hai phải changed=0.
2. Update B với fleet_fail_health=true. Task chủ động báo lỗi sau khi B đã qua health. Đây là mô phỏng lỗi sau kích hoạt. Phải thấy thông báo lỗi giả lập, rescued=1, failed=1 và thông báo dừng rollout về A. Script chỉ chấp nhận lỗi dự kiến này, sau đó kiểm tra A bằng một lượt độc lập.
3. Update B thật và kiểm tra B. Rollback A hai lần, lần hai không thay đổi. Kiểm tra A lần cuối. Chỉ chấp nhận dòng Verified rollback to A cùng mã thoát 0.

## 4. Trình diễn thủ công sau bài kiểm thử

```bash
ansible-playbook "${lab[@]}" ansible/site.yml -e fleet_action=update -e fleet_release=B
ansible-playbook "${lab[@]}" ansible/site.yml -e fleet_action=health -e fleet_release=B
ansible-playbook "${lab[@]}" discovery/discovery.yml -e run_id=duringB01
ansible-playbook "${lab[@]}" ansible/site.yml -e fleet_action=rollback -e fleet_release=A
ansible-playbook "${lab[@]}" ansible/site.yml -e fleet_action=health -e fleet_release=A
```

| Thao tác | Đầu vào và kết quả cần trình bày |
|---|---|
| update B | fleet_action chọn thao tác, fleet_release chọn slot. B có thêm tree và NGINX mainline. current đổi sang B, unit khởi động lại. |
| health B | Xác nhận liên kết, executable, systemd active, HTTP 200 với nội dung B tại loopback cổng 18080 và inode của master process. Mong đợi changed=0. |
| discovery | Mã duringB01 tạo snapshot mới. Đối chiếu gói native và trạng thái fleet-nginx với before01. Nếu thiếu quyền đọc executable, dùng bằng chứng health có sudo. |
| rollback A | Dùng lại liên kết và cấu hình đã xác minh của A, không build lại. |
| health A | Cùng phép kiểm tra nhưng HTTP phải trả A. Recap một máy, failed=0, unreachable=0. |

Để đánh giá Docker trên chính lab đã được duyệt có bộ runtime native và bản sao repo, dùng tài khoản có quyền đọc socket local.

```bash
python3 docker/assess.py --approved-lab HOSTNAME
```

Thay HOSTNAME bằng hostname thực của VM. Lệnh đối chiếu CLI Nix và daemon native. Đọc báo cáo theo [hướng dẫn Docker](docker/README.md). Không cài Engine chỉ để hoàn thành demo.

## 5. Kết thúc

Lưu recap đã lọc, kết quả health, mã snapshot và hash lock theo từng OS. Lặp lại trên Ubuntu, Debian và Amazon Linux 2023 với alias và run_id riêng. Một máy đạt không đại diện cả fleet. Nếu mất kết nối hoặc rollback thất bại thì dừng rollout, cô lập lab và xác minh current trước khi thao tác tiếp. Rollback A giữ Nix, service và các slot. Dùng snapshot theo quy trình chủ lab để trở về trạng thái ban đầu.
