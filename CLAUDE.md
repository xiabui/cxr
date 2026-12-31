# CXR Nodule Detection — Project Context

Tài liệu này là bộ nhớ dự án cho Claude Code. Đọc file này trước khi làm bất cứ việc gì.

**Trạng thái:** khởi đầu là đồ án MÔN HỌC, đã xong (KHÔNG phải luận văn). Hiện chỉ
tập trung vào **bài báo quốc tế**; tác giả nhắm Q1 nên ưu tiên số một là chính xác.
**Mục tiêu công bố:** tạp chí Q2 (trần thực tế), hoặc workshop MICCAI / IEEE EMBC.

---

## 1. Bài toán

Phát hiện nốt phổi **khó thấy** trên ảnh X-quang ngực, đánh giá **phân tầng theo
subtlety** thay vì chỉ báo cáo chỉ số trung bình.

Luận điểm trung tâm: chỉ số trung bình bị nhóm nốt dễ (chiếm đa số) kéo lên, che
giấu việc mô hình thất bại ở nhóm khó, mà nhóm khó mới là nhóm có giá trị lâm sàng
vì nốt rõ thì bác sĩ vốn đã thấy.

---

## 2. Môi trường và đường dẫn

```
Máy:        homeserver, user bvxia, RTX 3060 Mobile 6GB VRAM, driver 595
Conda env:  ai_env  (~/miniconda3/envs/ai_env)  — KHÔNG phải cxr_env
Project:    /home/bvxia/workspace/cancer-detection/cxr_nodule/
```

Mỗi phiên SSH mới mở ở `base`, phải `conda activate ai_env` trước.

Ràng buộc lặp lại nhiều lần: **6GB VRAM**. Luôn chạy với
`PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True`. Nếu OOM thì giảm batch.

---

## 3. Dữ liệu

| Tập | Vai trò | Ghi chú |
|---|---|---|
| JSRT (247 ảnh) | fine-tune + đánh giá | 154 nốt + 93 ảnh bình thường; nốt xác nhận bằng CT. **Nhãn subtlety do BA bác sĩ gán** — 20 bác sĩ là nhóm tham gia nghiên cứu ROC để KIỂM CHỨNG thang này (tương quan r=0,999), không phải nhóm gán nhãn. Ghi cũ gộp hai việc làm một. Mỗi ảnh dương tính chỉ 1 nốt; đường kính 5–60mm, trung vị 15mm, 97% ≤30mm |
| NIH ChestX-ray14 (112.120 ảnh) | pre-train backbone | nhãn khai thác tự động từ báo cáo nên **có nhiễu**; chỉ dùng học biểu diễn |
| bone_shadow (241 cặp) | train U-Net khử xương | Kaggle `hmchuong/xray-bone-shadow-supression` |
| VinDr-CXR | external validation (ĐANG LÀM) | xem mục 7 |

Phân bố nốt theo subtlety: **25 / 29 / 50 / 38 / 12** (mức 1→5).
Hai nhóm biên rất ít mẫu, mọi chênh lệch phải diễn giải thận trọng.

Cấu trúc thư mục JSRT lồng hai lớp: ảnh nằm ở `data/jsrt/images/images/`, nên
config phải đặt `images_dir: images/images`.

---

## 4. Kết quả (con số chính thức)

### LOOCV — dùng cho bài báo

| Cấu hình | Thuật toán | CPM |
|---|---|---|
| Baseline | ResNet34 | **29,5%** |
| + bone suppression + attention | ResNet34 + U-Net + CBAM | **34,2%** |
| Foundation model | RAD-DINO (frozen) + U-Net | **42,5%** |

Độ nhạy phân tầng tại 1,0 FP/ảnh:

| Mức | Baseline | ResNet34+U-Net+CBAM | RAD-DINO+U-Net |
|---|---|---|---|
| 1 Cực khó | 0,0% | 8,0% | 4,0% |
| 2 Rất khó | 6,9% | 20,7% | 27,6% |
| 3 Trung bình | 20,0% | 32,0% | 48,0% |
| 4 Tương đối rõ | 68,4% | 57,9% | 73,7% |
| 5 Rõ ràng | 83,3% | 58,3% | 75,0% |

### Ablation 10-fold

ResNet34: baseline 29,3% | +U-Net 29,7% | +U-Net+CBAM 37,6% | +U-Net+weighted loss 33,3%

RAD-DINO (frozen): 3 kênh lặp 36,5% | +U-Net **44,4%** | +U-Net+augmentation **23,9%**

### CẬP NHẬT 15/09/2026 (3) — LOOCV CÓ GIEO HẠT XONG, VÀ MỘT BẤT ĐỒNG QUAN TRỌNG

| Cấu hình LOOCV (seed 42, có lưu điểm thô) | CPM |
|---|---|
| RAD-DINO 3 kênh lặp | 40,3% [34,0; 48,0] |
| + khử xương U-Net | 44,6% [37,7; 51,3] |
| **Hiệu số bắt cặp** | **+4,3 [+0,7; +8,6]**, p=0,019 |

Tổng thể khớp với 10-fold gộp 5 seed (+2,9 [+0,7; +5,1]). **Hiệu ứng khử xương
tái lập qua hai giao thức.**

**NHƯNG LỢI ÍCH RƠI VÀO NHÓM NÀO THÌ KHÔNG TÁI LẬP:**

| Mức | 10-fold gộp 5 seed | LOOCV 1 seed |
|---|---|---|
| 1 | −0,8 | +0,0 |
| 2 | +1,4 | **+17,2 [+3,8; +31,0]** ✱ |
| 3 | +1,6 | +4,0 |
| 4 | **+6,3 [+1,9; +11,4]** ✱ | +13,2 [0,0; +24,5] |
| 5 | +10,0 | −16,7 |

10-fold chỉ vào nhóm DỄ, LOOCV chỉ vào nhóm KHÓ. Cùng ảnh, cùng mô hình, cùng
kênh khử xương.

**Cách xử lý trong bài:** báo cáo CẢ HAI, không chọn cái đẹp hơn. Coi 10-fold
gộp seed là đáng tin hơn (đã trung bình qua 5 seed, loại được nhiễu khởi tạo
~4 điểm), nhưng nêu thẳng bất đồng như một KẾT QUẢ. Nó chính là luận điểm của
bài quay lại áp dụng cho chính bài: với 12–50 nốt mỗi nhóm, ước lượng phân tầng
không đủ vững để chống đỡ một lập luận cơ chế, dù hiệu ứng tổng thể đứng vững.

Thứ sống sót qua cả hai: khử xương cộng vài điểm CPM, và **nhóm 1 không nhúc
nhích ở cả hai**.

### ĐÍNH CHÍNH: src/train.py CÓ gieo hạt

Tôi từng khẳng định `src/train.py` không gieo hạt vì grep `manual_seed` ra 0.
SAI. Nó gọi `set_seed(cfg["seed"])` ở dòng 150, và `set_seed` trong `src/utils.py`
gieo đủ `random`, `numpy`, `torch`, `torch.cuda`.

Vấn đề thật với hai dòng ResNet trong Bảng 1 không phải "không gieo hạt" mà là
**một seed duy nhất và không lưu điểm thô**, nên không tính được khoảng tin cậy
về sau. Đã sửa cách diễn đạt trong bài.

Bài học: grep tên hàm chuẩn không đủ, dự án có thể bọc trong hàm riêng.

### BÀI HỌC VẬN HÀNH: đừng sửa script shell đang chạy

Sửa `loocvrun.sh` lúc 06:39 trong khi nó đang chạy. Bash đọc script theo vị trí
byte; ghi đè làm vị trí lệch, và khi nhánh plain xong nó **chạy lại nhánh plain**
thay vì sang unet. Mất ~4 giờ. Dấu hiệu nhận biết: log chỉ có MỘT dòng tiêu đề
nhưng có HAI tiến trình cùng tag.

Cách đúng: sửa xong thì chạy bản mới ở lần sau, hoặc gọi thẳng python không qua
script trung gian.

### CẬP NHẬT 15/09/2026 (2) — KIỂM ĐỊNH NGOẠI VinDr ĐÃ XONG

Dữ liệu lấy từ Kaggle `vinbigdata-chest-xray-abnormalities-detection` (phải tự
bấm chấp nhận điều khoản). **Không cần tải 190GB DICOM**: bộ `xhlulu/vinbigdata`
có sẵn PNG 512×512 chỉ 2GB, cộng `train_meta.csv` chứa kích thước gốc.

1.426 ảnh (826 có nốt + 600 thường), 2.580 hộp gộp IoU còn **1.795 nốt**.

| Nới biên hộp | Dung sai | CPM |
|---|---|---|
| 0 px | ~7,6 px | 13,7% |
| 14 px | ~21,6 px | 15,7% |
| 21 px | ~28,6 px | **16,5% [14,7; 18,3]** |

**Kết luận: tiêu chí đo chỉ giải thích ~2,8 điểm.** Nội bộ 43,3% → ngoại 16,5%
ngay cả khi dung sai RỘNG HƠN nội bộ. Khoảng 26 điểm còn lại là **tổng quát hóa
kém thật**, không phải lỗi cách đo.

**BA LỖI THẦM LẶNG đã bắt được, đừng lặp lại:**

1. **Quy ước sáng/tối ĐẢO NGƯỢC.** JSRT sau tiền xử lý là phổi SÁNG; PNG VinDr
   là phổi TỐI. 1.417/1.426 ảnh phải đảo. `read_dicom` có xử lý MONOCHROME1
   nhưng đường PNG không chạy qua đó. Nay `lung_is_bright()` phát hiện theo
   TỪNG ẢNH (nguồn trộn cả hai quy ước).
2. **Kênh khử xương làm sai cách.** JSRT dùng `suppress_image_masked` — CÓ MẶT
   NẠ PHỔI, ngoài phổi giữ nguyên. `external_vindr.py` từng tự viết lại thành
   trộn phẳng, lại chạy U-Net ở 256px trong khi checkpoint ghi 512px. Nay gọi
   thẳng `load_bs_model` + `suppress_image_masked` của `src`.
3. **Toạ độ hộp sai tỉ lệ.** Ảnh PNG đã resize sẵn nên `img.shape` KHÔNG phải
   kích thước gốc. Thêm `--meta-csv` và kiểm tra hộp tràn khung.

Cả ba đều KHÔNG ném lỗi — chỉ làm số thấp đi rồi bị đọc nhầm thành "tổng quát
hóa kém". Luôn kiểm quy ước ảnh và đường sinh kênh trước khi tin số ngoại.

**Hạn chế phải nêu:** nhãn 3 bác sĩ gộp IoU (không phải đồng thuận 5 bác sĩ của
tập test, chỉ có trên PhysioNet); `Nodule/Mass` gộp cả khối u nên đích khác
JSRT; 9 ảnh (0,6%, 3 nốt) có quy ước mơ hồ.

### CẬP NHẬT 15/09/2026 — tinh chỉnh một phần XONG, giả thuyết của phát hiện 2 ĐƯỢC XÁC NHẬN

Mở băng 4 tầng cuối RAD-DINO (28,4/86,6 triệu tham số), hai nhánh chỉ khác
`--variants`, đã kiểm lại từng tham số trong file kết quả: hợp lệ.

| Backbone | Không tăng cường | Có tăng cường | Hiệu |
|---|---|---|---|
| Đóng băng (10 fold, 60 ep) | 43,3 | 21,2 | **−22,1 [−28,2; −16,1]** |
| Mở 4 tầng (5 fold, 20 ep) | 42,2 | 39,1 | **−3,1 [−8,5; +2,1]** |

**Hình phạt tụt từ 22,1 xuống 3,1 điểm, khoảng tin cậy chứa 0. Hai khoảng KHÔNG
chồng lấn.** Lời giải thích trong bài — backbone đóng băng không thích nghi được
nên ảnh biến đổi lệch khỏi phân bố tiền huấn luyện — đã được kiểm chứng, không
còn là giả thuyết treo.

Hai điều phải nói kèm khi viết:
- Hai dòng dùng giao thức khác nhau (10 fold/60 ep so với 5 fold/20 ep), nên so
  sánh HAI HIỆU SỐ là so chéo giao thức. Trong từng dòng thì có kiểm soát.
- Nhánh tinh chỉnh chỉ một seed, mà nhiễu khởi tạo là ~4 điểm. Cú sụp từ 22 về
  gần 0 nằm ngoài nhiễu đó rất xa; con số 3,1 còn lại thì không.

**Tinh chỉnh KHÔNG cải thiện hiệu năng tổng thể**: 42,2% [35,3; 49,3] so với
43,3% của backbone đóng băng + khử xương. Giá trị của nó là GIẢI THÍCH, không
phải thực dụng.

Ghi chú vận hành: tinh chỉnh CHẠY ĐƯỢC trên 6GB ở batch 2 (~0,5 phút mỗi
fold-epoch, nhánh B mất 6 giờ 9 phút). Mục 8.4 không bị khoá vào Colab.

### CẬP NHẬT 14/09/2026 — 5 seed đã chạy xong, phát hiện 1 ĐỨNG VỮNG nhưng NHỎ HƠN NHIỀU

Năm seed, 10-fold, bắt cặp trên cùng 247 ảnh (`seed_pooled_ci.py`):

| | A: 3 kênh lặp | B: +khử xương | Hiệu |
|---|---|---|---|
| Trung bình ± đlc | 40,4 ± 1,0 | 43,3 ± 1,4 | **+2,9 ± 1,0** |
| Bootstrap gộp seed | | | **+2,9 [+0,7; +5,1]**, p=0,012 |

Dương ở **5/5 seed** (1,6 / 2,9 / 2,7 / 2,8 / 4,5).

**Khử xương CÓ tác dụng thật, nhưng là +2,9 điểm chứ không phải +7,9.**
Con số 7,9 cũ là ~2,9 thật cộng nhiễu khởi tạo.

**Bài học phương pháp quan trọng nhất của cả dự án:** bootstrap trên MỘT seed
cho [−0,9; +6,3] chứa 0 → tưởng không có hiệu ứng. Sai. Khoảng đó rộng vì nó
gộp nhiễu HUẤN LUYỆN vào cái nó trình bày là nhiễu MẪU ẢNH. Phải trung bình
qua seed TRƯỚC, rồi mới bootstrap theo ảnh quanh trung bình đó.
Khoảng tin cậy rộng KHÔNG tự động nghĩa là không có hiệu ứng — có thể là đang
đo nhầm nguồn nhiễu.

**Phát hiện quan trọng nhất cho bài báo — lợi ích rơi vào nhóm DỄ:**

| Mức | Hiệu số @1,0 FP | Khoảng tin cậy |
|---|---|---|
| 1 Cực khó | **−0,8** | [−8,6; +7,5] |
| 2 Rất khó | +1,4 | [−5,8; +8,5] |
| 3 Trung bình | +1,6 | [−4,5; +8,0] |
| 4 Tương đối rõ | **+6,3** | **[+1,9; +11,4]** ← chỉ mức này không chứa 0 |
| 5 Rõ ràng | +10,0 | [−1,4; +20,0] |

Toàn bộ mức tăng 2,9 điểm đến từ nốt VỐN ĐÃ tương đối dễ thấy. Nhóm khó nhất
có ước lượng ÂM. Đây chính là luận điểm trung tâm ở mục 1, nay có số liệu:
chỉ số trung bình tăng mà giá trị lâm sàng không tăng.

### Ghi chép cũ 13/09/2026 — bootstrap một seed (đọc kèm phần trên)

Chạy lại 10-fold seed 42 kèm bootstrap bắt cặp (`bootstrap_ci.py`):

| Đối chiếu | Hiệu số CPM | Khoảng tin cậy 95% | Kết luận |
|---|---|---|---|
| Khử xương (3 kênh → +U-Net) | **+2,8** | **[−0,9; +6,3]** | chứa 0 — nhưng xem cập nhật 14/09: đây là do gộp nhầm nhiễu huấn luyện |
| Tăng cường khi backbone đóng băng | **−22,1** | **[−28,2; −16,1]** | vững chắc |

Hai điều buộc phải ghi nhớ:

1. **Số 7,9 điểm của phát hiện 1 không tái lập được.** Chạy lại đúng cấu hình
   đã cho 36,5% thì ra **40,5%** — chênh 4 điểm chỉ do khởi tạo ngẫu nhiên, vì
   `raddino_train2.py` trước đây KHÔNG gieo hạt cho torch (đã sửa). Hiệu ứng
   7,9 nhiều khả năng là ~2,8 thật cộng nhiễu thuận chiều ở cả hai đầu.
2. **Phát hiện 2 và 3 vững.** Tăng cường làm sụt 22 điểm, mọi mức FP đều có
   khoảng tin cậy không chứa 0. Số đo mới: B=43,3% → C=21,2%.

**Quan sát mới, đáng đưa vào bài:** tăng cường làm sụt 22 điểm tổng thể và 42
điểm ở nhóm 5, nhưng nhóm 1 **không đổi** (+0,0 [−11,5; +11,5]). Nhóm 1 đã ở
mức sàn 4% (1/25) nên không còn gì để mất. Nhóm khó nhất trơ với cả thay đổi
có lợi lẫn thay đổi có hại.

Bản thảo trong `paper/` đã được định khung lại theo bằng chứng này. Đọc
`paper/README_PAPER.md` mục 3 trước khi sửa khung bài.

### Ba phát hiện chính của bài báo (KHUNG CŨ — xem cập nhật ở trên)

1. **Bone suppression nhất quán qua hai kiến trúc.** Cộng 7,9 điểm ngay cả với
   backbone đóng băng. Bằng chứng chéo kiến trúc mạnh hơn quan sát đơn lẻ.
2. **Augmentation phản tác dụng khi backbone frozen.** Trừ 20,5 điểm. Vì backbone
   không thích nghi được, ảnh biến đổi lệch khỏi phân bố pre-training.
3. **Nhóm subtlety 1 kháng lại mọi cấu hình**, dao động 0-8% kể cả với mô hình
   nền quy mô lớn. Quy mô pre-training không tự giải quyết được nốt khó nhất.
   (Con số 882.775 là ĐÚNG cho checkpoint công khai — xem đính chính ở mục 8b.1.)

Lưu ý: chênh lệch nhóm 1 giữa 8,0% và 4,0% chỉ là **một nốt trên 25**, nằm trong
dao động ngẫu nhiên. Không được diễn giải là cấu hình nào tốt hơn.

---

## 5. Các lỗi đã mắc (đừng lặp lại)

| Lỗi | Triệu chứng | Cách sửa |
|---|---|---|
| Tâm Gaussian không đúng 1.0 | model không học được gì | ép `hm[iy,ix]=1.0` sau khi làm tròn |
| Mất cân bằng dương/âm | model xuất giá trị thấp khắp nơi | `pos_weight` 40x |
| **Ngưỡng FROC vs subtlety lệch nhau** | bảng subtlety cho số vô lý (84%) | dùng CÙNG ngưỡng theo mức FP. **Đã mắc HAI lần** |
| Bùng nổ gradient | loss thành inf rồi NaN | clip norm 5.0 + clamp 1e-4 + giảm LR |
| **AMP gây tràn số** | loss bằng đúng 0, không học | `amp: false`. Đây là breakthrough lớn nhất |
| Chạy nhầm code cũ | kết luận sai rằng attention vô dụng | kiểm tra phiên bản trước khi kết luận |
| Eval trên chính tập train | độ nhạy 100% mọi nhóm | model `train_full` CHỈ để vẽ hình |
| Đổi 2 yếu tố cùng lúc | không quy kết được nguyên nhân | ablation phải đổi từng cái một |
| fd leak khi LOOCV | crash ở fold 119, "Too many open files" | `persistent_workers=False`, `ulimit -n 65535` |

---

## 6. Cấu trúc mã nguồn

```
src/                          (nằm trên máy, không có trong gói này)
  dataset.py       JSRTNoduleDataset — trả về (img, heatmap, wmap, meta) 4-tuple
  model.py         HeatmapDetector, CBAM, focal_mse_loss(weight_map=...)
  train.py         train_one_fold, train_full, load_full_model, list_images
  froc.py          extract_peaks, match_detections, compute_froc
  bone_suppression.py  UNet + train_bone_suppression
  gen_bs_channel.py    sinh images_bs/ từ U-Net
  preprocess.py, parse_jsrt_labels.py, pretrain_nih.py, analysis.py

Scripts RAD-DINO (trong gói này)
  raddino_extract.py      trích xuất đặc trưng đơn giản (3 kênh lặp)
  raddino_extract2.py     trích xuất CÓ augmentation + kênh khử xương
  raddino_train3.py       train head, ngưỡng nhất quán, chia fold theo ẢNH
  raddino_export_head.py  train head trên toàn bộ JSRT rồi lưu (cho external)

External validation (trong gói này)
  vindr_prepare.py        DICOM→PNG, gộp hộp của 3 bác sĩ
  external_vindr.py       inference + FROC trên VinDr

Thống kê (trong gói này)
  bootstrap_ci.py         khoảng tin cậy BCa, lấy mẫu lại THEO ẢNH; có chế độ
                          --compare so sánh hai cấu hình CÓ BẮT CẶP
  run_seeds.py            chạy nhiều seed rồi tổng hợp trung bình ± độ lệch chuẩn
```

`raddino_train3.py` và `external_vindr.py` nay ghi thêm `runs/scores_*.json`
chứa điểm thô **gom theo từng ảnh**. Đây là đầu vào bắt buộc của `bootstrap_ci.py`:
không có điểm thô thì không tính lại được ngưỡng trong mỗi lần lấy mẫu.

Ba tham số bật/tắt đóng góp trong config:
`in_channels: 2` (U-Net) · `use_attention: true` (CBAM) · `subtlety_weighted_loss: true`

---

## 7. External validation trên VinDr-CXR (việc đang làm)

### Điều cần biết về VinDr

- 18.000 ảnh PA, train 15.000 / test 3.000, định dạng **DICOM**
- **Tập train: 3 bác sĩ gán nhãn độc lập** → cùng một nốt có tới 3 hộp trùng.
  Không gộp thì đếm sai số nốt. Script `vindr_prepare.py` gộp theo IoU.
- **Tập test: đồng thuận 5 bác sĩ** → sạch hơn, **nên dùng tập này**.
- Cột: `image_id, rad_id, class_name, x_min, y_min, x_max, y_max`
  (tập test **không có** `rad_id`)
- Nhãn cần lọc: `class_name == "Nodule/Mass"`
- DICOM có thể là MONOCHROME1 (đảo màu), phải xử lý + apply VOI LUT

### Quy trình

```bash
conda activate ai_env
cd ~/workspace/cancer-detection/cxr_nodule

# 1. chuẩn bị dữ liệu (ưu tiên tập test)
python vindr_prepare.py --dicom-dir /data/vindr/test \
    --ann /data/vindr/annotations_test.csv \
    --out-dir data/vindr --size 512 --include-normal 500

# 2. train head trên toàn bộ JSRT rồi lưu
python raddino_export_head.py --config configs/jsrt_10fold.yaml

# 3. chạy external validation
python external_vindr.py --vindr-dir data/vindr --backbone raddino \
    --bs-ckpt checkpoints/bone_suppression_unet.pt \
    --head checkpoints/raddino_head.pt
```

### Quyết định phương pháp quan trọng

Tiêu chí hit trên VinDr là **đỉnh dự đoán nằm trong hộp thật**, không dùng bán
kính mm. Lý do: nhãn VinDr là bounding box, và pixel spacing của DICOM khác nhau
giữa các ảnh nên quy đổi mm không tin cậy.

Hệ quả: **CPM trên VinDr KHÔNG so sánh trực tiếp được với CPM trên JSRT** vì hai
tiêu chí hit khác nhau. Phải nêu rõ điều này trong bài báo. Chỉ dùng để đánh giá
mức độ tổng quát hóa một cách định tính.

---

## 8. Việc còn lại trước khi nộp bài

Xếp theo tỷ lệ lợi ích trên công sức:

1. ~~**Bootstrap khoảng tin cậy**~~ — CÔNG CỤ ĐÃ XONG, còn phải CHẠY trên máy.
   `bootstrap_ci.py` đã viết và đã kiểm thử trên dữ liệu giả. Chạy lại
   `raddino_train3.py` một lần để sinh `runs/scores_*.json`, rồi:
   ```bash
   python bootstrap_ci.py runs/scores_raddino_aug_loco_seed42.json
   python bootstrap_ci.py --compare runs/scores_<baseline>.json \
                                    runs/scores_<raddino>.json
   ```
   Chế độ `--compare` mới là thứ trả lời được phản biện "7,9 điểm có phải nhiễu
   không": nó cho khoảng tin cậy của HIỆU SỐ, bắt cặp trên cùng 247 ảnh.
2. **External validation VinDr** (mục 7). Đang làm. Script đã sẵn sàng và nay
   cũng ghi `runs/scores_vindr.json` để chạy bootstrap được.
3. **Chạy nhiều seed** — `run_seeds.py` đã viết, `raddino_train3.py` đã có `--seed`.
   Còn phải chạy trên máy.
4. Tinh chỉnh một phần tầng cuối RAD-DINO — tốt nhưng khó trên 6GB.

**Ba quy tắc thống kê không được vi phạm** (đã mã hóa trong `bootstrap_ci.py`):

- Lấy mẫu lại theo **ẢNH**, không theo nốt. Ngưỡng FROC định nghĩa theo số FP
  trên mỗi ảnh, tách nốt khỏi ảnh của nó là làm ngưỡng vô nghĩa.
- **Tính lại ngưỡng trong từng lần lấy mẫu.** Dùng ngưỡng cố định của tập gốc
  cho khoảng hẹp giả tạo. Đây là biến thể của lỗi ngưỡng ở mục 5.
- So sánh hai cấu hình phải **bắt cặp** (cùng chỉ số ảnh cho cả hai), nếu không
  khoảng tin cậy rộng một cách vô ích vì không triệt tiêu biến thiên chung.

## 8b. BA ĐÍNH CHÍNH QUAN TRỌNG (15/09/2026) 

### 1. Số ảnh huấn luyện RAD-DINO: KHÔNG phải 882.775

> **ĐÍNH CHÍNH 31/12/2026: mục này SAI, 882.775 mới là số ĐÚNG** cho checkpoint
> `microsoft/rad-dino`. Danh sách `training_images.csv` có đúng 882.775 dòng và
> trang mô hình ghi cùng con số (MIMIC 368.960, CheXpert 223.648, PadChest
> 136.787, NIH 112.120, BRAX 41.260). Số ~748k là tôi SUY RA bằng phép trừ
> 838.336 − 90.000 từ bài gốc, không tra nguồn.

Bài gốc ghi **838k** ở phần đóng góp và Bảng 4 (Multi-CXR 838k). Nhưng còn một
điểm tinh vi hơn:

- 838k **bao gồm 90k ảnh RIÊNG TƯ từ USMix**.
- Tác giả huấn luyện thêm một bản **chỉ dùng dữ liệu công khai** để chia sẻ.
- Checkpoint `microsoft/rad-dino` ta đang dùng **chính là bản công khai đó**,
  cộng các tập trong Bảng D.1 thì còn **~748k ảnh**.

**Viết "dùng mô hình học từ 838k ảnh" là SAI** với checkpoint ta chạy. Người
phản biện nắm bài gốc sẽ bắt ngay. Cách viết đúng: RAD-DINO được đề xuất với
838k, còn checkpoint công khai dùng ở đây huấn luyện trên tập con công khai.

Số tham số: bài ghi **87M** (ta đo được 86,6M trong trọng số đã tải).

### 2. Nguồn bộ 241 cặp ảnh khử xương: KHÔNG phải Gusarev

Gusarev và cs. 2017 là bài **phương pháp** (autoencoder/CNN), họ *dùng* dữ liệu
chứ không tạo ra nó. Nguồn đúng là hai bài:

- **Shiraishi và cs. 2000** — ảnh JSRT gốc.
- **Juhász, Horváth, Nikházy, Horváth, Horváth 2010**, MEDICON, tr. 359–362 —
  bản đã khử xương (BSE-JSRT).

Kaggle `hmchuong/xray-bone-shadow-supression` chỉ là **nơi phân phối lại**, ghi
như điểm truy cập chứ không phải nguồn. JSRT có 247 ảnh, bản khử xương phủ 241.
Vẫn trích Gusarev được, nhưng như một phương pháp trước đó để so sánh.

### 3. Điểm CÓ LỢI: Phụ lục C.1 của bài RAD-DINO

Chính tác giả RAD-DINO ghi nhận hiệu năng **giảm ở độ phân giải thấp với tổn
thương khó thấy** (tràn khí màng phổi, ống dẫn lưu) và nhấn mạnh cần độ phân
giải cao để phát hiện dấu hiệu tinh vi.

Đây là chỗ chống lưng mạnh: phát hiện của ta về nhóm subtlety 1 **không phải bất
thường** mà nhất quán với hạn chế đã biết của chính mô hình đó. Đã đưa vào phần
Thảo luận.

## 8c. Thêm hai điểm tra được (15/09/2026)

**Con số r = 0,999 rất có lợi.** Trong chính nghiên cứu ROC của JSRT, điểm tin
cậy trung bình của 20 bác sĩ tương quan với mức subtlety được gán ở r = 0,999.
Nghĩa là thang subtlety **neo vào độ khó phát hiện đo được ở người thật**, chứ
không phải phân nhóm tuỳ tiện. Đây là lập luận biện minh cho toàn bộ cách tiếp
cận phân tầng — nên nêu sớm trong bài.

**Kết quả ngoại mạnh nhất của Horry đạt được bằng cách LOẠI BỎ nhóm khó.**
Nguyên văn: *"In external testing, E-D6 provided an excellent generalization
result when very subtle and extremely subtle nodules were excluded from the
JSRT training data"* — 76,7% ở 7,6 FP/ảnh. Và: *"Best results were obtained for
category C, excluding subtle and extremely subtle nodules"*.

Nêu điều này một cách công bằng (họ viết rõ trong bài, không giấu), nhưng nó
làm luận điểm của ta thành cụ thể: **một con số hiệu năng luôn có điều kiện là
nhóm khó nào được tính vào**, và hai nhóm khó nhất thường bị loại ra.

## 9. Cần biết khi viết bài

Không được tuyên bố là người đầu tiên làm bất cứ điều gì. Cụ thể:

- **Đánh giá phân tầng theo subtlety đã có công trình làm.** Có bài dùng kiến trúc
  encoder-decoder full-resolution trên JSRT đã phân tích theo subtlety, và còn
  **đề xuất bone suppression như hướng khắc phục**. Định vị đúng: bài báo kiểm
  chứng chính đề xuất mà họ để ngỏ.
- **Phát hiện về mô hình nền đóng băng làm mất tín hiệu tổn thương nhỏ đã được
  công bố độc lập** trong một bài 2026. Coi đây là tái lập độc lập, phải trích dẫn.
- JSRT đã nằm trong tập huấn luyện của NODE21, benchmark chuẩn hiện nay.

Hạn chế phải nêu rõ: dữ liệu nhỏ, một nguồn duy nhất, backbone đóng băng chứ chưa
tinh chỉnh, và hiệu năng còn dưới các công bố khác trên cùng JSRT.

### BÀI HỌC VẬN HÀNH 16/09/2026 — hai cái bẫy trong một đêm

**1. `nvidia-smi` chết KHÔNG có nghĩa là CUDA chết.** `unattended-upgrades`
nâng driver 595.84 → 595.91 lúc 07:21 ngày 16/09. Kernel vẫn nạp module cũ nên
`nvidia-smi` báo "Driver/library version mismatch". Tôi suy ra là mọi tiến
trình CUDA mới sẽ chết và đòi khởi động lại máy. SAI. Chỉ tầng NVML (tầng giám
sát) lệch; đường tính toán CUDA vẫn nguyên. Đã kiểm chứng bằng
`torch.randn(...).cuda()` — chạy tốt, chỉ cảnh báo "Can't initialize NVML".

Quy tắc: khi `nvidia-smi` hỏng, KIỂM CHỨNG bằng một phép nhân ma trận thật
trước khi kết luận. Đừng đòi khởi động lại máy dựa trên một công cụ giám sát.

**2. `pgrep -af "train.py"` KHÔNG bắt được `python -m src.train`.** Dòng lệnh
không chứa chuỗi "train.py". Suýt kết luận nhầm là job đã chết trong khi nó
vẫn chạy bình thường. Dùng `pgrep -af "src.train"` hoặc khớp theo `--tag`.

