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

## Sửa đổi 2 — 01/01/2027, trước khi chạy Qure trên bất kỳ ảnh nào của ta

Thêm một ứng viên cho Bước 2: mô hình khử xương của Qure.ai (arXiv:2609.24937, trọng số
`qureaiorg/bone-suppression`, bản `9c8222ce`), học từ ảnh chiếu CT, không dùng JSRT hay VinDr để huấn luyện.

**Đã biết gì khi viết.** Một ảnh mẫu JSRT do tác giả công bố (trông sạch); số của họ trên JSRT: giữ chi tiết 1,05,
không làm nốt rõ hơn (+0,008 [−0,022; +0,039]). Về phát hiện, đã thấy hai hạt giống đầu của U-Net đầy đủ
(+0,8 và +1,1). Chưa có kết quả phát hiện nào với Qure.

**Đo trên JSRT** (120 cặp, cùng cách chọn với `gen_bs_full.py`), sau CLAHE, ở 512 px. So với U-Net chưa thấy ảnh:

1. Mức khử ở chỗ có xương: phần năng lượng dải tần cỡ bờ xương sườn bị mất đi, trong 30% điểm ảnh mà BSE-JSRT thay
   đổi nhiều nhất.
2. Giữ chi tiết ở chỗ không có xương: tỉ số phương sai Laplace so với ảnh gốc, trong 30% điểm ảnh BSE-JSRT thay đổi
   ít nhất (1 là giữ nguyên).
3. Hệ số khử và tương quan với BSE-JSRT: chỉ báo cáo. Thước này thiên vị U-Net, mạng học từ chính BSE-JSRT, nên
   không dùng mốc 0,58 để loại Qure. Mặt nạ ở điểm 1–2 cũng lấy từ BSE-JSRT nên thiên vị còn lại, nhưng nhỏ hơn.

**Chọn Qure cho Bước 2 và 3 nếu đủ cả ba:** mức khử (1) không kém U-Net chưa thấy ảnh quá 0,05; giữ chi tiết (2)
trong khoảng 0,80–1,25; xem 12 ảnh JSRT và 30 ảnh VinDr chọn ngẫu nhiên (hạt giống 0) không thấy vân giả, mảng trắng hay
đảo sáng tối ở quá 2 ảnh. Lý do ưu tiên Qure khi ngang nhau: không thể rò rỉ từ JSRT. Nếu không đủ: theo Bước 2 cũ.

Bước 1 không đổi. Ảnh VinDr cho Qure lấy từ bản 1024 px của cùng người chuyển ảnh (`xhlulu`), tải tối 01/01/2027; chiều sáng
tối của từng ảnh xác định bằng tương quan với ảnh 512 px đang dùng trong bài. (Bản đầu của mục này ghi phải phóng từ 512 px.)

## Lỗi nhỏ tìm ra 01/01/2027 khi đối chiếu ảnh VinDr 1024 px

Cả 1.426 ảnh gốc đều có phổi TỐI. `lung_is_bright` nhận nhầm 9 ảnh (3 nốt) là phổi sáng nên không đảo; 9 ảnh này đi vào
phép kiểm ngoài của bài với chiều sáng tối sai. Bài đang ghi nguồn "trộn hai quy ước" và 9 ảnh "có thể" sai chiều: phải sửa
thành đúng như trên. VIỆC CẦN LÀM: đảo lại 9 ảnh, chạy lại phép kiểm ngoài, cập nhật số nếu đổi, trước khi làm Bước 3.

**Đã xong 01/01/2027 (9 ảnh VinDr ngược chiều).** Đảo lại 9 ảnh, giữ bản cũ ở `data/vindr/images_sai_chieu`, tính lại toàn bộ phép kiểm ngoài; CPM ở biên 21 px đổi từ 16,5 xuống 16,4, không kết luận nào đổi. Đã sửa trong bài và khai ở mục (n) của thư R2.

### Kết quả chấm Qure (01/01/2027, 120 cặp JSRT, chưa huấn luyện bộ phát hiện nào trên kênh này)

| Kênh | Khử tại chỗ có xương | Giữ chi tiết |
|---|---|---|
| U-Net trong bài | 0,12 | 0,97 |
| U-Net mạnh, chưa thấy ảnh | 0,34 | 0,71 |
| **Qure** | **0,26 [0,24; 0,28]** | **0,92 [0,91; 0,92]** |
| BSE-JSRT (chuẩn) | 0,38 | 1,53 |

