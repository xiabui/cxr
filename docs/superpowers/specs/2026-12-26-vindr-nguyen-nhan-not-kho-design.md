# Vì sao mô hình bỏ sót nốt phổi khó? Thiết kế thí nghiệm trên VinDr-CXR

Ngày 26/12/2026. **Bản nháp chờ duyệt. Chưa chạy GPU, chưa viết mã thí nghiệm.**

## 1. Tóm tắt

**Câu hỏi.** Khi bộ phát hiện dùng mô hình nền bỏ sót nốt nhỏ và khó, phần nào do
độ phân giải đầu vào, phần nào do biểu diễn, phần nào do nhãn?

**Thí nghiệm lõi.** Ba nhánh chỉ khác nhau ở ảnh đầu vào:

| Nhánh | Đường ảnh | Lưới patch | Thông tin ảnh |
|---|---|---|---|
| L (thấp) | 1024 → 518 | 37×37 | thấp |
| U (phóng) | 1024 → 518 → 1036 | 74×74 | thấp |
| H (cao) | 1024 → 1036 | 74×74 | cao |

- **H − U** đo tác dụng của thông tin ảnh khi số patch bằng nhau. Đây là đối chiếu chính.
- **U − L** đo tác dụng của việc chia patch dày hơn, gồm cả thay đổi tỉ lệ vật thể.

**Thứ tự làm.** Kiểm toán nhãn trước (CPU), chạy thử nhỏ, rồi mới chạy ba nhánh.
Phần biểu diễn chỉ làm sau khi có kết quả độ phân giải.

## 2. Tài liệu đã có và khoảng trống