**3. Sửa `src/froc.py` lúc 07:14 không cứu được tiến trình khởi động lúc 05:39.**
Python nạp module một lần lúc khởi động. Lần chạy `resnet_bs_s3` vẫn dùng bản
lỗi và lại chết trước bước ghi file. Đã khôi phục từ pickle, CPM khớp log
(35,6%). Quy tắc: vá xong thì mọi lần chạy đang dang dở vẫn phải coi là chạy
bản cũ.

### CẬP NHẬT 16/09/2026 — 5 SEED ResNet XONG: KHỬ XƯƠNG **KHÔNG** TÁI LẬP SANG KIẾN TRÚC THỨ HAI

ResNet-34 (backbone NIH), 10-fold, 5 hạt giống, đổi ĐÚNG một yếu tố
(`in_channels`), CBAM TẮT ở cả hai nhánh:

| Hạt giống | Cơ sở | + khử xương | Hiệu |
|---|---|---|---|
| 0 | 31,5 | 35,5 | +4,0 |
| 1 | 34,4 | 36,3 | +1,8 |
| 2 | 37,1 | 32,7 | **−4,4** |
| 3 | 31,4 | 35,6 | +4,2 |
| 4 | 36,3 | 34,1 | **−2,2** |
| **TB ± đlc** | 34,1 ± 2,6 | 34,8 ± 1,4 | **+0,7 ± 3,8** |

Bootstrap gộp theo ảnh: **+0,7 [−2,4; +3,9]**, p = 0,651. Dương ở 3/5.

**Phân biệt bắt buộc giữ đúng khi viết:** đây là "KHÔNG CHỨNG MINH ĐƯỢC", KHÔNG
phải "KHÔNG TỒN TẠI". Hai khoảng gộp — RAD-DINO [+0,7; +5,1] và ResNet
[−2,4; +3,9] — CHỒNG LẤN gần hết. Không được viết là hai kiến trúc phản ứng
khác nhau.

**Sai lầm thiết kế phải tự nêu:** độ lệch chuẩn theo hạt giống của ResNet là
3,8 điểm, gấp gần 4 lần RAD-DINO (1,0). Để bắt hiệu ứng 2,9 điểm trước độ phân
tán 3,8 cần **~14 hạt giống**, không phải 5. Tôi định liệu số hạt giống theo
hiệu ứng muốn tìm chứ không theo độ nhiễu của nhánh đang tìm trong đó. Đây đúng
là sai lầm mà bài báo đang phê phán, chỉ khác hình dạng.

Đã viết thành Mục "The Effect Is Not Demonstrable on a Second Architecture"
(sec:arch) ở bản Anh và "Hiệu ứng không chứng minh được trên kiến trúc thứ hai"
(sec:kientruc-vi) ở bản Việt, kèm sửa tóm tắt và danh mục đóng góp.

Hai dòng ResNet trong Bảng LOOCV nay có ghi chú: chúng đổi HAI yếu tố cùng lúc
(khử xương + CBAM) và bị mục mới thay thế cho mọi khẳng định về khử xương.

### CẬP NHẬT 16/09/2026 — VinDr có sẵn một thang độ khó mà ta bỏ quên

Số bác sĩ (trong 3 người) đã đánh dấu một nốt CHÍNH LÀ chỉ báo độ dễ thấy,
tương đương subtlety nhưng do nhóm bác sĩ khác gán, trên 1.795 nốt:

| Số bác sĩ | Số nốt | Độ nhạy @1,0 FP | KTC 95% |
|---|---|---|---|
| 1/3 | 1.224 | 13,6% | [11,5; 15,8] |
| 2/3 | 361 | 21,6% | [17,3; 26,7] |
| 3/3 | 207 | 37,7% | [30,5; 44,2] |

Theo kích thước (cạnh tương đương √(wh), tứ phân vị): 4,9% / 9,8% / 25,6% /
31,8%.

**Hai trục KHÔNG quy về nhau.** Trung vị kích thước có tăng theo đồng thuận
(14,9 → 18,0 → 31,4 px), nhưng lập bảng chéo thì gradient đồng thuận vẫn còn
trong TỪNG dải kích thước (nhỏ: 4,4/10,0/18,8; vừa: 11,2/24,4/32,4) và ngược
lại.

Ý nghĩa: hạn chế "12–50 nốt mỗi tầng" của phân tích trên JSRT nay được bù bằng
1.224 nốt ở tầng khó nhất của tập ngoài. Thứ tái lập ra ngoài là **thứ tự**,
không phải việc quy kết mức tăng.

Ghi chú phải nêu: 3/1.795 nốt bị gộp thành n_rad ≥ 4 (bất khả với 3 người gán),
là tạo tác khi một bác sĩ vẽ hai hộp chồng nhau. Không xếp vào tầng nào.

Công cụ: `vindr_failures.py` (phân tầng + chọn ca), `vindr_strat_ci.py` (BCa),
`vindr_render.py` (vẽ lưới 16 ca — CHẠY ĐƯỢC TRÊN CPU, không cần chiếm GPU).

**Bẫy khi vẽ hình, đã mắc và đã sửa:** `external_vindr.py` gán mỗi đỉnh cho hộp
ĐẦU TIÊN nó rơi vào rồi dừng. Nếu khi vẽ lại đánh dấu "trúng" cho mọi hộp chứa
đỉnh thì ảnh có hộp chồng nhau sẽ hiện dấu cộng nằm trong ô đang dán nhãn "bỏ
sót" — hình tự phản bác chú thích. Phải lặp lại y hệt quy tắc gán của mã đánh
giá, và cần một loại dấu thứ ba cho "đỉnh trúng nốt khác".

---

## 10. TRẠNG THÁI NỘP BÀI

**Journal of Imaging Informatics in Medicine** (Springer, tên cũ Journal of
Digital Imaging). Mô hình **subscription**, không mất phí.

| Mốc | Ngày |
|---|---|
| Mã bản thảo | **JDIM-S-26-05248** |
| Nộp lần đầu | 16/09/2026 |
| Reviewers Assigned | 24/09/2026 |
| Major Revisions | 25/11/2026 (mã thư quyết định **JDIM-D-26-04244**) |
| **Nộp bản sửa R1** | **20/12/2026** — sớm hơn hạn 09/01/2027 hai mươi ngày |

Article Type: Original Paper · Section: Scientific Imaging Informatics

Tên tác giả **đã chốt dạng `Xia Bui Van` / `Nga Tran Thi Quynh`** cho khớp
metadata của hệ thống, vì dòng tác giả trên bài xuất bản lấy từ hệ thống chứ
không lấy từ file. Trích dẫn sẽ thành *Bui Van, X.* — **dùng đúng dạng này cho
mọi bài sau**, nếu không hồ sơ Scopus bị tách thành nhiều người.

Bản tiếng Việt (`main_vi.tex`) giữ thứ tự tiếng Việt: Bùi Văn Xía.

Dựng lại gói nộp: `./make_submission.sh` — 18 cổng kiểm tra, dừng nếu có cổng
nào không đạt. Đọc `paper/SUBMISSION_CHECKLIST.md` cho phần việc làm tay.

**Bài học cho lần nộp sau:** thư gửi ban biên tập KHÔNG nên tải lên dưới dạng
*Supplementary Material* — loại file đó người phản biện xem được, mà cuối thư có
tên, địa chỉ và số điện thoại tác giả. Dùng ô nhập thư riêng trong luồng nộp bài.

### 25/11/2026 — MAJOR REVISIONS, hạn nộp lại 09/01/2027

Thư quyết định ghi mã **JDIM-D-26-04244** (khác mã nộp JDIM-S-26-05248 — cần
xác minh). Reviewer #3 và #4. **Bản sửa phải nộp bằng mã nguồn .tex, KHÔNG nhận
PDF** — dùng `submission/latex_source_flat/`.

**Đã kiểm chứng ba nhóm góp ý:**

1. **Reviewer #4 báo lỗi định dạng — SAI.** Kiểm trong chính PDF mà Editorial
   Manager dựng cho người phản biện đọc: `[−0.9, +6.3]` đủ ngoặc ở cả 4 chỗ,
   `Mean ± SD` đủ dấu, `∆ [95% CI]` đủ. Đây là lần thứ BA có người báo cùng
   kiểu lỗi này ở cùng vùng (hai lần trước là AI review). Nguyên nhân chung:
   công cụ trích xuất văn bản làm rơi ký tự chế độ math. Không sửa gì, nhưng
   phải trả lời khéo trong thư phản hồi.

2. **Reviewer #3 báo "four-point spread" — ĐÚNG, lỗi thật.** Bài nói
   "roughly four CPM points of initialisation spread" ở 4 chỗ (dòng 90, 534,
   887, 1303 của main.tex), ngay sau khi báo cáo 40,4 ± 1,0 và 43,3 ± 1,4.
   Số đo thật:

   | Nhánh | SD | Biên độ |
   |---|---|---|
   | RAD-DINO 3 kênh | 0,96 | 2,6 |
   | RAD-DINO +khử xương | 1,37 | 2,8 |
   | ResNet cơ sở | **2,64** | **5,7** |
   | ResNet +khử xương | 1,44 | 3,6 |

   Con số 4 đến từ so sánh cũ 36,5% → 40,5%, mà đó là giữa một lần chạy KHÔNG
   gieo hạt ở phiên bản mã cũ với một lần chạy có gieo hạt — lẫn thay đổi mã
   vào nhiễu khởi tạo. Phải thay bằng số theo từng nhánh. Lập luận phía sau
   vẫn đứng (biên độ 2,6 so với hiệu ứng 2,9 vẫn là "tương đương").

3. **Tài liệu tham khảo — ĐÚNG.** 6/13 mục thiếu volume hoặc pages,
   8/13 thiếu DOI. Xem `refs.bib`.

**VẤN ĐỀ KHOA HỌC NGHIÊM TRỌNG NHẤT — rò rỉ qua U-Net khử xương:**

U-Net được huấn luyện trên 241 cặp BSE-JSRT, tức CHÍNH những ảnh JSRT sau đó
đem ra đánh giá. Nó không thấy nhãn nốt, nhưng nó học tái tạo ảnh đã khử xương
*của đúng các bệnh nhân đó* — ảnh có nguồn gốc từ chụp hai mức năng lượng. Một
U-Net ghi nhớ sẽ tái tạo chi tiết giải phẫu thật trung thực hơn mức nó làm được
với ảnh mới. Nghĩa là **thông tin từ một phương thức chụp chất lượng cao hơn
rò vào kênh thứ hai, đúng cho các ảnh dùng để đánh giá**. Đây là rò rỉ thật và
nó đe doạ trực tiếp Phát hiện 1.

**Thí nghiệm dứt điểm (đã thiết kế, chưa chạy):** huấn luyện HAI U-Net trên hai
nửa rời nhau của 241 cặp. Với mỗi ảnh JSRT, sinh kênh khử xương bằng U-Net
KHÔNG được huấn luyện trên ảnh đó. Chạy lại so sánh 5 hạt giống. Nếu +2,9 còn
thì loại trừ được rò rỉ; nếu sụp thì đó là phát hiện lớn và ăn khớp hoàn toàn
với luận điểm của bài. Cả hai kết quả đều công bố được.

**CÒN THIẾU:** tài liệu đính kèm chi tiết của Reviewer #3 — chưa tải về.

### 28/11/2026 — HAI LỖI THẬT tìm ra khi xử lý review của Reviewer #3

Reviewer #3 quan sát thấy tương quan giữa hai nhánh qua các hạt giống là
**+0,66 ở RAD-DINO nhưng −0,75 ở ResNet**, và độ lệch chuẩn của hiệu số ResNet
(3,84) **vượt quá** căn bậc hai tổng bình phương hai nhánh (3,01) — điều chỉ xảy
ra khi tương quan âm. Họ hỏi tại sao. Đã kiểm lại số: khớp chính xác.

Truy vào `src/model.py` thì ra **HAI khiếm khuyết**, không phải một:

**1. Bắt cặp theo hạt giống bị hỏng ở nhánh ResNet.**
`make_backbone` tạo `nn.Conv2d(in_channels, 64, 7, 2, 3)` TRƯỚC khi tạo decoder
và head. Với `in_channels=1` nó rút 3.136 số ngẫu nhiên, với `in_channels=2` rút
6.272. Dòng RNG lệch đi, nên **decoder và head của hai nhánh được khởi tạo khác
nhau dù cùng hạt giống**. Hai nhánh ResNet thực chất là hai lần chạy ĐỘC LẬP,
không bắt cặp. Với n=5, r=−0,75 chỉ là nhiễu quanh 0.

**2. Nhánh 2 kênh KHÔNG nhận trọng số conv1 tiền huấn luyện trên NIH.**
`load_pretrained_backbone` lọc theo `own[k].shape == v.shape`. conv1 của mô hình
2 kênh là [64,2,7,7], của checkpoint NIH là [64,1,7,7] → **bị bỏ qua**. Nhánh cơ
sở nhận conv1 đã tinh chỉnh trên NIH; nhánh khử xương giữ khởi tạo ImageNet lặp
kênh. Đây là một chênh lệch có hệ thống **bất lợi cho nhánh khử xương** — đúng
chiều với kết quả rỗng đã quan sát.

**Hệ quả:** kết luận "khử xương không chứng minh được trên kiến trúc thứ hai"
hiện KHÔNG đứng vững — nó có thể là tạo tác của hai lỗi trên. Phải chạy lại
nhánh ResNet sau khi sửa cả hai, trước khi giữ hay bỏ kết luận đó.
Số n≈14 cũng dựa trên SD=3,84 bị thổi phồng do mất bắt cặp.

Cách sửa: gieo lại hạt giống NGAY TRƯỚC khi tạo decoder/head, và nội suy conv1
NIH sang 2 kênh (chia đôi hoặc lặp) thay vì bỏ qua.

### 28/11/2026 — PHÉP KIỂM CỦA REVIEWER #3 (mục 5) ĐÃ CHẠY: họ đoán đúng

`perseed_strat.py` — không cần GPU, đọc thẳng `runs/ci_compare_plain_s*_vs_unet_s*.json`.

Hiệu số khử xương @1,0 FP theo TỪNG hạt giống, chỉ trong giao thức 10-fold:

| Nhóm | nhỏ nhất | lớn nhất | **biên độ** | gộp 5 hạt | bỏ-một |
|---|---|---|---|---|---|
| 1 cực khó | −16,0 | +12,0 | **28,0** | −0,8 | 0,0 |
| 2 rất khó | −13,8 | +6,9 | **20,7** | +1,4 | +17,2 |
| 3 trung bình | 0,0 | +6,0 | 6,0 | +1,6 | +4,0 |
| 4 tương đối rõ | +2,6 | +10,5 | 7,9 | +6,3 | +13,2 |
| 5 rõ ràng | −8,3 | +25,0 | **33,3** | +10,0 | −16,7 |

**Nhóm "thắng" nhảy qua BA mức khác nhau (1, 4, 5) chỉ do đổi hạt giống.**
Hạt 3 còn đặt mức tăng lớn nhất vào **mức 1** (+12,0) — đúng nhóm mà bài gọi là
"kháng lại mọi cấu hình".

**Hệ quả cho bài — luận điểm MẠNH LÊN, không yếu đi:**

Bài hiện quy bất đồng về cách quy kết cho **giao thức** (10-fold so với bỏ-một).
Sai. Bất đồng đó tái hiện đầy đủ **bên trong riêng 10-fold** khi chỉ đổi hạt
giống. Vậy nó là hiện tượng của **cỡ mẫu**, không phải của giao thức. Khung cũ
còn bị lẫn vì hai nhánh khác nhau cả giao thức lẫn số hạt giống.

Đồng thời điều này hậu thuẫn mục 8 của Reviewer #3: mức 1 dao động 28 điểm chỉ
do hạt giống, nên "kháng lại mọi cấu hình" phải đổi thành "không có bằng chứng
về cải thiện".

### 28/11/2026 — BOOTSTRAP HAI TẦNG (Reviewer #3 mục 1): hiệu ứng chính sống sót, nhưng sát mép

`twolevel_ci.py` — lấy mẫu lại CẢ hạt giống LẪN ảnh trong mỗi lần bootstrap,
giữ nguyên ba quy tắc cũ (theo ảnh, tính lại ngưỡng, cùng chỉ số cho mọi lần
chạy). Không cần GPU.

| Chỉ số | Ước lượng | Chỉ lấy mẫu ảnh | **Hai tầng** | Rộng thêm |
|---|---|---|---|---|
| CPM | +2,9 | [+0,7; +5,0] | **[+0,1; +5,5]** | ×1,25 |
| mức 1 | −0,8 | [−8,8; +7,8] | [−12,0; +11,5] | ×1,42 |
| mức 2 | +1,4 | [−6,2; +8,1] | [−9,6; +12,2] | ×1,52 |
| mức 3 | +1,6 | [−4,4; +8,4] | [−5,7; +10,2] | ×1,24 |
| mức 4 | +6,3 | [+1,9; +11,8] | **[−0,0; +14,1]** | ×1,43 |
| mức 5 | +10,0 | [−1,7; +21,2] | [−6,7; +30,0] | ×1,60 |

Chạy lại B=5000 với ba hạt giống RNG khác nhau cho CPM: [+0,11; +5,54],
[+0,07; +5,50], [+0,02; +5,57], p ≈ 0,02. **Ổn định, và vẫn dương.**

**Kết luận:** hiệu ứng tổng thể +2,9 **đứng vững** qua phân tích đúng hơn, chỉ
là cận dưới tụt từ +0,7 xuống ≈ +0,1 và p từ 0,012 lên ≈ 0,02.

**Nhưng mức 4 — khẳng định phân tầng DUY NHẤT của bài — chạm số không.**
Cộng với kết quả per-seed (nhóm thắng nhảy qua ba mức), bài không còn giữ được
bất kỳ cách quy kết theo nhóm nào. Đó đúng là điều Reviewer #3 mục 6 đề nghị:
bỏ hẳn việc ưu tiên một cách quy kết, giữ thông điệp chặt hơn là **không cách
quy kết nào nên được diễn giải**.

Chỉ lấy mẫu hạt giống (cố định ảnh): CPM [+2,1; +3,8] — hẹp, cho thấy phần lớn
bất định đến từ mẫu ảnh chứ không từ huấn luyện.

### 28/11/2026 — KIỂM ĐỊNH BẤT ĐỒNG GIỮA HAI GIAO THỨC (Reviewer #3 mục 6)

`protocol_heterogeneity.py` — bootstrap bắt cặp trên HIỆU CỦA HIỆU, cùng tập
chỉ số ảnh cho cả 12 lần chạy, ngưỡng tính lại trong từng lần. Không cần GPU.

| Chỉ số | 10-fold | bỏ-một | chênh | KTC 95% | p | BH q |
|---|---|---|---|---|---|---|
| CPM | +2,9 | +4,3 | −1,4 | [−5,5; +1,8] | 0,322 | — |
| mức 1 | −0,8 | +0,0 | −0,8 | [−7,0; +5,8] | 0,898 | 0,898 |
| mức 2 | +1,4 | +17,2 | **−15,9** | [−29,0; −3,0] | 0,016 | 0,073 |
| mức 3 | +1,6 | +4,0 | −2,4 | [−16,4; +8,1] | 0,478 | 0,598 |
| mức 4 | +6,3 | +13,2 | −6,8 | [−17,7; +4,6] | 0,374 | 0,598 |
| mức 5 | +10,0 | −16,7 | **+26,7** | [+3,6; +53,0] | 0,029 | 0,073 |

**Hai giao thức ĐỒNG Ý về chỉ số tổng thể** (p=0,32) — củng cố phát hiện chính.

Mức 2 và 5 thoạt nhìn bất đồng thật, nhưng **không mục nào sống sót BH**
(q = 0,073). Và quan trọng hơn: **mọi chênh lệch giữa hai giao thức đều nằm
GỌN trong biên độ mà riêng việc đổi hạt giống tạo ra bên trong 10-fold** —
mức 2 chênh 15,9 so với biên độ hạt giống 20,7; mức 5 chênh 26,7 so với 33,3.

**Kết luận cho bài:** không cần đổi giao thức mới tạo ra được chênh lệch cỡ đó;
đổi một hạt giống là đủ. Vậy quy bất đồng cho GIAO THỨC là không có cơ sở. Phải
bỏ hẳn khung "hai giao thức bất đồng" và thay bằng khung "ở cỡ mẫu này, quy kết
theo nhóm không ổn định" — đúng điều Reviewer #3 đề nghị, và gọn hơn khung cũ.

### Phân tích còn lại cần ổ backup

