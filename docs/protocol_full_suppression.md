# Giao thức chốt trước: khử xương đầy đủ trên RAD-DINO

Viết ngày 01/01/2027, TRƯỚC khi huấn luyện bất kỳ bộ phát hiện nào trên kênh mới.

**Vì sao làm.** Kênh khử xương của bài còn giữ phần lớn xương. Hồi quy thay đổi của kênh theo thay đổi
của ảnh BSE-JSRT (đã bỏ chênh độ sáng chậm, 81 cặp) cho hệ số 0,19 (1 là khử đủ). Nguyên nhân: pha 70%,
mặt nạ phổi thô, và U-Net chạy trên ảnh đã CLAHE trong khi được huấn luyện trên ảnh chưa CLAHE.

**Cách chọn kênh mới.** Chỉ bằng chất lượng ảnh so với BSE-JSRT, không nhìn kết quả phát hiện. Các cách
đã so: hiện tại 0,19 (tương quan 0,51); U-Net 100% trên ảnh CLAHE 0,58 (0,60); U-Net trên ảnh gốc rồi
CLAHE 0,53 (0,50); khớp độ sáng, U-Net 100%, rồi CLAHE 0,74 (0,62). Chọn cách cuối, không mặt nạ, với MỘT
đường cong độ sáng chung cho mọi ảnh. Mã: `gen_bs_full.py`.

**Thiết kế.** Cùng lệnh huấn luyện với `ctl_bone_d10_s*`, chỉ đổi thư mục đặc trưng. RAD-DINO đóng băng,
10-fold, dropout 0,1, 60 epoch, hạt giống 0–15. Nhánh so sánh là `ctl_plain_d10_s0..15` đã có. Nhánh này
được thêm SAU khi đã biết kết quả rỗng của kênh cũ; bài phải nói rõ điều đó.

**Chỉ số chính.** Hiệu số CPM (khử xương đầy đủ trừ 3 kênh), bootstrap hai tầng (hạt giống và ảnh),
B = 5000. Chỉ tuyên bố có mức tăng nếu khoảng 95% hai tầng nằm hẳn trên 0.

**Phụ.** Khoảng theo ảnh; so với kênh cũ; năm mức độ khó kèm Benjamini–Hochberg. Mang tính mô tả.

**Nếu chỉ số chính dương.** Chưa tuyên bố cho tới khi chạy lại với U-Net chưa từng thấy ảnh đang xét
(chia nửa, như Mục 4.5 của bài), vì khử mạnh hơn có thể rò rỉ nhiều hơn.

**Không làm.** Không đổi cấu hình, không thêm hạt giống, không thử kênh khác sau khi thấy kết quả. Kết quả
vào bài dù dương, rỗng hay âm.

---

## Sửa đổi 1 — 01/01/2027, trước khi có bất kỳ kết quả phát hiện nào trên kênh mới

Lúc sửa, mới chỉ sinh kênh và trích xuất đặc trưng cho `gen_bs_full.py`; CHƯA huấn luyện bộ phát hiện nào.
Tác giả yêu cầu tìm thuật toán khử xương tốt hơn vì còn thời gian. Vì vậy:

1. Được so bao nhiêu thuật toán khử xương tuỳ ý, nhưng CHỈ bằng chất lượng ảnh: hệ số khử và tương quan
   với BSE-JSRT trên ảnh mà mạng CHƯA được huấn luyện, cộng xem ảnh bằng mắt. Không nhìn kết quả phát hiện.
2. Chỉ MỘT thuật toán được đưa vào thí nghiệm phát hiện trên JSRT, theo đúng thiết kế và chỉ số chính ở trên.
3. Kết quả trên 120 cặp của `gen_bs_full.py`: hệ số 0,77 (tương quan 0,65), so với 0,20 (0,53) của kênh cũ.
   Đây là số đo trên ảnh mạng đã thấy, nên phải đo lại theo điểm 1 trước khi so với thuật toán khác.

### Số đo trên ảnh mạng CHƯA thấy (01/01/2027, `gen_bs_full.py --heldout`, 120 cặp)

Hệ số 0,58 (tương quan 0,55), so với 0,09 (0,37) của cách cũ đo cùng kiểu. Thấp hơn 0,77 đo trên ảnh đã thấy;
mạng chia nửa chỉ học 120–121 cặp, nên phần sụt này gộp cả "chưa thấy ảnh" lẫn "ít dữ liệu hơn".
Mọi thuật toán khác phải so với mốc 0,58 (0,55) này. Chưa huấn luyện bộ phát hiện nào.

### Chốt thuật toán (01/01/2027, trước khi huấn luyện bộ phát hiện)

Đã thử BS-LDM (trọng số SZCH-X-Rays công khai, `bsldm_jsrt_qc.py`) trên 21 cặp JSRT. Số: hệ số khử / tương
quan / sai số tương đối (1 = như không khử gì).

| Cách | Hệ số | Tương quan | Sai số |
|---|---|---|---|
| BS-LDM, 1 lần | 0,35 | 0,21 | 1,74 |
| BS-LDM, trung bình 4 lần | 0,34 | 0,26 | 1,44 |
| U-Net chưa thấy ảnh | 0,56 | 0,55 | 0,98 |
| U-Net đầy đủ | 0,76 | 0,65 | 0,93 |

BS-LDM còn tạo vệt sáng và vân phổi không có trong ảnh gốc. Trên 3 cặp ví dụ của chính tác giả nó đạt
0,53–0,67, nên nhiều khả năng đây là lệch miền (phim số hoá so với ảnh số). Lưu ý: thước đo lấy BSE-JSRT làm
chuẩn, mà U-Net học đúng chuẩn đó, nên thước đo có lợi cho U-Net. Chỉ thử 20 bước lấy mẫu trên JSRT.

**Chọn: U-Net đầy đủ (`images_bs_full`, `features_bsfull_v0`).** Chạy `fullbsrun.sh`, hạt giống 0–15.
Kênh kiểm rò rỉ nếu kết quả dương: `images_bs_full_hold`.

---

## Kết quả (01/01/2027, đủ 16/16 lần, `python diag_analysis.py full`, B = 5000)

| Đối chiếu | CPM | Hiệu | Hai tầng 95% | p | Dương |
|---|---|---|---|---|---|
| **Chính:** 3 kênh → khử xương đầy đủ | 44,0 ± 1,3 → 44,5 ± 1,6 | **+0,55** | **[−2,48; +3,47]** | 0,736 | 8/16 |
| Kênh cũ → khử xương đầy đủ | 43,2 ± 1,5 → 44,5 ± 1,6 | +1,26 | [−1,47; +3,79] | 0,375 | 12/16 |

Khoảng hai tầng chứa 0: **không tuyên bố có mức tăng**. Không nhóm độ khó nào qua Benjamini–Hochberg
(nhóm 4: +6,1 [−1,3; +14,1], q = 0,297). Vì chỉ số chính không dương nên không chạy bản U-Net chưa thấy ảnh.
Theo cam kết ở trên: không thêm hạt giống, và kết quả này vào bài.