1. Mức khử phải ≥ 0,29: **KHÔNG đạt** (0,26). 2. Giữ chi tiết 0,80–1,25: đạt. 3. Xem 12 ảnh JSRT và 30 ảnh
VinDr (thu nhỏ): đạt, không thấy mảng trắng, vân giả hay đảo sáng tối; xương sườn mờ đi rõ.

Theo quy tắc đã chốt (phải đạt cả ba), **Qure không được chọn**. Ghi nhận thẳng: mắt nhìn thấy Qure khử sạch
hơn con số 0,26 gợi ra, nên thước đo 1 có thể chưa tốt. Không đổi ngưỡng lúc này. Nếu Bước 1 qua cổng và muốn
dùng lại Qure thì phải có một sửa đổi công khai, viết trước khi huấn luyện bất kỳ bộ phát hiện nào trên kênh Qure.

---

## Sửa đổi 3 — 01/01/2027, 23:55, TRƯỚC khi huấn luyện bất kỳ bộ phát hiện nào trên kênh Qure

**Ai quyết và vì sao.** Tác giả quyết định chạy Qure trước Bước 1, sau khi đã biết: (a) khử xương mạnh bằng U-Net
cho +0,55 [−2,48; +3,47]; (b) Qure KHÔNG đạt tiêu chí 1 (0,26 so với ngưỡng 0,29); (c) nhìn ảnh thì Qure khử sạch.

**Không đổi ngưỡng.** Qure vẫn bị ghi là trượt tiêu chí chọn. Nhánh này là **THĂM DÒ, thêm sau**, nằm ngoài quy tắc
"chỉ một thuật toán vào thí nghiệm phát hiện" của `protocol_full_suppression.md`; bài phải nói rõ cả hai điều.

**Thiết kế.** Giống hệt `ctl_full_d10_s*`, chỉ đổi kênh thứ hai thành `images_bs_qure` (thư mục đặc trưng
`features_qure_v0`). RAD-DINO đóng băng, 10-fold, dropout 0,1, 60 epoch, hạt giống 0–15, tag `ctl_qure_d10_s*`.
So bắt cặp với `ctl_plain_d10_s0..15`.

**Chỉ số chính.** Hiệu số CPM, bootstrap hai tầng, B = 5000. Phụ: so với `ctl_full`, năm mức độ khó kèm BH.

**Cách đọc.** Đây là kênh khử xương thứ ba được thử trên cùng 247 ảnh, nên báo p đã hiệu chỉnh Holm cho ba kênh
(kênh trong bài, U-Net mạnh, Qure) cạnh p gốc. Dù dương cũng chỉ là gợi ý, phải xác nhận trên VinDr (Bước 3) trước
khi viết là có tác dụng. Rỗng hay âm đều vào bài. Không thêm hạt giống, không đổi cấu hình sau khi thấy kết quả.

**Bước 1** giữ nguyên thiết kế, chạy lại từ đầu sau khi Qure xong. Hai lần đang chạy dở (o2 và o3, hạt giống 0, khoảng
4 phút, chưa có điểm CPM nào) bị huỷ và không dùng.

### Kết quả nhánh Qure (02/01/2027, đủ 16/16, phân tích đúng như Sửa đổi 3)

| So sánh | CPM | Hiệu | Hai tầng 95% | p | Dương |
|---|---|---|---|---|---|
| **3 kênh → Qure (chính)** | 44,0 ± 1,3 → 46,4 ± 1,5 | **+2,47** | **[−0,99; +6,06]** | 0,161 | 16/16 |
| U-Net mạnh → Qure | 44,5 → 46,4 | +1,92 | [−1,06; +4,97] | 0,197 | 15/16 |
| kênh trong bài → Qure | 43,2 → 46,4 | +3,19 | [−0,17; +6,63] | 0,061 | 16/16 |

Holm cho ba kênh: p = 0,48. Năm mức độ khó: +0,8 / −2,6 / +2,6 / +5,9 / +5,2, mọi khoảng chứa 0.
Tính lại bằng mã độc lập từ điểm thô: +2,47; hai tầng (B = 600) [−0,60; +5,91].

**Kết luận: chưa chứng minh được.** Khoảng của phép so sánh chính chứa 0. Dương ở 16/16 hạt giống (khoảng t theo hạt giống
[+1,8; +3,1]) chỉ nói hiệu số ổn định khi huấn luyện lại TRÊN CÙNG 247 ảnh; nó không nói gì về bệnh nhân khác. Bất định còn lại
gần như hoàn toàn do chỉ có 154 nốt, nên thêm hạt giống không giúp được; cần thêm ảnh, tức là VinDr. Không thêm hạt giống.