Hồi quy thay bảng chéo VinDr (Reviewer #3 mục 11) **chưa chạy được**: máy này
chỉ còn `runs/vindr_strat_ci.json` (bản tóm tắt), thiếu `scores_vindr_m21.json`
và `data/vindr/vindr_gt.json`. Cần khôi phục từ ổ backup.

### 28/11/2026 — HỒI QUY VinDr (Reviewer #3 mục 11): phát hiện ngoại ĐỨNG VỮNG

`vindr_regression.py`. Dùng hồi quy logistic + **bootstrap cụm theo ảnh** thay
vì GEE như reviewer gợi ý, vì biến phụ thuộc "có phát hiện được không" phụ thuộc
NGƯỠNG, mà ngưỡng là hàm của toàn mẫu; GEE coi biến phụ thuộc cố định nên không
mô tả được bất định đó, còn bootstrap cụm thì tính lại ngưỡng trong từng lần.

| Hiệp biến | Tỉ số chênh | KTC 95% |
|---|---|---|
| Số bác sĩ đánh dấu (+1 người) | **1,61** | [1,37; 1,91] |
| log cạnh tương đương (+1) | **2,05** | [1,80; 2,33] |

Hai hiệp biến trong CÙNG mô hình nên mỗi hệ số đã hiệu chỉnh cho cái kia. Cả hai
khoảng đều không chứa 1 → **hai trục độc lập thật**, không phải một trục đội lốt
hai. Mạnh hơn hẳn bảng chéo 3×3 cũ.

Bảng chéo nay có khoảng tin cậy (Reviewer đòi cho Bảng 12). Ô n=16 cho
[0,0; 44,5] — đúng như họ cảnh báo, **không được dựa vào ô đó**.

### Ba lỗi thực tế đã xác minh trong bản thảo

1. **JSRT**: dòng 290 ghi "14 medical centres", dòng 1190 ghi "single-centre",
   dòng 1245 ghi "one institution". JSRT đúng là từ 14 cơ sở → hai chỗ sau SAI.
2. **Bảng margin**: dung sai JSRT là 21,4px. Dòng khớp là **14px (≈21,6px)**,
   không phải 21px (≈28,6px) như bài viết. Giữ 21px được nhưng phải gọi là
   cận thận trọng, không gọi là "khớp tiêu chí".
3. **B**: Methods ghi 2000, Bảng 8 ghi 3000. Phải thống nhất.

### Máy chủ đã dựng lại — WSL2, truy cập được

```
ssh -p 2222 bvxia@192.168.1.74      # WSL2 Ubuntu, env conda ten "ai"
                                     # IP DHCP — da doi .66 -> .74 ngay 04/12
/usr/lib/wsl/lib/nvidia-smi          # RTX 3060 6GB, driver 621.24
torch 2.5.1+cu121, cuda: True
```

**Backup còn NGUYÊN** ở `/mnt/d/homeserver-20261017/`:
- `03-files/cxr_nodule-results.tar.gz` (4,2 GB) — code, configs, runs/, và
  **checkpoints đầy đủ**: bone_suppression_unet.pt, nih_backbone_resnet34.pt,
  raddino_head.pt
- `06-tier2/cxr_nodule-data.tar.gz` (7,8 GB) — jsrt/, **bone_shadow/ (BSE_JSRT)**,
  vindr/

Nghĩa là KHÔNG phải bỏ NIH; cả hai thí nghiệm GPU đều chạy lại được đầy đủ.

### 28/11/2026 — ĐÃ SỬA HAI LỖI TRONG `src/model.py`, có phép kiểm chứng minh

**Lỗi 1 — dòng RNG lệch theo số kênh đầu vào.** Lưu `torch.get_rng_state()`
trước khi tạo `conv1` rồi khôi phục ngay sau. Phần sau của dòng ngẫu nhiên —
decoder và head — nay không còn phụ thuộc `in_channels`.

**Lỗi 2 — conv1 của checkpoint NIH bị bỏ ở nhánh 2 kênh.** Thêm `adapt_conv1()`
trải nhân 1 kênh ra đủ số kênh (chia cho `in_channels` để giữ độ lớn kích hoạt;
bn1 đứng ngay sau nên vốn hấp thụ tỉ lệ, phép chia chỉ để bỏ một chênh lệch tuỳ
tiện). `load_pretrained_backbone` nay trải thay vì bỏ qua. Dùng chung hàm đó cho
cả đường ImageNet, nên hai đường nhất quán.

`test_pairing_fix.py` — chạy CPU, không cần dữ liệu. Kết quả trên máy chủ:

```
LỖI 1: hạt giống 0/1/2 — ĐẠT, 0 tham số lệch
LỖI 2: (64,1,7,7) -> (64,2,7,7), hai kênh giống nhau ĐẠT, tổng giữ nguyên ĐẠT
ĐỐI CHỨNG (tái hiện cơ chế cũ):
  nhánh 1 kênh: [0.3563, 0.4976, 0.2214]
  nhánh 2 kênh: [-0.3944, -0.3433, 1.8322]   -> KHÁC NHAU
```

Đối chứng là thứ đáng đưa vào thư phản hồi: nó tái hiện đúng cơ chế gây lỗi và
cho thấy bản sửa loại bỏ được nó.

### Máy chủ: khôi phục XONG

13 GB đã giải nén về `~/workspace/cancer-detection/cxr_nodule`. torchvision
0.20.1+cu121. Truy cập: `sshpass -e ssh -p 2222 bvxia@192.168.1.74` (IP DHCP, hay đổi).
**Lưu ý vận hành:** SSH hay từ chối khi gọi liên tiếp nhanh (giới hạn số lần
thử). Phải chèn `sleep` giữa các lần và thử lại vài vòng.

### 28/11/2026 — Sửa ba lỗi thực tế, và MỘT LẦN TÔI SUÝT TỰ TẠO LỖI MỚI

1. **Mâu thuẫn số cơ sở JSRT.** Dòng 290 ghi 14 cơ sở (ĐÚNG). Hai chỗ khác ghi
   "single-centre" và "one institution" (SAI) — tệ hơn là chúng nằm trong phần
   Hạn chế, tức bài tự nhận một hạn chế không có thật. Đã sửa thành: nhiều cơ sở
   về nguồn gốc nhưng phân phối như MỘT bộ cố định, nên khoảng tin cậy mô tả việc
   lấy mẫu lại bên trong bộ đó chứ không phải giữa các cơ sở.

2. **Bảng margin VinDr.** Dung sai JSRT là 21,4px → dòng khớp là **14px
   (≈21,6px)** cho CPM 15,7%, không phải 21px (≈28,6px). Nay nêu cả hai: tiêu
   chí giải thích **2,0 điểm** ở mức khớp, **nhiều nhất 2,8 điểm** ở mức rộng hơn.

3. **`B` không thống nhất — và suýt sửa sai chiều.** Tôi đổi Bảng 8 từ 3000
   xuống 2000 cho khớp Methods, rồi mới nghĩ ra là phải TRA lại. Kiểm
   `runs/ci_compare_*.json`: nhánh tăng cường và nhánh LOOCV **thật sự dùng
   B=3000**, chỉ nhánh 5 hạt giống dùng 2000. Vậy bảng đúng, Methods sai. Đã
   hoàn lại và sửa Methods.

   **Bài học:** khi người phản biện báo "hai chỗ không khớp", đừng chọn bừa một
   bên làm chuẩn. Phải tra xem lần chạy thật dùng số nào. Hợp nhất nhầm chiều
   là biến một lỗi trình bày thành một lỗi số liệu.

### 28/11/2026 — CÔNG THỨC TÁI LẬP CHÍNH XÁC (lấy từ `seedrun.sh` trong backup)

```
nhánh A (plain): raddino_train2.py --config jsrt_10fold.yaml --epochs 60 --seed $s
nhánh B (unet) : raddino_train3.py --config jsrt_10fold.yaml --epochs 60 --seed $s \
                                   --max-variants 1
```

**`--max-variants 1`** — đây là chỗ quan trọng mà file kết quả KHÔNG ghi lại.
`results_*.json` ghi `"variants": 8` nhưng đó là số variant CÓ SẴN trong thư mục
đặc trưng, không phải số được DÙNG (`min(K, max_variants)`). Thiếu ghi nhận này
chính là một trong các lỗ hổng tái lập Reviewer #3 nêu ở mục 13 — phải bổ sung
vào Methods và vào phần ghi kết quả.

Hai nhánh dùng HAI script trích xuất khác nhau: `raddino_extract.py` (3 kênh lặp,
cho nhánh A) và `raddino_extract2.py` (có kênh khử xương, cho nhánh B). Vì vậy
**nhánh A không phụ thuộc kênh khử xương** → thí nghiệm rò rỉ chỉ phải chạy lại
nhánh B, tái dùng `runs/scores_plain_s*.json`. Giảm một nửa khối lượng.

Đã thêm `--bs-dir` và `--out-dir` cho `raddino_extract2.py`, `--feat-dir` cho
`raddino_train3.py` (mặc định giữ nguyên hành vi cũ). `leakrun.sh` chạy giai
đoạn 3.

### 28/11/2026 — Sửa tiếp bốn mục văn bản (không phụ thuộc kết quả thí nghiệm)

**1. Bỏ hẳn con số "four CPM points"** ở cả bốn chỗ (tóm tắt, mục 4.3, mục 4.9,
kết luận). Thay bằng số đo thật theo từng nhánh: RAD-DINO SD 1,0 và 1,4 (biên độ
2,6 và 2,8); ResNet cơ sở SD 2,6 (biên độ 5,7). Thêm một đoạn **tự khai** rằng
con số 4 cũ đến từ một cặp chạy 36,5 so với 40,5 thực hiện TRƯỚC khi phát hiện
lỗi gieo hạt, nên nó trộn thay đổi mã vào nhiễu khởi tạo. Khai ra thì mất ít hơn
là để người phản biện tự tìm thấy lần hai.

**2. Bảng 8 nay đủ NĂM mức.** Trước chỉ có 1, 3, 5. Số bổ sung lấy từ
`runs/ci_compare_unet_kfold_vs_unetaug_kfold.json`:

| Mức | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Hiệu | 0,0 | −20,7 | −26,0 ✱ | −26,3 ✱ | −41,7 ✱ |

Hiển thị đủ lại **củng cố** luận điểm: suy giảm đơn điệu theo độ dễ thấy, và
BA mức vượt 0 chứ không phải hai.

**3. Chú thích Hình 2 sai.** Nó nói "không hiệu số phân tầng nào phân giải được
trừ hai mức dễ nhất" — mâu thuẫn Bảng 8, nơi mức 3 và 4 cũng vượt 0. Đây là dòng
"Takeaway" chính tôi thêm hồi tháng 9. Đã viết lại cho đúng.

**4. Intro "four to eight percentage points" sai.** Một nốt đổi trạng thái dịch
độ nhạy 100/n điểm: mức 3 có 50 nốt → **2,0 điểm**, mức 5 có 12 nốt → 8,3 điểm.
Đã sửa thành "hai đến tám" kèm giải thích.

**Điểm cần làm rõ trong thư phản hồi:** Reviewer #4 ngờ nhánh không-tăng-cường
của Bảng 8 là một lần chạy đơn lẻ chứ không phải trung bình 5 hạt giống, vì CPM
43,3 trùng với trung bình 5 hạt giống. Đúng là một lần chạy đơn (hạt giống 42,
`unet_kfold`) — và 43,3 **trùng ngẫu nhiên** với trung bình 5 hạt giống. Phải
nói rõ chỗ trùng hợp này, nếu không nó trông như lỗi.

### 28/11/2026 — LẠI MẮC ĐÚNG LỖI ĐÃ GHI TRONG CHÍNH FILE NÀY

Giai đoạn 3 "chạy xong" trong **32 giây** và không sinh ra một file nào. Tôi đã
viết `leakrun.sh` với `2>&1 | grep -E "CPM|Seed:"` và `| tail -3` — y hệt sai
lầm ở mục `resnetrun.sh` tháng 9, đã ghi vào đây rồi mà vẫn lặp lại.

**Nguyên nhân thật:** `pip install transformers` kéo về **5.20.2**, bản này đòi
torch ≥ 2.6 còn môi trường có 2.5.1+cu121. `is_torch_available()` trả về False
nên `AutoModel` ném ImportError. Toàn bộ traceback bị grep nuốt.

**Cách xử lý:** hạ `transformers==4.46.3`, **KHÔNG nâng torch** — nâng torch sẽ
làm lệch số so với lần chạy gốc, mà tái lập đúng lần gốc mới là mục đích.

**Đã sửa `leakrun.sh` cho đúng cách:** ghi toàn bộ đầu ra ra file log riêng, chỉ
tóm tắt ra màn hình, rồi **KIỂM TRA kết quả có thật**: mã thoát khác 0, hoặc
dưới 200 file `.npy`, hoặc thiếu `runs/scores_<tag>.json` → in 15 dòng cuối log
và `exit 1`.

**Quy tắc rút ra, lần này viết cho rõ:** không bao giờ đưa `| grep` hay `| tail`
vào đường ống chính của một lệnh chạy dài. Ghi log đầy đủ ra file, lọc khi ĐỌC,
và luôn kiểm tra sản phẩm đầu ra tồn tại thay vì tin vào việc lệnh "đã chạy".

Trích xuất đặc trưng sau khi sửa: **35 giây cho 247 ảnh**, 247 file npy.

### 28/11/2026 — Bốn mục nhỏ nữa, và MỘT ĐIỂM PHẢI TỰ TRA

**r = 0,999.** Reviewer #3 ngờ hệ số này tính trên **năm trung bình nhóm** chứ
không phải trên từng nốt, và yêu cầu nêu rõ đã tương quan cái gì. Suy luận của
họ gần như chắc đúng — r = 0,999 trên 154 nốt riêng lẻ là bất khả. Nhưng tôi
KHÔNG có bài Shiraishi 2000 trong tay nên đã viết theo lối "chúng tôi đọc nó
là..." thay vì khẳng định.

**VIỆC CHO TÁC GIẢ:** mở bài Shiraishi 2000 xác minh r = 0,999 tính trên cái gì,
rồi sửa câu đó thành khẳng định chắc chắn. Đây là khẳng định về công trình của
người khác nên không được đoán.

Ba mục còn lại đã sửa dứt điểm:
- Đóng góp 8: "two orders of magnitude" → "one to two" (1.795 so với 12–50 là
  36 đến 150 lần).
- Tóm tắt: "Every figure carries an interval" không đúng với Bảng 1–2 → đổi
  thành "Every seeded result carries...".
- Bảng 11: biên khoảng chồng nhau (11–17 và 17–36) → viết thành nửa mở
  $[11,17)$, $[17,36)$.

### 28/11/2026 — PHÁT HIỆN LỚN: hạt giống đổi CẢ cách chia fold

Khi viết mục Methods bổ sung, tôi gõ câu "hạt giống KHÔNG đổi cách chia fold"
rồi mới đi kiểm. **Sai.** `raddino_train3.py` dòng 192:

```python
np.random.RandomState(seed).shuffle(idx)
parts = np.array_split(idx, k)
```

Hạt giống **xáo lại chỉ số ảnh rồi mới chia 10 fold**. Nghĩa là mọi con số
"dao động do khởi tạo ngẫu nhiên" trong bài thực chất là **phương sai GỘP của
khởi tạo mạng VÀ cách chia fold**. Reviewer #3 hỏi đúng điều này ở mục 2 và họ
đã đoán trúng.

Riêng bỏ-một thì phân hoạch là tất định (mỗi ảnh một fold), nên ở đó hạt giống
chỉ tác động tới khởi tạo và thứ tự dữ liệu.

**Đã sửa toàn bộ cách gọi tên**: bỏ "initialisation noise/variance/spread" ở
năm chỗ, thay bằng "run-to-run variance" và nói rõ nó gộp hai nguồn. Mục
Methods mới nêu thẳng rằng thiết kế hiện tại KHÔNG tách được hai thành phần, và
muốn tách thì phải giữ cố định phân hoạch qua các hạt giống — việc ta chưa làm.

**Ý nghĩa thực ra có lợi:** người đọc hỏi "chạy lại nghiên cứu này thì sao" cần
đúng đại lượng gộp, vì chạy lại thì cũng chia lại fold. Chỉ người hỏi "hạt
giống mạng ảnh hưởng bao nhiêu" mới cần thành phần riêng. Nhưng phải gọi đúng
tên, và trước đây bài gọi sai.

**Bài học lặp lại lần thứ hai hôm nay:** tôi suýt viết vào bản thảo một khẳng
định về chính mã nguồn của mình mà chưa đọc mã. Lần trước là chuyện `B=3000`.
Cả hai lần đều do người phản biện hỏi đúng chỗ.

### 28/11/2026 — THÍ NGHIỆM RÒ RỈ U-NET XONG: **KHÔNG CÓ RÒ RỈ ĐÁNG KỂ**

Trả lời dứt điểm mục 7 của Reviewer #3.

| Hạt giống | `thay` (có rò rỉ) | `chuathay` (sạch) | Chênh |
|---|---|---|---|
| 0 | 43,6 | 41,8 | +1,8 |
| 1 | 45,9 | 44,8 | +1,1 |
| 2 | 41,9 | 42,1 | −0,2 |
| 3 | 41,8 | 42,6 | −0,9 |
| 4 | 42,9 | 45,1 | **−2,3** |
| **TB ± đlc** | 43,2 ± 1,7 | 43,3 ± 1,6 | **−0,1 ± 1,6** |

**Hiệu ứng rò rỉ: −0,1 [−1,7; +1,2], p = 0,817.** Dương ở 2/5. Bằng không.

Mức tăng do khử xương, so với `scores_plain_s*.json` cũ:

| Kênh | Mức tăng | KTC 95% | p |
|---|---|---|---|
| Có rò rỉ | +2,8 | [+0,7; +4,5] | 0,009 |
| **Không rò rỉ** | **+2,9** | **[+0,9; +4,8]** | **0,007** |

Kênh sạch cho mức tăng **bằng, thậm chí nhỉnh hơn**, và trùng khớp con số +2,9
gốc. **Phát hiện khử xương KHÔNG phải tạo tác của rò rỉ.**

Thêm một kết luận phụ: cả hai kênh đều sinh từ U-Net huấn luyện trên 120 cặp
(nửa dữ liệu) mà vẫn cho +2,9 như U-Net 241 cặp → lượng dữ liệu huấn luyện
U-Net cũng không phải yếu tố quyết định.

**BÀI HỌC VỀ CHÍNH MÌNH:** ở hạt giống 0 tôi thấy chênh +1,8 và đã báo cho tác
giả là "rò rỉ có thể chiếm hơn một nửa mức tăng" (có kèm cảnh báo). Hạt giống 0
hoá ra là cặp CỰC ĐOAN NHẤT; hạt giống 4 cho −2,3, ngược hẳn. Nếu dừng ở một
cặp thì đã kết luận sai hoàn toàn về phát hiện trung tâm của bài. Đây đúng là
luận điểm của bài áp vào chính quy trình làm việc của tôi.

Một mục phân tầng vượt 0 (mức 1: +4,0 [+0,7; +9,5], p=0,041) nhưng đó là 1 trong
5 phép so sánh không hiệu chỉnh, và mức 1 chỉ có 25 nốt — không diễn giải.

### 28/11/2026 — ĐÃ VIẾT LẠI PHẦN QUY KẾT PHÂN TẦNG (mục 5, 6, 8 của Reviewer #3)

Bản thảo nay **rút lại hoàn toàn** việc ưu tiên một cách quy kết theo nhóm.
Ba mục mới trong phần Kết quả:

- `sec:twolevel` — bootstrap hai tầng, kèm bảng ba cách lấy mẫu và tỉ lệ nới
  rộng. Nêu luôn dòng "chỉ lấy mẫu hạt giống" ([+2,1; +3,8]) để chỉ ra phần lớn
  bất định đến từ MẪU ẢNH chứ không từ huấn luyện — ngược với ấn tượng mà con số
  "four points" cũ tạo ra.
- `sec:leak` — thí nghiệm rò rỉ U-Net, bảng 5 hạt giống, kết quả âm.
- `sec:unstable` viết lại — bảng `tab:perseed` cho hiệu số từng nhóm theo từng
  hạt giống, rồi ba lập luận: bất ổn định tái hiện trong MỘT giao thức; chênh
  lệch giữa hai giao thức không vượt nhiễu hạt giống và không sống sót BH; và
  không khẳng định phân tầng nào sống sót bootstrap hai tầng.

**Đã XOÁ `tab:multi`** (bảng hiệu chỉnh đa so sánh) cùng toàn bộ lập luận dựa
trên nó — vì lập luận đó vòng tròn: p của 10-fold nhỏ hơn phần lớn là DO trung
bình hạt giống, đúng như Reviewer #3 chỉ ra ở mục 6. Hai chỗ khác tham chiếu tới
nó (Methods và Hạn chế) đã sửa theo.

Câu chốt mới: *"That is not a weaker claim than the one it replaces; it is the
same claim with the part we could not support removed."*

Bài: **25 trang**, 0 lỗi, 0 tham chiếu treo, 0 float mồ côi.

### Đang chạy: `resnetrun2.sh`

Tag `resnet2_*` để GIỮ NGUYÊN kết quả cũ `resnet_*` cho so sánh trước–sau.
Phóng 20:26, 10 lần chạy, dự kiến ~20 giờ. Có kiểm tra thất bại từng bước
(mã thoát + sự tồn tại của `runs/scores_<tag>.json`), không lọc traceback.

### 28/11/2026 — MỤC 8 VÀ 12 CỦA REVIEWER #3 ĐÃ XỬ LÝ

**Mục 8 — nhóm sàn.** Viết lại hoàn toàn. Số học của reviewer kiểm lại chính xác:

| Số nốt phát hiện | Độ nhạy | Clopper-Pearson 95% |
|---|---|---|
| 0/25 | 0,0% | [0,0; 13,7] |
| 1/25 | 4,0% | **[0,1; 20,4]** |
| 2/25 | 8,0% | [1,0; 26,0] |

Dữ liệu **không loại trừ được** một cải thiện vừa phải. Đổi từ "kháng lại mọi
cấu hình" sang **"không có bằng chứng về cải thiện"**.

Và nêu thẳng lời giải thích thứ hai mà bài chưa kiểm — **độ phân giải**. Kiểm
lại số: ảnh gốc 2048 px @ 0,175 mm → trường nhìn 358,4 mm; thu về 512 px thành
**0,70 mm/px**. Nốt 5 mm = 7,1 px, nốt 10 mm = 14,3 px. RAD-DINO dùng patch
14×14, nên nốt nhỏ nhất chiếm **nửa patch tới một patch**. Reviewer đúng từng
con số. Bài nay **rút lại** khẳng định "quy mô tiền huấn luyện không giải quyết
được", chỉ nói: ở 512×512 nhóm này ở mức không phân biệt được với ngẫu nhiên,
và ta KHÔNG biết là do biểu diễn hay do độ phân giải.

**Mục 12 — hai bảng chạy đơn.** Đổi tiêu đề mục 4.2 từ "Stratification Reverses
the Ordering" thành **"An Illustration, Without Inference"**. Nêu rõ các thí
nghiệm có gieo hạt **KHÔNG tái lập** sự đánh đổi dễ-lấy-khó đó — reviewer tìm
không thấy và họ đúng. Viết lại đoạn Thảo luận "What stratification buys" cho
khớp: cả hai kết cục đều dẫn tới cùng một kết luận, chỉ số tổng thể một mình
không đủ để báo cáo.

Sửa luôn câu tôi tự thêm hồi tháng 9 nói Hình 2 "vẽ lại chính bảng đó" — sai,
Hình 2 vẽ ba cấu hình RAD-DINO có gieo hạt, không phải cấu hình của Bảng 2.

### 28/11/2026 — MỤC 14 XONG, VÀ TÔI LẶP LẠI ĐÚNG "FATAL FLAW" CŨ

Thêm bốn đoạn vào Related Work: hidden stratification, phương sai trong đo chuẩn
ML, phương pháp luận FROC/JAFROC, và một đoạn **định vị lại đóng góp** của bài
theo đúng đề nghị của Reviewer #3 — không phải phương pháp mới cũng không phải
mô hình đánh giá mới, mà là **một nghiên cứu trường hợp được ghi chép kỹ**, kể
cả những phân tích thất bại và những lỗi tìm thấy trong chính mã của mình.

Ba trích dẫn để **khung TODO** cho tác giả tự tra: Oakden-Rayner CHIL 2020,
Bouthillier MLSys 2021, Chakraborty JAFROC.

**LỖI LẶP LẠI:** tôi đặt ghi chú tiếng Việt vào trường `note={}` của BibTeX.
pdflatex ném 15 lỗi Unicode, và nếu nó không ném lỗi thì các dòng đó đã **in
thẳng vào thư mục tài liệu** — đúng cái mà vòng phản biện ngoài đầu tiên gọi là
"Fatal Flaw", đã ghi vào file này từ tháng 9.

Đã chuyển hết sang comment `%`. Kiểm lại: 0 dòng ngoài ASCII không phải comment,
0 chữ TODO hiện trong bản in, 0 ký tự tiếng Việt trong thư mục tài liệu.

**Quy tắc:** trong `refs.bib`, mọi ghi chú cho người Việt đọc PHẢI là comment
`%`. Trường `note={}` là nội dung in ra, không phải chỗ ghi chú công việc.

### 29/11/2026 — KIỂM TOÁN MÃ TĂNG CƯỜNG: hai confound, phải rút lại Phát hiện 2

Reviewer #3 mục 10 yêu cầu loại trừ lỗi cài đặt TRƯỚC khi quy 22 điểm cho
backbone đóng băng. Đọc lại mã trả lời được **ba trong bốn câu, không cần GPU**.

**1. Heatmap CÓ biến hình cùng ảnh.** `apply_affine_pts(M, pts)` dùng đúng `M`.
Nhưng `raddino_extract2.py:189` **loại** nốt bị đẩy ra ngoài khung, còn
`raddino_finetune.py` thì **giữ**. Hai pipeline khác nhau.

**2. HAI KÊNH NHẬN NHIỄU CƯỜNG ĐỘ KHÁC NHAU — lỗi thật.** `build_rgb` gọi
`photometric(g, rng, …)` rồi `photometric(b, rng, …)` trên CÙNG một `rng` đã
chạy tiếp. Mỗi lần rút 3 số → kênh 1 lấy số 1–3, kênh 2 lấy số 4–6. Kênh 2 lẽ
ra là bản khử xương của kênh 1, quan hệ đó bị phá. Trong `raddino_finetune.py`
thì ngược lại: photometric chỉ áp cho `g`, `b` không được áp gì. Border mode
cũng khác (REPLICATE so với REFLECT101).

**3. NHÁNH TĂNG CƯỜNG CHẠY 8 LẦN SỐ BƯỚC.** `train_head` lặp qua TOÀN BỘ
`stems × variants`, còn `CosineAnnealingLR(T_max=epochs)` bước theo *epoch*.
Không tăng cường ~1.680 bước, có tăng cường ~13.320 bước, trên cùng đường
cosine.

**Hệ quả:** −22,1 điểm **không còn quy được** cho "backbone không thích nghi".
Nhưng tỉ lệ 8× là GIỐNG NHAU ở cả hai dòng Bảng 11, nên nó KHÔNG giải thích
được cú sụp từ 22,1 xuống 3,1. Lỗi kênh thì khác nhau giữa hai pipeline nên
vẫn sống sót vào so sánh liên dòng. Giữ phép đo, bỏ cơ chế.

**ĐIỂM AN ỦI ĐÃ KIỂM:** nhánh không tăng cường dùng `--max-variants 1`, chỉ
biến thể `v0`, mà `v0` có `first=True` nên KHÔNG chạy photometric lần nào.
Vậy **phát hiện khử xương +2,9 không bị ảnh hưởng.**

### 29/11/2026 — HỒI QUY VinDr ĐÃ CHẠY TỪ 28/11 MÀ CHƯA HỀ VIẾT VÀO BÀI

`runs/vindr_regression.json` có sẵn, CLAUDE.md đã ghi kết quả, nhưng `main.tex`
**không có một dòng nào** về nó. Suýt gửi thư phản hồi khai là "đã thêm vào
Mục 4.14" trong khi mục đó không tồn tại.

**Quy tắc:** trước khi viết thư phản hồi, grep từng khẳng định "đã sửa" vào
chính file PDF đã biên dịch. Tôi kiểm 49 khẳng định bằng script; 1 cái sai.
Chạy xong một phân tích KHÔNG có nghĩa là nó đã vào bản thảo.

### 29/11/2026 — Bảng chéo VinDr: tính lại thì nghịch lý tự tan

`vindr_crosstab_ci.py` (mới, CPU). Khoảng tin cậy cho từng ô, **biên tertile
cũng tính lại trong từng lần bootstrap** vì chúng là hàm của mẫu.

Ô n=16: **18,8% [0,0; 43,8]** — đúng như reviewer cảnh báo, vô dụng.

Và "điểm nghịch lý" mà bản cũ đem ra bàn (nốt lớn 2 bác sĩ không được phát hiện
nhiều hơn nốt lớn 1 bác sĩ) hoá ra là **27,6% so với 29,1%, chênh 1,5 điểm**,
hai khoảng chồng gần hết. Không cần giải thích gì. Bản cũ dùng biên tertile
khác (26px) nên con số trông nghịch lý hơn thực tế.

### 29/11/2026 — Số bảng dịch chuyển, tiêu đề mục nói điều bài không còn nói

Sau khi thêm 4 mục và 4 bảng, mọi số bảng lệch. Ba tiêu đề mục con vẫn khẳng
định điều đã rút lại:
- 4.5 "The Effect Is Not Demonstrable on a Second Architecture" → đã rút lại
- 4.9 "...Not Stable Across Protocols" → đã bỏ khung giao thức
- 4.11 "Unfreezing...Removes Most of the Penalty" → test bị confound

**Quy tắc:** khi rút lại một kết luận, tiêu đề mục là chỗ dễ sót nhất. Và thư
phản hồi phải có BẢNG ĐỐI CHIẾU số bảng cũ/mới, nếu không người phản biện tra
số họ đã trích sẽ ra bảng khác.

### 29/11/2026 — Chẩn đoán cho Reviewer #4 (thay vì chỉ nói "bạn sai")

`pdftotext` trên chính PDF của ta cho thấy math mode xuất **U+2212 MINUS SIGN**
(110 lần) thay vì hyphen ASCII, và **U+2206 INCREMENT** (10 lần) thay vì U+0394
GREEK CAPITAL DELTA. Bất kỳ đường đọc nào chuẩn hoá hoặc lược bỏ code point lạ
sẽ làm hỏng ĐÚNG phần ký hiệu bị báo lỗi, trong khi glyph vẽ ra vẫn đúng.

Đây là lý do khả dĩ cho việc BA người đọc độc lập báo cùng một lỗi ở cùng một
vùng. Thư phản hồi nêu chẩn đoán này kèm đề nghị thay Δ bằng chữ "difference"
trong tiêu đề bảng nếu ban biên tập muốn.

### 29/11/2026 — Máy chủ MẤT KẾT NỐI, `resnetrun2.sh` gần như chắc chắn chết

22:35 ngày 28/11: cổng 2222 còn nhận TCP nhưng reset trước banner → Windows còn
sống, WSL2 đã tắt. Từ 23:51: `Operation timed out`, mất hẳn TCP → máy tắt hoặc
rời mạng. `resnetrun2.sh` phóng 20:26, nên chạy được nhiều nhất ~2 giờ trong
kế hoạch ~20 giờ.

**Trước khi chạy lại:** tắt chế độ ngủ của Windows (laptop idle là WSL2 treo
theo), và thêm vào `/etc/wsl.conf` trên máy đó:
```
[boot]
systemd=true
```

### 29/11/2026 — TUYÊN BỐ ĐẠO ĐỨC VÀ GIẤY PHÉP: tra được, và có một vấn đề thật

Tra trực tiếp từng trang (browser pane, vì Kaggle cần JavaScript):

| Bộ | Đường ta dùng | Giấy phép HIỂN THỊ |
|---|---|---|
| JSRT ảnh + nhãn subtlety | Kaggle `raddar/nodules-in-chest-xrays-jsrt` | **Unknown** |
| BSE-JSRT (241 cặp) | Kaggle `hmchuong/xray-bone-shadow-supression` | **CC0: Public Domain** |
| VinDr-CXR | thi VinBigData, qua bản PNG resize | **Unknown** + "use constitutes acceptance of the competition rules" |
| VinDr trên PhysioNet (KHÔNG dùng) | — | PhysioNet Credentialed Health Data License 1.5.0, cần credential + CITI + DUA |

**VẤN ĐỀ THẬT:** nhãn CC0 do **người phân phối lại** gán, mà họ không tạo ra
ảnh gốc lẫn bản khử xương. Không được coi đó là giấy phép chi phối. Bài nay nêu
thẳng và lấy điều khoản của Shiraishi 2000 + Juhász 2010 làm cái chi phối.

**Phát hiện thêm:** trang database tiếng Anh của JSRT (`db.jsrt.or.jp/eng.php`)
hiện **404**, root **403**, HTTPS sai certificate. Site còn nhưng không phục vụ.
Đó là lý do phải đi đường Kaggle. Đã ghi vào bài như một sự thật kiểm được.

**Và nhãn JSRT cũng qua Kaggle** (`raddar/nodules-in-chest-xrays-jsrt`) — đường
thứ ba mà ghi chép cũ chưa khai. Tìm ra nhờ grep `src/parse_jsrt_labels.py:4`.

**BẢN ẨN DANH KHÔNG CHỨA Declarations** (`\ifdefined\blind\else`), nên người
phản biện sẽ KHÔNG thấy tuyên bố này. Phải trích nguyên văn vào thư phản hồi.

### 29/11/2026 — Pass nén: đo trước khi cắt

Mục nhỏ 13 phê văn phong hùng biện + trùng lặp. Cách làm:

1. **Đo trùng lặp bằng máy** thay vì đoán: quét cụm 9 từ lặp lại trong PDF.
   Ra **3 chỗ trùng thật** (giải thích backbone đóng băng, câu khoảng chính xác,
   câu về trung bình hạt giống). Còn lại là boilerplate trong chú thích bảng —
   giữ, để chú thích đứng độc lập được.
2. Cắt 14 câu tự quy chiếu, kể cả tic "worth stating/recording" (5 lần).
3. Viết lại Discussion 1.617→1.364 từ, Conclusion 587→431.

**Bẫy đã mắc:** sửa chỗ trùng #2 bằng cách chép câu Clopper-Pearson từ
`sec:floor` xuống Conclusion → **tạo ra trùng lặp mới**. Phải chạy lại máy đo
sau mỗi lần sửa, không tin vào việc "đã cắt rồi".

**Số liệu trung thực để nói với ban biên tập:** bài 32 trang so với 25 lúc nộp.
Nén thu lại được 1 trang; không bù được 7 trang nội dung reviewer yêu cầu.
Không được giả vờ đã "làm ngắn bài".

**Lỗi tìm thấy trong Recommendation 4:** vẫn dùng lập luận đa so sánh đã XOÁ
("only one of the two survived multiplicity adjustment"). Khi xoá một lập luận,
phải quét cả danh mục khuyến nghị và tiêu đề mục, không chỉ phần Results.

### Quy tắc: `\ref` trong declarations.tex sẽ in ra "??" ở trang bìa rời

`declarations.tex` dùng chung cho `main.tex` và `title_page.tex`. File thứ hai
biên dịch độc lập nên KHÔNG có nhãn của bài. Tôi viết `Section~\ref{sec:external}`
→ trang bìa in ra "Section ??". Trong `declarations.tex` chỉ được tham chiếu
bằng lời ("the external-validation section"), không bằng `\ref`.

### 29/11/2026 — ĐỔI TIÊU ĐỀ (chốt)

Cũ: *Subtlety-Stratified Evaluation of Nodule Detection in Chest Radiographs:
Aggregate Gains Replicate, Their Stratified Attribution Does Not*

Mới: **Bone Suppression for Nodule Detection in Chest Radiographs: A
Reproducible Aggregate Gain with No Stable Stratified Attribution**

Lý do đổi cả hai nửa:
- "Replicate" — 10-fold và bỏ-một trên CÙNG 247 ảnh không phải tái lập độc lập
  (Reviewer #3 mục 5). Bài đã đổi hết sang "holds under both protocols".
- "Their Stratified Attribution Does Not" — hàm ý hai cách quy kết mâu thuẫn
  nhau. Bài đã bỏ khung đó; bất ổn tái hiện trong MỘT giao thức chỉ do đổi hạt
  giống. "No Stable" mới khớp.
- Tiêu đề cũ KHÔNG nhắc khử xương → không tìm ra được bằng từ khoá, dù đó
  chính là can thiệp bài đo.

Bản Việt: *Khử xương trong phát hiện nốt phổi trên X-quang ngực: mức cải thiện
tổng thể lặp lại được, nhưng không có cách quy kết vững theo nhóm độ khó thấy*

**TIÊU ĐỀ IN RA LẤY TỪ METADATA EDITORIAL MANAGER, KHÔNG LẤY TỪ `.tex`** — y
như dòng tác giả. Phải sửa ở cả hai nơi. Trên máy nằm ở 3 file:
`paper/main.tex`, `paper/title_page.tex` (tiêu đề BA DÒNG, dễ sót dòng), và
`paper/main_vi.tex`.

### 29/11/2026 — LẠI VI PHẠM QUY ƯỚC `\,` TRONG KHOẢNG TIN CẬY

27 chỗ. Cổng kiểm số 6 của `make_submission.sh` bắt được:
```
grep -cE '\$\[[^]]*[0-9][,;] ?[+-]'
```
Phải viết `$[+0.7,\,+5.1]$`, KHÔNG được `$[+0.7, +5.1]$`. Lý do: dấu phẩy math
của Computer Modern bị công cụ trích xuất đọc nhầm thành dấu thập phân — đây
chính là cái Reviewer #4 báo và vòng ngoài gọi là "Fatal Flaw".

**Quy tắc:** sau MỌI lần viết thêm đoạn có khoảng tin cậy, chạy
`./make_submission.sh` chứ đừng tự kiểm bằng mắt. Tôi tự kiểm overfull ở ngưỡng
20pt trong khi cổng đặt 15pt, và bỏ sót hoàn toàn cổng `\,`.

### 29/11/2026 — Hai thứ gói nộp CHƯA có, phải làm tay

1. **`submission/cover_letter.pdf` là thư của lần nộp ĐẦU (16/09)** — không
   được tải lên cho bản sửa. Thư mới ở `paper/cover_letter_revision.md`, còn
   `[DATE]` và `[AUTHORS]` phải điền. Nhớ bài học: KHÔNG tải thư lên dưới dạng
   Supplementary Material, dùng ô nhập thư riêng.
2. **Bản tiếng Việt tụt lại 11 trang** (21 so với 32). Nó chưa có 4 mục mới, và
   mục `sec:kientruc-vi` vẫn mang tiêu đề khẳng định điều bản Anh đã rút lại.
   Nếu còn dùng bản Việt thì phải đồng bộ.

### 29/11/2026 — ĐỒNG BỘ BẢN TIẾNG VIỆT (21 → 32 trang, khớp bản Anh)

Bản Việt về cơ bản vẫn là bài TRƯỚC khi sửa. Đã đồng bộ toàn bộ.

**Xoá cái đã sai:**
- `tab:daso-vi` (bảng đa so sánh) + toàn bộ lập luận dựa vào nó, và 3 chỗ tham
  chiếu tới nó (Methods, Hạn chế, trong mục bất ổn định)
- 5 tiêu đề mục con khẳng định điều đã rút lại: `sec:kientruc-vi`,
  `sec:batondinh-vi`, `sec:tangcuong-vi`, `sec:tinhchinh-vi`, `sec:san-vi`
- "khoảng bốn điểm CPM", "nhiễu khởi tạo", "tái lập được dưới bỏ-một",
  "lời giải thích đứng vững", "chỉ một cách sống sót"

**Thêm cái còn thiếu** (7 mục/bảng mới):
- `sec:caidat-vi` Chi tiết cài đặt — gồm tăng cường, U-Net, hạt giống kiểm soát
  gì, conv1 hai kênh, cách tính p-value
- `sec:haitang-vi` + `tab:haitang-vi` bootstrap hai tầng
- `sec:roeri-vi` + `tab:roeri-vi` thí nghiệm rò rỉ
- `sec:kiemtoan-vi` kiểm toán mã tăng cường
- `sec:minhhoa-vi` Một minh hoạ, không kèm suy luận
- `tab:hatgiong-vi` hiệu số theo từng hạt giống
- `tab:dibiet-vi` dị biệt hai giao thức kèm khoảng cho CẢ HAI
- `tab:tangcuong-vi` đủ 5 mức
- `tab:hoiquy-vi` hồi quy VinDr; `tab:ngoaicheo-vi` tính lại có khoảng từng ô
- Khai báo: đạo đức mở rộng + mục Sử dụng dữ liệu và giấy phép

**Bẫy riêng của bản Việt:**
1. **Quy ước khoảng là `$[+0{,\,}7;\,+5{,\,}1]$`** — dấu thập phân `{,\,}` và
   dấu phân cách là **chấm phẩy**, không phải phẩy. Khác bản Anh.
2. **Nhãn dùng hậu tố `-vi`** và tên tiếng Việt (`sec:kientruc-vi`). Chép nhãn
   từ bản Anh sang là tham chiếu treo.
3. **`main_vi.tex` cần `xelatex`**, không phải pdflatex (dùng `fontspec`).
   Tôi chạy pdflatex, nó lỗi fontspec, PDF cũ còn nguyên → tưởng đã dựng xong
   mà thực ra đang đọc bản cũ. `make_submission.sh` dòng 56 đã dùng xelatex.
4. **`main_vi.tex` có mục Khai báo RIÊNG**, không `\input{declarations.tex}`.
   Sửa declarations.tex không ảnh hưởng bản Việt.
5. **Cổng "float mồ côi"** chỉ kiểm `tab|fig|eq`, không kiểm `sec`. Nhưng bảng
   mới mà không ai `\ref` tới là hỏng cổng — phải chèn tham chiếu trong thân.

Kết quả: main 32 trang, main_vi 32, title_page 3, main_blinded 30. MỌI CỔNG ĐẠT.

### 04/12/2026 — VIỆC 3 XONG: kênh khử xương KHÔNG mang lại gì ra ngoài tập

Trả lời mục 11(d) của Reviewer #3. Head thứ hai train trên cùng 247 ảnh JSRT,
kênh 2 thay bằng bản lặp kênh 1, rồi áp cho cùng nhóm ngoài.

| Nới biên | 3 kênh lặp | + khử xương | Hiệu |
|---|---|---|---|
| 14 px (khớp) | 15,9 | 15,7 | — |
| 21 px | 16,5 | 16,5 | **+0,0 [−0,9; +0,8]**, p=0,99 |

Mọi điểm vận hành từ 0,125 tới 4,0 FP/ảnh đều có khoảng chứa 0.

**Đối lập đáng giá cho bài:** cùng kênh đó đáng **+2,9 [+0,7; +5,1]** nội bộ,
lặp lại qua 5 hạt giống và cả hai giao thức, sống sót phép đối chứng rò rỉ — mà
ra ngoài thì **0,0**. Mức sụt ngoại KHÔNG phải tạo tác của việc mang theo kênh
lệch miền, vì bỏ kênh đi không lấy lại được gì.

Đã viết vào `sec:external` (bảng `tab:extchannel`), Discussion, abstract, và
bản Việt (`tab:kenhngoai-vi`).

**Cách tạo đặc trưng phẳng cho đối chứng này:**
```
python raddino_extract2.py --variants 1 --bs-dir /khong-ton-tai \
       --out-dir features_plain_v0
python raddino_export_head.py --feat-dir features_plain_v0 \
       --out checkpoints/raddino_head_plain.pt
python external_vindr.py --head checkpoints/raddino_head_plain.pt \
       --bs-ckpt "" --margin 21 --tag plain_m21
```
Dùng `extract2` chứ không dùng `features_raddino` có sẵn: thư mục đó đặt tên
`STEM.npy`, thiếu `coords.json` nên `raddino_export_head.py` không đọc được.
Và đi qua `extract2` thì **cùng đường mã với nhánh khử xương**, chỉ khác kênh 2
(`use_bs = os.path.isdir(bs_dir)` → False → `b = g`). Tương phản có kiểm soát thật.
`--bs-ckpt ""` tắt khử xương ở external (`gen_bone_suppressed` trả về `u8`).
Đã thêm `--feat-dir` và `--out` cho `raddino_export_head.py`.

### 04/12/2026 — BA CÁI BẪY GẶP TRONG HÔM NAY

**1. `raddino_export_head.py` CHỈ dùng biến thể v0.** Dòng
`keys = [f"{s}_v0" for s in stems]` — "chỉ bản gốc, không tăng cường", bất kể
thư mục đặc trưng là `features_aug` (8 biến thể) hay không. Tôi đã lo rằng head
ngoại gốc được train CÓ tăng cường, tức lẫn với hình phạt 22 điểm. **Không
phải.** Cả hai head ngoại đều không tăng cường → so sánh sạch. Phải kiểm mã
trước khi lo.

**2. `src/dataset.py:65` có FALLBACK ÂM THẦM.** Thiếu ảnh khử xương thì
`img_bs = img.copy()` — lặp kênh gốc rồi train tiếp, không lỗi không cảnh báo.
Nếu `images_bs/` rỗng thì nhánh "khử xương" sẽ âm thầm thành nhánh 2-kênh-lặp và
phép so sánh đo được **số không**. Trước mỗi lần chạy nhánh 2 kênh phải kiểm:
đủ 247 file, khớp tên, và không cặp nào `np.array_equal`. Đã kiểm 04/12: 247/247,
0 thiếu, 0 cặp giống hệt, chênh lệch 0,61–1,46 mức xám.

**3. `images_bs` nằm ở `data/jsrt/processed/images_bs/`**, KHÔNG phải
`data/jsrt/images_bs/`. Tôi tra sai chỗ rồi tưởng nó rỗng và suýt kết luận phải
sinh lại. Đọc `processed_dir` từ config thay vì đoán đường dẫn.

**4. Cổng kiểm của chính tôi dò sai tên file.** `--tag plain_m14` sinh ra
`runs/scores_plain_m14.json`, nhưng tôi dò `runs/scores_vindr_plain_m14.json`
nên script báo "### HONG" trong khi lần chạy đã THÀNH CÔNG. Cổng kiểm phải khớp
đúng ngữ nghĩa tag của script, nếu không nó tạo báo động giả — và lần sau sẽ bị
bỏ qua thật.

### 04/12/2026 — Vận hành máy chủ

IP đổi `.66` → `.74` (DHCP; máy đã khởi động lại). Triệu chứng khi WSL2 chưa bật
ssh: **cổng 2222 nhận TCP nhưng reset trước banner** — Windows còn sống và vẫn
forward cổng, nhưng phía sau không có sshd. Lệnh bật:
```
wsl -l -v
wsl -d Ubuntu -u root service ssh start
```
Nếu bật rồi vẫn không vào được: `netsh interface portproxy show v4tov4`, so
`connectaddress` với `wsl hostname -I` (WSL2 nhận IP nội bộ mới mỗi lần khởi
động lại).

**SSH giới hạn số lần thử rất gắt** — gọi liên tiếp là `Permission denied`. Đã
viết helper `/tmp/cxr/rs` tự chèn PATH conda, tự thử lại 6 lần cách nhau 15s.
Mọi lệnh trên máy chủ nên đi qua nó.

### Đang chạy: `resnetrun2.sh` (phóng 13:15 ngày 04/12)

10 lần chạy, ~20 giờ. Kiểm trước khi phóng: hai config khác ĐÚNG một yếu tố
(`in_channels` 1 so với 2; CBAM tắt cả hai; amp false; cùng checkpoint NIH;
120 epoch), `images_bs` đủ và khác ảnh gốc thật, `model.py` có bản sửa.
Theo dõi bằng `~/RESNET2_DONE` và `pgrep -cf resnetrun2.sh`.

### 05/12/2026 — WINDOWS UPDATE NGẮT `resnetrun2.sh` lúc ~05:00, đã tiếp tục

Phóng 13:15 ngày 04/12 (thực tế vòng chạy bắt đầu 13:39:45), chạy **15 giờ 20**
rồi Windows tự khởi động lại để update. Chữ ký nhận biết giống lần 29/11: cổng
2222 **nhận TCP nhưng `Connection timed out during banner exchange`** — Windows
còn sống và vẫn forward cổng, phía sau không còn sshd.

Lời khuyên "tắt chế độ ngủ" của tôi hôm 04/12 **không đúng nguyên nhân**. Phải
hoãn luôn Windows Update (Settings → Windows Update → Pause 5 tuần) khi có job
dài. Ngủ và update là hai nguồn chết khác nhau.

**Giữ được 6/10 lần chạy** (`scores_resnet2_{base,bs}_s{0,1,2}.json`), mất 9
fold dở của `base_s3`.

| Hạt | Cơ sở | + khử xương | Hiệu | *(bản lỗi cũ)* |
|---|---|---|---|---|
| 0 | 31,1 | 29,7 | −1,4 | *+4,0* |
| 1 | 26,7 | 32,6 | +5,9 | *+1,8* |
| 2 | 32,8 | 34,6 | +1,8 | *−4,4* |

Biên độ hiệu số 7,3 điểm ở n=3 — **không diễn giải**, chờ đủ 5 hạt và bootstrap
gộp. Thứ tự từng hạt KHÔNG khớp bản lỗi, đúng như mong đợi: dòng RNG đã đổi và
nhánh `bs` nay nhận conv1 NIH trải 2 kênh.

**`resnetrun3.sh` (mới) — khác `resnetrun2.sh` đúng một điểm: ngữ nghĩa cổng
chặn pickle.** Bản cũ kiểm pickle ở MỌI thư mục nên nay tự từ chối (6 thư mục
đã xong đều có 10 pickle). Nhưng pickle của lần chạy ĐÃ XONG là vô hại: vòng lặp
bỏ qua lần đó theo `scores_*.json`, không vào lại thư mục ấy. Pickle chỉ nguy
hiểm ở lần chạy SẮP THỰC HIỆN. Cổng mới chỉ kiểm thư mục của lần chưa có scores.

**Xoá 9 fold của `base_s3` thay vì resume**, dù `src/train.py:152` cho phép.
`set_seed()` gọi MỘT LẦN trước vòng fold nên dòng ngẫu nhiên chạy xuyên các fold;
resume giữa đường thì fold 10 nằm ở vị trí RNG của fold 1 trong một tiến trình
mới, khác hẳn `bs_s3` chạy liên mạch. Tiết kiệm 2 giờ nhưng đổi lấy một fold
không bắt cặp trên 25 ảnh rồi phải khai trong thư phản hồi — không đáng.

Phóng lại 07:44:22 ngày 05/12, còn 4 lần chạy, dự kiến xong ~16:40.

### 05/12/2026 — VIỆC 1 XONG: 5 HẠT GIỐNG ResNet ĐÃ SỬA LỖI. KẾT LUẬN **KHÔNG ĐỔI**

Xong 16:41 (phóng lại 07:44, tổng cả hai chặng ~24 giờ máy).

| Hạt | Cơ sở | + khử xương | Hiệu | KTC 95% | p | *(bản lỗi)* |
|---|---|---|---|---|---|---|
| 0 | 31,1 | 29,7 | −1,4 | [−6,9; +4,1] | 0,644 | *+4,0* |
| 1 | 26,7 | 32,6 | **+5,8** | **[+0,4; +11,7]** | **0,036** | *+1,8* |
| 2 | 32,8 | 34,6 | +1,8 | [−4,7; +8,2] | 0,603 | *−4,4* |
| 3 | 36,1 | 34,2 | −1,9 | [−8,3; +4,3] | 0,586 | *+4,2* |
| 4 | 34,1 | 28,9 | −5,2 | [−11,8; +1,1] | 0,119 | *−2,2* |
| **TB ± đlc** | **32,2 ± 3,6** | **32,0 ± 2,6** | **−0,2 ± 4,2** | | | *+0,7 ± 3,8* |

Bootstrap gộp theo ảnh: **−0,2 [−2,8; +2,5], p = 0,911.** Dương ở 2/5.
Bản lỗi cho +0,7 [−2,4; +3,9], p = 0,651, dương 3/5.

**Hai điều rút ra, và chúng chỉ hai hướng khác nhau.**

**1. Chẩn đoán của Reviewer #3 ĐÚNG về cơ chế.** Tương quan hai nhánh dịch
**−0,75 → +0,09**, và đlc hiệu số 4,20 nay nằm **DƯỚI** căn tổng bình phương
hai nhánh (4,40) — đúng như một cặp không tương quan âm buộc phải thế. Dị
thường số học từng khiến đi kiểm toán đã mất. Nhưng +0,09 ở n=5 cũng không
phân biệt được với 0, và còn xa +0,66 của RAD-DINO (backbone đóng băng để lại
ít phần mạng tự do lệch nhau hơn).

**2. Kết quả rỗng SỐNG SÓT, và tôi đã đoán SAI chiều.** Thư phản hồi bản trước
tôi viết "chiều của khiếm khuyết nghĩa là tương phản đã sửa, nếu có gì, sẽ CÓ
LỢI HƠN cho khử xương". Sai: chữa thiên lệch vốn bất lợi cho nhánh khử xương
làm ước lượng điểm dịch **+0,7 → −0,2**. Đã tự khai trong thư thay vì để nguyên
lời đoán cũ trong hồ sơ trao đổi.

**→ Kết luận "khử xương không chứng minh được trên kiến trúc thứ hai" ĐƯỢC PHỤC
HỒI** trên bằng chứng có hiệu lực. Mục `sec:arch` đổi tên thành "A Second
Architecture: Two Code Defects, and the Corrected Contrast" (vẫn là 4.5, Bảng 4
— số không dịch).

**ĐÍNH CHÍNH SỐ n:** tôi tưởng đlc 3,84 bị thổi phồng do mất bắt cặp nên n≈14
là ước lượng quá cao. **Ngược lại.** Bắt cặp đúng cách KHÔNG làm độ phân tán
nhỏ lại: đlc hiệu số là **4,2**, cao hơn 3,84, vì tương quan chỉ +0,09. Công
thức cho **n ≈ 16**, không phải 14. Năm hạt giống chỉ bằng ~1/3 nhu cầu.
Luận điểm "định ngân sách hạt theo hiệu ứng muốn tìm chứ không theo nhiễu của
nhánh đang tìm" nay MẠNH HƠN trước.

Số dao động giữa các lần chạy phải dùng bản ĐÃ SỬA: nhánh cơ sở ResNet
**đlc 3,6, biên độ 9,4** (trước ghi 2,6 và 5,7); nhánh khử xương 2,6.
Biên độ hiệu số 11,1 điểm — gấp ~4 lần hiệu ứng đang tìm.

Đã viết vào: `sec:arch` + `tab:arch` (có panel dưới cho bản bị thay thế),
`sec:noise`, tóm tắt, danh mục đóng góp, Thảo luận ("What our own code cost
us"), Hạn chế, Kết luận; bản Việt đồng bộ đủ 7 chỗ tương ứng. Thư phản hồi:
mục 3, mục 4, bảng tồn đọng, dòng tiêu đề mục.
**main 34 trang, main_vi 34 trang, MỌI CỔNG ĐẠT.**

**Bản Việt còn sót một lỗi từ 29/11 nay mới bắt được:** mục `sec:nhieu-vi` vẫn
còn câu "Bốn điểm dao động chỉ do khởi tạo" — đúng cụm mà bản Anh đã bỏ ở năm
chỗ. Đồng bộ bản Việt lần trước chỉ quét các mục mới thêm, không quét các mục
CŨ chứa cụm đã bị cấm. Quy tắc: sau khi bỏ một cách gọi tên, phải grep cụm đó
trên CẢ HAI bản, không chỉ bản vừa sửa.

### 05/12/2026 — VIỆC 2 XONG: QUÉT DUNG SAI TRÚNG. HIỆU ỨNG CHÍNH KHÔNG PHỤ THUỘC DUNG SAI

Trả lời mục 9 của Reviewer #3. Chạy lại đủ 10 cấu hình (5 hạt × 2 nhánh) với
`--dump-geom` (tag `tol*`, KHÔNG ghi đè file của bài), rồi ghép lại ở 5 dung sai.
`tolrun.sh` phóng 17:57, xong 19:26 (87 phút, ~53 giây/fold).

| Dung sai | Trung vị | A (3 kênh) | B (+khử xương) | Hiệu | KTC 95% | p |
|---|---|---|---|---|---|---|
| cố định 15mm *(của bài)* | 15,0 | 39,7 ± 0,7 | 43,2 ± 1,1 | **+3,5** | [+1,2; +5,8] | 0,002 |
| cố định 7,5mm | 7,5 | 36,4 ± 1,0 | 39,4 ± 1,7 | **+3,0** | [+0,9; +5,1] | 0,005 |
| bán kính+0 | 7,5 | 38,2 ± 1,2 | 41,1 ± 0,7 | **+2,9** | [+0,7; +5,0] | 0,008 |
| bán kính+5 | 12,5 | 39,8 ± 0,8 | 43,3 ± 1,1 | **+3,5** | [+1,2; +5,8] | 0,001 |
| bán kính+10 | 17,5 | 40,3 ± 0,7 | 43,8 ± 0,7 | **+3,4** | [+1,2; +5,8] | 0,003 |

Thắt dung sai làm mất hiệu năng TUYỆT ĐỐI (B: 43,2 → 39,4; tỉ lệ nốt có đỉnh
trong dung sai 68% → 58%) nhưng **HIỆU SỐ không theo**: giữ trong +2,9…+3,5,
mọi khoảng không chứa 0. **Mức tăng không phải tạo tác của bán kính ghép rộng.**

**Reviewer đoán ĐÚNG về phần phân tầng.** Ở 7,5mm gradient gần như biến mất:
+0,8 / +0,7 / +0,0 / +6,8 / +3,3 (mức 1→5), so với −0,8 / +2,8 / +3,2 / +5,8 /
+5,0 ở 15mm. Mức 4 là nhóm duy nhất có khoảng loại 0 ở 4/5 dung sai, và ở
bán kính+0 nó chạm đúng 0 (+5,3 [+0,0; +12,1], p=0,056). Cùng kết luận với
`sec:unstable` nhưng đến bằng đường khác: đổi QUY TẮC GHÉP cũng đủ phá cách quy
kết theo nhóm.

**MÁY DỰNG LẠI KHÔNG TÁI LẬP TỪNG LẦN CHẠY — phải khai trong bài.** Dòng 15mm
mới cho +3,5 còn bài công bố +2,9 cho CÙNG cấu hình. Không phải lỗi: CUDA khác
phiên bản, CPM từng hạt dịch tới ~2 điểm, trung bình 5 hạt ổn định tới vài phần
mười. Bằng chứng đã có sẵn từ 28/11 (nhánh `thay` 43,6/45,9/41,9/41,8/42,9 so
với `unet` gốc 42,1/44,8/42,0/42,9/44,7). Vì vậy Bảng 7 có dòng 15mm RIÊNG —
đem 7,5mm mới so 15mm cũ là trộn hai nguồn phương sai, đúng lỗi bài đang phê.

**BÀI HỌC: CỔNG KIỂM ĐẶT SAI BẢN CHẤT, HAI LẦN TRONG MỘT VIỆC.**
1. Tôi đặt cổng "chạy lại phải ra đúng CPM đã lưu". Bất khả trên máy đã dựng
   lại — và dữ kiện chứng minh điều đó đã nằm trong chính file này từ 28/11.
   Cổng đúng là **tương đương MÃ**: mã khớp lại của tôi có tái lập đúng phần
   đã khớp trong chính file đó không. ĐẠT ở 10/10 file: CPM trùng tới 6 chữ số
   thập phân, cả 6 ngưỡng FP trùng khít.
2. Cổng tương đương đầu tiên so **độ dài danh sách FP** → báo "cả 247 ảnh khác
   nhau", nhưng đó chỉ là tạo tác của việc cắt còn 64 đỉnh/ảnh (file gốc lưu
   ~29.000 FP). Đo ở mức CHỈ SỐ thì khít. Phần bị cắt nằm dưới mọi ngưỡng.

Quy tắc: cổng kiểm phải so thứ mà kết luận PHỤ THUỘC VÀO (chỉ số, ngưỡng),
không so thứ dễ đếm (độ dài danh sách, bit-chính-xác).

Đã viết vào `sec:tol` + `tab:tol` (mục 4.8, Bảng 7), Methods, abstract, danh
mục đóng góp, đoạn tái lập; bản Việt `sec:dungsai-vi` + `tab:dungsai-vi`.
Thư phản hồi mục 9: OUTSTANDING → Done, kèm khai báo chênh 0,6 điểm.
**main 35 trang, main_vi 35 trang, MỌI CỔNG ĐẠT.**

**Bảng đối chiếu số bảng trong thư phản hồi ĐÃ SAI TRƯỚC LƯỢT NÀY** — nó chưa
tính `tab:extchannel` thêm hôm 04/12. Nay dựng lại từ `main.aux` + bản đã nộp
(`git show 13ddaef:paper/main.tex`) chứ không đếm tay. Bảng đã nộp có 12 bảng,
nay 17. Quy tắc: mỗi lần thêm/xoá bảng, DỰNG LẠI bảng đối chiếu từ aux, đừng
sửa từng dòng.

**Script mới (đều trên máy chủ, đều CPU trừ phần chạy lại):**
`jsrt_tolerance.py` (ghép lại ở dung sai khác, xuất file điểm ĐÚNG ĐỊNH DẠNG
chuẩn nên mọi thống kê vẫn đi qua `bootstrap_ci.py`/`seed_pooled_ci.py` đã
kiểm toán; có `--check-reproduces`), `tolrun.sh` (10 lần chạy + cổng tương
đương 10 file + quét 5 dung sai). `raddino_train2/3.py` thêm `--dump-geom`
(mặc định TẮT) lưu 64 đỉnh mạnh nhất + hình học nốt; bản gốc ở `*.pregeom`.

### 05/12/2026 — VIỆC 4: MÃ ĐÃ VIẾT VÀ KIỂM, ĐANG CHẠY (phóng 22:44)

Trả lời mục 10 của Reviewer #3. Mục tiêu: chạy lại tương phản tăng cường sau khi
sửa hai confound, và TÁCH tăng cường hình học khỏi tăng cường cường độ.

**Ba bản sửa, mỗi bản có ĐỐI CHỨNG tái hiện cơ chế cũ (`test_aug_fix.py`, CPU):**

1. **Hai kênh nhận tham số quang hoc khác nhau.** Tách `photometric` thành
   `draw_photometric` (rút tham số) + `apply_photometric` (áp). Cờ
   `--shared-photometric`. Đối chứng: đường cũ cho kênh 1 `[4,5,6,7]`, kênh 2
   `[0,0,0,0]` từ CÙNG một ảnh vào; bản sửa cho hai kênh giống nhau, **và trùng
   khớp đường cũ ở kênh THỨ NHẤT** — nên bản sửa không đổi phân bố, chỉ đồng bộ.
2. **Ngân sách bước lệch 8 lần.** Cờ `--variant-sampling {all,one}` trong
   `raddino_train3.py`. `one` = một biến thể mỗi ảnh mỗi epoch → **1.680 bước,
   bằng đúng nhánh không tăng cường**; `all` = 13.320 bước (7,93 lần; không
   đúng 8,00 vì làm tròn theo lô). `all` giữ **nguyên ngữ nghĩa cũ**, kể cả việc
   xáo TẠI CHỖ trên cùng một list (xáo bản copy sẽ cho dãy ngẫu nhiên khác).
3. **Tách chế độ:** `--aug-mode {both,geom,intensity}`. `intensity` vẫn RÚT tham
   số affine rồi mới bỏ hình học đi, nên **both = geom + intensity trên CÙNG bộ
   tham số** thay vì ba dòng ngẫu nhiên khác nhau.

**MỘT CONFOUND HOÁ RA KHÔNG TỒN TẠI — đo được, không phải suy đoán.** Lỗi "nốt
bị đẩy ra ngoài khung thì bị rót" (khác biệt giữa `extract2` và `finetune`):
`features_aug/coords.json` cho **0/1232 mục tiêu bị rót**. Lý do: nốt gần ria
nhất cách ria **59,5 px**, dịch chuyển lớn nhất của phép affine là **58,9 px**.
Vượt đúng **0,6 px**. Nên đây là chênh lệch TIỀM ẨN giữa hai pipeline, không
phải confound cho các lần chạy đã báo cáo — nhưng nó cách chỗ phát tác một
vị trí nốt. Phải nêu cả hai nửa.

**Năm nhánh × 5 hạt giống = 25 lần chạy** (`augrun.sh`):

| tag | đặc trưng | biến thể | sampling | vai trò |
|---|---|---|---|---|
| `aug2_none` | augfix_gi | 1 | – | mốc |
| `aug2_geo` | augfix_geo | 8 | one | chỉ hình học, khớp ngân sách |
| `aug2_int` | augfix_int | 8 | one | chỉ cường độ, tham số DÙNG CHUNG |
| `aug2_both` | augfix_gi | 8 | one | bản đã sửa của nhánh cũ |
| `aug2_bothall` | augfix_gi | 8 | all | tách riêng yếu tố NGÂN SÁCH |

**Thứ tự CÓ Ý:** bốn nhánh khớp ngân sách chạy trước (phần khoa học thiết yếu),
`bothall` để cuối vì nó đắt nhất (~8 lần số bước). Nếu chết giữa đường thì phần
cốt lõi đã an toàn. Dự kiến ~9 giờ, xong ~08:00 ngày 06/12.

**Cổng quan trọng nhất trong `augrun.sh`:** biến thể `v0` của thư mục mới phải
TRÙNG KHÍT từng bit với `features_aug/*_v0.npy` cũ. `v0` có `first=True` nên
không biến hình và không nhiễu cường độ — nếu bản vá làm nó đổi thì nhánh
`none` không còn là cấu hình đã công bố, và phát hiện khử xương +2,9 (chạy qua
đúng đường `v0` này) bị kéo theo.

Bản gốc hai script ở `*.preaug`. Bản đã vá đồng bộ về repo ở `scripts_server/`.

### 05/12/2026 — LẦN THỨ BA ĐẶT CỔNG ĐÒI BIT-CHÍNH-XÁC. VIẾT THÀNH LUẬT.

Cổng "v0 mới phải trùng khít `features_aug/*_v0.npy`" **HỎNG ở cả 247 ảnh**,
làm `augrun.sh` dừng lúc 22:51. Không phải lỗi vá:

| Bằng chứng | Số |
|---|---|
| Tuổi `features_aug` | **14/08/2026** — trước khi dựng lại máy |
| v0 giữa hai thư mục MỚI (cùng máy, cùng phiên) | **0/247 khác nhau, lệch đúng 0** |
| cũ so với mới | lệch TB 0,00093 trên độ lớn đặc trưng 0,471 = **0,20%**, max 0,031 |

Forward pass của ViT đóng băng chạy trên cuDNN khác phiên bản. Y hệt nguyên
nhân làm từng lần chạy huấn luyện không tái lập.

**LUẬT: không bao giờ đặt cổng đòi trùng khít từng bit với sản phẩm sinh ra
TRƯỚC ngày dựng lại máy (14/08 so với 05/12).** Mọi thứ đi qua GPU — đặc trưng,
trọng số, điểm thô — đều trôi ~0,2% ở mức giá trị và tới ~2 điểm CPM ở mức kết
quả. Chỉ trung bình qua hạt giống là ổn định.

**Cổng đúng phải ĐỘC LẬP VỚI MÁY.** Thay bằng hai phần, cả hai ĐẠT:
1. **Đầu vào uint8** của v0 do bản vá sinh ra so với bản gốc `*.preaug` sinh ra
   — nạp cả hai module rồi dựng lại ảnh RGB trên CPU: **0/247 khác nhau**. Đây
   mới là thứ kiểm BẢN VÁ.
2. v0 trùng khít **giữa các thư mục mới**: 0/247 khác nhau.

Ba lần cùng một lỗi, ba hình dạng khác nhau: (a) đòi CPM chạy lại trùng CPM đã
lưu, (b) so độ dài danh sách FP thay vì chỉ số, (c) đòi đặc trưng trùng bit qua
lần dựng lại máy. Mẫu chung: **tôi kiểm thứ dễ so, không kiểm thứ kết luận phụ
thuộc vào.** Trước khi viết một cổng, hỏi: cổng này hỏng thì điều gì SAI về mặt
khoa học? Nếu không trả lời được thì cổng sai.

Lỗi phụ, cùng lượt: `importlib.util.spec_from_file_location` trả `None` khi đuôi
file không phải `.py` (bản gốc tên `*.preaug`), nên `module_from_spec` ném
`AttributeError: 'NoneType' object has no attribute 'loader'`. Dùng
`spec_from_loader` + `SourceFileLoader` chỉ định thẳng.

Phóng lại 22:53, hai cổng ĐẠT, đang trích xuất `features_augfix_int`.

### 06/12/2026 — VIỆC 4 XONG, VÀ MỘT LỖI TÁI LẬP NGHIÊM TRỌNG HƠN CẢ THÍ NGHIỆM

**Phần kết quả (25 lần chạy, tag `aug2_*`, xong 10:16):** hình phạt 22 điểm
của tăng cường **BIẾN MẤT** khi sửa hai confound. Tất cả cùng máy, 5 hạt, bắt cặp:

| Tương phản | Hiệu | KTC 95% | p | dấu |
|---|---|---|---|---|
| mốc `none` 43,0 ± 1,6 | — | — | — | — |
| chỉ hình học | **+3,7** | [+1,2; +6,4] | 0,003 | 5/5 |
| chỉ cường độ | +0,4 | [−1,0; +1,8] | 0,61 | 2/5 |
| cả hai, khớp ngân sách | **+2,6** | [+0,1; +5,1] | 0,041 | 5/5 |
| thả 8× số bước | **−3,8** | [−6,5; −1,3] | 0,003 | 0/5 |

**Tăng cường cài đặt đúng và khớp ngân sách LÀM TỐT LÊN +2,6 điểm, không phải
xấu đi 22,1.** Lợi ích đến từ hình học; cường độ bằng không. Lời giải thích
"backbone đóng băng không thích nghi được" phải **rút lại hoàn toàn** — không
còn hiện tượng nào để giải thích.

**LỖI TÁI LẬP: `hash()` CỦA CHUỖI BỊ NGẪU NHIÊN HOÁ THEO TIẾN TRÌNH.**

`raddino_extract2.py:216` gieo `np.random.RandomState(abs(hash(stem)) % 2**31)`.
Ba lần gọi `hash("JPCLN001")` trong ba tiến trình cho 1964363082 / 943483206 /
2019085733. `PYTHONHASHSEED` không đặt. Hậu quả:

1. **`features_aug` (14/08) là MỘT hiện thực tăng cường KHÔNG THỂ KHÔI PHỤC.**
   Nhánh tăng cường đã công bố không tái lập được, kể cả trên cùng máy.
2. **Ba thư mục `aug2_*` trích ở ba tiến trình nên KHÔNG dùng chung tham số
   biến hình.** Khẳng định "both = geom + intensity trên cùng bộ tham số" của
   tôi là SAI. Ba con số +3,7 / +0,4 / +2,6 vẫn đọc được như BA TƯƠNG PHẢN độc
   lập so với cùng một mốc, nhưng KHÔNG phải một phân rã cộng tính.
3. `v0` trùng khít ở mọi thư mục nên cổng v0 không bắt được — `first=True`
   không rút số nào từ rng.

Cổng (b) của `augrun2.sh` bắt được: v1 lệch **63,5%** so với `features_aug`,
trong khi độ trôi thư viện chỉ 0,2%. Lần này cổng đặt ĐÚNG và nó sinh lợi.

**Bản sửa:** `variant_rng(stem, v)` dùng `zlib.crc32(f"{stem}#v{v}")`, cờ
`--stable-rng` (mặc định TẮT). Gieo theo **TỪNG BIẾN THỂ** chứ không một dòng
chung cho cả ảnh — nhờ vậy số biến quang học bị rút (3 khi dùng chung, 6 khi
không) **không làm lệch biến hình của biến thể sau**, nên đổi shared/unshared
chỉ đổi ĐÚNG MỘT yếu tố. Đã kiểm qua hai tiến trình riêng: ổn định, và biến
hình y nguyên giữa hai chế độ quang học.

**`augrun3.sh` phóng 10:34** — làm lại toàn bộ trên nền RNG ổn định: 4 bộ đặc
trưng (`fx_gi`/`fx_geo`/`fx_int` dùng chung + `fx_bug` KHÔNG dùng chung) và
6 nhánh × 5 hạt = 30 lần chạy, ~20 giờ, xong ~07:00 ngày 07/12. Giữ nguyên
`aug2_*` để đối chiếu trước–sau.

Bốn cổng, đều dùng `coords.json` nên rẻ và độc lập với máy: (1) v0 trùng khít
cả 4 bộ; (2) **hình học y nguyên giữa `gi`/`geo`/`bug`** — đây mới là phép kiểm
trực tiếp cho "chỉ đổi một yếu tố"; (3) `fx_int` không biến hình; (4) đặc trưng
`v1` của `gi` và `bug` phải KHÁC nhau, nếu giống thì bản sửa không có hiệu lực
và cả thí nghiệm vô nghĩa.

**Phải viết vào Methods và thư phản hồi (mục 13 của Reviewer #3):** nhánh tăng
cường đã công bố không tái lập được vì lý do này, và nay đã sửa. Khai ra thì
mất ít hơn là để người phản biện tự tìm.

**Bài học vận hành:** watcher đặt 10 giờ cho việc dự kiến 9 giờ, thực tế mất
11,4 giờ nên hết hạn trước khi job xong và không có thông báo. Luôn chừa biên
≥30% cho watcher.

### 06/12/2026 — `augrun3.sh` BỐN NHÁNH KHỚP NGÂN SÁCH XONG: HÌNH PHẠT 22 ĐIỂM KHÔNG TÁI LẬP

Nền RNG ổn định (`--stable-rng`), 4 nhánh × 5 hạt, bắt cặp trên cùng ảnh,
hình học Y NGUYÊN giữa `gi`/`geo`/`bug` (cổng 2 đo từ `coords.json`).

| Nhánh | CPM (TB ± đlc) | Hiệu so với `none` | KTC 95% | p | dấu |
|---|---|---|---|---|---|
| `none` | 42,8 ± 1,5 | — | — | — | — |
| + chỉ hình học | 45,4 ± 0,8 | **+2,6** | [−0,0; +5,4] | 0,051 | 5/5 |
| + chỉ cường độ | 43,2 ± 1,1 | +0,4 | [−1,1; +1,9] | 0,608 | 2/5 |
| + cả hai | 44,5 ± 0,8 | +1,6 | [−0,8; +4,1] | 0,197 | 5/5 |

**Số NHỎ HƠN bản `aug2` (RNG không ổn định): geo +3,7 → +2,6, both +2,6 → +1,6,
và không nhánh nào còn khoảng loại 0.** Tôi báo cáo bản ổn định vì nó là bản
người đọc dựng lại được, KHÔNG phải vì nó đẹp hơn — nó là bản kém hơn.

**Kết luận đổi so với lượt trước:** không nhánh nào LÀM XẤU ĐI (hình phạt 22
điểm biến mất hoàn toàn), nhưng **không chứng minh được là tăng cường CÓ LỢI**.
Hình học là ứng viên mạnh nhất (5/5 hạt, t-interval theo hạt [+1,2; +4,0]) còn
khoảng có kèm mẫu ảnh thì chạm 0. Cường độ bằng không ở cả hai khoảng.

**MỘT NGUỒN PHƯƠNG SAI THỨ BA, đo được:** cùng máy, cùng mã, chỉ đổi cách gieo
→ ước lượng điểm dịch ~1 điểm CPM. Đó là phương sai của **hiện thực phép biến
đổi**, cạnh nhiễu khởi tạo mạng và cách chia fold. Đã viết vào `sec:aug`.

Lưu ý B: `seed_pooled_ci.py` với B=500 cho geo [+0,1; +5,7] p=0,044 nhưng
B=3000 cho [−0,0; +5,4] p=0,051. Báo cáo B=3000 (khớp nhánh tăng cường của bài).

**Hai nhánh đắt còn chạy** (`bothall`, `bug` — 8 lần số bước): xong ~05:00
ngày 07/12. `bug` là phép đo lỗi hai kênh; dự đoán đã viết trước là ≈ −22, NHƯNG
cổng (4) cho thấy lỗi kênh chỉ dịch đặc trưng **3,0%** trong khi cache đã công bố
lệch **63,5%** so với bản mới — phần lớn chênh lệch của cache cũ là do nó là một
HIỆN THỰC KHÁC (hash), không phải do lỗi kênh. Nên −22 có thể không về từ `bug`.

### Đã viết vào bài (bản Anh, 37 trang, MỌI CỔNG ĐẠT)

- **Methods** mục Augmentation: khai báo lỗi `hash()` bị salt theo tiến trình →
  nhánh tăng cường đã công bố KHÔNG tái lập được; mã phát hành dùng `crc32` của
  cặp (ảnh, biến thể), gieo theo TỪNG biến thể nên hình học độc lập với số tham
  số quang học mà biến thể trước đã rút.
- **4.11 `sec:aug`** viết lại hoàn toàn, đổi tên thành "Augmentation,
  Reimplemented: The Penalty Does Not Reproduce". `tab:aug` thay nội dung, giữ
  panel dưới cho bản bị thay thế (−22,1) như đã làm với `tab:arch`.
- **4.12 `sec:ft`** đổi tên thành "A Test of a Hypothesis That No Longer Has a
  Subject". Giữ bảng vì nó đã nằm trong bản nộp, nhưng nêu rõ hàng trên đo một
  hiện tượng không tồn tại nên khoảng cách hai hàng KHÔNG là bằng chứng về thích
  nghi. Thứ còn lại: tinh chỉnh không cải thiện gì (42,2 so với 43,3).
- **4.13 `sec:augaudit`** nay BỐN phát hiện (thêm mục không tái lập được), và
  đoạn "ba lần chạy chúng tôi chưa làm" đổi thành "đã làm, và PHÉP ĐO cũng
  không sống sót".
- **Hình 2**: chú thích nêu rõ đường tăng cường là lần chạy đã bị thay thế; giữ
  hình vì mục đích của nó là ĐỘ RỘNG khoảng, không phải xếp hạng cấu hình.
- **Mục sàn**: đoạn "non-response to augmentation" viết lại thành minh hoạ số
  học từ lần chạy đã rút — số học vẫn đúng bất kể phép biến đổi đó thực ra là gì.
- **Thảo luận** hai đoạn: "What our own code cost us" (nay nêu nghịch lý — lỗi
  NHIỀU hơn lại là lỗi ĐẮT hơn, vì ResNet sửa xong kết luận còn, tăng cường sửa
  xong phép đo mất) và "Frozen backbones and augmentation" (rút lại cả hai, kèm
  lập luận: lỗi KHÔNG ở phần thống kê — khoảng, hiệu chỉnh đa so sánh, trung
  bình hạt giống đều lấy đầu ra của pipeline làm thứ cần phân tích).
- **Tóm tắt, đóng góp, Hạn chế (mục 3 và 4), Kết luận**: nay nói NĂM lỗi mã —
  hai cái sửa xong kết luận vẫn đứng, ba cái làm mất hẳn phép đo lớn nhất của bài.

**Chưa làm:** đồng bộ bản Việt (còn 35 trang), thư phản hồi mục 10 và 13, và
hai dòng `bothall`/`bug` của `tab:aug`.

### 07/12/2026 — HAI NHÁNH ĐẮT XONG, VÀ **DỰ ĐOÁN CỦA TÔI SAI HẲN**

`augrun3.sh` xong 05:39. Đủ 30 lần chạy, 6 phép gộp.

| Nhánh | CPM (TB ± đlc) | Hiệu so với `none` | KTC 95% | p | dấu |
|---|---|---|---|---|---|
| `none` | 42,8 ± 1,5 | — | — | — | — |
| + hình học | 45,4 ± 0,8 | +2,6 | [−0,0; +5,4] | 0,051 | 5/5 |
| + cường độ | 43,2 ± 1,1 | +0,4 | [−1,1; +1,9] | 0,608 | 2/5 |
| + cả hai | 44,5 ± 0,8 | +1,6 | [−0,8; +4,1] | 0,197 | 5/5 |
| + cả hai, thả ngân sách | 40,9 ± 3,0 | −2,0 | [−5,1; +0,9] | 0,157 | 1/5 |
| + thêm lỗi tách kênh | 39,7 ± 2,0 | **−3,1** | [−6,2; −0,5] | 0,025 | 0/5 |

Bậc riêng: ngân sách −2,0; thêm lỗi kênh −1,1 [−2,7; +0,4].

**Tôi đã viết trước dự đoán `none → bug` ≈ −22. Ra −3,1. SAI HẲN.**
Hai lỗi mã chỉ giải thích **~1/7** của 22,1 điểm đã công bố.

**Đã loại trừ giả thuyết "cache cũ là một lần rút lệch phân bố":**
`features_aug/coords.json` cho dịch chuyển nốt TB **19,0 px** (max 46,4) so với
bản mới **19,1 px** (max 51,4), từng biến thể cũng khớp. Metadata khớp
(variants 8, size 512, use_bs True, 1976 file). Hình học cache cũ HỢP LỆ.

Nên hiện **không có lời giải thích** cho việc một cấu hình dựng lại được 39,7 ±
2,0 lại từng ra 21,2. Bài nay nói thẳng: con số đã công bố **không tái lập
được**, phần giải thích được là ~3 điểm, phần còn lại **không biết**.

**Một quan sát phụ đáng giữ:** nhánh thả ngân sách có đlc theo hạt **3,0** so với
0,8–1,5 của các nhánh khớp ngân sách. Thả 8 lần số bước trên lịch cosine dựng
cho 1/8 số bước không chỉ hạ trung bình mà còn làm kết quả **bất ổn hơn** giữa
các lần chạy — đúng chế độ mà một lần chạy đơn dễ gây nhầm nhất.

### Đang chạy: `pubrun.sh` (phóng 20:12 ngày 07/12)

Phép kiểm dứt điểm: chạy lại ĐÚNG cấu hình đã công bố
(`--feat-dir features_aug --max-variants 8 --variant-sampling all --epochs 60`)
trên CHÍNH cache cũ, seed 42 rồi 0–4. Tag `pub_*`, không ghi đè gì của bài.
6 lần × ~90 phút ≈ 9 giờ, xong ~05:00 ngày 08/12.

- Nếu seed 42 ra ~21 → khoảng cách là thuộc tính của CACHE đó, và đó là một
  phát hiện lạ cần đoạn riêng (hai lần rút cùng phân bố không thể lệch 18 điểm).
- Nếu ra ~39 → lần chạy đơn đã công bố đơn giản là không tái lập được, hết.

Cả hai kết cục đều công bố được. Viết dự đoán ra trước lần nữa: tôi nghiêng về
~39, vì phân bố hình học đã khớp và không còn cơ chế nào tôi biết để sinh 18 điểm.

**Lệnh tái lập đã công bố (từ `run_ci_ablation.sh`, Sep 13):**
```
python raddino_train3.py --config configs/jsrt_10fold.yaml --epochs 60 --seed 42
```
Mặc định `FEAT_DIR="features_aug"`, `--max-variants 99` → nv=min(8,99)=8,
`--variant-sampling all`. Kết quả `runs/results_*.json` KHÔNG ghi epochs,
feat_dir hay variant_sampling — thêm một lỗ hổng tái lập phải nêu ở mục 13.

### BÀI HỌC: dự đoán viết trước CÓ GIÁ TRỊ KỂ CẢ KHI SAI

Lần này sai hoàn toàn, và cái sai đó chỉ ra việc cần làm tiếp (chạy lại trên
cache cũ) nhanh hơn là nếu tôi không viết dự đoán. Nếu tôi đã viết thư phản hồi
kiểu "hai lỗi mã giải thích cú sụp 22 điểm" thì đó là một khẳng định SAI gửi cho
người phản biện. Giữ thói quen này.

### Đã viết vào bài

`tab:aug` nay 6 dòng + panel bị thay thế. Thêm ba đoạn vào `sec:aug`:
"Reintroducing the defects does not recover the penalty" (bậc riêng, phần
không giải thích được, và bằng chứng cache cũ hợp lệ về phân bố), và đoạn
phương sai của nhánh thả ngân sách.

**Bẫy định dạng:** nhãn dòng "both, budget unmatched, channels unshared" làm
`tab:aug` tràn lề 40pt → cổng 15pt hỏng. Sửa thành dòng tiếp "\quad and split
channel jitter" (đọc ra nghĩa CỘNG DỒN, lại ngắn). main 37 trang, MỌI CỔNG ĐẠT.

### 07/12/2026 (chiều) — `pub_s42` = 23,8: SỐ ĐÃ CÔNG BỐ **TÁI LẬP ĐƯỢC** TRÊN CACHE CŨ

Dự đoán tôi viết trước là ~39. Ra **23,8** so với 21,2 đã công bố — lệch 2,6
điểm, đúng mức dao động từng hạt của máy dựng lại. **Sai dự đoán lần thứ hai
liên tiếp**, và lần này đổi hẳn kết luận:

Khung "lần chạy đơn đã công bố không tái lập được" **ĐÃ CHẾT**. Nó tái lập trên
chính cache của nó. Khoảng cách 16 điểm (23,8 so với `aug3_bug` 39,7 ± 2,0) là
**thuộc tính của cache `features_aug`**, không phải của một lần chạy may rủi.

**MỘT HƯỚNG SAI TÔI ĐÃ TỰ BẮT ĐƯỢC — đừng lặp lại.** Tôi đo tương quan giữa
toạ độ ghi trong `coords.json` và dịch chuyển đo bằng tương quan pha trên bản
đồ đặc trưng 37×37: cache cũ r ≈ −0,05, cache mới r ≈ −0,38. Tôi đã sắp kết
luận "nhãn lệch khỏi ảnh" — một cơ chế rất gọn, giải thích được cú sụp.

**SAI.** Phép kiểm trực tiếp (`/tmp/selfcheck.py`): nạp cả hai module, cho sinh
phép affine, rồi warp một ảnh dấu tại toạ độ gốc qua CHÍNH phép gọi đó và dò
đỉnh. Cả hai bản: **0/200 cặp lệch >3 px, lệch lớn nhất 1,23 px** (dưới một ô
lưới). Toạ độ KHỚP ảnh ở cả hai. Tương quan pha chỉ là nhiễu: dịch chuyển trung
bình 1,4 ô đo ở độ phân giải NGUYÊN, kèm cả xoay và co giãn.

Đây là **lần thứ tư** cùng một mẫu lỗi: tôi đo thứ dễ đo (tương quan dịch
chuyển toàn cục) thay vì thứ kết luận phụ thuộc vào (toạ độ có khớp phép biến
hình đã áp cho ĐÚNG ảnh đó không). Phép kiểm đúng là tất định, độc lập với máy,
và rẻ hơn phép sai.

**DANH SÁCH ĐÃ LOẠI TRỪ (tám mục, đều đo được):**

| Thuộc tính | Cache cũ so với mới |
|---|---|
| metadata (variants/size/use_bs/số file) | khớp, 1976 file |
| phân bố dịch chuyển nốt | 19,0 so với 19,1 px; từng biến thể 18,1–20,1 so với 18,4–20,4 |
| độ lệch đặc trưng v0→vk | **0,5717 so với 0,5724** (rel-L2) |
| đặc trưng v0 | lệch 0,2% (trôi thư viện) |
| ghép toạ độ↔ảnh | ĐẠT cả hai bản mã, max 1,23 px |
| trộn nhiều lần chạy | KHÔNG — 1976 file trong 6 phút, coords cùng lần |
| float16 | 0 phi hữu hạn, 0 bão hoà, TB/đlc trùng 4 chữ số |
| cụm theo chỉ số biến thể (lỗi của BẢN SỬA) | không có ở cả hai |

Nghĩa là hai cache **không phân biệt được** ở mọi thuộc tính tôi đo, mà huấn
luyện ra 23,8 so với 39,7. Bài phải nói đúng thế: khoảng cách gắn với cache,
chúng tôi đã loại trừ tám khả năng, và **vẫn không biết nguyên nhân**.

Chờ `pub_s0..s4` (~05:00 ngày 08/12) để biết 23,8 có vững qua hạt giống hay
không. KHÔNG viết lại `sec:aug` trên n=1 — đó đúng là lỗi bài đang phê.

### Đã thêm vào mục Reproducibility

Khai lỗ hổng xuất xứ: `runs/results_*.json` ghi hạt giống, số fold và số biến
thể CÓ SẴN trong cache, nhưng **không ghi số epoch, thư mục cache, lẫn quy tắc
lấy biến thể** — đúng ba thứ phân biệt các nhánh của Bảng 11. Nên một file kết
quả KHÔNG xác định được cấu hình sinh ra nó; tôi phải truy lệnh đã công bố từ
script shell. Bản phát hành ghi đủ ba trường. Thêm `jsrt_tolerance.py` và
`test_aug_fix.py` vào danh mục script.

### 07/12/2026 — BẢN VIỆT ĐÃ ĐỒNG BỘ VIỆC 4 (35 → 38 trang)

Xoá/đổi: `sec:tangcuong-vi` viết lại hoàn toàn + bảng 6 dòng; `sec:tinhchinh-vi`
đổi tên; `sec:kiemtoan-vi` ba → bốn phát hiện; Methods thêm khai báo hash;
chú thích Hình 2; đoạn mức sàn; hai đoạn Thảo luận; tóm tắt/Hạn chế/Kết luận
nay nói NĂM khiếm khuyết mã; khai báo mã nguồn thêm lỗ hổng `results_*.json`.

**Chênh lệch cấu trúc CÓ TỪ TRƯỚC, không phải lỗi:** bản Anh có 22 mục con,
bản Việt 21. Bản Anh tách `sec:where` (`tab:bonestrat`, gộp 5 hạt) khỏi
`sec:unstable`; bản Việt gộp cả hai cột vào `tab:batondinh-vi`. Nội dung đủ
(dòng 1073 có `+6,3 [+1,9; +11,4]`). Tách ra bây giờ chỉ làm lệch số bảng.

Bản Việt nay DÀI HƠN bản Anh (38 so với 37) — bình thường, tiếng Việt dài hơn.
Trước đây hai bản khớp số trang chỉ là trùng hợp, không phải cổng kiểm.

Sửa một tham chiếu treo tôi tự tạo: `tab:minhhoa-vi` không tồn tại (mục
`sec:minhhoa-vi` dùng `tab:loocv-vi`). Nhắc lại: nhãn bản Việt KHÔNG suy ra
được từ tên mục, phải grep trước khi viết `\ref`.

### 08/12/2026 — **TÌM RA CƠ CHẾ**: cache đã công bố BỊ LỆCH CẶP (ảnh, nhãn)

`pubrun.sh` xong 05:12, 6/6, `HONG=0`.

| Hạt | 42 | 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|---|
| CPM trên cache cũ | 23,8 | 25,2 | 23,1 | 27,3 | 23,3 | 26,7 |

Năm hạt 0–4: **25,1 ± 1,9**. Con số 21,2 đã công bố nằm trong dao động đó.
Gộp bắt cặp theo ảnh so với `aug3_bug` (39,7 ± 2,0):
**−14,6 [−19,2; −10,2], p < 0,001, âm 5/5.** Mức 2–5 sụt 15–22 điểm; mức 1 chỉ
−2,4 [−7,8; +2,9] (lại là sàn).

**PHÉP KIỂM ĐÃ GIẢI QUYẾT — head chỉ huấn luyện trên `v0`, áp cho `v1–v7`:**

| Cache | `v0` | `v1–v7` |
|---|---|---|
| `features_aug` (đã công bố) | 100% | **50,7%** |
| `fx_bug` (mới) | 100% | **97,4%** |
| `fx_gi` (mới) | 100% | 97,1% |

Mức NGẪU NHIÊN là 59% — dán nhãn bằng toạ độ chưa biến hình vẫn trúng 59% vì
dịch chuyển trung vị 19 px < dung sai 21,4 px. **Cache cũ ở 50,7% tức THẤP HƠN
mức ngẫu nhiên đó**: nhãn của nó gần như không mang thông tin vị trí.

Ma trận chéo chỉ số biến thể: cache mới đường chéo 95–99% / ngoài 31–45%;
cache cũ đường chéo 45–55% / ngoài 28–43%. Không phải lệch chỉ số.

**Phân bố theo TỪNG ẢNH (154 ảnh dương tính) — hai đỉnh:**
27 ảnh trúng 7/7, 31 ảnh ≥6/7 (20,1%); phần còn lại dồn ở 2–3/7 (mức ngẫu nhiên).
Lệch theo ẢNH, đúng như mã gieo RNG bằng `hash(stem)`.

**CƠ CHẾ: hai tiến trình + `os.path.exists(out): continue`.**
Tiến trình 1 bị ngắt sau ~80% việc. Tiến trình 2 sinh ~20% còn thiếu rồi ghi
`coords.json` cho CẢ 247 ảnh. Phần nó tự sinh thì khớp; phần nó BỎ QUA giữ đặc
trưng của tiến trình 1 nhưng bị gán toạ độ của tiến trình 2 — mà `hash()` khác
muối theo tiến trình nên hiện thực khác. Suy luận cũ của tôi ("một lần chạy duy
nhất, 1976 file trong 6 phút") SAI: cửa sổ 6 phút chứa được hai lần chạy nối
tiếp, một lần bị ngắt.

**HAI LỖI RIÊNG LẺ ĐỀU NHẸ, GHÉP LẠI THÌ PHÁ:** chỉ `hash()` bị muối → cache
không tái lập được nhưng vẫn TỰ KHỚP. Chỉ bỏ-qua-file → vô hại nếu gieo ổn
định. Cùng lúc → nhãn lệch khỏi ảnh.

**MẮT XÍCH KHỚP CẢ BẢNG 12:** `raddino_finetune.py:368` sinh ảnh VÀ toạ độ
trong CÙNG lệnh gọi `imgs.variant(s, v, rng)`, không qua cache → không thể lệch
cặp. Vì vậy:

| Nhánh | đường sinh | hình phạt |
|---|---|---|
| đóng băng | cache `features_aug` lệch cặp | −22,1 |
| tinh chỉnh | sinh ngay lúc train | −3,1 |
| `bug` dựng lại | cache ghép ĐÚNG, còn 2 lỗi cũ | **−3,1** |

Hai đường độc lập đều cho −3,1. Khoảng cách 22 → 3 mà bài từng quy cho
"backbone thích nghi được" chính là **cái cache**. Nay có lời giải thích đầy đủ
và định lượng: ~3 điểm do hai lỗi gốc, ~19 điểm do lệch cặp.

**TÔI TỪNG BÁC ĐÚNG MANH MỐI NÀY.** Hôm 07/12 tương quan pha cho cache cũ
r ≈ −0,05 so với mới −0,38, tôi đã sắp kết luận "nhãn lệch khỏi ảnh" rồi BÁC vì
phép kiểm warp ảnh dấu ĐẠT. Hai phép kiểm đo hai thứ khác nhau: **MÃ tự khớp,
CACHE thì không.** Bài học: "mã đúng" không chứng minh "sản phẩm của mã đúng" —
sản phẩm có thể do nhiều lần chạy mã đúng tạo ra.

**CÔNG CỤ ĐÁNG PHÁT HÀNH:** phép kiểm nhất quán nhãn cho cache tăng cường —
huấn luyện head trên dữ liệu KHÔNG biến hình, đo trên dữ liệu CÓ biến hình, kỳ
vọng ~97%; dưới ~60% là lệch cặp. Rẻ, tất định, độc lập với máy. Phải nêu mức
ngẫu nhiên kèm theo, nếu không 50% trông như "khó" thay vì "sai".

### 08/12/2026 — ĐỐI CHỨNG CONFOUND: ranh giới KHỐI, không phải gradient độ khó

Nghi ngờ hợp lý: mtime tăng đơn điệu theo tên ảnh, nên r = −0,415 có thể chỉ
đang đo "ảnh sau khó hơn". Đối chứng: chạy đúng phân tích đó trên cache MỚI
(`features_fx_gi`, ghép cặp chắc đúng), trục đổi từ mtime sang CHỈ SỐ stem để
hai cache so được.

| Tứ phân vị stem | `features_aug` (cũ) | `features_fx_gi` (đúng) |
|---|---|---|
| 0–37 | 59,8% | 99,6% |
| 38–75 | **69,2%** | 97,7% |
| 76–113 | **35,0%** | 97,0% |
| 114–153 | 39,6% | 94,3% |
| r | −0,421 | −0,229 |

**Confound có thật nhưng nhỏ:** cache ghép đúng cũng tụt 5,3 điểm từ đầu tới
cuối danh sách (ảnh JSRT cuối khó hơn thật). Cache cũ dao động 34 điểm. Độ khó
giải thích tối đa ~1/6.

**Bằng chứng mạnh hơn cả r: cache cũ KHÔNG ĐƠN ĐIỆU.** Tứ phân vị 2 CAO NHẤT
(69,2) rồi sụp còn 35,0. Gradient độ khó buộc phải đơn điệu; **ranh giới khối**
quanh stem ~76 thì không. Đó là chữ ký của hai tiến trình chia nhau danh sách.

**ĐÍNH CHÍNH CƠ CHẾ ĐÃ VIẾT HÔM QUA.** Tôi viết "tiến trình 1 bị ngắt sau ~80%,
tiến trình 2 sinh phần thiếu rồi ghi coords cho cả 247". Thứ tự đó cho PHẦN ĐẦU
lệch cặp — ngược hẳn quan sát (phần đầu ĐÚNG). Thứ tự khớp dữ liệu là **hai tiến
trình CHẠY SONG SONG**: cả hai lặp cùng danh sách đã sắp; tiến trình khởi động
trước chiếm phần đầu; tiến trình thứ hai bỏ qua file đã có nên phóng tới phần
sau; phần sau vì vậy pha trộn sản phẩm của cả hai; tiến trình kết thúc SAU ghi
`coords.json` cho cả 247 ảnh. Khớp mtime (ghép đúng t0+47s, ghép sai t0+117s,
coords t0+321s) và khớp ranh giới khối.

**Bài học, lần thứ hai trong hai ngày:** tôi suy ra một trình tự rồi mới đi đo.
Hướng của hiệu ứng là thứ phải ĐỌC từ dữ liệu, không phải thứ suy ra từ câu
chuyện gọn nhất. Cả hai lần dữ liệu đã có sẵn trước khi tôi viết câu sai.

### 08/12/2026 — CƠ CHẾ ĐÃ VIẾT VÀO BẢN ANH (40 trang, 28/28 CỔNG ĐẠT)

Khung "số đã công bố không tái lập được" ĐÃ CHẾT, thay bằng khung "cache lệch
cặp, và chúng tôi đã định lượng được". Những chỗ đã sửa:

- **`sec:aug`** đổi tiêu đề: "The Penalty Does Not Reproduce" → **"The Penalty
  Was a Corrupted Feature Cache"**. Thêm 5 đoạn: nhánh đã công bố TÁI LẬP ĐƯỢC
  trên cache của nó (25,1 ± 1,9; hiệu so `aug3_bug` −14,6 [−19,2; −10,2]);
  phép kiểm nhất quán nhãn + **Bảng 12 mới (`tab:pairing`)**; ba phép đo định vị
  lỗi (không phải lệch chỉ số / theo ẢNH / theo KHỐI); hai lỗi nhẹ ghép thành
  một lỗi nặng; và khớp luôn Bảng tinh chỉnh.
- **`sec:ft`** đổi tiêu đề → "A Contrast Between a Corrupted Cache and a Clean
  One". Phép kiểm xác nhận cũ đồng ý vì lý do KHÔNG liên quan giả thuyết.
- **`sec:augaudit`** bốn → **NĂM** phát hiện, thêm `\paragraph{The resume logic
  composes with the seeding defect.}`
- Tóm tắt, Thảo luận (2 đoạn), Hạn chế mục 4, Kết luận: **SÁU** khiếm khuyết mã
  (2 ResNet + 4 tăng cường), và nêu phân tách 3 điểm + 19 điểm.
- Thêm một đoạn Thảo luận về bài học "mã đúng ≠ sản phẩm của mã đúng", kèm tự
  khai đã thấy tín hiệu yếu rồi bác bỏ nó bằng chính phép kiểm đúng-nhưng-không-
  liên-quan.
- Khuyến nghị mới, đủ tổng quát để người khác dùng: **phép kiểm nhất quán nhãn
  trên mọi cache dữ liệu tăng cường tính trước** (huấn luyện trên bản không biến
  hình, đo trên bản có biến hình; ~97% là đạt; phải nêu mức ngẫu nhiên kèm theo).

**Bảng 12 mới làm MỌI SỐ BẢNG TỪ 12 TRỞ ĐI DỊCH +1.** Bảng đối chiếu trong thư
phản hồi phải DỰNG LẠI từ `main.aux`, không sửa tay.

**CÒN LẠI:** đồng bộ bản Việt (38 trang, chưa có cơ chế); thư phản hồi mục 10
và 13; dựng lại bảng đối chiếu số bảng.

### 08/12/2026 — DỰ ĐOÁN VIẾT TRƯỚC: thí nghiệm lệch cặp CÓ CHỦ Ý

Cơ chế hiện có ba chân: phép kiểm nhất quán nhãn (đo trực tiếp lỗi), cấu trúc
theo ảnh/theo khối, và hai đường độc lập cùng cho −3,1. **Thiếu chân thứ tư:
chưa có gì cho thấy lệch cặp ở mức đó GÂY RA mức sụt đó.**

Thiết kế: lấy `features_fx_gi` (ghép đúng, RNG ổn định), KHÔNG trích xuất lại —
symlink đặc trưng, chỉ sinh `coords.json` mới trong đó 75% ảnh nhận toạ độ từ
một dòng ngẫu nhiên KHÁC (`variant_rng(stem+"#mis", v)`). Đổi đúng MỘT yếu tố:
cách ghép nhãn. Train 5 hạt, khớp ngân sách (`--variant-sampling one`), so với
`aug3_both` 44,5 ± 0,8.

**Vì sao 75%:** giải 0,507 = (1−f)·0,971 + f·0,35 → f = 0,747. Tức tỉ lệ ảnh
lệch cặp ở cache đã công bố, suy từ chính phép kiểm.

**DỰ ĐOÁN (viết trước khi chạy):** sụt 10–18 điểm, tức rơi vào 27–35. Căn cứ:
ở chế độ 8× bước, lệch cặp đáng −14,6 (39,7 → 25,1). Nếu sụt DƯỚI 5 điểm thì
lời giải thích cơ chế SAI và phải rút lại — lệch cặp tồn tại nhưng không phải
nguyên nhân của cú sụp.

Cổng kiểm (đúng loại: đo thứ kết luận phụ thuộc vào, độc lập máy): phép kiểm
nhất quán nhãn trên cache cố tình làm lệch phải ra ~50%, không phải 97%.

### 08/12/2026 — THƯ PHẢN HỒI + BẢN VIỆT ĐÃ ĐỒNG BỘ CƠ CHẾ

**Thư phản hồi:**
- Mục 10 viết lại hoàn toàn. Trước ghi "phép đo đứng vững như một mô tả" và
  "OUTSTANDING" — cả hai đã sai. Nay: bảng 6 nhánh, khai phần truy tiếp xa hơn
  yêu cầu, bảng phép kiểm nhất quán nhãn, cơ chế, và khai luôn rằng phép kiểm
  xác nhận tinh chỉnh đồng ý vì lý do không liên quan giả thuyết.
- Mục 13: một → **BA** lỗ hổng tái lập. `results_*.json` thiếu epoch, thư mục
  cache và quy tắc lấy biến thể — đúng ba thứ phân biệt các nhánh Bảng 11; cộng
  `PYTHONHASHSEED` không đặt.
- **Bảng đối chiếu số bảng DỰNG LẠI TỪ `main.aux` + `git show 13ddaef`**, không
  đếm tay. Đã nộp 12 bảng, nay **18**. Hai bảng bị xoá là `tab:unstable` (số 6)
  và `tab:multi` (số 7). Đã kiểm mọi `Section 4.x` / `Table N` trong thư khớp
  aux: `sec:aug`=4.11, `sec:ft`=4.12, `sec:augaudit`=4.13, `sec:tol`=4.8,
  `tab:aug`=11, `tab:pairing`=12, `tab:ft`=13.
- Danh mục việc còn lại rút từ 5 xuống **3** mục (chỉ còn việc tác giả làm tay).
  Ba mục đã xong: quét dung sai, chạy lại tăng cường, chạy lại ResNet.

**Bắt được ba tham chiếu treo trong chính thư:** "New Section 4.12" (phải là
4.13), "Table 10 as submitted 8" (phải là Table 11), "Sections 4.4, 4.6 và 4.7"
(thiếu 4.8). Quy tắc: sau mỗi lần thêm/xoá mục hay bảng, grep MỌI `Section N.N`
và `Table N` trong thư rồi đối chiếu `main.aux`.

**Bản Việt đồng bộ xong: 40 trang, khớp bản Anh 40.** Đã thêm `tab:ghepcap-vi`,
5 đoạn cơ chế, đổi tên `sec:tangcuong-vi` và `sec:tinhchinh-vi`,
`sec:kiemtoan-vi` bốn → năm phát hiện, tóm tắt/Hạn chế/Thảo luận/Kết luận nay
nói **SÁU** khiếm khuyết. 28/28 cổng đạt.

### 08/12/2026 — LỆCH CẶP CÓ CHỦ Ý: DỰ ĐOÁN SAI, VÀ THIẾT KẾ CỦA TÔI LỆCH GIAO THỨC

Kết quả (`mis_s0..4`, cache `fx_gi` + toạ độ lệch 75% ảnh, khớp ngân sách):

| Hạt | 0 | 1 | 2 | 3 | 4 | TB ± đlc |
|---|---|---|---|---|---|---|
| CPM | 43,0 | 41,3 | 37,4 | 40,8 | 42,2 | **40,9 ± 2,1** |

So `aug3_both` (44,5 ± 0,8): **−3,5 [−7,6; +0,8], p = 0,129**, âm 5/5.
t theo hạt: −4,38, [−5,8; −1,3].

**Dự đoán tôi viết trước là sụt 10–18. Ra 3,5. SAI, lần thứ ba liên tiếp.**

**NHƯNG PHÉP ĐỐI CHỨNG CỦA TÔI LỆCH GIAO THỨC — lỗi thiết kế của tôi.**
Khoảng cách 19 điểm đo giữa `pub` và `aug3_bug`, mà cặp đó khác nhau ĐÚNG một
yếu tố (ghép cặp): cả hai đều `all`-sampling, cả hai đều quang học KHÔNG dùng
chung. Tôi lại dựng đối chứng trên `fx_gi` (quang học DÙNG CHUNG) + `one`-sampling.
Lệch HAI trục. Đúng loại lỗi bài đang phê — và tôi mắc nó khi đang viết mục phê
nó.

Hai cách đọc, chưa phân biệt được:
(a) Lệch cặp TƯƠNG TÁC với ngân sách: 8× số bước trên nhãn sai 75% phá nhiều hơn
    hẳn 1/8 số bước (head gần như chưa kịp fit nhãn sai).
(b) Lệch cặp KHÔNG phải nguyên nhân của 19 điểm, và `features_aug` còn thứ khác.

**KHÔNG được chọn (a) vì nó cứu câu chuyện.** Phép kiểm khớp đúng: dựng
`features_fx_bugmis` = `fx_bug` + ĐÚNG bộ 75% ảnh ấy bị lệch (cùng hạt 12345,
cùng muối `#mis`), chạy `--variant-sampling all`, so với `aug3_bug` 39,7 ± 2,0.

**DỰ ĐOÁN VIẾT TRƯỚC (lần 4):** nếu (a) đúng thì ra ≈25 và sụt ≈ −14. Nếu ra
≈37–40 thì (b) đúng, lệch cặp chỉ đáng vài điểm, và tôi phải RÚT LẠI toàn bộ
phần quy 19 điểm cho lệch cặp trong cả hai bản thảo và thư phản hồi — quay lại
khung "phần còn lại không biết", lần này có thêm một giới hạn trên đo được cho
lệch cặp.

Giá trị của kết quả `one`-sampling được giữ bất kể: nó cho thấy cùng mức lệch cặp
chỉ đáng −3,5 khi head lấy 1/8 số bước. Đó là một phép đo về tương tác, không
phải một kết quả rỗng.

### 09/12/2026 — LỆCH CẶP KHỚP GIAO THỨC: **DỰ ĐOÁN ĐÚNG**, CƠ CHẾ ĐƯỢC XÁC NHẬN

`bugmisrun.sh` xong 05:19. Cache `fx_bug` + ĐÚNG 116 ảnh bị lệch (cùng hạt 12345,
cùng muối `#mis`) + `--variant-sampling all` — khác `aug3_bug` đúng MỘT yếu tố.

| Hạt | 0 | 1 | 2 | 3 | 4 | TB ± đlc |
|---|---|---|---|---|---|---|
| CPM | 21,2 | 23,5 | 24,0 | 23,1 | 24,7 | **23,3 ± 1,3** |

Dự đoán viết trước: ≈25 thì cách đọc (a) đúng. **Ra 23,3. ĐÚNG**, sau ba lần sai
liên tiếp.

**Ba phép so sánh, đều bắt cặp theo ảnh, B=3000:**

| Đối chiếu | Hiệu | KTC 95% | p | dấu |
|---|---|---|---|---|
| lệch cặp so với bộ sinh đôi ghép đúng | **−16,5** | [−20,9; −11,9] | <0,001 | 0/5 |
| bộ ĐÃ CÔNG BỐ so với cùng bộ sinh đôi | −14,6 | [−19,2; −10,0] | <0,001 | 0/5 |
| **đã công bố so với lệch cặp có chủ ý** | **−1,8** | **[−5,4; +1,9]** | **0,37** | — |

**Hai bộ KHÔNG PHÂN BIỆT ĐƯỢC VỚI NHAU** — mọi khoảng phân tầng đều chứa 0.

**Chữ ký phân tầng tái lập, kể cả cái rỗng:**

| Mức | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| đã công bố | −2,4 | −15,9 | −14,8 | −20,5 | −21,7 |
| lệch cặp có chủ ý | −1,6 | −19,3 | −13,6 | −22,6 | −30,0 |

Mức 1 không nhúc nhích ở CẢ HAI (khoảng chứa 0) — nhóm đã ở sàn thì không còn gì
để mất. Đây là chi tiết thuyết phục nhất: không chỉ con số tổng khớp, mà cả HÌNH
DẠNG khớp, kể cả chỗ nó bằng không.

**Cổng kiểm đã đặt trước ĐẠT:** phép kiểm nhất quán nhãn trên `fx_bugmis` cho
**50,1%** (tứ phân vị 57,9/42,9/51,5/48,2) so với 50,7% của bộ đã công bố và
97,4% của `fx_bug`. Mức ngẫu nhiên 59%.

**Kết luận: mười chín điểm QUY ĐƯỢC cho lỗi lệch cặp**, không chỉ trùng thời.
Làm lệch một bộ đúng theo cùng cách DỰNG LẠI được nhánh đã công bố trên cả ba
trục: phép kiểm ghép cặp, CPM, và cả năm nhóm phân tầng.

**Và thiệt hại TƯƠNG TÁC với ngân sách tối ưu hoá** — 3,5 điểm ở ngân sách khớp
so với 16,5 ở gấp tám lần số bước. Hôm 08/12 tôi nêu tương tác này như một cách
đọc và TỪ CHỐI nhận vì nó tiện. Nay nó là phép đo. Giữ đúng thứ tự ấy: từ chối
trước, đo sau, rồi mới nhận.

**Đã viết vào bài:** `sec:aug` đoạn `The mispairing accounts for the gap` (thay
đoạn `What we can and cannot attribute`, có TỰ KHAI lỗi thiết kế lệch hai trục),
`tab:pairing` thêm cột `fx_bugmis`, `tab:aug` thêm hai dòng (lệch cặp 23,3 và bộ
đã công bố chạy 5 hạt 25,1) kèm ghi chú dấu thập; tóm tắt, mục kiểm toán, kết
luận nay nói "quy được" thay vì "là thuộc tính của". Bản Việt đồng bộ đủ 6 chỗ.
Thư phản hồi mục 10 viết lại kèm bảng ba dòng.
**main 41 trang, main_vi 41, 28/28 CỔNG ĐẠT. Số bảng KHÔNG dịch** (aug=11,
pairing=12, ft=13) nên bảng đối chiếu trong thư vẫn đúng.

**Hai dòng mới của `tab:aug` CHƯA có khoảng tin cậy so với mốc không tăng cường**
— máy chủ tắt trước khi chạy được `none` so với `bugmis`/`pub`. Ghi chú dấu thập
nói rõ vì sao không ghi (hai phép so sánh ấy không nói gì về tăng cường), nên
bài vẫn đứng. Nếu muốn bổ sung:
```
python seed_pooled_ci.py --a 'runs/scores_aug3_none_s*.json' --b 'runs/scores_bugmis_s*.json' --B 3000
python seed_pooled_ci.py --a 'runs/scores_aug3_none_s*.json' --b 'runs/scores_pub_s[0-4].json' --B 3000
```

### 14/12/2026 — MÁY CHỦ TẮT HẲN (khác hai lần trước)

Không còn TCP ở cổng 2222 trên CẢ `.74` lẫn `.66`: `Operation timed out` rồi
`Host is down`. Phân biệt ba chữ ký:

| Chữ ký | Nghĩa |
|---|---|
| nhận TCP, reset/timeout TRƯỚC banner | Windows sống, WSL2 hoặc sshd chết → `wsl -d Ubuntu -u root service ssh start` |
| `Operation timed out` rồi `Host is down` | máy TẮT hoặc rời mạng → không sửa được từ xa |
| `Permission denied` liên tiếp | giới hạn số lần thử, chèn `sleep` rồi thử lại |

Mọi kết quả cần thiết đã nằm trong bài trước khi mất máy. Phần GPU còn lại là
TUỲ CHỌN, không phải điều kiện để nộp.

### 14/12/2026 — r = 0,999 ĐÃ XÁC MINH TỪ TOÀN VĂN (tác giả gửi PDF)

Shiraishi 2000, **trang 73 cột 1**, nguyên văn:

> "The relationship between the degree of subtlety and the **average confidence
> rating score (maximum = 50)**, which were obtained in ROC experiments indicated
> a high correlation coefficient, **r = 0.999** (Fig. 4)."

**Hình 4 vẽ ĐÚNG NĂM ĐIỂM**, trục hoành "Degree of Subtlety" 1–5, trục tung
"Average Confidence Rating Score" 0–50, mỗi điểm có thanh sai số.

→ Reviewer #3 đoán ĐÚNG. Cách đọc dè dặt của bài cũng đúng. Đã đổi từ
"we read it as" sang khẳng định thẳng ở cả hai bản. Mục nhỏ 4 trong thư phản hồi:
OUTSTANDING → **Done**, có trích nguyên văn. DOI đã thêm vào `refs.bib`.

**Toàn văn xác nhận thêm (khỏi phải tra lại):**

| Điều | Nguồn trong bài |
|---|---|
| 247 ảnh = 154 + 93 | Materials |
| **13 cơ sở Nhật + 1 cơ sở Mỹ = 14** | Materials — bài ta ghi "14 medical centres" ĐÚNG |
| 2048×2048, 0,175 mm, 12-bit, OD 0,0–3,5 | Materials |
| Phân bố 25/29/50/38/12 | Materials — khớp y nguyên |
| **BA bác sĩ gán subtlety theo đồng thuận** | Materials — khớp đính chính cũ |
| 20 bác sĩ là nhóm ROC, 2–22 năm KN (TB 12,1) | Materials |
| Kích thước: TB 17,3 mm, 4 nốt 31–60 mm | Materials + Bảng 2 |

**Con số mới ĐÁNG GIÁ, đã đưa vào mục sàn:** Az theo từng mức (Hình 3) là
0,990 / 0,960 / 0,876 / 0,753 / **0,568** (rõ ràng → cực khó thấy). Tức **chính
20 bác sĩ cũng chỉ đạt Az ≈ 0,57 ở mức 1**, sát mức đoán mò 0,50. Đây là chỗ
chống lưng mạnh cho mục sàn: mô hình cho số gần không ở tầng ấy đang thất bại
trên những ca mà chuyên gia cũng sát ngẫu nhiên. Đã nêu kèm cảnh báo không đặt
dấu bằng giữa hai thí nghiệm (nhiệm vụ đọc, điểm vận hành, cách tính điểm đều khác).

**Lưu ý:** tóm tắt ghi dải Az "0,574 đến 0,991" còn Hình 3 ghi 0,568 và 0,990 —
bài gốc tự không khớp. Bài ta viết **0,57** và **0,99**, làm tròn thì cả hai
nguồn cùng ra, nên không dính vào mâu thuẫn ấy.

### 14/12/2026 — LẠI BẮT ĐƯỢC LỖI BẢN VIỆT SÓT TỪ 28/11

Bản Việt dòng 149 vẫn ghi "**bốn** đến tám điểm phần trăm" — đúng cụm bản Anh
đã sửa thành "hai đến tám" từ 28/11 (mức 3 có 50 nốt → 2,0 điểm). Lần đồng bộ
05/12 không bắt được vì chỉ quét các mục MỚI.

Đây là **lần thứ hai** cùng một mẫu. Quy tắc viết lại cho gắt: sau khi sửa một
con số hay một cách gọi tên ở bản Anh, phải grep cụm CŨ trên bản Việt NGAY
trong cùng lượt, không để sang lượt đồng bộ sau. Lượt đồng bộ quét mục mới;
nó không quét mục cũ chứa cụm đã bị thay.

**main 41 trang, main_vi 42, 28/28 cổng đạt.** Việc tay còn lại rút xuống **2**:
volume/pages/DOI cho bốn tài liệu, và giới hạn số từ abstract.

### 14/12/2026 — DANH MỤC TÀI LIỆU: TRA XONG, VÀ BẮT ĐƯỢC HAI LỖI TÁC GIẢ

Bốn mục tác giả cần tra đã xong, **nhưng kiểm toán bằng script thì ra tám mục
khác cũng thiếu trường** — cùng đúng điều Reviewer #3 phàn nàn mà lần trước
tưởng đã xử lý. Đã sửa cả 12.

| Mục | Thêm/sửa |
|---|---|
| `oakdenrayner2020hidden` | CHIL 2020, tr. 151–159, doi 10.1145/3368555.3384468 |
| `bouthillier2021variance` | Proc. MLSys **3**, tr. 747–769; MLSys KHÔNG cấp DOI → dùng `url` |
| `chakraborty1990freeresponse` | Radiology 174(3):873–881, doi 10.1148/radiology.174.3.2305073 |
| `chakraborty2017observer` | CRC Press 2017, doi 10.1201/9781351228190 |
| `perezgarcia2024raddino` | Nature MI **7**(1):119–130 |
| `wang2017chestxray` | CVPR 2017 tr. 3462–3471 + DOI |
| `woo2018cbam` | ECCV 2018 tr. 3–19 + DOI |
| `sogancioglu2024node21` | TMI **43**(8):2839–2853 |
| `nguyen2022vindr` | Sci Data **9**(1), số bài 429, + DOI |
| `horry2023fullres` | tr. 143016–143036 |
| `ibrahim2025bonesup` | JIIM **38**(6):4276–4292 |
| `gusarev2017bonesup` | tr. 1–7 |
| `juhasz2010bse` | doi 10.1007/978-3-642-13039-7_90, series IFMBE |

**HAI LỖI THẬT, nặng hơn thiếu số trang:**

1. **`horry2023fullres` thiếu hẳn một tác giả.** Ta ghi 9 người, bài có **10** —
   thiếu **Mir, Hasan Saeed**, và Acharya bị đặt sai vị trí (bài để cuối).
   Cũng phải là "Horry, Michael J." chứ không phải "Michael".
2. **`gusarev2017bonesup` thiếu hẳn một tác giả.** Ta ghi 4, bài có **5** —
   thiếu **Khattak, Asad Masood**.

**BẪY SUÝT MẮC — danh sách tác giả arXiv KHÁC bản xuất bản.** Bouthillier trên
arXiv v1 có **17** người (có Dmitriy Serdyuk, ghi "Naz Sepah"); bản MLSys chính
thức có **16** người và ghi "Mohammadi Sepahvand, Nazanin". Nếu lấy từ arXiv thì
đã **thêm một người không phải tác giả** vào danh mục. Quy tắc: lấy danh sách
tác giả từ BIBTEX CỦA NƠI XUẤT BẢN, không lấy từ arXiv.

**Ba mục còn thiếu DOI là ĐÚNG BẢN CHẤT, không phải sót:** `muthyala2026frozen`
(preprint arXiv, đã xác minh 2606.11606 tồn tại, 9 tác giả khớp),
`bouthillier2021variance` (MLSys không cấp DOI).

Đổi tên khoá: `TODO-*` → `oakdenrayner2020hidden` / `bouthillier2021variance` /
`chakraborty1990freeresponse`+`chakraborty2017observer`. Chỗ JAFROC nay trích
**cả hai** — quyển 2017 cho các phép kiểm ý nghĩa mà câu trong bài nói tới, bài
1990 cho nguồn gốc của tên JAFROC.

**Công cụ nên giữ:** script kiểm toán `refs.bib` (regex quét từng entry, so với
bộ trường bắt buộc theo `@type`). Nó bắt được tám mục mà mắt đã bỏ qua hai vòng.
Chạy nó trước mỗi lần nộp.

**Cũng sửa trong thư phản hồi:** mục nhỏ 13 còn ghi "32 trang so với 25" —
nay **41 so với 25**, 22 mục con so với 17, 18 bảng so với 12. Bảng đối chiếu số
bảng đã kiểm lại bằng script so với `main.aux`: **0 dòng lệch**.

Việc tay còn lại rút xuống **MỘT**: giới hạn số từ abstract.

### 14/12/2026 — HƯỚNG DẪN TÁC GIẢ JIIM: HAI YÊU CẦU TA ĐANG VI PHẠM

Tra trực tiếp `link.springer.com/journal/10278/submission-guidelines`.

**1. Abstract: "Please provide an abstract of 150 to 250 words."**

Bản **nộp lần đầu đã 474 từ**, sau khi sửa thành **639**. Vi phạm có từ đầu,
không ai bắt (reviewer lẫn ban biên tập). Nay rút còn **247 từ**, giữ đủ: luận
điểm, +2,9 [+0,7; +5,1] hai giao thức, quy kết phân tầng không tái lập, ngoại
16,5 so với 43,3 và kênh khử xương bằng 0 ngoài tập, và khai sáu khiếm khuyết mã.
Bỏ: đoạn giải thích ngoặc vuông, đoạn single-run estimand, chi tiết 1/3 bác sĩ,
câu "no novelty claimed" (đã có trong Related Work).

**Đã thêm cổng kiểm (mục 8b)** đếm trên NGUỒN, không trên PDF (pdftotext tách
công thức thành nhiều mảnh). Bẫy: `s.index(r"\begin{abstract}")` không cộng
`len(...)` thì `{abstract}` còn lại thành một "từ" → đếm dư 1.

**2. "Revised manuscripts should be prepared with tracked-changes... Please
upload only the tracked-changes version (a clean manuscript version is not
required)."** — Gói nộp KHÔNG có bản này. Đã thêm **mục 7c** dựng bằng
`latexdiff` so với commit đã nộp `13ddaef`.

**Ba bẫy của latexdiff, đều đã mắc:**

| Thử | Kết quả |
|---|---|
| `latexdiff --flatten` trơn | 200 lỗi `Misplaced \omit` — chèn `\DIFadd` vào giữa `&` và `\\` của bảng booktabs |
| thêm `--append-safecmd=toprule,...` | **TỆ HƠN**: 101 lỗi, không ra PDF |
| `--config 'PICTUREENV=...\|table\|tabular'` | **0 lỗi, 43 trang** — coi cả bảng là một khối không đánh dấu bên trong |

**Và hai bẫy nữa:**
- `\newlabel` CHỈ dùng được trong preamble (LaTeX đưa vào `@onlypreamble` sau
  khi đọc `.aux` ở `\begin{document}`). Cần nó để gán lại số cũ cho
  `tab:unstable`(6) và `tab:multi`(7) — hai bảng ĐÃ XOÁ, chỉ còn `\ref` trong
  phần gạch bỏ nên treo.
- `grep -c` trả **exit 1 khi đếm được 0**, nên `$(grep -c ... || echo 99)` nối
  thêm dòng "99" vào biến → cổng báo `(là 0\n99, cần 0)`. Dùng
  `$( { grep -c ... || true; } | head -1 )`.

**RỦI RO NẶNG NHẤT, suýt lọt:** bản tracked-changes dựng từ `main.tex` thường
**LỘ DANH TÍNH** — đã đo: lộ "Xia Bui Van", "Nga Tran Thi Quynh", "buivanxia10",
"Thu Dau Mot", mục Declarations. Mà tạp chí nói chỉ tải lên bản NÀY, tức người
phản biện đọc chính nó. Nay dựng với `\def\blind{}` và có **cổng chống lộ riêng**.
File đổi tên thành `1_manuscript_tracked_changes_blinded.pdf`.

**BASE=13ddaef trong script** — nếu nộp lại vòng nữa thì phải đổi.

### 14/12/2026 — KIỂM TOÁN TOÀN BỘ TÀI LIỆU: `paper/check_refs.py`

Script mới, chạy `python3 paper/check_refs.py` trước mỗi lần nộp. Ba phần:
trường bắt buộc theo `@type`; **đối chiếu từng trường với Crossref theo DOI**
(tiêu đề, volume, pages, năm, **SỐ TÁC GIẢ**, nơi đăng); và khớp khoá trích dẫn
giữa `refs.bib`, `main.tex`, `main_vi.tex`.

Kết quả hiện tại: **ĐẠT**. 12/14 mục có DOI khớp chính xác Crossref. Hai mục
miễn trừ CÓ GHI LÝ DO trong `EXEMPT`. Hai mục trong `VENUE_OK` (Woo, Juhász)
vì Crossref ghi theo series nhà xuất bản (LNCS / IFMBE) còn bib ghi tên hội
nghị — cả hai đều đúng.

**Chính phép so SỐ TÁC GIẢ bắt được hai lỗi mà hai vòng rà soát bằng mắt bỏ
lọt.** Đó là lý do giữ script.

**Phát hiện thêm: bản Việt THIẾU HẲN bốn đoạn Related Work** thêm cho mục 14 của
Reviewer #3 (phân tầng ẩn, phương sai đo chuẩn, phương pháp luận FROC, định vị
đóng góp). Bắt được nhờ so khoá trích dẫn: bản Anh dùng 18 khoá, bản Việt 13.
Đã bổ sung. Nay **cả hai dùng đúng 17 khoá như nhau**, 0 khoá thừa, 0 khoá thiếu.

(Khoá `#1` xuất hiện trong phép so là dương tính giả từ
`\providecommand{\dcite}[2]{\cite{#1}}` ở dòng 29 — script đã lọc.)

**main 41 trang, main_vi 43, tracked-changes 43, 33/33 CỔNG ĐẠT.**
Thư phản hồi: danh mục việc còn lại nay **TRỐNG**.

### 14/12/2026 — SOÁT KỸ TOÀN BỘ: bản Việt THIẾU HAI BẢNG, trong đó có bảng chủ đạo

Soát bằng máy, không bằng mắt. Phép đo hữu ích nhất: **trích mọi con số ở cả hai
bản, chuẩn hoá thập phân, rồi tìm giá trị có ở bản này mà bằng 0 ở bản kia.**
Đếm thô vô dụng (hai bản diễn đạt khác nhau), nhưng "vắng hoàn toàn" thì trúng.

**Bản Việt thiếu đúng hai bảng** (16 so với 18):

| Bảng | Nội dung | Vì sao nghiêm trọng |
|---|---|---|
| `tab:strat` | độ nhạy phân tầng LOOCV, 5 mức × 3 cấu hình | mục "Một minh hoạ" **không có minh hoạ nào** |
| `tab:bone` | khử xương 5 hạt giống RAD-DINO | **bảng kết quả chủ đạo của cả bài** |

Dấu vết dẫn tới: 83,3 / 68,4 / 73,7 / 75,0 / 58,3 (từ `tab:strat`) và 39,3 /
40,2 / 42,0 / 44,7 (từ `tab:bone`) vắng mặt hoàn toàn ở bản Việt.

**Nguyên nhân gốc là một lần tôi "sửa" sai.** Ghi chép 07/12 nói: *"Sửa một tham
chiếu treo tôi tự tạo: `tab:minhhoa-vi` không tồn tại, mục dùng `tab:loocv-vi`."*
Tôi đã chữa tham chiếu treo bằng cách trỏ sang bảng khác thay vì **dựng bảng còn
thiếu**. Cổng "float mồ côi" không bắt được: nó kiểm bảng-không-ai-trỏ-tới, chứ
không kiểm trỏ-tới-nhầm-bảng. Nay đã thêm `tab:phantang-vi` và `tab:khuxuong-vi`.

**Quy tắc:** gặp `\ref` treo, hỏi "bảng này đáng lẽ phải TỒN TẠI chứ?" trước khi
đổi đích. Đổi đích là cách sửa rẻ nhất và cũng là cách giấu mất nội dung.

**Bốn lỗi khác của bản Việt, cùng một gốc — lượt đồng bộ chỉ quét mục MỚI:**

1. **Mục 5 danh mục đóng góp còn nguyên khẳng định ĐÃ RÚT LẠI** — "rút lại cách
   đọc theo cơ chế... *trong khi giữ lại phép đo*". Phép đo đã bị rút từ 06/12.
2. **Thiếu hẳn mục đóng góp về gradient độ khó ngoại** (1.795 so với 12–50, gấp
   36 đến 150 lần). Bản Việt 9 mục nhưng KHÔNG tương ứng 1:1 với 9 mục bản Anh.
3. **Thiếu bốn đoạn Related Work** của mục 14 (bắt được nhờ so khoá trích dẫn:
   Anh 18 khoá, Việt 13).
4. **Abstract 1026 từ** so với 247 của bản Anh. Nay 383 (tiếng Việt dài hơn ~1,5
   lần nên tỉ lệ này là khớp).

**Hai quy ước nghìn lẫn lộn trong bản Việt:** `1.795` (chuẩn Việt) ở hầu hết chỗ
nhưng `1{\kern0.08em}224` ở ba chỗ. Đã thống nhất về dấu chấm.

### Sửa trong bản Anh (ba mục nhỏ)

1. Mục 4.1 và 4.2 **không có `\label`** — không kiểm được bằng máy, và thư phản
   hồi trích "Section 4.2". Đã thêm `sec:aggregate`, `sec:illustration`; xác minh
   đúng là 4.1 và 4.2 từ `main.aux`.
2. **Thư nói "Clopper–Pearson", bài chỉ viết "exact binomial".** Cùng một thứ,
   nhưng người phản biện tra từ khoá sẽ không thấy. Đã đặt tên ở cả hai bản.
3. Bài viết "0,175 mm và chúng tôi làm ở 512×512, tức 0,70 mm/px" — **bỏ bước
   2048 px → 358,4 mm**, nên phép tính không tự chứng minh được. Bản Việt có bước
   ấy. Đã thêm vào bản Anh.

### LẦN THỨ NĂM CÙNG MỘT MẪU LỖI CỔNG KIỂM

Tôi viết phép kiểm "mọi khẳng định trong thư phải tra được trong PDF" rồi dùng
`grep -oi ".\{45\}odds.\{45\}"` — đòi 45 ký tự ngữ cảnh HAI BÊN. `pdftotext` tãi
bảng thành từng dòng ngắn ("Odds ratio" đứng riêng một dòng), nên phép kiểm báo
"KHÔNG THẤY" cho một bảng vẫn hiện đầy đủ ở trang 29. Hai báo động giả nữa cùng
lượt: "Clopper" (bài dùng từ khác) và "404" (bài viết "did not resolve", chính
xác hơn).

Năm hình dạng của cùng một lỗi: (a) đòi CPM chạy lại trùng CPM đã lưu, (b) so độ
dài danh sách FP, (c) đòi đặc trưng trùng bit qua lần dựng lại máy, (d) cổng dò
sai tên file tag, (e) đòi ngữ cảnh cố định quanh chuỗi trong văn bản đã tãi.
**Mẫu chung: tôi kiểm thứ dễ so, không kiểm thứ kết luận phụ thuộc vào.**

### Những thứ đã soát và ĐẠT

- **Số học nội tại, 25 phép**: 25+29+50+38+12=154; 154+93=247; 0,175×2048=358,4;
  358,4/512=0,70; 1795/50=36 và /12=150; 100/50=2,0 và 100/12=8,3;
  1224+361+207+3=1795; 826+600=1426; f=0,747 từ 0,507; √(3,6²+2,6²)=4,44 (đlc
  hiệu 4,2 nằm DƯỚI, đúng như tương quan không âm bắt buộc); n=16,5; 39,7−23,3=16,4.
- **Thư phản hồi**: mọi `Section N.N` và `Table N` khớp `main.aux`, 0 treo.
- **Float mồ côi**: 0 ở cả hai bản.
- **Quy ước khoảng**: 0 vi phạm `\,` ở bản Anh, 0 chỗ bản Việt dùng nhầm kiểu Anh.
- **Cụm đã rút lại**: 0 ở cả hai bản. Ba chỗ bản Việt nhắc "hiệu chỉnh đa so
  sánh" và một chỗ nhắc "nhiễu khởi tạo" đều là phần TỰ KHAI về bản nháp cũ —
  đúng, giữ nguyên.
- **Hình**: 4 hình, 4 nhãn, khớp cả hai bản.
- `check_refs.py`: ĐẠT.

**main 41 trang, main_vi 43, tracked-changes 43, 33/33 CỔNG ĐẠT.**

### 15/12/2026 — HƯỚNG DẪN JIIM TRA LẠI ĐẦY ĐỦ: KHÔNG CÓ GIỚI HẠN ĐỘ DÀI

Đọc trọn trang `link.springer.com/journal/10278/submission-guidelines` (phải
qua browser pane — WebFetch bị chuyển hướng sang `idp.springer.com`, tưởng là
tường đăng nhập nhưng thật ra trang vẫn mở được trong trình duyệt).

| Điều | Hướng dẫn nói gì |
|---|---|
| Độ dài bài | **Không nêu bất kỳ giới hạn nào** — không trang, không số từ, không số bảng/hình |
| Abstract | 150–250 từ |
| Cấp tiêu đề | **tối đa BA cấp** (ta dùng section/subsection/paragraph — đạt, 0 `subsubsection`) |
| Thứ tự phần | Abstract, Introduction, Materials and Methods, Results, Discussion, Conclusions |
| Bảng kiểm báo cáo | "recommended to adhere to the minimum reporting guidelines hosted by the EQUATOR Network", và **phải tóm tắt thành một câu đặt trong mục Declarations**. Danh sách nêu CONSORT/STROBE/PRISMA/STARD/TRIPOD/CARE/AGREE/SQUIRE/CHEERS/ARRIVE. **CLAIM KHÔNG có trong danh sách** |
| Phụ lục | gọi là "Online Resource", đặt tên `ESM_1.pdf`, thân bài phải trích dẫn đến |

**Hệ quả quan trọng:** lời khuyên "rút bài xuống 20–25 trang, đẩy phần kiểm toán
mã sang ESM" **không có cơ sở trong hướng dẫn của tạp chí**. Và nó có rủi ro
thật: phần dài thêm chính là phần Reviewer #3 yêu cầu, đẩy sang phụ lục trông
như giấu đi thứ họ đòi. Thư phản hồi đã khai thẳng 41 trang so với 25.

### 15/12/2026 — HÌNH 1 VÀ 2 BỎ NHÁNH TĂNG CƯỜNG ĐÃ BỊ THAY THẾ

Cả hai hình vẫn vẽ nhánh tăng cường chạy trên cache lệch cặp, dưới nhãn
"+ augmentation". Hình 2 có chú thích cảnh báo; **Hình 1 thì KHÔNG có một chữ
nào**. Tôi đã quyết định hồi 06/12 là "giữ hình vì mục đích của nó là độ rộng
khoảng". Quyết định đó sai sau khi biết cơ chế: nhãn ấy nay là nhãn SAI — đường
đó không đo tăng cường, nó đo một cache hỏng.

**Quy tắc rút ra, viết luôn vào bài:** một DÒNG BẢNG mang được lời cảnh báo ở ô
bên cạnh; một ĐƯỜNG ĐÃ VẼ thì không. Chỗ nào lời cảnh báo không đi theo được
dấu vẽ, bỏ dấu vẽ đi. Vì vậy bảng giữ số cũ (Bảng 11 và 13 có panel dưới), hình
thì bỏ.

Sửa trong `plot_figures.py`: thêm cờ `--with-superseded-aug` (mặc định TẮT) chứ
không xoá mã, để dựng lại hình của bản nộp đầu khi cần. **Hai nhánh còn lại
KHÔNG đổi một bit**: `rng` dùng chung chạy tuần tự plain → unet → aug, bỏ phần
tử CUỐI không chạm được vào hai phần tử trước. Đây là lập luận trên chính mã,
không phải phỏng đoán.

Kiểm cả `submission/figures_tiff/`: TIFF có được dựng lại (froc 559,8K → 470,8K),
không phải bản cũ còn sót.

### 15/12/2026 — BẢNG KIỂM CLAIM 2024 BẮT ĐƯỢC MỘT LỖI THẬT

Dùng **CLAIM 2024 Update** (Tejani và cs., Radiol Artif Intell 2024;6(4):e240300,
doi 10.1148/ryai.240300) — **44 mục**, đáp án Yes/No/N/A. KHÔNG dùng bản 2020
(42 mục). Bản 2024 còn đổi thuật ngữ: ưa "external testing" hơn "external
validation" (bài ta dùng từ cũ, đã nêu rõ trong chính bảng kiểm).

**Mục 1 KHÔNG ĐẠT:** "phải nêu thể loại công nghệ AI trong tiêu đề và/hoặc tóm
tắt". Tiêu đề không có, và **tóm tắt cũng không có một chữ nào** về học sâu,
mạng tích chập hay transformer. Người tìm "deep learning nodule detection" sẽ
không ra bài. Đã sửa câu Phương pháp của abstract để nêu đích danh bộ phát hiện
tích chập, đặc trưng tự giám sát RAD-DINO và nền ResNet-34 — và phải CẮT chỗ
khác để giữ trong 250 từ (nay 249).

Hai mục trả lời **No**, có đoạn giải thích riêng: mục 21 (không có cỡ mẫu định
trước) và mục 36 (bốn bộ dữ liệu đều không công bố nhân khẩu học). Mục 38 trả
lời Yes cho phân định nhưng nói rõ không có hiệu chuẩn.

**Bốn khẳng định tôi viết theo trí nhớ rồi phải sửa sau khi tra bản thảo:**
mục 13 (không được khẳng định VinDr "không công bố" tham số chụp — ta chỉ không
đọc chúng), mục 20 (KHÔNG được nói "một ảnh một bệnh nhân" — bài chỉ nói một
nốt một ảnh, và không bộ nào công bố mã bệnh nhân), mục 25 (phải nêu siêu tham
số KHÔNG độc lập với dữ liệu test), mục 26 (U-Net khử xương CÓ tập validation
10%, bộ phát hiện thì không).

### 15/12/2026 — MỘT CỔNG KIỂM ĐẶT ĐÚNG, VÀ NÓ BẮT ĐƯỢC LỖI CỦA TÔI NGAY

Cổng mới trong mục 7d: "số đoạn giải thích phải BẰNG số mục trả lời No". Nó báo
`(là 3, cần 2)` — tôi viết ba ghi chú (a)(b)(c) nhưng chỉ đánh No cho hai mục;
ghi chú (c) nói về mục 38 vốn trả lời Yes. Bảng và phần ghi chú mâu thuẫn nhau.

Đây là đối chứng cho năm lần đặt cổng SAI đã ghi ở trên: cổng này đo đúng thứ
kết luận phụ thuộc vào (bảng kiểm có tự nhất quán không), nên nó sinh lợi ngay
lần chạy đầu. Trước khi viết một cổng, vẫn là câu hỏi đó: cổng này hỏng thì
điều gì SAI về mặt khoa học?

**Gói nộp nay có 40 cổng** (33 + 7 cổng CLAIM). `ESM_1_CLAIM_checklist.pdf` dựng
ở chế độ ẩn danh, có cổng chống lộ danh tính riêng — vì người phản biện đọc được
file phụ lục. Phải thêm lại tên tác giả khi bài được chấp nhận.

### 15/12/2026 — MÁY CHỦ MỞ LẠI, PHÓNG 11 HẠT GIỐNG ResNet (tổng 16)

Máy sống ở `192.168.1.74` (banner `OpenSSH_10.2p1`), GPU rảnh 855/6144 MiB,
không job nào chạy. **Tôi đã kết luận nhầm là máy còn tắt** — chữ ký 14/12 là
`Host is down`, nhưng người dùng đã bật lại mà tôi không kiểm lại trước khi
báo cáo. Quy tắc: trước khi nói "máy chủ không dùng được", PROBE lại, đừng dựa
vào kết quả của lần kiểm trước.

Một lỗi đọc nữa cùng lượt: tôi chạy `ls runs/ | grep ^scores_resnet | tail -25`
rồi kết luận `scores_resnet2_base_s*` bị THIẾU. Thực ra `tail` cắt mất phần
đầu danh sách. Dùng `tail` trên đầu ra đã sắp xếp rồi suy ra "không có" là
cùng một họ lỗi với các cổng kiểm sai trước đây.

**`resnetrun4.sh`** — hạt 5..15, 22 lần chạy, cùng tag `resnet2_{base,bs}_s{N}`
nên `glob s*` gom đủ 16. Đã kiểm `seed_pooled_ci.py` ghép theo
`sorted(glob)` + `zip`, mà hai danh sách sắp xếp giống hệt nhau (chỉ khác
`base`/`bs` ở cùng vị trí), nên `base_s10` vẫn ghép đúng `bs_s10` dù thứ tự từ
điển là s0, s1, s10, s11… **Lưu ý: cột "seed" mà script in ra là CHỈ SỐ VỊ TRÍ,
không phải số hạt giống.** Vòng lặp từng hạt của tôi in số thật.

**Ba cổng chặn trước khi chạy, đều đã ĐẠT:**
1. Hai config khác đúng các khoá `in_channels` + `resume_dir` — kiểm theo TÊN
   KHOÁ, không đếm số dòng diff.
2. `images_bs`: 247 file, tên khớp, **0 cặp giống hệt ảnh gốc**. Đây là cổng
   chặn cái bẫy `src/dataset.py:65` (thiếu ảnh khử xương thì âm thầm
   `img_bs = img.copy()`, và nhánh "khử xương" sẽ đo đúng SỐ KHÔNG).
3. Pickle của lần chạy chưa xong bị XOÁ chứ không resume — `set_seed()` gọi
   một lần trước vòng fold nên resume giữa đường làm lệch dòng RNG và mất bắt
   cặp. Lần này cổng TỰ XOÁ thay vì `exit 1`, vì job chạy 2 ngày không có người
   trực; vòng lặp vẫn bỏ qua các lần đã có `scores_*.json`, nên **phóng lại là
   tiếp tục được**, không mất phần đã xong.

**DỰ ĐOÁN VIẾT TRƯỚC (lần 5).** Với 5 hạt: −0,2 ± 4,2, gộp −0,2 [−2,8; +2,5].
Tôi đoán 16 hạt cho ước lượng điểm trong khoảng **−1,5 đến +1,5** và khoảng
gộp vẫn CHỨA 0, tức kết quả rỗng được giữ nhưng nay CÓ LỰC. Căn cứ: 3/5 nguồn
nhiễu đã loại (bắt cặp đã sửa, conv1 đã trải, cùng máy), và ước lượng điểm đã
dịch từ +0,7 về −0,2 sau khi sửa thiên lệch vốn bất lợi cho nhánh khử xương —
không còn cơ chế nào tôi biết để kéo nó lên +2,9 như RAD-DINO.

Nếu ra **dương và loại 0**: phải viết lại `sec:arch`, tóm tắt, danh mục đóng
góp — và đó là kết quả ĐÁNG GIÁ HƠN, vì nó nói hiệu ứng khử xương tái lập sang
kiến trúc thứ hai. Nếu ra rỗng có lực: mục 4.5 đổi từ "không chứng minh được
với n=5, cần ~16" thành "đã chạy đủ 16, và vẫn không có". Cả hai đều công bố
được; cái thứ hai là bài tự thực hành khuyến nghị số 3 của chính nó.

### 15/12/2026 — BẢN VIỆT PHẦN HÌNH VÀ CLAIM: ĐÃ XONG TỪ TRƯỚC, NAY CÓ CỔNG

Đi kiểm lại vì hai dòng "**Chưa làm:** đồng bộ bản Việt" (dòng 1818) và
"**CÒN LẠI:** đồng bộ bản Việt" (dòng 2099) vẫn nằm trong file này. Cả hai là
ghi chép LỊCH SỬ của ngày 06/12 và 08/12, đã bị các mục sau thay thế — nhưng
đọc rời ra thì chúng vẫn trông như việc tồn đọng.

Thực tế: commit `17278e9` đã sửa `main_vi.tex` 61 dòng, gồm cả hai chú thích
hình, hai câu trong thân bài, đoạn bất đối xứng hình-vs-bảng, abstract nêu đích
danh công nghệ, và `\paragraph{Hướng dẫn báo cáo.}`. Kiểm lại bằng máy: 12/12
phép parity đạt.

**Cũng kiểm luôn hình thứ ba:** `fig_forest` chỉ vẽ hiệu số khử xương
(A=plain so B=unet) qua 5 hạt giống, không dính nhánh tăng cường;
`fig:vindrcases` là lưới ca VinDr. Nên chỉ Hình 1 và 2 cần sửa, đã sửa đủ.

**Thêm cổng 7e (bốn cổng, tổng 44).** Bản Việt đã trôi khỏi bản Anh BA lần
(28/11, 05/12, 14/12), lần nào cũng bắt bằng tay và lần nào cũng sót thêm một
vòng, vì lượt đồng bộ chỉ quét các mục MỚI. Cổng đo bốn thứ: hai bản cùng số
hình; không chú thích hình nào nhắc tăng cường; cả hai có đoạn giải thích vì
sao bảng giữ dòng cũ còn hình thì bỏ dấu; cả hai abstract nêu đích danh công
nghệ (mục 1 của CLAIM).

Cổng này trả lời được câu hỏi bắt buộc "hỏng thì điều gì SAI về mặt khoa học":
hai bản sẽ khẳng định khác nhau về việc hình vẽ những cấu hình nào — mà một
đường đã vẽ không mang theo được lời cảnh báo, nên đó là một quy kết sai chứ
không phải một lỗi trình bày.

**Đã thử đối chứng** thay vì chỉ xem nó báo ĐẠT: tiêm lại cụm
"The augmentation arm is shown for reference" vào chú thích Hình 1 trên một bản
sao thì cổng trả về 0 và bắt được. Đây là thứ năm lần đặt cổng sai trước đây
thiếu.

Hai dòng "chưa làm" ở trên GIỮ NGUYÊN — sửa nhật ký đã ghi theo ngày là xoá mất
dấu vết của việc gì tồn đọng lúc nào. Mục này là cái đính chính.

### 16/12/2026 — CHỮ KÝ THỨ TƯ: `ConnectTimeout` KHÔNG phủ bước trao đổi banner

19:12 ngày 16/12: `nc -z -w 6 192.168.1.74 2222` **thành công**, nhưng đọc banner
treo tới hết 8 giây. `.66` cho `Host is down`. Tức chữ ký thứ nhất đã ghi —
Windows sống và vẫn forward cổng, phía sau không còn sshd.

**Điều MỚI, phải nhớ:** `~/.cxr/rs` dùng `-o ConnectTimeout=40`, mà tuỳ chọn đó
chỉ phủ `connect()`. Ở chữ ký này `connect()` THÀNH CÔNG, chỗ treo nằm sau nó.
Nên helper không báo lỗi sau 40 giây như tưởng — nó treo **vô hạn**. Đã thấy
chùm `sshpass` với `ELAPSED 12:45:17`, tức treo gần 13 tiếng.

Hệ quả: mỗi lượt kiểm định kỳ tốn 16 phút rồi trả về output RỖNG, và không có
dòng nào nói vì sao. Cách đúng: **bọc ngoài bằng `timeout 60`** và thêm
`-o ServerAliveInterval=10 -o ServerAliveCountMax=3`.

**Phân biệt chữ ký mà không tốn một lần đăng nhập SSH:** `nc -z -w 6 IP 2222`
kiểm bắt tay TCP, rồi `exec 3<>/dev/tcp/IP/2222 && head -c 60 <&3` đọc banner.
Hai phép này không chạm tới lớp xác thực nên không dính giới hạn số lần thử.
Luôn probe bằng chúng TRƯỚC khi gọi `rs`.

| nc | banner | kết luận |
|---|---|---|
| thành công | có banner | sshd sống, lỗi nằm ở xác thực hoặc ở job |
| thành công | treo/rỗng | Windows sống, WSL2 hoặc sshd chết |
| `Host is down` | — | máy tắt hoặc rời mạng |

**Bẫy lặp lại lần thứ hai trong cùng việc:** tôi lại đưa `| tail -10` vào đường
ống chính của một lệnh chạy dài, nên file output rỗng suốt 16 phút và không đọc
được gì giữa chừng. Đúng quy tắc đã ghi 28/11. Lần này nó còn che mất chính
thông tin cần nhất.

**Nguyên nhân chưa biết.** Người dùng đã hoãn Windows Update từ 15/12, nên đây
là nguồn chết THỨ BA, khác cả ngủ lẫn update. Nếu chỉ sshd chết thì
`resnetrun4.sh` vẫn chạy; nếu WSL2 xuống thì job chết. Chỉ phân biệt được khi
vào lại. Job phóng 19:46:49 ngày 15/12, sshd ngừng quanh 06:27 ngày 16/12 →
chạy được ~10,7 giờ trong kế hoạch ~53 giờ.

**Bổ sung cùng ngày — pipe còn LÀM SAI MÃ THOÁT, không chỉ nuốt output.**
Lệnh treo trả về lúc 19:2x: `Read from remote host ...: Operation timed out`,
`client_loop: send disconnect: Broken pipe`, **`[exited with code 0]`**. Thất bại
hoàn toàn mà mã thoát bằng 0, vì `| tail -10` thay mã thoát của `ssh` bằng mã
thoát của `tail`. Mọi cổng kiểm bắt theo `$?` sẽ đọc thành "thành công". Đây là
nửa thứ hai của quy tắc 28/11, trước đây chỉ ghi vế "nuốt traceback": trong zsh
và bash mặc định, mã thoát của một pipeline là mã thoát của lệnh CUỐI. Cần
`set -o pipefail` hoặc bỏ hẳn pipe.

`client_loop:` chỉ in ra khi phiên ĐÃ thiết lập xong, nên lần đó ssh có kết nối
và xác thực được rồi mới mất máy giữa chừng. `service ssh stop` không giết phiên
đang mở; WSL2 xuống thì có. Bằng chứng nghiêng về WSL2 sập, tức job chết theo —
nhưng mới là suy luận từ một dòng lỗi, phải xác nhận bằng `pgrep -cf resnetrun4`
khi vào lại.

### 18/12/2026 — Cùng chữ ký, nhưng probe rẻ có HAI dạng khác nhau

Kiểm lại lúc ~01:3x và ~09:4x ngày 18/12: máy **vẫn ở chữ ký thứ nhất**. ARP cho
`.74` có MAC thật (`a0:80:69:f5:ce:27`) → máy nằm trên mạng; `.66` incomplete →
IP cũ đã bỏ hẳn, đừng dò nữa.

`ssh -v` một lần (có `BatchMode=yes` nên không chạm tới mật khẩu, không tốn lần
thử xác thực) cho đúng câu cần: `Connection established.` rồi
**`Connection timed out during banner exchange`**, rc=255.

**Điều MỚI, phải ghi vào bảng chữ ký:** probe `/dev/tcp` + `head -c 60` không
phải lúc nào cũng treo. Lần cron 01:3x cho **rc=124** (treo, bị `timeout` cắt);
ba lần liên tiếp lúc 09:4x cho **rc=0 với 0 byte** (kết nối đóng ngay). Hai dạng
cùng nghĩa, nhưng nếu cổng kiểm chỉ xem `rc` thì **rc=0 đọc nhầm thành "có
banner"**. Phải xét CẢ `rc` LẪN số byte: có banner = rc 0 **và** bytes > 0.
Prompt của cron đã viết "banner treo/**rỗng**" nên vẫn đúng, nhưng lý do thì nay
mới đo được.

Lưu ý phụ: `nc -z -w 4` trên macOS KHÔNG luôn tôn trọng `-w` ở host không phản
hồi — lệnh dò `.66` chạy quá 30 giây. Bọc ngoài bằng `timeout` cả với `nc`.

### 18/12/2026 (tối) — TÔI CHẨN ĐOÁN NHẦM "MÁY TẮT": thủ phạm là giao diện mạng ở ĐẦU NÀY

Một lượt kiểm cho `nc: Operation timed out` + `arp -n 192.168.1.74` → **`no entry`**.
Tôi báo là máy tắt hoặc rời mạng (chữ ký thứ ba). **Sai.** Lượt sau đó `.74` trả
lời bình thường, ARP có MAC thật — và điểm khác biệt duy nhất là **giao diện**:
lượt báo "no entry" ghi `on en0`, lượt sau ghi `on en8`. Máy Mac đã chuyển mạng
(Wi-Fi sang Ethernet hoặc ngược lại); bảng ARP của giao diện mới còn rỗng và mọi
gói đi sai đường ra.

**Chữ ký thứ ba thiếu một điều kiện:** `Host is down` / `no entry` chỉ có nghĩa
"máy chủ rời mạng" khi giao diện mạng ở ĐẦU NÀY không đổi giữa hai lần đo. Phải
ghi kèm tên giao diện: `arp -n IP` đã in sẵn (`on en0` / `on en8`), và
`route get IP | grep interface` cho biết gói sẽ đi đường nào. Khác tên giao diện
so với lần trước → đo lại, đừng kết luận.

Trạng thái thật của máy chủ lúc này, xác nhận bằng `ssh -v -o BatchMode=yes`
(không chạm mật khẩu, không tốn lần thử xác thực):
`Connection established.` → **`kex_exchange_identification: read: Connection
reset by peer`**. Đúng chữ ký thứ nhất: Windows sống, vẫn forward 2222, phía sau
không có sshd. Vẫn cần gõ ở Windows: `wsl -d Ubuntu -u root service ssh start`.

Lần thứ sáu cùng một mẫu lỗi: tôi đọc một phép đo dễ lấy (`arp` báo no entry) mà
không kiểm điều kiện mà kết luận PHỤ THUỘC VÀO (phép đo có đi qua cùng một
đường mạng không).

### 18/12/2026 — 16 HẠT GIỐNG ResNet XONG (job xong 17/12 21:47). **DỰ ĐOÁN ĐÚNG**

Job sống sót qua đợt mất sshd — suy luận "WSL2 sập kéo job chết" hôm 16/12 SAI.
`~/RESNET4_DONE` ghi 17/12 21:47:12; 22 file mới + 10 cũ = 32, đủ 16 hạt × 2 nhánh.

| | A: cơ sở | B: + khử xương | Hiệu |
|---|---|---|---|
| TB ± đlc (16 hạt) | **32,2 ± 3,3** | **33,4 ± 2,7** | **+1,2 ± 4,3** |

Bootstrap gộp theo ảnh **+1,2 [−0,6; +3,0]**, p = 0,201 (B=3000); B=2000 cho cùng
khoảng, p = 0,187. Dương 9/16. t theo hạt: t=1,11, [−0,9; +3,3].

Từng hạt (nhãn THẬT, từ vòng lặp riêng — KHÔNG phải cột "seed" của
`seed_pooled_ci.py`, cột đó là chỉ số vị trí theo `sorted(glob)`):
s0 −1,4 · s1 +5,8 · s2 +1,8 · s3 −1,9 · s4 −5,2 · s5 +4,8 · s6 +4,7 · s7 +6,4 ·
s8 +1,4 · s9 −0,1 · s10 +5,4 · s11 −6,1 · s12 −1,3 · s13 −4,7 · s14 +6,1 · s15 +3,2

**Dự đoán 15/12: ước lượng điểm −1,5…+1,5 và khoảng gộp vẫn chứa 0. ĐÚNG cả hai
vế** (+1,2; khoảng chứa 0). Lần đúng thứ hai sau ba lần sai liên tiếp.

**Hạt 0–4 tái lập KHỚP TUYỆT ĐỐI** giá trị 5-hạt đã ghi (−1,4/+5,8/+1,8/−1,9/−5,2).
Cùng máy, cùng thư viện thì khớp đến chữ số in ra — khác hẳn việc so với các lần
chạy TRƯỚC khi dựng lại máy.

**Dị thường số học của Reviewer #3 đóng lại hẳn:** √(3,3²+2,7²) = 4,26 so với đlc
hiệu số 4,3 → tương quan hai nhánh **−0,02**, bằng 0 ở n=16 (ở n=5 là +0,09).

**Hai mục phân tầng loại 0, KHÔNG diễn giải:**

| Mức | Hiệu | KTC 95% | p | **BH q** |
|---|---|---|---|---|
| 1 cực khó | +2,8 | [+0,5; +5,9] | 0,015 | **0,075** |
| 3 trung bình | +3,6 | [+0,0; +7,2] | 0,047 | **0,117** |
| 2 / 4 / 5 | −1,5 / +2,6 / −2,6 | chứa 0 | 0,41 / 0,25 / 0,36 | 0,411 |

Không mục nào sống sót BH (cùng ngưỡng bài đã dùng cho phép kiểm dị biệt giao
thức). Mức 1 là chính nhóm sàn 25 nốt — một kết quả dương ở đó, không sống sót
hiệu chỉnh, là **ví dụ minh hoạ cho luận điểm của bài**, không phải ngoại lệ.

**Việc viết lại (CHƯA LÀM):** `sec:arch` đổi từ "không chứng minh được với n=5,
cần ~16" sang "đã chạy đủ 16, vẫn không có"; `tab:arch` thay 5 hạt bằng 16 (giữ
panel dưới cho bản bị thay thế); `sec:noise` cập nhật đlc nhánh cơ sở 3,3 (trước
3,6) và biên độ; tóm tắt, danh mục đóng góp, Thảo luận, Hạn chế, Kết luận; bản
Việt 7 chỗ tương ứng; thư phản hồi mục 3 và 4. Số n≈16 nay là việc ĐÃ LÀM chứ
không phải đề xuất.

### 18/12/2026 — 16 HẠT GIỐNG ĐÃ VÀO BÀI, VÀ GÓI NỘP ĐANG CHỨA **THƯ NỘP LẦN ĐẦU**

Viết xong kết quả 16 hạt vào cả hai bản và thư phản hồi. **main 42 trang,
main_vi 45, tracked-changes 44, 47/47 CỔNG ĐẠT.** Số mục và số bảng **KHÔNG
dịch** (arch=4.5, tab:arch=4, aug=11, pairing=12, ft=13) nên bảng đối chiếu
trong thư vẫn đúng — kiểm bằng script so với `main.aux`, 0 tham chiếu treo.

Chỗ đã sửa trong bài: `sec:arch` đổi tên thành "A Second Architecture: Two Code
Defects, and a Null Result at Sixteen Seeds", `tab:arch` 16 dòng + hai panel
(5 hạt của bản sửa trước, và bản lỗi), ba đoạn mới (ngân sách hạt giống, dấu
đảo, phân tầng kèm BH), `sec:noise`, tóm tắt (250 từ chẵn), đóng góp (thêm một
mục), khuyến nghị 3, Thảo luận, Hạn chế, Kết luận; bản Việt đủ 9 chỗ tương ứng.

**BẪY THẬT TÌM RA KHI DỰNG LẠI GÓI — `submission/upload_to_editorial_manager/
3_cover_letter.pdf` LÀ THƯ NGÀY 16/09, MANG TIÊU ĐỀ CŨ.** `make_submission.sh`
dòng 235 dựng từ `cover_letter.md` (thư lần đầu) chứ không phải
`cover_letter_revision.md`. Cổng duy nhất về thư chỉ dò chỗ trống `[DATE]`, mà
thư cũ **không có chỗ trống nào** nên nó ĐẠT. 44 cổng đạt trong khi gói chứa
đúng thứ CLAUDE.md đã cảnh báo không được tải lên.

Đã sửa ba thứ:
1. Dựng từ `cover_letter_revision.md`, **bằng `xelatex` chứ không `pdflatex`** —
   thư có `U+2212 MINUS SIGN`, pdflatex ném lỗi Unicode rồi KHÔNG sinh file, mà
   `2>/dev/null` nuốt lỗi nên bản cũ còn nguyên và script vẫn in "xong". Nay
   `rm -f` trước, và kiểm `-s` sau.
2. Hai cổng mới: thư phải có mã **JDIM-D-26-04244**, và phải nêu tiêu đề MỚI mà
   không dùng tiêu đề CŨ làm tiêu đề bài. Đối chứng trên chính thư cũ: hỏng cả
   hai.
3. Thông báo cuối mục 7b quy MỌI thất bại thành "CÓ HÌNH TIẾNG VIỆT LẪN VÀO
   GÓI" vì `FAIL` là biến đếm tích luỹ — một lỗi quy kết sai làm người đọc đi
   tìm nhầm chỗ. Nay chỉ dùng khi `vi_leak` thật sự khác 0.

Cũng cập nhật `cover_letter_revision.md`: mục 2 còn ghi "withdrawn pending a
corrected re-run" (đã chạy xong), mục 3 còn ghi "retain the measurement" (đã rút
từ 06/12), và đoạn cuối còn ghi "bốn phân tích còn tồn đọng" (nay trống). Đã
điền `[AUTHORS]`; **`[DATE]` vẫn là việc tay** và cổng nay cảnh báo riêng nó chứ
không coi là lỗi — một cổng hỏng vĩnh viễn thì lần sau sẽ bị bỏ qua thật.

