# Docker phương án B

Phạm vi PoC gồm Engine, containerd và runc do APT (Ubuntu, Debian) hoặc DNF (Amazon Linux 2023) bảo trì. Chọn một bộ gói được hỗ trợ cho từng OS. Không trộn containerd.io với containerd/runc riêng nếu chúng cùng cung cấp runtime. Xem [Ubuntu](https://docs.docker.com/engine/install/ubuntu/), [Debian](https://docs.docker.com/engine/install/debian/) và [DNF trên AL2023](https://docs.aws.amazon.com/linux/al2023/ug/package-management.html).

Nix cung cấp CLI qua /opt/fleet/current/docker-client/bin/docker. Dùng đường dẫn tuyệt đối để tránh CLI native đi kèm phụ thuộc Engine. Không gỡ CLI native nếu giao dịch kéo theo daemon. Compose, Buildx và rootless cần đánh giá riêng. Hai release demo hiện cùng bản CLI, do đó A → B chỉ kiểm tra tính liên tục.

## Demo

Chạy từ gốc dự án. Trên controller, `python -B -m unittest discover -s docker` dùng Python không ghi bytecode (-B), chạy module unittest (-m), tìm test trong thư mục docker (-s). Đầu vào là dữ liệu giả lập. Đầu ra OK chỉ xác nhận logic ngoại tuyến.

Chỉ trên lab Linux có phê duyệt, kiểm tra độc lập hostname với inventory do owner ký trước khi chạy. Ví dụ với máy có tên lab01, `python3 docker/assess.py --approved-lab lab01` chạy script cục bộ bằng Python 3.8+ với tham số xác nhận tên máy chính xác, không dùng tên lấy động. Cờ này là xác nhận của người vận hành, không tự chứng minh quyền. Cần quyền đã cấp đọc /proc của daemon và truy vấn socket. Không mở rộng quyền hoặc đổi mode socket để demo.

Script kiểm tra MainPID của docker.service và containerd.service, file /usr/bin/runc, chủ gói native và CLI Nix. Đây là kiểm tra nguồn file, chưa chứng minh daemon dùng đúng socket, containerd hay runc đó. Owner cần đối chiếu runtime thực tế. CLI chỉ truy vấn [version](https://docs.docker.com/reference/cli/docker/version/) và info, chỉ định --host là socket Unix cục bộ, --config cách ly cấu hình cá nhân và --format chọn trường. Không ép DOCKER_API_VERSION vì sẽ tắt [thương lượng API](https://docs.docker.com/reference/api/engine/).

Mã 0 và JSON basic_api_ok ghi phiên bản, API, driver và nguồn binary. Mã 1 blocked kèm bước lỗi yêu cầu kiểm tra quyền, gói, runtime hoặc API. Mã 2 từ chối nền tảng hoặc tên máy. Chỉ kết luận tương thích cho hai truy vấn trên, chưa đủ nghiệm thu workload.

## Bảo trì và phục hồi

1. Ghi báo cáo trước thay đổi, chủ quản, phiên bản đầy đủ từ DB gói, image digest đã duyệt và driver. Chuẩn bị bản sao nhất quán của dữ liệu lab, cấu hình và bộ gói native cũ. Thử phục hồi bản sao trên lab cô lập trước khi cho phép nâng Engine.
2. Thử riêng CLI mới qua release Nix mới trên một canary. Giữ Engine cố định. Lặp lại kiểm tra trên và ca chức năng bên dưới. Lỗi CLI thì chuyển lại profile cũ, kiểm tra lại trước khi mở đợt khác.
3. Trong cửa sổ bảo trì riêng, giữ CLI cố định, xem trước giao dịch native cho cả runtime. Chặn khi thay nguồn hoặc loại bỏ phụ thuộc ngoài dự kiến. Sau phê duyệt, dừng tải thử và cập nhật bộ native đồng bộ theo quy trình OS. Dự kiến daemon có thể restart. Kiểm tra cả CLI cũ và mới với Engine mới.
4. Ca chức năng có ghi dữ liệu cần duyệt riêng. Dùng image lab cục bộ đã duyệt, mạng bridge cô lập và volume dùng riêng. Ghi chuỗi mẫu, lưu SHA-256, tạo lại container gắn cùng volume và đọc lại. Đối chiếu mã băm, kết nối nội bộ, driver, trạng thái daemon và API trước/sau mỗi thay đổi và sau rollback. Không dùng dữ liệu nghiệp vụ.
5. Nếu daemon lỗi, dừng rollout, cô lập canary, phục hồi đồng bộ snapshot lab đã kiểm chứng gồm gói, cấu hình và dữ liệu. Không hạ binary trên dữ liệu đã chuyển định dạng. Không dùng rollback Nix thay cho khôi phục Engine. Chỉ mở đợt khác khi kết quả khớp và owner duyệt.
