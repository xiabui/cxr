# Lộ trình nhánh y tế: VinDr và xương

Ngày 26/12/2026. **Bản nháp chờ duyệt. Chưa chạy GPU, chưa viết mã.**
Bản vẽ 2D sang 3D và tính kết cấu được gác lại theo quyết định của tác giả.

## 1. Hai bài, một mạch câu hỏi

| Bài | Câu hỏi | Vai trò |
|---|---|---|
| 1. VinDr | Mô hình bỏ sót nốt khó vì độ phân giải, biểu diễn hay nhãn? | Làm trước. Xem [bản thiết kế](2026-12-26-vindr-nguyen-nhan-not-kho-design.md) |
| 2. Xương | Đường biên xương trên X-quang thật sai bao nhiêu mm, và xương che có làm mất nốt không? | Làm sau, dùng lại dữ liệu và mã của bài 1 |

Cầu nối là **mức xương che nốt**. Bài R1 thấy khử xương tăng 2,9 điểm CPM trên JSRT nhưng 0,0
trên VinDr. Đo mức che ở từng nốt có thể giúp giải thích chênh lệch đó.

## 2. Mục tiêu "> 0,95 và lệch tối đa 1–2 mm" cần sửa

**Con người cũng chưa chắc đạt.** Trên xương đòn của JSRT, người đọc độc lập đạt Jaccard
0,896 ([bảng VI, Novikov và cs.](https://arxiv.org/abs/1701.08816), trích lại từ nghiên cứu
SCR), tức Dice khoảng 0,945. Mô hình trong bài đó đạt Dice 0,929.

**Với xương mảnh, Dice rất nhạy.** Tính cho một dải thẳng, biên lệch đều hai bên:

| Bề rộng xương | Lệch 0,5 mm | Lệch 1 mm | Lệch 2 mm |
|---|---|---|---|
| 8 mm | 0,93–0,94 | 0,86–0,89 | 0,67–0,80 |
| 10 mm | 0,95 | 0,89–0,91 | 0,75–0,83 |
| 12 mm | 0,96 | 0,91–0,92 | 0,80–0,86 |

**Độ phân giải.** Trên JSRT, một điểm ảnh ở 512 px là 0,70 mm. Muốn bàn về sai số 1 mm thì
phải làm ở 1024 px (0,35 mm) trở lên.

**Mục tiêu thay thế:**
1. Sai số biên trung bình không quá 1 mm, và phân vị 95 không quá 2 mm với xương đòn.
2. Sai số của mô hình không lớn hơn bất đồng giữa hai người đọc.
3. Báo cáo Dice kèm theo, không dùng làm tiêu chí đạt.

Mức 1 là tham vọng: một phương pháp năm 2012 đạt trung bình
[1,1 ± 1,6 mm](https://www.diagnijmegen.nl/publications/hoge12/) trên 249 ảnh.

## 3. Đã có gì

| Nguồn | Nội dung | Ghi chú |
|---|---|---|
| [VinDr-RibCXR](https://arxiv.org/abs/2107.01327) | 245 ảnh, 20 xương sườn. Dice 0,834; HD95 15,5, bài không nêu đơn vị, ảnh huấn luyện 512 px | Mỗi ảnh một người khoanh, nên **không đo được bất đồng**. Phải ký thoả thuận để nhận dữ liệu |
| SCR (nhãn cho JSRT) | Phổi, tim, xương đòn; có người đọc thứ hai | Trang cũ trả 404 ngày 26/12/2026. Phải tìm nguồn khác |
| [CXAS](https://github.com/ConstantinSeibold/ChestXRayAnatomySegmentation) | Mô hình có sẵn, gồm từng xương sườn, xương đòn | Mã và trọng số ghi MIT; dữ liệu huấn luyện PAX-Ray++ ghi CC BY-NC. So với hai người đọc trên 50 ảnh thật, nhưng chỉ cho **điểm mốc**, không phải đường biên |
| [AnyCXR](https://arxiv.org/abs/2512.17263) | Huấn luyện từ X-quang mô phỏng, báo cáo mm | Nêu rõ biên chiếu từ CT khác biên bác sĩ nhìn thấy |
| BSE-JSRT | 241 cặp ảnh gốc và ảnh khử xương | Đã có trong bản sao lưu trên máy chủ |

**Khoảng trống có thể khai thác.** Trong phần đã tra, tôi chưa thấy bài nào đo sai số biên xương
sườn theo mm trên X-quang **thật**, so với bất đồng giữa người đọc. Đây là tra sơ bộ, chưa phải
bằng chứng rằng chưa ai làm.

**Không mới:** "xương che làm mất nốt" đã được ghi nhận nhiều lần, ở cả bác sĩ và AI.

## 4. Bài 2 gồm hai phần

### X1. Xương che và nốt bị bỏ sót (làm trước, rẻ)

1. Trên JSRT, lấy ảnh gốc trừ ảnh khử xương để có bản đồ xương. Mỗi nốt được một số đo: độ
   tương phản của xương tại vị trí nốt.
2. Trên VinDr, dùng CXAS lấy mặt nạ xương, tính phần diện tích nốt bị xương sườn hoặc xương
   đòn che.
3. Hồi quy khả năng phát hiện theo mức che, có hiệu chỉnh kích thước và độ khó (JSRT) hoặc số
   bác sĩ đồng thuận (VinDr). Bootstrap theo ảnh, tính lại ngưỡng mỗi lần.
4. Câu hỏi chính: khử xương có giúp **riêng** nốt bị che không? Kiểm bằng tương tác giữa khử
   xương và mức che.

**Giới hạn:** JSRT chỉ có 154 nốt, nên tương tác ở đó chỉ là thăm dò. Tính trước từ điểm
thật: phải có tương tác cỡ 6,8 điểm cho mỗi độ lệch chuẩn mới đạt lực 80%, trong khi mức tăng
trung bình chỉ 2,9 điểm. Mặt nạ CXAS trên VinDr
phải được kiểm bằng mắt trên khoảng 50 ảnh trước khi dùng.

### X2. Sai số biên theo mm (cần người đọc)

1. Chọn khoảng 50 ảnh JSRT, biết chắc 0,175 mm/điểm ảnh.
2. Hai người khoanh độc lập xương đòn và một số xương sườn định trước, che kết quả của nhau.
3. So mô hình với từng người và so hai người với nhau, bằng sai số biên trung bình, HD95 và Dice.
4. So CXAS có sẵn với một mô hình huấn luyện trên VinDr-RibCXR ở 512 và 1024 px.

**Giới hạn:** mm ở đây là mm trên mặt phẳng ảnh. Độ phóng đại do hình học chụp làm nó khác kích
thước thật trong cơ thể. Không có hai người khoanh thì X2 không trả lời được câu hỏi chính.

## 5. Thứ tự làm

| Bước | Việc | GPU | Dừng hoặc đổi hướng khi |
|---|---|---|---|
| 1 | Kiểm toán nhãn VinDr (phần A1–A3) | Không | Còn dưới 400 nốt nhỏ: tính lại lực thống kê |
| 2 | X1 trên JSRT từ cặp BSE có sẵn | Không | Mặt nạ hoặc hình học sai khi kiểm bằng mắt. Khoảng tin cậy chứa 0 là "chưa kết luận được", không phải "không liên quan" |
| 3 | Thí nghiệm độ phân giải VinDr (phần B) | Có | Theo các cổng trong bản thiết kế |
| 4 | X1 trên VinDr bằng CXAS | Ít | Mặt nạ sai ở nhiều ảnh khi kiểm bằng mắt |
| 5 | Viết bài 1 | Không | |
| 6 | X2 | Có | Không tìm được hai người khoanh |

Bước 1 và 2 không cần GPU và cho biết sớm bài 2 có đáng làm không.

## 6. Nối với dự án thực tế

- **Dùng được sớm:** lớp cảnh báo "vùng này bị xương che, độ tin cậy thấp" đặt cạnh kết quả phát hiện.
- **Không nên hứa:** phát hiện mọi nốt dưới 7 mm trên X-quang.
- **Giấy phép:** CXAS tự ghi là công cụ nghiên cứu, không dùng cho quyết định lâm sàng. Trước khi
  đưa vào sản phẩm phải làm rõ điều khoản của CXAS, PAX-Ray++, VinDr và các bộ khác.

## 7. Việc tác giả cần làm

1. Tìm người đọc: một bác sĩ X-quang cho khoảng 400 vị trí nốt (A5), hai người khoanh xương cho X2.
2. Xin quyền: PhysioNet cho tập test VinDr, và thoả thuận dữ liệu VinDr-RibCXR.
3. Bật máy chủ khi bắt đầu bước 1–2: bộ JSRT, cặp BSE và nhãn gốc VinDr không có trên máy Mac này.
