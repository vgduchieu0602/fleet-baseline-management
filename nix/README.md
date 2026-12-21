# Nix standalone cho lab

Mỗi kiến trúc Linux x86_64 và aarch64 có cùng bộ đầu ra. Nix chỉ cung cấp binary, Ansible quản lý dịch vụ và cấu hình. Không sửa PATH toàn hệ thống.

| Profile | A | B | Kiểm tra |
|---|---|---|---|
| common | common · jq, rg | common-b · thêm tree | bin/jq, bin/rg, bin/tree chỉ ở B |
| web | web · [Stable 1.30.6](https://github.com/NixOS/nixpkgs/blob/f68407657ad294471eb4b2e65d193df26edf729f/pkgs/servers/http/nginx/stable.nix) | web-b · [Mainline 1.31.8](https://github.com/NixOS/nixpkgs/blob/f68407657ad294471eb4b2e65d193df26edf729f/pkgs/servers/http/nginx/mainline.nix) | bin/nginx -v |
| docker-client | docker-client | docker-client | bin/docker --version, CLI 29 |

Phiên bản NGINX theo mã nguồn. Chuyển nhánh là tình huống demo. Chưa xác minh binary thực tế. [Nixpkgs](https://github.com/NixOS/nixpkgs/blob/f68407657ad294471eb4b2e65d193df26edf729f/pkgs/top-level/all-packages.nix) định nghĩa docker-client với clientOnly. Không triển khai Compose hoặc daemon qua flake.

## Kiểm tra trước khi kích hoạt

Chỉ trên máy lab đã duyệt, từ thư mục gốc repo, dùng Nix có nix-command và flakes. Lệnh dưới tải đầu vào đã khóa, build và chạy kiểm tra cho kiến trúc hiện tại. Có ghi Nix store nhưng không đổi profile. Đầu ra là log và mã thoát 0 nếu các phép thử thành công.

```sh
nix flake check --no-update-lock-file -L "path:$PWD/nix"
```

Tham số -L in log build, --no-update-lock-file chặn tự thay khóa, path chỉ rõ thư mục nguồn cục bộ. Lặp trên cả hai kiến trúc. Xem [flake check](https://nix.dev/manual/nix/stable/command-ref/new-cli/nix3-flake-check.html).

## Vòng đời

Ansible dùng [nix build](https://nix.dev/manual/nix/stable/command-ref/new-cli/nix3-build.html) với --profile để giữ kết quả tại /nix/var/nix/profiles/fleet-{common,web,docker-client}-{A,B}. Tham số `--out-link "{{ candidate }}/{{ item }}"` tạo symlink tới kết quả build theo tên profile trong thư mục bản phát hành đang chuẩn bị. Địa chỉ flake kết thúc bằng # và tên đầu ra trong bảng. Giữ nguyên profile đã phát hành và cả hai bộ đích khi còn cửa sổ phục hồi.

Đổi /opt/fleet/current sang bộ mới sau kiểm tra. Khi khôi phục, chuyển lại bộ cũ, phục hồi cấu hình phù hợp, kiểm tra cú pháp, khởi động lại dịch vụ lab và xác nhận HTTP cùng đường dẫn thực của tiến trình. Đổi symlink riêng lẻ không tự thay tiến trình đang chạy.

Khóa đầu vào lấy từ [Home Manager release-26.05](https://github.com/nix-community/home-manager/blob/release-26.05/flake.lock). Khi nâng cấp, tạo bản phát hành mới ở nhánh review, cập nhật lock bằng Nix, duyệt revision và narHash, thử trên từng kiến trúc rồi mới phát hành. Không tự động cập nhật lock trên VM. Nếu cần quay về nixpkgs cũ, giữ artifact và lock cũ cùng mã phát hành.