**LẦN THỨ SÁU ĐẶT CỔNG SAI, trong cùng lượt.** Cổng đầu tôi viết là "văn bản
không chứa chuỗi `Aggregate Gains Replicate`". Thư bản sửa **TRÍCH DẪN** tiêu đề
cũ để giải thích việc đổi, nên cổng báo động giả. Phép đo đúng là "thư có mô tả
bài HIỆN TẠI không": tiêu đề mới phải có mặt, phần đầu đặc trưng của tiêu đề cũ
(`Subtlety-Stratified Evaluation of Nodule Detection`) phải vắng. Mẫu chung vẫn
y nguyên: **đo thứ dễ so (có chứa chuỗi) thay vì thứ kết luận phụ thuộc vào
(chuỗi ấy đóng vai trò gì).**

### 19/12/2026 — GÓI NỘP THIẾU HẲN THƯ PHẢN HỒI, VÀ THƯ ẤY TỤT LẠI BẢY CHỖ

Người dùng hỏi làm bước 3 (tải lên Editorial Manager) thế nào. Đi kiểm gói thì
**bước 3 chưa làm được**: `make_submission.sh` **không hề dựng**
`paper/response_to_reviewers.md` (1.179 dòng, 12.154 từ) — grep tên file trong
script ra 0 dòng. Gói chỉ có 5 PDF. Với vòng Major Revisions, thư phản hồi là
tài liệu người phản biện đọc TRƯỚC cả bản thảo. **44 cổng đạt trong khi thiếu
file quan trọng nhất** — không cổng nào hỏi "thư phản hồi đâu".

