# Giao thức chẩn đoán: vì sao khử xương không giúp, và khi nào thì giúp

Viết 01/01/2027, khi `fullbsrun.sh` đang chạy và CHƯA có lần nào xong. Bắt đầu sau khi `fullbsrun.sh` xong và
đã được phân tích theo `protocol_full_suppression.md`. Dựa trên đề xuất 4 bước tác giả đưa, có sửa.

## Bước 1. Ảnh khử xương chuẩn và cách nạp kênh (JSRT, RAD-DINO đóng băng, hạt giống 0–15)

Kênh b* lấy từ BSE-JSRT, đi qua đúng đường ống của `gen_bs_full.py` (thay đầu ra U-Net bằng ảnh BSE).
Sáu ảnh không có cặp: b* = ảnh gốc; kèm phân tích chỉ trên 241 ảnh.

| Nhánh | RAD-DINO nhận | Đầu phát hiện nhận | So với |
|---|---|---|---|
| O1 | [g, b*, g] | 768 kênh | 3 kênh gốc (đã có) |
| O2 | [b*, b*, b*] | 768 kênh | 3 kênh gốc (đã có) |
| O3 | [g, g, g] và [b*, b*, b*] | nối, 1536 kênh | O3c |
| O3c | [g, g, g] hai lần | nối, 1536 kênh | – |

O3c là đối chứng bắt buộc: đầu phát hiện của O3 có gấp đôi kênh vào, nên so O3 với nhánh 768 kênh sẽ đổi hai
thứ cùng lúc. Lệnh huấn luyện giống hệt `ctl_plain_d10_s*`.

**Chỉ số chính:** hiệu số CPM của O2 và O3, bootstrap hai tầng, B = 5000, hiệu chỉnh Holm cho hai phép so.
O1 và năm mức độ khó là phụ. **Cổng:** đi tiếp Bước 2 nếu ít nhất một phép còn dương sau Holm.

**Giới hạn cách đọc:** BSE-JSRT do phần mềm tạo, không phải chụp hai mức năng lượng, và có thể đã làm mờ nốt.
Nó là mốc tham chiếu, KHÔNG phải trần lý thuyết. Kết quả rỗng ở đây không chứng minh khử xương vô ích.

## Bước 2. Mô hình khử xương dùng được thật (chỉ khi qua cổng)

Chọn bằng chất lượng ảnh, 5-fold, mỗi ảnh chấm bằng mạng chưa thấy nó; so ít nhất U-Net hiện tại và một
mạng dự đoán phần dư. Mốc phải vượt: 0,58 (tương quan 0,55). BS-LDM đã loại (0,34). Tương phản tại nốt chỉ để
báo cáo, không dùng để chọn, vì nó cần nhãn nốt. Chỉ MỘT mô hình, MỘT cách nạp kênh đi tiếp.

## Bước 3. Kiểm khẳng định trên VinDr

Cấu hình chốt từ Bước 1–2, huấn luyện và đánh giá k-fold trên VinDr, khử xương bằng mạng chưa thấy VinDr. Chia
fold theo ảnh. Chốt số hạt giống trước, từ độ lệch chuẩn của 3 hạt giống nhánh gốc. Đây là phép XÁC NHẬN: JSRT
để tìm, VinDr để kiểm. Khẳng định "khử xương có ích" cần khoảng hai tầng trên VinDr nằm hẳn trên 0.

Nếu Bước 1 không qua cổng: vẫn chạy Bước 3 với [g, b, g] hoặc O2 nếu còn thời gian, rồi mới xét ảnh 1024.
Bộ phát hiện ResNet thêm đường nối tắt chỉ xét sau cùng, vì nó là một mô hình mới, không phải phép kiểm khử xương.

## Ràng buộc chung

Mọi nhánh đã chạy đều được khai trong bài hoặc phụ lục, kể cả nhánh âm. Hạn nộp là 13/02/2027 (Editorial Manager). Ngừng
thí nghiệm mới sau 24/01/2027; nộp trước 10/02/2027. Nếu không kịp, bỏ theo thứ tự: ResNet thêm đường nối tắt,
ảnh 1024, rồi Bước 2. Giữ Bước 1 và Bước 3.

## Ghi chú 01/01/2027, khoảng 21:10

Theo yêu cầu của tác giả, điểm CPM từng hạt giống được hiển thị ngay khi mỗi lần chạy xong. Số lần chạy, cấu hình và
phép phân tích đã chốt từ trước và không đổi theo các con số giữa chừng: không dừng sớm, không thêm hạt giống.