| Công trình | Đã làm | Chưa làm (trong phần đã đọc) |
|---|---|---|
| [Muthyala 2026](https://arxiv.org/abs/2606.11606) | Năm ViT đóng băng. Tín hiệu nhỏ mất ở token CLS nhưng còn ở patch token. RAD-DINO với nốt trên ChestX-Det10: CLS 0,836, patch cục bộ 0,964 AUC. Có đối chứng tiêm nhiễu ở độ phân giải gốc của mô hình; nhiễu 4 px nằm dưới mức phát hiện | Phép dò được cho biết trước vị trí, không phải phát hiện FROC. Không so ảnh phóng với ảnh thật. Nêu rõ chưa đánh giá độ tin cậy của nhãn |
| [DINOv3 trên X-quang, Commun Med 2026](https://arxiv.org/abs/2510.07191) | Bảy bộ dữ liệu, tinh chỉnh. 512 có lợi cho tổn thương nhỏ, 1024 hiếm khi tốt hơn | Bài toán phân loại. Mới đọc được tóm tắt |
| [Wollek 2023](https://arxiv.org/abs/2306.06051) | 64 đến 1024. AUC nốt 0,780 ở 512 và 0,803 ở 1024 | Phân loại; định vị bằng GradCAM trên 18 nốt; batch khác nhau giữa các độ phân giải; không có đối chứng phóng ảnh |
| [Sabottke 2020](https://pubmed.ncbi.nlm.nih.gov/33937810/) | 32 đến 600. AUC nốt đạt đỉnh trong khoảng 256–448 | Phân loại. Mới đọc qua kết quả tìm kiếm |
| [RAD-DINO](https://arxiv.org/abs/2401.10815), phụ lục B.1 và C.1 | 224 đến 518. Độ phân giải ít quan trọng với dấu hiệu lớn, quan trọng với dấu hiệu tinh vi. VinDr là tập đánh giá ngoài | Không vượt 518, không xét riêng nốt |
| [Le 2022](https://arxiv.org/abs/2203.10611) | Dùng số bác sĩ đồng thuận làm trọng số huấn luyện trên VinDr | Không phân tầng đánh giá theo đồng thuận |
| [Angaitkar 2026](https://arxiv.org/abs/2609.24937) | Khử xương, bộ phát hiện VinDr 1024, ba hạt giống, tập test đồng thuận | Không so độ phân giải; tôi chưa thấy kết quả phát hiện riêng cho nốt |
| [Tri-Reader 2026](https://arxiv.org/abs/2601.19380) | Phân tầng theo đồng thuận bác sĩ trên CT | Không phải X-quang. Mới đọc qua kết quả tìm kiếm |

**Hệ quả cho cách định vị bài**

- "Độ phân giải giúp nốt nhỏ" và "CLS làm mất tín hiệu nhỏ" đều **không còn mới**.
- Phần có thể đóng góp là **tách** thông tin ảnh khỏi mật độ patch trong bài toán
  phát hiện, đo cùng lúc với độ tin cậy của nhãn, trên cùng một tập nốt.
- Chưa được viết "chưa ai làm". Đây chưa phải tổng quan hệ thống. Trước khi viết bài
  phải tìm thêm trên PubMed, IEEE Xplore, Scopus và đọc toàn văn bốn mục chưa đọc hết.

## 3. Dữ kiện đo được từ dữ liệu đang có

Các số dưới tính trên CPU từ `data/vindr/vindr_gt.json` và `runs/scores_vindr_m21.json`.

### 3.1. Nhiều nốt nhỏ hơn một patch

Một patch RAD-DINO ở 518 px tương ứng 13,8 px trên ảnh 512.

| Số bác sĩ đánh dấu | Số nốt | Nhỏ hơn 1 patch ở 518 | Nhỏ hơn 1 patch ở 1036 |
|---|---|---|---|
| 1/3 | 1.224 | 45,1% | 9,7% |
| 2/3 | 361 | 35,7% | 3,6% |
| 3/3 | 207 | 11,6% | 1,0% |

Giả thuyết độ phân giải vì vậy hợp lý và kiểm chứng được. Có 705 nốt nhỏ hơn 1 patch.

### 3.2. Tầng "1/3" lẫn lỗi gộp hộp

- 25,4% nốt "1/3" có tâm nằm trong hộp khác, hoặc chứa tâm của hộp khác. Một phần là
  cùng một nốt nhưng IoU dưới 0,3, hoặc một người khoanh vùng còn người kia đánh dấu từng nốt.
- Hiện tượng dồn vào ảnh nhiều nốt: ở ảnh dưới 5 nốt, tỉ lệ này chỉ còn 3,6%.
- `n_rad` hiện đếm **số hộp**, không đếm số `rad_id` khác nhau.

Bỏ các hộp này thì thứ tự theo đồng thuận **vẫn giữ** (độ nhạy ở 1 FP/ảnh):

| Tập nốt | 1/3 | 2/3 | 3/3 |
|---|---|---|---|
| Tất cả | 13,6% | 21,6% | 37,7% |
| Bỏ hộp trùng tâm | 16,0% | 23,0% | 37,1% |
| Chỉ ảnh dưới 5 nốt | 19,4% | 24,2% | 39,5% |

### 3.3. Chưa biết bao nhiêu nốt "1/3" là thật

- Mật độ nốt là 0,120/ảnh ở tập train nếu tính mọi dấu, 0,038 nếu cần ít nhất 2 người,
  và 0,095 ở tập test đồng thuận (286 nốt theo Angaitkar 2026).
- Nếu hai tập hoán đổi được cho nhau, khoảng 70% nốt "1/3" sẽ được đồng thuận chấp nhận.
- **Không được dùng con số này làm kết quả.** Chỉ cần tỉ lệ ở tập test lệch ±30%, nó đã
  chạy từ 35% đến trên 100%. Hai tập cũng khác nhau rõ: giãn động mạch chủ 15,7% so với
  7,3%, tuổi trung vị 43,8 so với 31,8.

## 4. Giả thuyết

| | Giả thuyết | Nếu đúng sẽ thấy |
|---|---|---|
| G1 | Thiếu thông tin ảnh | H > U ở nốt nhỏ hơn 1 patch; chênh ít hơn ở nốt từ 2 patch |
| G2 | Patch quá thô | U > L, còn H ≈ U |
| G3 | Biểu diễn mất tín hiệu | Phép dò tại đúng vị trí nốt cũng thất bại; tầng giữa hoặc tinh chỉnh cải thiện |
| G4 | Nhãn không đáng tin | Bác sĩ thứ ba hoặc người đọc lại cũng không xác nhận phần lớn nốt "1/3" |

Các giả thuyết không loại trừ nhau. Bài báo cáo độ lớn từng phần, không chọn một "thủ phạm".

## 5. Phần A: kiểm toán nhãn (CPU, làm trước)

**A1. Gộp hộp lại.** Đếm theo `rad_id` khác nhau. Gộp khi IoU ≥ 0,3 hoặc khi tâm hai hộp
nằm trong nhau và kích thước chênh không quá 2 lần. Hộp vùng chứa nhiều nốt được gắn cờ
riêng. Khoá quy tắc trước khi nhìn điểm mô hình, và báo cáo cả quy tắc cũ.

**A2. So bác sĩ với mô hình mà không lập luận vòng tròn.** Lần lượt giấu một bác sĩ và phân
tầng nốt theo **hai người còn lại** (1/2 hoặc 2/2). Đo độ nhạy của người bị giấu và của mô
hình trên cùng tập nốt, ở đúng mức FP/ảnh của người đó. Không thể dùng tầng 1/3 gốc, vì
theo định nghĩa hai người kia đã bỏ sót.

**A3. Ai tạo ra nốt "1/3"?** Đếm theo `rad_id`. Ba bác sĩ R8, R9, R10 đọc 94% ảnh bất
thường, nên tầng này có thể phản ánh ngưỡng của một người.

**A4. Tập test đồng thuận.** Huấn luyện trên tập train, đánh giá trên tập test, so độ nhạy
trong từng dải kích thước. Cần quyền PhysioNet. Đây là kiểm tra bổ trợ, không ước lượng
trực tiếp được tỉ lệ nốt thật (mục 3.3).

**A5. Bác sĩ đọc lại (nếu có người).** 200 nốt "1/3", 100 nốt ≥2/3, 100 vị trí giả khớp giải
phẫu, xáo trộn và che nguồn. Với 200 nốt, khoảng tin cậy rộng khoảng ±7 điểm. Đây là bằng
chứng mạnh nhất cho G4. **Không có A5 thì bài chỉ được nói về "đồng thuận", không được nói
nốt "thật" hay "giả"**, vì VinDr không có CT đối chiếu trong tài liệu tôi đọc.

## 6. Phần B: độ phân giải (thí nghiệm lõi)

### 6.1. Dữ liệu

- 826 ảnh có nốt và 600 ảnh không có nốt, như nhóm hiện tại. **Phải kiểm nhóm 600**: bài R1
  ghi là `No finding`, nhưng mã trong kho chỉ lấy ảnh không có `Nodule/Mass`.
- Ảnh 1024: Kaggle có `xhlulu/vinbigdata-chest-xray-resized-png-1024x1024` (7,9 GB). Trang này
  ghi giấy phép "Unknown"; điều khoản cuộc thi gốc vẫn chi phối.
- Bài chính thức nên dựng lại từ DICOM chỉ cho 1.426 ảnh này. Kích thước gốc trung vị là 2788×2446.
- **Không dùng kênh khử xương.** Nó cho +0,0 điểm trên VinDr, và U-Net chỉ chạy ở 512 nên
  sẽ thành yếu tố gây nhiễu.

### 6.2. Giữ mọi thứ khác bằng nhau

| Thành phần | Quy định |
|---|---|
| Nguồn | Cả ba nhánh xuất phát từ cùng ảnh 1024 đã cân bằng CLAHE một lần |
| Thu nhỏ | Có khử răng cưa. `cv2.resize` mặc định thì không |
| Đầu phát hiện | Đặc trưng nhánh L nội suy lên 74×74, nên ba nhánh dùng **cùng** đầu và cùng vùng nhìn |
| Đầu ra | Bản đồ nhiệt 148×148; Gaussian sigma 8 px trên hệ toạ độ 512 |
| Huấn luyện | Cùng số bước, batch, lịch học, fold, hạt giống và trọng số khởi tạo |
| Tăng cường | Không |
| Khớp nốt | Một đỉnh khớp một nốt, trên hệ toạ độ 512. Trúng khi đỉnh nằm trong hộp nới 14 px; quét thêm 7 và 21 px |
| Khử đỉnh trùng | Cửa sổ 20 px. Mã hiện tại dùng 10 ô × 4 px = 40 px, dễ nuốt nốt gần nhau |

**Bẫy lớn nhất:** bộ tiền xử lý của RAD-DINO tự thu ảnh về 518. Đưa ảnh 1024 vào mã hiện tại
sẽ âm thầm biến nhánh H thành L. Phải bỏ bước resize và crop, bật nội suy mã hoá vị trí.

**Nhánh kiểm tra độ vững:** cắt ảnh 1036 thành ô 518 chồng nhau cho U và H. Cách này giữ mã
hoá vị trí gốc nhưng mất ngữ cảnh toàn ảnh. Nếu H − U đổi dấu giữa hai cách, không kết luận.

### 6.3. Lặp lại

5-fold theo ảnh, 3 cách chia fold × 3 hạt giống khởi tạo, tức 9 lần mỗi nhánh. Thiết kế này
tách được hai nguồn dao động mà bài R1 phải gộp chung. Không có mã bệnh nhân nên không loại
trừ được trùng bệnh nhân giữa các fold; kiểm ảnh gần trùng trước khi chia.

### 6.4. Tái lập trên JSRT

Chạy cùng ba nhánh trên JSRT (ảnh gốc 2048, nốt có CT xác nhận). Với 154 nốt, phần này chỉ
dùng để xem hướng có khớp không.

## 7. Phần C: biểu diễn (chỉ làm sau B)

**C1. Phép dò tại vị trí nốt.** Hồi quy tuyến tính phân biệt patch chứa nốt với patch cùng vị
trí giải phẫu ở ảnh không nốt, chia theo ảnh, báo cáo theo tầng.
- Dò tốt mà FROC kém: tín hiệu còn, lỗi ở khâu tìm kiếm và xếp hạng.
- Dò cũng kém: tín hiệu không đọc được tuyến tính từ patch, hoặc nhãn sai. Phải đọc cùng phần A.

**C2. Tầng giữa.** So tầng 12 với tổ hợp tầng 3, 6, 9, 12. Chiếu cố định về cùng số chiều để
đầu phát hiện có cùng số tham số.

**C3. Tinh chỉnh 4 khối cuối ở 518**, so với đóng băng, cùng số bước. Đã chạy được trên 6GB ở
batch 2. Tinh chỉnh ở 1036 **nằm ngoài phạm vi** với GPU này.

## 8. Phân tích thống kê (khoá trước khi chạy nhánh H)

**Chỉ số chính:** độ nhạy ở 1 FP/ảnh trên nốt **nhỏ hơn 1 patch** (n = 705 theo cách gộp cũ,
cập nhật sau A1).

**Đối chiếu chính:** H − U. **Phụ:** U − L, hiệu chỉnh Holm cho cả hai. Kiểm tương tác bằng
cách so mức tăng của nốt nhỏ với nốt từ 2 patch (n = 556).

**Khoảng tin cậy:** bootstrap hai tầng (ảnh và lần chạy), bắt cặp, tính lại ngưỡng trong mỗi
lần lấy mẫu. Mọi kết quả khác là thăm dò.

**Hiệu ứng nhỏ nhất phát hiện được** (lực 80%, điểm phần trăm):

| Tầng | n | Độ nhạy nền 20% | Độ nhạy nền 35% |
|---|---|---|---|
| Nhỏ hơn 1 patch | 705 | 5,0–6,1 | 5,6–6,9 |
| Từ 2 patch | 556 | 5,4–6,7 | 6,2–7,7 |
| 1/3 | 1.224 | 4,5–5,4 | 5,0–6,1 |
| 1/3 và nhỏ hơn 1 patch | 552 | 5,6–6,8 | 6,3–7,9 |
| 3/3 | 207 | 7,8–9,9 | 9,0–11,6 |

Giả định: tương quan giữa hai nhánh 0,3–0,6, độ lệch chuẩn theo lần chạy 2,5 điểm với 5 lần.
Hai số này là **phỏng đoán** và sẽ được thay bằng số đo từ lần chạy thử. Kiểm tương tác cần
hiệu ứng lớn hơn bảng này.

**Ngưỡng có ý nghĩa: 7 điểm.** Cách đọc H − U:

| Khoảng tin cậy | Kết luận |
|---|---|
| Trên 0 | Thông tin ảnh có tác dụng; báo cáo độ lớn |
| KTC 90% nằm trọn trong ±7 | Không có tác dụng đáng kể ở mức đã định |
| Còn lại | Chưa kết luận được. Không viết "không có tác dụng" |

## 9. Cổng kiểm trước khi tin kết quả

1. Số token đúng 37² hoặc 74² ở từng nhánh.
2. Ảnh U thu về 518 khớp ảnh L. Ảnh H có năng lượng tần số cao hơn U.
3. Nguồn 1024 không phải ảnh 512 phóng lên (kiểm phổ).
4. Quy ước sáng/tối kiểm theo từng ảnh; không hộp nào ngoài khung.
5. Chấm một dấu nhân tạo vào tâm nốt, đi qua toàn bộ đường ảnh; đỉnh phải về đúng chỗ ở cả ba nhánh.
6. Trọng số khởi tạo của đầu phát hiện giống hệt nhau giữa ba nhánh cùng hạt giống.
7. Cache ghi vào thư mục mới, dừng nếu đã có file. File kết quả ghi mã băm của cache, cấu hình,
   số bước và commit.
8. Chạy lại cùng cấu hình trên cùng máy phải cho cùng CPM.

## 10. Trình tự và điểm dừng

| Bước | Việc | GPU | Điểm dừng |
|---|---|---|---|
| 0 | Đọc toàn văn các bài còn thiếu, tìm có hệ thống | Không | Nếu đã có bài tách H/U trong phát hiện nốt, đổi trọng tâm sang phần A |
| 1 | A1–A3 và kiểm nhóm 600 ảnh | Không | Nếu dưới 400 nốt nhỏ còn lại sau khi gộp, tính lại lực |
| 2 | Lấy ảnh 1024, chạy cổng 1–6 | Rất ít | Cổng nào hỏng thì dừng |
| 3 | Chạy thử L và U, 2 lần mỗi nhánh | Có | Đo thời gian, tương quan, độ lệch chuẩn. **Chưa chạy H** |
| 4 | Khoá kế hoạch phân tích | Không | Commit trước khi chạy H |
| 5 | L, U, H × 9 lần, rồi bản cắt ô và JSRT | Có | |
| 6 | Phần C, A4, A5 | Có | |

**Chi phí.** Cache mỗi nhánh khoảng 12 GB (1.426 × 768 × 74 × 74 × 2 byte). Thời gian GPU chưa
đo; bước 3 sẽ cho con số thật trước khi cam kết bước 5.

## 11. Các kết cục và bài viết tương ứng

| Kết quả | Thông điệp |
|---|---|
| H > U | Giới hạn 518 của mô hình nền làm mất nốt nhỏ; cần ảnh thật độ phân giải cao |
| U > L, H ≈ U | Không cần ảnh lớn hơn, chỉ cần patch dày hơn. Rẻ và áp dụng được ngay |
| Cả ba tương đương, khoảng hẹp | Độ phân giải không phải nút thắt; phần C trả lời tiếp |
| Bác sĩ cũng không xác nhận nốt "1/3" | Một phần "nhóm khó" là giới hạn của nhãn, không phải của mô hình |
| Khoảng quá rộng | Báo cáo giới hạn trên; không đủ cho một bài độc lập |

## 12. Hạn chế biết trước

- Một mô hình nền và một bộ dữ liệu chính. Không khái quát cho mọi mô hình nền.
- U − L trộn mật độ patch với thay đổi tỉ lệ vật thể và mã hoá vị trí. H − U không bị vấn đề này.
- H chỉ tới 1036 px, không nói gì về ảnh gốc khoảng 2800 px.
- `Nodule/Mass` gộp cả khối u, và nhãn không có CT đối chiếu.
- Bài R1 đã phân tầng VinDr theo số bác sĩ. Bài mới phải trích dẫn nó và không trình bày lại
  kết quả đó như phát hiện mới.

## 13. Việc cần tác giả quyết định

1. Có mời được bác sĩ X-quang đọc lại khoảng 400 vị trí (A5) không? Việc này quyết định bài
   được phép kết luận gì về nhãn.
2. Có quyền PhysioNet, hoặc xin được, cho tập test đồng thuận (A4) không?
