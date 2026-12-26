# Đính chính R1: đọc trước

Bản nháp, **chưa gửi**. Các file đã nộp trong `paper/` chưa bị sửa.

| File | Dùng làm gì |
|---|---|
| `1_letter_to_editor.md` | Thư gửi ban biên tập. Điền `[DATE]` rồi dán vào email hoặc mục liên hệ của Editorial Manager. Có tên tác giả |
| `2_corrected_text.md` | Tờ câu cũ, câu mới để đính kèm. Không có tên tác giả vì người phản biện có thể đọc |
| `cau_sua.patch` | Cùng các câu đó cho `main.tex` và bản tiếng Việt `main_vi.tex` |

Khi tạp chí cho nộp lại, áp câu sửa bằng:

    git apply paper/r1_correction/cau_sua.patch

Đã thử trên bản sao: cả hai bản biên dịch không lỗi, số mục và số bảng không đổi.
Thư phản hồi R1 không nằm trong file vá; chỗ cần sửa ghi ở mục 4 của `2_corrected_text.md`.
Nếu nộp lại, đổi `BASE` trong `make_submission.sh` sang commit nộp R1 (`d00f428`).

Mọi con số tạo lại được bằng `r1_errata_checks.py`, kết quả ở `runs/r1_errata_coverage.json`
và `runs/r1_errata_effect.json`.
