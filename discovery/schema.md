# Hợp đồng dữ liệu v0.1

Một JSON UTF-8 cho mỗi cặp run_id và host_id. Mỗi mảng là một bảng CSV toàn fleet cùng tên, thêm schema_version, run_id, host_id, observed_at ở đầu mỗi dòng. Bảng hosts gồm các trường gốc vô hướng và các trường của host. ID máy ổn định do inventory cấp, không dùng IP. Thời điểm UTC ISO 8601. Ví dụ giả lập rút gọn chỉ có nguồn native.

```json
{
  "schema_version":"0.1","run_id":"r1","host_id":"lab01","observed_at":"2026-01-01T00:00:00Z",
  "host":{"os":"ubuntu","os_version":"24.04","kernel":null,"arch":"x86_64","cpu_model":null,"vcpu":null,"ram_bytes":null},
  "coverage":[{"source":"native","scope":"system","status":"partial","reason":"sample"}],
  "disks":[],"services":[],"dependencies":[],"ownership":[],
  "packages":[{"package_id":"p1","name":"demo-tool","version":"1:2.0-3","arch":"amd64","manager":"dpkg","scope":"system","origin":null,"artifact":null,"category":"Common Tools","review":"pending","evidence":"dpkg_db"}]
}
```

## Từ điển

Mỗi trường phải có khóa. Mặc định là chuỗi. Dấu ? cho phép null. ID cục bộ duy nhất trong từng bảng của một snapshot. Khóa ngoại chỉ ghép trong cùng run và host.

| Bảng | Trường và quy tắc |
|---|---|
| hosts | os (ubuntu, debian, amzn), os_version, kernel, arch, cpu_model, vcpu và ram_bytes là số nguyên dương cho hai trường cuối. Cho phép null cho mọi thuộc tính host khi nguồn lỗi, kèm coverage. |
| coverage | source, scope, status (ok, partial, denied, unavailable, unsupported, unreachable, skipped), reason? là mã lỗi bắt buộc nếu khác ok. Một dòng cho mỗi nguồn dự kiến kể cả khi không có bản ghi. |
| disks | disk_id, parent_id?, kind (disk, partition, volume, filesystem), mount_alias?, fs_type?, size_bytes, available_bytes? là số nguyên không âm cho hai trường cuối. Với nhiều thiết bị cha, để trống parent_id và ghi partial. |
| packages | package_id, name, version?, arch?, manager (dpkg, rpm, nix, pip, npm, snap, manual, unknown), scope (mã profile hoặc phạm vi cài), origin? (mã kho đã xác minh), artifact? (output Nix hoặc đường dẫn an toàn), category? theo bốn lớp trong spec, review (pending, confirmed, disputed), evidence (mã nguồn). |
| services | unit, load_state?, unit_file_state?, active_state?, sub_state?, main_pid? (số nguyên dương), exe_path?, exe_state (observed, deleted, denied, no_pid, raced, redacted, unknown). Một dòng mỗi unit. |
| ownership | unit, package_id?, match (db_path, store_output, ambiguous, unmatched, unknown), evidence. Nhiều ứng viên thì mỗi gói một dòng ambiguous. |
| dependencies | from_id (package_id), relation (depends, pre_depends, requires, store_ref, declared), requirement (tên hoặc capability đã lọc), constraint?, alternative_group?, to_id? (package_id), resolution (resolved, ambiguous, unresolved). |

Phiên bản là chuỗi nguyên bản gồm epoch và revision/release nếu có. Giữ mọi phiên bản song song. Không tách version bằng cách đoán từ tên binary. Tên file thay cho tên package chưa biết chỉ khi manager=unknown và evidence=file_only. Không gán manual chỉ vì không có package owner.

CSV UTF-8 theo RFC 4180, có header kể cả bảng rỗng. Ô rỗng biểu diễn null, cấm chuỗi rỗng. Khi xuất, thêm một dấu nháy đơn cho chuỗi bắt đầu bằng dấu nháy đơn hoặc có ký tự đầu sau khoảng trắng là =, +, -, @. Khi nhập lại bỏ đúng tiền tố đã thêm. Cấm ký tự điều khiển. Đọc phiên bản và ID dưới dạng text.

## So sánh

Nhóm theo OS, phiên bản OS, kiến trúc chuẩn hóa (amd64 → x86_64, arm64 → aarch64) và vai trò do owner cấp. Ghép theo manager, name, kiến trúc gói chuẩn hóa và scope tương ứng, so tập (version, artifact). So unit theo tên và trạng thái, không so PID. Báo riêng khác nguồn cùng tên. Không xếp phiên bản khác hệ quản lý theo thứ tự từ điển. Chỉ kết luận thiếu khi cả hai nguồn cùng phạm vi đều ok. Nếu khác phạm vi, lỗi hoặc thiếu version thì ghi chưa xác minh.