---

## Sửa đổi 4 — 02/01/2027, khoảng 08:00: thí nghiệm XÁC NHẬN trên VinDr (thay Bước 2 và 3 cũ)

**Ai quyết.** Tác giả đồng ý dùng Qure cho VinDr sau khi biết kết quả thăm dò trên JSRT và biết Qure trượt tiêu chí 1. Vì đã có
Qure, không huấn luyện mạng khử xương riêng nữa (Bước 2 cũ).

**Đã biết gì khi viết.** JSRT: Qure +2,47 [−0,99; +6,06]; U-Net mạnh +0,55; kênh trong bài −0,7. VinDr: kênh U-Net trong bài,
với đầu phát hiện học trên JSRT, cho 0,0 [−0,9; +0,8]. CHƯA có kết quả phát hiện nào với Qure trên VinDr, và chưa có đầu phát
hiện nào được huấn luyện trên VinDr. Bước 1 đang chạy dở (24/64), chưa phân tích; kết quả của nó KHÔNG đổi thiết kế dưới đây.

**Dữ liệu.** Đúng 1.426 ảnh của phép kiểm ngoài trong bài (826 có nốt, 600 không), 1.795 hộp (`vindr_gt.json`), 9 ảnh ngược
chiều đã sửa. Ảnh không có mã bệnh nhân nên chia và lấy mẫu lại theo ảnh.

**Hai nhánh, khác nhau đúng kênh thứ hai.** `[g,g,g]` và `[g,q,g]`. g: ảnh 512 px của bài, CLAHE như cũ. q: thành phần xương do
Qure dự đoán từ ảnh 1024 px, thu về 512 px, trừ khỏi CHÍNH ảnh 512 px đó, rồi cùng CLAHE. Vì vậy q không nét hơn g.

**Huấn luyện.** `raddino_train3.py` không sửa: RAD-DINO đóng băng, 10-fold theo ảnh, dropout 0,1, 60 epoch, lr 1e-3, đích Gauss
ở tâm hộp. **16 hạt giống (0–15), cả hai nhánh, tag `vcv_plain_s*` và `vcv_qure_s*`.** Số này thay cho quy tắc "3 hạt giống thử"
ở Bước 3 cũ. Không thêm, không bớt, không dừng sớm.

**Chấm.** Đỉnh nằm trong hộp nới 14 px (khớp dung sai JSRT), quy tắc ghép của `external_vindr.py`, tính từ toạ độ đỉnh đã lưu.

**Chỉ số chính, duy nhất một.** Hiệu số CPM (Qure − 3 kênh), bootstrap hai tầng hạt giống × ảnh, B = 5000, khoảng 95%.
**Phụ, chỉ mô tả:** biên 0 và 21 px; nhãn `vindr_gt_v2`; độ nhạy ở 1,0 FP/ảnh theo số bác sĩ đánh dấu 1/2/3 (BH cho ba mức).

**Quy tắc viết bài, chốt trước.**
- Khoảng nằm hẳn trên 0: bài được viết "khử xương bằng Qure cải thiện phát hiện nốt trên VinDr", kèm cỡ hiệu ứng và khoảng. Vẫn phải
  nói: trên JSRT mới chỉ là gợi ý; hai kênh khử xương khác không có tác dụng rõ; Qure là kênh thứ ba được thử và trượt tiêu chí 1.
- Khoảng chứa 0: viết là không chứng minh được, nêu cận trên của khoảng. Khoảng nằm hẳn dưới 0: viết là có hại.
- Cả ba trường hợp đều vào bài. Đây là kiểm chứng chéo TRONG VinDr, không phải kiểm định ngoài của đầu phát hiện học trên JSRT.

**Cổng trước khi huấn luyện:** đủ 1.426 ảnh, cả hai kênh; chiều sáng tối đúng ở mọi ảnh; nhãn hai nhánh trùng; không giá trị hỏng; xem
bằng mắt 12 ảnh có thay đổi lớn nhất và 12 ảnh ngẫu nhiên. **Cổng khi chấm:** giới hạn 64 đỉnh mỗi ảnh không chạm ngưỡng 4 FP/ảnh.