**Bảy chỗ tụt lại trong chính thư ấy** (đều là di tích của các lượt sửa trước):

1. **Dòng `Title:` mang tiêu đề CŨ** — đúng lỗi tôi vừa đặt cổng cho thư gửi ban
   biên tập hôm 18/12. Tôi đặt cổng cho MỘT file mà không quét file còn lại cùng
   loại. Nay thêm dòng `Previous title:` (thư NÊN nói tiêu đề đã đổi).
2. **HAI bảng đối chiếu số bảng, MÂU THUẪN nhau.** Bảng ở cuối đã dựng lại từ
   `main.aux` hôm 14/12; bảng ở đầu thì không, nên nó còn mang đánh số TRƯỚC khi
   thêm `tab:pairing` (08/12) làm mọi số từ 12 trở đi dịch +1. Người phản biện
   tra "Table 11" nhận HAI câu trả lời khác nhau từ cùng một lá thư. Đã xoá bản
   stale, trỏ tới bản dựng từ aux.
3. **Ba tiêu đề mục: hai sai, một lệch số.** Thư ghi 4.5 là "and the Corrected
   Contrast" (nay là "a Null Result at Sixteen Seeds"), 4.11 là "Unfreezing the
   Backbone…" (nay là "The Penalty Was a Corrupted Feature Cache"), và gọi
   "Which Stratum Benefits…" là 4.9 trong khi nó là **4.10**.
