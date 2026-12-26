# Kết quả hai bước CPU: nhãn VinDr và xương che

Ngày chạy: 26/12/2026. Chỉ dùng CPU, không huấn luyện gì mới. Mã: nhánh `cpu-nhan-vindr-xuong-che`.
Mô hình là RAD-DINO đóng băng + khử xương của bài R1, chạy lại trên 1.426 ảnh VinDr: CPM 16,48% so với 16,46% của bài.

## Năm câu hỏi

**1. Tầng "1/3 bác sĩ" có phải do lỗi gộp hộp không? Không.**
Đếm theo từng bác sĩ, tổng số nốt giảm từ 1.795 còn 1.745, và tầng 1/3 giảm từ 1.224 còn 1.180. Còn 702 nốt nhỏ hơn một patch (13,8 px), trên ngưỡng dừng 400.

**2. Thứ tự 1/3 < 2/3 < 3/3 có còn không? Còn.**
Độ nhạy ở 1 FP/ảnh, biên 14 px:

| Số bác sĩ | Nhãn cũ | Nhãn mới |
|---|---|---|
| 1/3 | 13,6 [11,6; 15,9] | 13,5 [11,4; 15,8] |
| 2/3 | 19,9 [15,6; 24,8] | 20,9 [16,5; 25,7] |
| 3/3 | 37,7 [30,8; 44,7] | 36,7 [29,8; 43,7] |

**3. Bác sĩ và mô hình cách nhau bao nhiêu? Rất xa, ở cả hai tầng.**
Lần lượt giấu một trong ba bác sĩ R8, R9, R10, rồi chấm người đó và mô hình theo hai người còn lại. Mô hình được đặt ở cùng mức báo nhầm với bác sĩ (0,044 FP/ảnh, có trọng số theo toàn tập). 773 ảnh có nốt.

| Tham chiếu | Bác sĩ bị giấu | Mô hình | Hiệu |
|---|---|---|---|
| 1/2 người đánh dấu | 26,0 [22,9; 28,9] | 3,9 [2,7; 5,3] | −22,1 [−25,4; −18,8] |
| 2/2 người đánh dấu | 63,8 [58,7; 68,5] | 7,7 [5,0; 10,5] | −56,1 [−61,3; −50,5] |

Bác sĩ thứ ba chỉ tìm lại 26% số nốt mà đúng một trong hai người kia đánh dấu. Tầng khó vì vậy gồm hai phần: nốt khó thật, và nốt mà chính bác sĩ không đồng ý với nhau. Nhưng ở tầng cả hai người đồng ý, mô hình vẫn kém 56 điểm; **phần này không đổ cho nhãn được**.

**4. 600 ảnh âm tính có đúng là `No finding` không? Không.** Xem mục đính chính.

**5. Khử xương có giúp nhiều hơn ở nốt bị xương che không? Chưa kết luận được.**
JSRT, 146 nốt, cho mỗi độ lệch chuẩn của chỉ số xương che:

| Đại lượng | Hệ số | KTC 95% |
|---|---|---|
| Mức tăng nhờ khử xương (`gain`, chỉ số chính) | +0,5 | [−4,0; +4,8] |
| Khả năng phát hiện khi không khử xương (`detect`, phụ) | +7,3 | [+0,6; +13,6] |

Không đọc dòng dưới là "xương giúp phát hiện". Nốt càng dễ thấy thì chỉ số càng cao, có thể vì phần mềm khử xương xoá một phần nốt rõ. JSRT không tách được hai cách giải thích này. Muốn trả lời phải khoanh xương trực tiếp.

## Hai điểm cần đính chính trong bài R1 (đã sửa trong `main.tex` và `main_vi.tex` ngày 26/12; thư chưa gửi, ở `paper/r1_correction/`)

**A. Câu về 600 ảnh âm tính sai.** `paper/main.tex:1925`, `paper/main_vi.tex:1791`, `paper/response_to_reviewers.md:778`.
Cả 600 ảnh đều không có nốt, nhưng chỉ 315 ảnh được cả ba bác sĩ ghi `No finding`; 285 ảnh còn lại có tổn thương khác. Nếu bốc lại 600 ảnh từ đúng 315 ảnh `No finding`, CPM khoảng 17,0% [15,3; 19,0] thay cho 16,5%. 600 ảnh này là 600 ảnh không nốt đầu tiên trong CSV, không lấy ngẫu nhiên.
Câu thay thế đề xuất: *"added 600 images without a nodule annotation as negatives, of which 315 were read as `No finding` by all three radiologists and 285 carried another finding"*.

**B. Mặt nạ phổi của kênh khử xương thường sai.** `paper/main.tex:477`, `paper/main_vi.tex:427`, `paper/response_to_reviewers.md:454`.
`estimate_lung_mask` giữ hai vùng sáng lớn nhất, và không khí ngoài cơ thể cũng sáng. Mặt nạ mất ít nhất một lá phổi ở 16/247 ảnh JSRT và ít nhất 327/1.426 ảnh VinDr (89 ảnh mất cả hai; 284 ảnh nữa không đo được). Lá phổi bị mất gần như không được khử xương.
Câu trong bài nói đúng cơ chế ("used only inside a lung mask estimated from the image") nhưng không cho biết mặt nạ hay hỏng.
Câu bổ sung đề xuất: *"This threshold-based mask is unreliable: it missed at least one lung in 16 of 247 JSRT and at least 327 of 1,426 VinDr-CXR images, where the suppressed output was largely not applied"*.
- Mức tăng +2,9 điểm trên JSRT vẫn là số đo thật của đúng quy trình đã chạy. Chưa biết nó đổi ra sao nếu mặt nạ đúng.
- Bỏ 16 ảnh ấy khỏi phép đánh giá, không huấn luyện lại: +2,4 [+0,2; +4,7] (`r1_errata_checks.py`).
- Kết luận "khử xương không giúp trên VinDr" vẫn giữ ở 815 ảnh có mặt nạ phủ đủ hai phổi: +0,3 [−0,8; +1,4]. Phép kiểm này là thăm dò, và mô hình đã huấn luyện trên kênh JSRT có cùng lỗi.

## Hạn chế

- Câu 3 chỉ nói về ba bác sĩ. Tham chiếu hai người không phải sự thật, và bác sĩ xem ảnh gốc còn mô hình xem ảnh 512 px. Trọng số giữ cố định qua các lần bootstrap.
- Cổng chấm lại ở biên 21 px **không đạt**: lệch 0,34 điểm, mức cho phép là 0,3. Đã tìm ra nguyên nhân: quy tắc gán khi hộp chồng nhau khác nhau (80 ảnh). Dùng quy tắc cũ thì trùng khít 1.426/1.426 ảnh.
- Kết quả câu 5 từng chạy một lần với mặt nạ sai (+1,1 và +6,8). Mặt nạ mới được chốt trước khi xem số mới; JPCLN034 và JPCLN036 bị loại vì viền phim.

## Đề xuất

1. **Chuẩn bị câu đính chính A và B trước**, để dùng khi tạp chí trả lời hoặc gửi sớm cho ban biên tập.
2. **Sang phần B, thí nghiệm độ phân giải (GPU).** Đủ nốt nhỏ (702), gradient còn giữ, và khoảng cách 56 điểm ở tầng đồng thuận cho thấy mô hình còn nhiều chỗ để cải thiện. Sửa mặt nạ phổi trước khi tạo lại bất kỳ kênh khử xương nào.
3. **Bác sĩ đọc lại (A5)** vẫn cần cho tầng 1/3, nhưng không chặn bước 2.