**Cổng trước khi huấn luyện: ĐẠT (02/01/2027, 08:27), trước khi có bất kỳ kết quả nào của nhánh Qure trên VinDr.** 1.426 ảnh, 1.795 hộp; chiều sáng
tối đúng ở mọi ảnh; nhãn hai nhánh trùng; không giá trị hỏng (`runs/vcv_gate.json`). Xem 12 ảnh đặc trưng đổi nhiều nhất và 12 ảnh ngẫu nhiên:
không có mảng trắng, vân giả hay đảo chiều. Chạy thử đường ống bằng riêng nhánh 3 kênh (3 epoch, hạt giống 999): CPM 23,7 theo thước mm của
JSRT, không dùng vào phân tích. Mã chấm trùng từng ảnh với `external_vindr.py` trên 1.426 ảnh.

**Sự cố 02/01/2027, 07:58–08:08.** Chạy việc thứ ba trên GPU lúc đang có hai lần huấn luyện; driver GPU treo, phải khởi động lại máy. Mất hai lần chạy
dở của Bước 1 (o2 và o3, hạt giống 6), chạy lại từ đầu. 88 tệp điểm đã có trên máy chủ đều đọc được. Từ đó mỗi lúc chỉ một việc dùng GPU ngoài huấn luyện.


## Ghi chú 02/01/2027, khoảng 14:00

Theo yêu cầu của tác giả, trang giám sát nay hiện cả khoảng tin cậy hai tầng tạm tính (`mon_ci.py`) khi chưa đủ 16 hạt giống,
cho Bước 1 (lúc đó 50/64) và cho VinDr khi chạy. Khoảng này chỉ để xem. Số lần chạy, cấu hình, chỉ số chính và quy tắc kết
luận không đổi: không dừng sớm, không thêm hạt giống. Kết luận chỉ lấy từ `diag_analysis.py` và `vcv_analysis.py` khi đủ số lần
chạy; Bước 1 còn phải hiệu chỉnh Holm cho hai phép so chính, điều mà khoảng trên trang chưa làm.

## Kết quả Bước 1 — 02/01/2027, 16:35 (đủ 64/64 lần, không lần nào hỏng)

Chạy `python diag_analysis.py step1`, đúng phép phân tích đã chốt. CPM, bootstrap hai tầng, B = 5000.

| Phép so | CPM | Hiệu | Khoảng 95% | p | Holm (2 phép) | Hạt giống dương |
|---|---|---|---|---|---|---|
| **O2** (chính): 3 kênh gốc → chỉ ảnh khử xương | 44,0 → 33,8 | **−10,17** | [−16,16; −4,26] | 0,001 | 0,002 | 0/16 |
| **O3** (chính): O3c → ảnh gốc + ảnh khử xương | 43,6 → 45,8 | **+2,22** | [−1,39; +6,01] | 0,224 | 0,224 | 16/16 |
| O1 (phụ): 3 kênh gốc → [g, b*, g] | 44,0 → 42,6 | −1,39 | [−4,49; +1,84] | 0,398 | – | 4/16 |
| O3c (đối chứng): 3 kênh gốc → ảnh gốc hai lần | 44,0 → 43,6 | −0,33 | [−1,67; +1,02] | 0,612 | – | 6/16 |

Trên 241 ảnh có cặp thật, kết luận không đổi: O2 −8,84 [−14,61; −3,00], O3 +2,22 [−1,28; +5,89], O1 −0,74
[−3,90; +2,39].

**Cổng: KHÔNG QUA.** Không phép chính nào dương sau Holm. Bỏ Bước 2; Bước 3 vẫn chạy như đã định, theo Sửa đổi 4.

**Được phép viết:** thay hẳn ảnh gốc bằng BSE-JSRT làm phát hiện kém đi rõ; thêm BSE-JSRT bên cạnh ảnh gốc chưa
chứng minh được là có ích. **Không được viết:** O3 "có xu hướng có ích" như một kết quả, hay 16/16 hạt giống như một
bằng chứng có ý nghĩa: 16 lần chạy dùng chung 247 ảnh, nên con số đó không nói gì về bất định do mẫu ảnh. Vì sao O2
kém đi thì chưa đo (bộ đặc trưng học từ ảnh thường, hoặc BSE-JSRT làm mờ nốt); chỉ nêu như giả thuyết.

Ghi nhận về lực: với O3, khoảng chỉ lấy mẫu ảnh là [−1,19; +5,78], gần bằng khoảng hai tầng. Bất định đến từ 247 ảnh,
không phải từ số hạt giống, nên thêm hạt giống trên JSRT không giúp được.