4. **Mục tóm tắt 2** còn ghi kết luận ResNet "withdrawn pending a corrected
   re-run" — đã chạy xong 16 hạt và kết luận đã phục hồi.
5. **Mục tóm tắt 3** còn ghi "The measurement stands" — phép đo đã mất từ 06/12.
6. **Mục 14** còn ghi thư mục tài liệu "is being completed throughout" — xong từ
   14/12, và chính `check_refs.py` bắt được hai danh sách tác giả thiếu người.
7. Số trang 41→42, abstract 247→**248 từ**, "offset sixteen"→seventeen,
   "four sections and four tables are new"→**năm mục con và tám bảng, hai bảng
   bị xoá** (22 so với 17 mục con, 18 so với 12 bảng — đếm từ aux).

**Năm cổng mới, đã đối chứng bằng cách tiêm lại từng lỗi:** thư có mã bản sửa
(1), dòng `Title:` mang tiêu đề mới (bản tiêm lỗi ra 0), đúng MỘT bảng đối chiếu
(bản tiêm ra 2), không lộ danh tính (bản tiêm bắt được), và cảnh báo `[DATE]`.

**Cổng tiêu đề của thư phản hồi đặt KHÁC cổng của thư gửi ban biên tập, có
lý do.** Ở thư gửi ban biên tập, tiêu đề cũ được phép xuất hiện vì thư TRÍCH DẪN
nó; ở đây cũng vậy. Nên cả hai cổng đều đo **vai trò** (dòng `Title:` mang tiêu
đề nào) chứ không đo **sự có mặt** của chuỗi. Đây là bản sửa đúng cho mẫu lỗi đã
lặp sáu lần.

