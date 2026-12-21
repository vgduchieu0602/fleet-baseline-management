# Fleet Baseline Management

**Bản nháp để review · Chưa triển khai**  
Người đọc dự kiến là người phụ trách hạ tầng và đội vận hành. Quyết định cần review là phạm vi, cách phân chia trách nhiệm và điều kiện chuyển phase.

## Goal

Chuẩn hóa phần mềm trên các Linux VM hiện hữu mà vẫn giữ nguyên hệ điều hành. Với mỗi nhóm máy, đội vận hành cần xác định được phiên bản mong muốn, phát hiện sai lệch và chứng minh khả năng cập nhật, khôi phục trong phạm vi đã thử nghiệm.

## Context

Phạm vi gồm Ubuntu, Debian và Amazon Linux 2023. Khi lập brief, repo chưa có inventory hoặc baseline. Chưa biết số VM, phiên bản Ubuntu/Debian, kiến trúc CPU, nguồn gói và dịch vụ đang chạy. [Kế hoạch 8 phase](PHASE-PLAN.md) mô tả cách thu thập và kiểm chứng các thông tin này sau khi được phép.

| Thành phần | Trách nhiệm dự kiến |
|---|---|
| APT trên Ubuntu/Debian, DNF trên Amazon Linux 2023 | Duy trì OS Foundation, gồm kernel, thư viện hệ thống và công cụ thiết yếu của OS. |
| Nix standalone | Quản lý common packages và platform packages đã qua đánh giá tương thích. Gắn phiên bản với bản phát hành baseline. |
| Ansible | Khảo sát, bootstrap, áp cấu hình, điều phối cập nhật theo nhóm, kiểm tra sức khỏe và khôi phục theo quy trình của từng thành phần. |

## Constraints và giới hạn

- Lần này chỉ viết tài liệu. Không kết nối production, tạo tài nguyên AWS, cài gói hay thay đổi VM hiện tại. Duyệt tài liệu không cấp quyền thực thi.
- Giữ nguyên OS, không chuyển sang NixOS. Business Application và triển khai production nằm ngoài kế hoạch này.
- Đề xuất dùng dữ liệu xuất sẵn cho khảo sát và lab cô lập được cấp riêng cho thử nghiệm. Mỗi thành phần trên một nhóm máy có một nguồn quản lý phiên bản. Ghi riêng người quản lý cấu hình, dịch vụ và dữ liệu.
- Khôi phục phiên bản Nix chỉ là một phần của rollback. Phải xác minh riêng cấu hình, trạng thái dịch vụ, gói native và dữ liệu liên quan.

## Done when

- **Bản review** gồm brief và kế hoạch đúng 8 phase, mỗi phase có đủ 6 mục và nêu bằng chứng có thể kiểm tra. Các giả định được tách khỏi kết quả thực tế.
- **Dự án sau này** có ma trận hỗ trợ cho cả ba dòng OS, baseline có phiên bản, kết quả thử cập nhật và khôi phục theo từng nhóm được hỗ trợ, cùng hướng dẫn vận hành đã được kiểm tra độc lập. Nhóm chưa đạt phải ghi rõ lý do và không được đưa vào rollout.

## Kiểm tra tài liệu

Chạy PowerShell tại thư mục gốc. Lệnh kiểm tra cấu trúc và nội dung khác rỗng, không xác nhận trạng thái VM.

```powershell
$plan = Get-Content -Raw -Encoding UTF8 PHASE-PLAN.md
$parts = $plan -split '(?m)^## Phase '
if ($parts.Count -ne 9) { throw 'Expected 8 phases' }
foreach ($i in 1..8) {
    if (!$parts[$i].StartsWith("$i. ")) { throw "Phase $i" }
    foreach ($field in 'Goal','Scope','Deliverables','Acceptance Criteria','Dependencies','Proof') {
        if ([regex]::Matches($parts[$i], "(?m)^\*\*$field\*\* +\S").Count -ne 1) { throw "$i $field" }
    }
}
'PASS 8 phases / 48 fields'
```

## Khi gặp trở ngại

Đổi cách làm trong phạm vi đã duyệt. Nếu chỉ một phần bị chặn, hoàn thành phần độc lập và báo rõ phần còn thiếu. Hỏi trước khi thay đổi đầu ra đã yêu cầu. Thiếu bằng chứng thì ghi “chưa xác minh” và giữ lại bước phụ thuộc.