**Lỗi trình bày, bắt được vì đã ĐỌC bản in chứ không chỉ xem cổng:** pandoc coi
xuống dòng thường là dấu cách, nên khối tiêu đề thư dính thành một đoạn chạy dài
— thứ đầu tiên ban biên tập đọc. Sửa bằng hai dấu cách cuối dòng (ngắt dòng cứng
của markdown). Cổng không bắt được loại này; chỉ mở file ra nhìn mới thấy.

**Checklist cũng viết cho LẦN NỘP ĐẦU, không phải vòng sửa.** Thêm mục 2.-1:
vào **Submissions Needing Revision → Revise Submission**, tuyệt đối không
"Submit New Manuscript" (tạo hồ sơ thứ hai, vòng phản biện cũ không nối vào
được); hệ thống mang sẵn file cũ sang nên phải THAY và XOÁ từng mục. Sửa đường
dẫn chết `manuscript/manuscript.pdf` (file thật tên `manuscript_full.pdf`).

**Hai lá thư đi HAI đường, đã ghi rõ vào checklist:** thư gửi ban biên tập vào ô
nhập thư riêng (có địa chỉ, số điện thoại — bài học 16/09); thư phản hồi vào mục
Response to Reviewers, **người phản biện phải đọc được nó**, nên dựng ẩn danh và
có cổng chống lộ riêng.

Gói nay 6 file, **51/51 cổng đạt**. main 42 trang, main_vi 45, tracked-changes
44, thư phản hồi 21 trang. Việc tay còn **ba**: điền `[DATE]` vào CẢ HAI thư,
mở kho GitHub sang public, và tải lên đúng luồng Revise Submission.

### 19/12/2026 — AN DANH NAM TRÊN DÒNG LỆNH, KHÔNG NẰM TRONG FILE. VÒNG SỬA NỘP MÃ NGUỒN, NÊN ĐÓ LÀ LỖ THẬT

Điền ngày 19/12/2026 vào cả hai thư, rồi rà lại toàn bộ. Lần rà này tìm ra lỗi
**nặng nhất của cả gói**, và nó thuộc loại không rút lại được.

**Cả dự án ẩn danh bằng cách truyền `\def\blind{}` CHO pdflatex.** Bản thân file
nguồn chỉ có dòng chú thích `%% \def\blind{}` kèm lời dặn "uncomment before
submitting" — một chỉ dẫn cho người đọc mà không có gì cưỡng chế. Vòng sửa này
nộp **mã nguồn**, và Editorial Manager **tự biên dịch nguồn** rồi đưa PDF cho
người phản biện.

Đã đo, không suy đoán: biên dịch `source/tracked_changes.tex` bằng pdflatex trơn
ra bản **45 trang CÓ tên tác giả, đơn vị công tác, email và link GitHub**. Mọi
cổng ẩn danh của script vẫn ĐẠT trong khi thứ thật sự được nộp thì lộ. Cổng cũ
kiểm `main_blinded.pdf` — một file **do script dựng**, không phải file được nộp.

**Hai lỗi nữa trong cùng file `tracked_changes.tex`, cùng một gốc:** nó được chép
vào `latex_source_flat/` **SAU** khi `flatten_source.py` chạy, nên không hề đi
qua hai phép xử lý mà gói phẳng dựa vào:
- **Chú thích tiếng Việt còn nguyên**, kể cả dòng "tất cả trích dẫn đang là CHỖ
  TRỐNG" từ bản nháp đầu tiên (nay sai), và cả đường dẫn thư mục tạm trên máy này.
- **Hình gọi theo `fig/...`** trong khi gói phẳng để mọi file một cấp → nguồn đã
  nộp dựng ra **43 trang với BỐN khung hình RỖNG**. Lỗi này có từ trước, bị che
  vì mục 7c dựng thử trong thư mục tạm CÓ `fig/`.

**Bản sửa:** một bước python chèn `\def\blind{}` ngay sau `\documentclass` (chèn
theo vị trí `\documentclass`, KHÔNG dựa vào sự tồn tại của dòng chú thích —
latexdiff không giữ khối `%%` đó), bóc chú thích, và viết lại đường dẫn hình.
Kiểm độc lập sau khi sửa: **44 trang, 0 lỗi, 0 hình thiếu, 0 ref treo, 0 `[?]`,
626 dấu thêm / 400 dấu bỏ, không lộ gì.**

**LẦN THỨ BẢY CÙNG MẪU LỖI CỔNG KIỂM, và lần này cổng của chính tôi sập ngay.**
Cổng EM đầu tiên tôi viết chỉ đo **sự lộ**, không đo **nguồn có dùng được
không** — nên bản thảo dựng ra thiếu bốn hình vẫn qua. Phải thêm hai cổng nữa
(0 lỗi biên dịch, 0 dòng `not found: using draft`). Bảy hình dạng của cùng một
lỗi: (a) đòi CPM chạy lại trùng CPM đã lưu, (b) so độ dài danh sách FP, (c) đòi
đặc trưng trùng bit qua lần dựng lại máy, (d) dò sai tên file tag, (e) đòi ngữ
cảnh cố định quanh chuỗi trong văn bản đã tãi, (f) đo sự có mặt của tiêu đề cũ
thay vì vai trò của nó, (g) đo sự lộ mà không đo tính dùng được.
**Quy tắc mới, cụ thể hơn: cổng phải kiểm THỨ ĐƯỢC NỘP, không kiểm thứ script
dựng ra để tự xem.**

**Thư mục nộp gom về một chỗ** (mục 7f mới): `upload_to_editorial_manager/` nay
có đủ 6 PDF + `source/` + `0_HUONG_DAN_TAI_LEN.md` ánh xạ từng file sang từng mục
trong form. Bốn cổng mới, đã đối chứng bằng cách tiêm lại lỗi: thư mục đúng 8 mục
(thiếu một file phải nộp → hỏng; lẫn một file không được nộp → hỏng), `source/`
trùng khít `latex_source_flat/` (sửa một dòng → hỏng), không lẫn hình tiếng Việt,
không còn `[DATE]`.

**Đã rà và ĐẠT:** `check_refs.py`; 15 phép số học nội tại; 0 tham chiếu treo
trong cả hai thư (đối chiếu `main.aux`); bảng đối chiếu khớp aux (8 bảng mới,
2 bảng xoá, 18 bảng); quy ước khoảng (EN 0 vi phạm `\,`, VI 0 chỗ dùng nhầm kiểu
Anh); hai bản cùng 4 hình / 18 bảng / 17 khoá trích dẫn thật.

**Ba báo động giả của chính phép rà, ghi lại để khỏi đuổi lại:** cụm "Declarations"
trong thư phản hồi và ESM_1 là **đúng** — bản ẩn danh bỏ mục Declarations nên thư
phải trích lại nội dung cho người phản biện, còn ESM_1 thì tham chiếu tới mục đó.
Cụm "initialisation spread/variance" trong `main.tex` nằm trong đoạn **tự khai**
về con số "bốn điểm" cũ và trong Methods giải thích thuật ngữ. Khoá `#1` lệch
giữa hai bản là `\providecommand{\dcite}[2]{\cite{#1}}`.

**58/58 CỔNG ĐẠT.** main 42 trang, main_vi 45, tracked-changes 44, thư phản hồi
21, ESM_1 3, trang bìa 3. Việc tay còn **HAI**: mở kho GitHub sang public, và
tải lên theo đúng luồng Revise Submission.

### 19/12/2026 — ĐÃ ĐẨY ĐIỂM THÔ LÊN KHO CÔNG KHAI, VÀ MỘT CỔNG ĐẶT ĐÚNG CHỖ

Kho `github.com/xiabui/cxr` **public từ 16/09** — tôi đã ba lượt bảo người dùng
"mở kho sang public" mà chưa hề probe. Họ sửa. Việc thật khác hẳn: kho đóng băng
ở `pushed_at 2026-09-16`, **86 commit chưa đẩy**, và `runs/` bị `.gitignore`
chặn ở **hai** dòng (6 và 26) nên **chưa bao giờ được commit**. Declarations in
ra một khẳng định kiểm được trong một cú bấm — *"per-image raw detection scores
are released with the code"* — và nó **đang sai trong bản công khai**.

Đã đẩy 87 commit (`96aa130..49d41b4`) kèm 61 file điểm, 21 MB. Xác nhận từ ngoài:
`runs/` có 62 mục trên GitHub.

**Quét trước khi đẩy:** 0 mật khẩu, 0 địa chỉ IP, 0 đường dẫn tuyệt đối trong
trường `config` của mọi file điểm. `.gitignore` nay là `runs/*` + `!runs/*.json`
+ `!runs/README.md`, vẫn chặn pickle/log/thư mục con hàng GB.

**`seed_pooled_ci.json` lưu ở B=500 trong khi bài báo cáo B=3000.** Dựng lại
bằng `--B 3000 --seed 0`: **+2,9 [+0,6; +5,0] p=0,013** so với [+0,7; +5,1]
p=0,012 trong bài. Lệch 0,1 ở mỗi biên là nhiễu RNG bootstrap, đúng cỡ bài đã
khai cho phân tích hai tầng. **KHÔNG dò hạt RNG để ép khớp** — đó đúng là lỗi
bài đang phê. Hạt mặc định là 0 và CÓ gieo, nên file phát hành tái lập đúng
bằng một lệnh, và bản B=500 cũ lấy lại được bằng `--B 500 --seed 0`.

`runs/README.md` ánh xạ từng họ file sang từng bảng (**số bảng lấy từ
`main.aux`**, không đếm tay; đã kiểm cả 18 số và cả 21 tên file được nhắc đều
tồn tại), kèm ba ghi chú thật thà: trường `variants` ghi số CÓ SẴN chứ không
phải số ĐƯỢC DÙNG; chênh lệch 0,1 ở trên; và điểm của vòng sửa (`resnet2_*`,
`aug3_*`, `pub_*`, `bugmis_*`, `tol*`) **không có trong gói** vì nằm trên máy
chủ đã mất quyền truy cập.

**ORCID `0009-0008-0566-6131`** (tác giả liên hệ) vào `paper/title_page.tex`.
Chữ số kiểm tra MOD 11-2 hợp lệ — phép kiểm này tại chỗ và bắt được lỗi gõ.
**KHÔNG tra `orcid.org`**: làm vậy là gửi định danh cá nhân của người dùng ra
dịch vụ ngoài, mà checksum đã đủ cho lỗi gõ; việc liếc tên để lại cho tác giả.
Đã thêm mã vào **cả năm** vòng cổng chống lộ danh tính. Kiểm sau khi dựng: ORCID
xuất hiện **đúng một lần**, ở `1_title_page.pdf` (ban biên tập đọc), **0 lần** ở
cả bốn file người phản biện đọc và 0 trong `source/`.

**CỔNG MỚI (mục 8), và lần này đặt ĐÚNG ngay từ đầu.** Dòng cuối script trước
đây in *"Quan trọng nhất: kho GitHub phải PUBLIC trước khi bấm nộp"* — một lời
nhắc về việc đã xong từ tháng 9, tức chính lỗi người dùng vừa sửa tôi. Thay bằng
`git ls-files 'runs/*.json'`: nó đo **thứ khẳng định khoa học phụ thuộc vào**
(file điểm có được git theo dõi không), không đo thứ dễ đo (kho có public không).
Đối chứng trong một kho tạm: `runs/` bị chặn → đếm 0 → HỎNG; sau khi sửa → 1 →
ĐẠT. Thêm một dòng CHÚ Ý (không phải HỎNG) khi còn commit chưa đẩy — cổng hỏng
vĩnh viễn thì lần sau sẽ bị bỏ qua thật.

**59/59 CỔNG ĐẠT.**

### 19/12/2026 — ĐƯỜNG ĐI ZENODO (tra từ chính trang trợ giúp, không theo trí nhớ)

Người dùng không tìm thấy chỗ nối GitHub. **Nó KHÔNG nằm trong Settings** —
đó là lý do. Thứ tự đúng, ba bước ở ba chỗ:

1. **menu hồ sơ ở thanh đầu trang → Linked accounts** → `Connect` cạnh GitHub.
   Nối luôn ORCID ở đây thì bản ghi tự mang `0009-0008-0566-6131`.
2. **menu hồ sơ → GitHub** (mục này chỉ hiện SAU bước 1) → `Sync now` → tìm
   `xiabui/cxr` → gạt công tắc → **tải lại trang**.
3. **menu hồ sơ → GitHub → chọn kho → `Create release`.** Zenodo chỉ lưu trữ
   khi có *release*, KHÔNG lưu theo commit.

Zenodo cấp **hai** DOI: một cho từng phiên bản và một *concept DOI* trỏ về mọi
phiên bản. Bài phải trích **concept DOI** — khôi phục được máy chủ rồi phát hành
thêm bản thì nó vẫn trỏ đúng.

`help.zenodo.org` đổi slug: `/docs/vcs/enable-repository/` (không phải
`enable-a-repository`), `/docs/vcs/archive-software/vcs-upload/`,
`/docs/profile/linking-accounts/`. Trang `linking-github-repository` là 404.

**`CITATION.cff` đã thêm vào gốc kho.** Zenodo ĐỌC file này để điền tiêu đề,
tác giả và ORCID cho bản ghi; không có nó thì bản ghi lấy `xiabui/cxr` làm tiêu
đề. Dạng tên theo đúng dạng đã chốt: `family-names: "Bui Van"` +
`given-names: "Xia"` → trích dẫn ra *Bui Van, X.*, khớp hồ sơ Scopus.

**CHƯA CÓ GIẤY PHÉP, và đó là quyết định của tác giả.** Kho không có `LICENSE`,
GitHub báo `license: None`, và Declarations chỉ bàn giấy phép của BỐN BỘ DỮ LIỆU
chứ không nêu giấy phép cho mã nguồn và điểm thô của chính nhóm. Không có giấy
phép nghĩa là mặc định bảo lưu mọi quyền — mâu thuẫn với một gói phát hành nhằm
mục đích tái lập. Zenodo bắt chọn giấy phép lúc tạo release. Tôi KHÔNG tự chọn.

### 19/12/2026 — ZENODO v1.0.0: CONCEPT DOI ĐÃ CẮM, VÀ MÃ ĐẦU TIÊN NHẬN ĐƯỢC LÀ MÃ SAI

| | |
|---|---|
| concept DOI (**bài trích cái này**) | `10.5281/zenodo.25409806` |
| DOI phiên bản v1.0.0 | `10.5281/zenodo.25409807` |
| commit lưu trữ | `e3d8a46` = HEAD = origin/main |

**Mã tác giả đưa lúc đầu là `…807`, tức DOI của MỘT phiên bản.** Mã in to ở đầu
trang bản ghi Zenodo là mã phiên bản; concept DOI nằm ở cột phải, khung
**Versions**, trong câu *"You can cite all versions by using the DOI…"*. Hai mã
chênh nhau đúng 1 nên nhìn lướt là lấy nhầm.

**Cách xác minh, rẻ và dứt khoát:** `curl -s https://zenodo.org/api/records/<id>`
trả về CẢ `doi` LẪN `conceptdoi`. Đừng suy ra bằng cách trừ 1 — Zenodo không bảo
đảm quan hệ đó. Cũng đừng tin con mắt trên trang.

Bản ghi đã kiểm qua API: tiêu đề lấy đúng từ `CITATION.cff` (không rơi về
`xiabui/cxr`), `license: mit-license`, `type: software`, ORCID gắn đúng tên.
Ảnh chụp zip mang tên `xiabui-cxr-e3d8a46`, đối chiếu `git ls-tree` ở commit đó:
**61 file điểm**, `LICENSE`, `CITATION.cff`, `runs/README.md` đều có. Tức thứ
Declarations hứa đúng là thứ nằm trong bản lưu trữ vĩnh viễn.

**DOI LÀ THÔNG TIN ĐỊNH DANH, ngang link GitHub** — nó phân giải tới một bản ghi
mang tên hai tác giả và ORCID. Đã thêm `zenodo.25409806` vào **cả năm** danh sách
token chống lộ của `make_submission.sh`, và đặt DOI vào nhánh `\else` của
`\ifdefined\blind`. Kiểm sau khi dựng: 1 lần ở `1_title_page.pdf` (ban biên tập
đọc), **0 lần** ở cả bốn file người phản biện đọc.

**Phép kiểm đáng giữ — biên dịch nguồn ĐÚNG CÁCH EM SẼ LÀM.** Vừa đưa một chuỗi
định danh mới vào `source/*.tex` thì phải kiểm lại chính thứ được nộp, không
kiểm file script tự dựng (lỗi dạng (g) ngày 19/12). Chép `source/` sang thư mục
tạm, chạy `pdflatex` TRƠN (không truyền `\def\blind{}`): ra 0 DOI, 0 tên tác giả,
0 email — vì `\def\blind{}` nằm NGAY TRONG file nguồn.

**Bẫy định dạng:** thêm URL dài vào đoạn Reproducibility bản Việt làm tràn lề
**59pt** — và dòng tràn KHÔNG phải dòng chứa URL, mà là cụm `\texttt{}` ở xa
phía dưới, vì chèn vào giữa đoạn làm dòng chảy lại toàn bộ. Sửa bằng
`\begin{sloppypar}` quanh cả đoạn, như bản Anh vốn đã có. Nhắc lại: cổng tràn lề
chỉ cho biết ĐOẠN nào hỏng, không cho biết câu nào gây ra.

**59/59 cổng đạt.** main 42 trang, main_vi 46, tracked-changes 44, thư phản hồi
21, ESM_1 3, trang bìa 3. Việc tay còn **MỘT**: tải lên theo luồng Revise
Submission.

### 20/12/2026 — VÒNG RÀ NGOÀI: 3 lỗi thật, 2 lỗi ảo, và một hướng sửa SAI phải bác

**Lỗi THẬT (đã sửa):**

1. **Mâu thuẫn giao thức chính, hai chỗ cách nhau một trang.** Mục 3.4 viết
   "one more reason to treat the ten-fold results as primary"; Mục 3.5 viết
   "The primary protocol is leave-one-out". Tra `git show 13ddaef`: câu bỏ-một
   có TỪ BẢN NỘP ĐẦU, còn câu 10-fold là thêm trong vòng sửa. **Bản Việt dòng
   528 đã nói 10-fold là chính**, và thư phản hồi dòng 890 cũng vậy — tức câu
   tiếng Anh mâu thuẫn với CẢ BA chỗ còn lại. Hướng sửa không phải chọn bừa:
   mọi phân tích nhiều hạt giống đều chạy trên 10-fold.
2. **Kết luận còn "1.0 to 2.6"** — số của 5 hạt giống. Sau 16 hạt là 3,3 và 2,7.
   Danh mục đóng góp (dòng 164) đã ghi đúng từ 18/12; chỉ Kết luận bị sót. Đổi
   thành "1.0 to 3.3" ở cả hai bản.
3. **Code availability và Reproducibility trùng gần nguyên văn** (link, DOI,
   danh sách điểm phát hành/không, hai script, giấy phép MIT).

**HƯỚNG SỬA ĐƯỢC ĐỀ NGHỊ LÀ SAI, phải bác.** Người rà bảo giữ nội dung ở
`Code availability` và bỏ `Reproducibility`. Làm thế là **giấu mất thông tin
với người phản biện**: `declarations.tex` nằm trong `\ifdefined\blind\else`
nên bản ẩn danh KHÔNG có mục Declarations, còn `Reproducibility` nằm NGOÀI
guard. Người phản biện chỉ đọc mục thứ hai. Đã làm ngược lại: giữ nguyên
Reproducibility, rút `Code availability` còn link + DOI + giấy phép + ranh giới
bốn bộ dữ liệu (thứ duy nhất không có ở Reproducibility) + một câu trỏ sang.
**Quy tắc: trước khi gộp hai mục trùng nhau, hỏi ai đọc được mục nào.**

**Lỗi ẢO (không sửa gì):**

4. **"Mục 1 mất số, có số 1 lạc trên chữ Abstract".** `pdftotext` trơn tách
   `1` và `Introduction` thành hai dòng; `pdftotext -layout` cho đúng
   `1    Introduction`. Số "1" trên "Abstract" là **số trang ở chân trang 1**.
5. **Dấu trừ ở Bảng 13, trang 17, trang 24.** Kiểm trong chính PDF người phản
   biện đọc: `−3.1 [−8.5, +2.1]`, `+1.8 to −2.3`, `−16.5 [−20.9, −11.9]` đều
   đúng. (`− 3.1` có khoảng trắng khi trích xuất là do `\phantom{0}` căn thập
   phân cho thẳng cột với `−22.1`, không phải lỗi.)

Đây là **lần thứ tư và thứ năm** có người đọc độc lập báo lỗi ký hiệu/định dạng
không tồn tại ở bài này, cùng một nguyên nhân: công cụ trích xuất văn bản.
Chẩn đoán đã có sẵn trong thư phản hồi từ 29/11 — không thêm gì.

**Đã khai mục 1 vào thư phản hồi** (bảng Methods, dòng "Which protocol is
primary"), vì bản tracked-changes sẽ hiện thay đổi đó và Reviewer #3 từng đẩy
đúng hướng này ở mục 6 của họ.

Số mục KHÔNG dịch (4.5, 4.8–4.13) nên bảng đối chiếu trong thư vẫn đúng. Quét
trùng lặp cụm 9 từ sau khi sửa: 0 chỗ còn trùng ở vùng mã nguồn/giấy phép.
**59/59 cổng đạt.** main 42 trang, main_vi 46, ẩn danh 40, tracked-changes 44.

### 20/12/2026 — ZIP MÃ NGUỒN: dựng bằng script, không nén tay

Một số cấu hình Editorial Manager chỉ nhận MỘT file nguồn. Đã thêm
`5_latex_source.zip` vào gói nộp — nhưng dựng bằng chính `make_submission.sh`,
không nén tay: nén tay thì lần dựng lại sau nó sẽ lệch khỏi `source/` ngay, và
lúc đó không ai biết bản nào được tải lên.

```
rm -f $UP/5_latex_source.zip
( cd $UP/source && zip -q -X -D ../5_latex_source.zip * )
```

Nén từ BÊN TRONG `source/` nên entry phẳng; `-D` bỏ mục thư mục, `-X` bỏ thuộc
tính riêng của macOS. Đã kiểm: giải nén ra 10 file cùng cấp, 0 thư mục con.

**Phép kiểm thật sự quan trọng là biên dịch bản giải nén y như EM sẽ làm** —
`pdflatex` trơn, không truyền gì: **44 trang, 0 lỗi, 0 hình thiếu, 0 lộ danh
tính**, khớp đúng PDF trong gói. Nếu EM dựng ra 43 trang không dấu sửa thì nó
đã lấy `main.tex` chứ không phải `tracked_changes.tex`.

**Cổng mới (tổng 60), đối chứng bốn cách rồi mới tin:**

| Tình huống | Kết quả |
|---|---|
| nguyên bản | 0 (đạt) |
| thêm file vào `source/` | 1 (bắt được) |
| thêm file vào zip | 1 (bắt được) |
| zip có thư mục con | 1 (bắt được) |

Lần đầu thử "thêm file vào zip" tôi dùng `zip ... /etc/hostname`, `zip` từ chối
với *"Nothing to do!"* nên cổng trả 0 và trông như **hỏng**. Suýt kết luận cổng
sai trong khi phép tiêm mới là thứ không chạy. Quy tắc: khi đối chứng một cổng,
phải kiểm rằng **phép tiêm lỗi đã thật sự xảy ra**, không chỉ xem cổng trả gì.

Cổng đo thứ kết luận phụ thuộc vào (EM giải nén ra có đúng bộ nguồn không), chứ
không đo thứ dễ đếm (kích thước, số byte) — tránh đúng bảy hình dạng lỗi cổng đã
ghi ở trên.

**60/60 cổng đạt.**

### 20/12/2026 — NGÀY TRÊN THƯ: cổng CẢNH BÁO, không phải cổng HỎNG

Hai lá thư đề 19/12 trong khi nộp ngày 20/12. Chỉ có đúng hai chỗ mang ngày
(`cover_letter_revision.md` dòng 3, `response_to_reviewers.md` dòng 7); bản
thảo, trang bìa và ESM_1 không có ngày nào.

Thêm cổng so ngày trên thư với `date "+%-d %B %Y"`, **dạng CẢNH BÁO** chứ không
phải HỎNG: gói được dựng lại nhiều lần trước ngày nộp thật, nên một cổng hỏng
mỗi lần như thế sẽ bị bỏ qua thật — đúng lý do cổng `[DATE]` cũng để ở dạng
cảnh báo. Khi khớp thì in dòng ĐẠT, nên nó vẫn là một xác nhận chủ động chứ
không im lặng.

Đối chứng: tiêm lại ngày 19/12 → in `CHÚ Ý: 3_cover_letter.pdf đề ngày
"19 December 2026", hôm nay là "20 December 2026"`. Khôi phục → ĐẠT.

**KHÔNG đổi `publication_date` của bản ghi Zenodo (2026-12-19)** — release thật
sự xảy ra hôm 19, và đó là dữ kiện chứ không phải chỗ trống cần điền.

**61/61 cổng đạt.** Gói: 6 PDF + `5_latex_source.zip` + `source/` + hướng dẫn.

### 20/12/2026 — LỖ THẬT TÌM RA KHI MỞ FORM: không có `tracked_changes.bbl`

Dropdown item type của Editorial Manager có 8 mục, trong đó **LaTeX Supporting
File(s) (if applicable; *.sty, *.bib, *.bbl, *.nls etc.)** — danh sách đuôi file
KHÔNG có `.tex`. Nghĩa là file `.tex` chính đi vào mục **Blinded Manuscript**,
còn mục kia chỉ dành cho file phụ trợ. Và **không có mục nào cho thư gửi ban
biên tập** → xác nhận thư ấy vào ô Comments, đúng bài học 16/09.

**Lỗ thật, phát hiện nhờ mô phỏng đúng cái EM làm:** `tracked_changes.tex` dùng
`\bibliography{refs}`, mà lệnh đó đòi `<jobname>.bbl`. Gói chỉ có `main.bbl`.
Nếu EM chạy **pdflatex không kèm bibtex** — rất thường gặp — thì:

| | pdflatex + bibtex | **chỉ pdflatex** |
|---|---|---|
| trang | 44 | **43** |
| chỗ `[?]` | 0 | **26** |
| mục References | có | **không có** |

Bài mất sạch danh mục tài liệu, mà cổng cũ KHÔNG bắt được vì nó tự chạy bibtex
— tức nó mô phỏng trường hợp TỐT thay vì trường hợp xấu nhất. Đúng mẫu lỗi cổng
đã ghi bảy lần: **đo thứ mình kiểm soát, không đo thứ bên kia thật sự làm.**

**Bản sửa:** script nay sinh `.bbl` cho TỪNG jobname (`tracked_changes.bbl` và
`main.bbl`) rồi đưa vào gói nguồn. Cổng mô phỏng EM đổi sang chạy **pdflatex
trơn ba lượt, không bibtex**, và thêm hai phép đo mới: 0 chỗ `[?]`, và số trang
phải BẰNG `1_manuscript_tracked_changes_blinded.pdf`.

Kiểm bản cuối từ chính file zip: 11 file, chỉ pdflatex → **44 trang, 0 chỗ
`[?]`, có mục References**.

**63/63 cổng đạt.**

### 20/12/2026 — FORM EM VÒNG SỬA: "PDF is not allowed at this stage"

Mở được form mới biết, không đoán được từ trước:

- **Ba mục BẮT BUỘC**: Blinded Manuscript, Author's Response to Reviewers'
  Comments, Title Page.
- **"only to submit your editable source files (i.e. Word, Tex). PDF is not
  allowed at this stage."** Mà trang bìa và thư phản hồi của ta chỉ có bản PDF.
  Đã dựng thêm `1_title_page.docx` và `4_response_to_reviewers.docx` bằng pandoc
  trong chính `make_submission.sh`. Giữ cả PDF để đối chiếu.
- **Zip được chấp nhận**: *"individually or as a single zip file"*.
- **`LaTeX Supporting File(s)` bị giới hạn theo ĐUÔI FILE** (`*.sty, *.bib,
  *.bbl, *.nls`) — nó hiện cho `refs.bib` nhưng KHÔNG hiện cho `fig_*.pdf`.
  Nên bốn hình phải chọn **Figure**. Lời khuyên trước đó của tôi ("để hình ở
  LaTeX Supporting File cho khỏi bị đổi tên") là bất khả.

`title_page.tex` có `\input{declarations.tex}` mà **pandoc không tự đọc
`\input`**, phải gộp trước rồi mới chuyển.

**Hai chiều ẩn danh NGƯỢC NHAU, nên gác riêng:** trang bìa PHẢI mang tên tác
giả và ORCID (ban biên tập đọc); thư phản hồi PHẢI KHÔNG mang (người phản biện
đọc). Đã kiểm: `response_to_reviewers.md` sạch từ gốc, 0/9 token.

**LẦN THỨ TÁM ĐẶT CỔNG SAI — và lần này nó báo hỏng một file hoàn toàn đúng.**
Tôi viết cổng "trang bìa .docx đủ **7** mục khai báo" với danh sách gõ tay từ
trí nhớ. `declarations.tex` thật ra có **10** `\paragraph`, và chuỗi
"Consent to participate" không khớp vì mục đầy đủ là "Consent to participate
and for publication." Cổng báo HỎNG trong khi .docx không thiếu gì.

**Bản sửa, và đây là dạng đúng cho mọi cổng loại này:** suy danh sách TỪ CHÍNH
NGUỒN (`re.findall(r"\\paragraph\{([^}]*)\}", declarations.tex)`) rồi đếm mục
nào vắng trong .docx. Cổng và thứ nó kiểm nay đọc cùng một nguồn, nên không
trôi được. Đối chứng ba cách: nguyên bản 0; giấu một mục khỏi docx → 1; thêm
một mục vào .tex → 1.

**Quy tắc bổ sung:** cổng không được chứa một danh sách gõ tay về nội dung của
file khác. Nếu phải gõ, nó sẽ sai vào ngày file kia thay đổi — hoặc ngay hôm nay.

**`.DS_Store`:** Finder tạo khi người dùng mở thư mục nộp; cổng kiểm kho dùng
`ls` nên KHÔNG thấy file ẩn, tức nó kiểm một thư mục khác thư mục thật. Đổi
sang `ls -A` + `find -delete`.

**66/66 cổng đạt.** Gói 11 mục.

### 20/12/2026 — **ĐÃ NỘP BẢN SỬA R1.** Những gì học được từ chính cái form

Nộp qua **Submissions Needing Revision → Revise Submission** trên
JDIM-D-26-04244, ngày 20/12/2026, sớm hơn hạn 09/01/2027 hai mươi ngày.

**Bộ file đã nộp và item type (ghi lại cho vòng sau):**

| File | Item type |
|---|---|
| `source/tracked_changes.tex` | Blinded Manuscript |
| `source/tracked_changes.bbl` · `source/refs.bib` | LaTeX Supporting File(s) |
| 4 × `source/fig_*.pdf` | Figure |
| `1_title_page.docx` | Title Page |
| `4_response_to_reviewers.docx` | Author's Response to Reviewers' Comments |
| `ESM_1_CLAIM_checklist.pdf` | Supplementary Material |
| thư gửi ban biên tập | dán vào ô **Comments** (không phải file) |

**KHÔNG nộp:** `main.tex`, `main.bbl`, `declarations.tex`, `claim_checklist.tex`
(hai file `\documentclass` cùng lúc thì EM có thể dựng nhầm file),
`2_manuscript_blinded.pdf`, `5_latex_source.zip` (đã tải từng file).

**BỐN điều chỉ biết khi mở form, không đoán được từ trước:**

1. **"PDF is not allowed at this stage"** — chỉ nhận nguồn sửa được (Word, Tex).
   Ba mục BẮT BUỘC là Blinded Manuscript, Author's Response, Title Page; hai mục
   sau ta mới có PDF nên phải dựng `.docx`.
2. **`LaTeX Supporting File(s)` lọc theo ĐUÔI FILE** (`*.sty, *.bib, *.bbl,
   *.nls`). Nó không hiện cho `.pdf`, nên hình phải chọn **Figure**.
3. **Ô Comments mang sẵn THƯ NỘP LẦN ĐẦU (16/09)** — không trống. Thư cũ mang
   tiêu đề cũ và SÁU khẳng định bài đã rút lại (bốn điểm dao động, hiệu chỉnh đa
   so sánh, "0–8% under every configuration", khung hai giao thức, câu "every
   confidence interval", và cả hai dòng số trang `1`/`2` lọt vào khi dán từ PDF).
   Phải `Cmd+A` xoá sạch rồi dán mới. **Mọi ô mang nội dung cũ đều phải coi là
   nội dung PHẢI THAY, không phải nội dung mặc định.**
4. **Manuscript Data cũng mang tiêu đề và abstract CŨ.** Dòng tác giả, tiêu đề
   và abstract của bài xuất bản lấy từ đây chứ không lấy từ `.tex`.

**PDF hệ thống dựng: 82 trang, và đó là bình thường** — nó ghép NĂM tài liệu:
trang bìa hành chính + thư (1–3), **bản thảo (4–47, đúng 44 trang)**, phiếu
Supplementary (48), thư phản hồi (49–78), trang bìa (79–82). Phần dựng từ Word
khác phông so với phần LaTeX vì EM chuyển từng mục bằng một bộ chuyển riêng —
không phải lỗi.

**Đã kiểm trên chính PDF đó trước khi duyệt:**

| Phép đo | Kết quả |
|---|---|
| Bản thảo | 44 trang, khớp đúng bản dựng ở máy |
| Trích dẫn | 17 mục `[1]`–`[17]`, **0 chỗ `[?]`** → `tracked_changes.bbl` đã ăn |
| Hình | 4 hình trong thân bài (trang 15–16, 24) + 17 ảnh raster |
| Dấu sửa latexdiff | còn nguyên, đỏ gạch / xanh gạch dưới |
| **Lộ danh tính trang 4–47** | **0** |

**Không kiểm được từ file này:** bản người phản biện nhận là một lần dựng KHÁC,
EM tự loại mục Title Page ra. Ẩn danh ở đây là ẩn danh theo CẤU TRÚC (tên nằm ở
một mục riêng, và nguồn đã nướng sẵn `\def\blind{}` bên trong file), không phải
nhờ một bước lọc nào của ta.

**Việc cho vòng sau, nếu có R2:** `BASE=13ddaef` trong bước dựng tracked-changes
phải đổi thành commit của lần nộp R1 này; nếu không, bản diff sẽ hiện lại toàn
bộ thay đổi của R1 mà người phản biện đã đọc rồi. Và `ESM_1` phải dựng lại CÓ
tên tác giả khi bài được chấp nhận.

**Lịch chờ, suy từ chính vòng đầu:** nộp → phân công phản biện 8 ngày → quyết
định 10 tuần. Vòng sửa thường nhanh hơn. Đáng hỏi tạp chí nếu đứng ở
*Editor Invited* quá 3–4 tuần; *Under Review* kéo dài là bình thường.

### 31/12/2026 — R2 (MINOR REVISION): BẢN SỬA, THƯ VÀ GÓI NỘP ĐÃ DỰNG

Quyết định vòng 2: Reviewer #3 đề nghị *Minor revision*. Bản sửa nằm ở nhánh
`cpu-nhan-vindr-xuong-che`. Thân bài 42 → 35 trang, 16 → 14 mục con Results, 17
bảng; mục 4.12, 4.13 và phần truy lỗi của 4.11 cũ sang `esm2.tex`. Thư mới:
`paper/response_to_reviewers_r2.md`, `paper/cover_letter_r2.md`. Gói R1 giữ ở
`submission_R1/`. `make_submission.sh` nay so với `BASE=d00f428`, chạy ~26 giây.

**Bài học: đọc TOÀN VĂN báo cáo phản biện, không đọc bản tóm tắt.** Tôi làm theo
sáu gạch đầu dòng rồi báo "xong"; toàn văn .docx đòi nhiều hơn hẳn.

**Ba khẳng định sai của chính tôi, bắt được khi viết thư:**
1. Nhóm sàn: R1 ghi 0–8%, tôi "sửa" thành 0–16% (`c53ead2`) vì chỉ xem file
   `ci_compare_*`. Đếm trên cả 200 file điểm JSRT: **0–6/25 (0–24%)**, trung bình
   nhánh 1,0–12,8%.
2. "Phiên bản CUDA khác": PyTorch 2.5.1+cu121 ở CẢ HAI máy. Khác đã biết: driver,
   hệ điều hành, Python. Nguyên nhân chưa cô lập.
3. "Mã phát hành ghi đủ ba trường": không script nào ghi. Đã bổ sung vào mã.

Mã trên kho từng CŨ HƠN mã đã chạy trên máy chủ; trước khi phát hành phải so
md5 hai bên. `seed_pooled_ci.py` luôn ghi đè `runs/seed_pooled_ci.json` (file phát
hành) — chạy nó trong thư mục tạm có `runs/` riêng.

**Minor 4 đã kiểm (31/12/2026):** `check_raddino_overlap.py` trên danh sách ảnh
RAD-DINO: 0/1.426 mã VinDr, 0 tên theo định dạng JSRT hay VinDr. Cùng lúc lộ ra số
748.336 trong bài R1 là sai, đúng là **882.775** (mục (i) trong thư R2).

### 31/12/2026 — RÀ CÁC KHẲNG ĐỊNH VỀ CÔNG TRÌNH CỦA NGƯỜI KHÁC: sáu chỗ SAI, qua hai vòng phản biện không ai bắt

Tra từng nguồn (arXiv toàn văn, tóm tắt PubMed) thay vì dựa vào ghi chép cũ:

1. **"Chưa ai kiểm khử xương với việc phát hiện nốt" — SAI.** Oda 2009 và Li 2011 (cả
   hai trên JSRT), Freedman 2011, Schalekamp 2013 (phân tầng theo độ dễ thấy), Novak
   2013 (CAD, đăng trên chính tạp chí này khi còn tên J Digit Imaging), Kim 2023.
2. **Horry "sụp đổ/thất bại gần hoàn toàn" — SAI.** Bảng 8 của họ: ~58% ở mức cực khó.
   Câu trích của ta còn lược mất "such as dual energy CXR image acquisition".
3. **"Nốt dễ chiếm đa số" — SAI với JSRT**: mức 1–2 có 54, mức 4–5 có 50. Mục 1 của
   file này vẫn mang luận điểm cũ; lập luận đúng là CPM tính mọi nốt ngang nhau.
4. **BSE-JSRT KHÔNG phải ảnh hai mức năng lượng**, mà do thuật toán xử lý ảnh JSRT. Mục
   "RÒ RỈ" ngày 25/11 lập luận sai chỗ này; thí nghiệm và kết quả vẫn đúng.
5. "Tái lập độc lập Muthyala" — ta không hề kiểm điều đó. Đã bỏ.
6. Số ảnh RAD-DINO (mục 8b.1).

**Quy tắc: mọi câu dạng "chưa ai làm X" phải có một lượt tìm PubMed đi kèm; mọi câu nói về
kết quả của bài khác phải tra bảng gốc. Khi trích có dấu \ldots, đọc phần bị lược.**
