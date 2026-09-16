# Quy trình nộp bài — làm theo đúng thứ tự

`./make_submission.sh` lo phần dựng và kiểm tra tự động. File này là phần
**máy không làm thay được**.

---

## GIAI ĐOẠN 0 — trước khi đụng tới hệ thống nộp bài

### 0.1 Đọc Instructions for Authors của đúng tạp chí, phiên bản hiện hành

**Làm việc này trước tiên, không phải sau cùng.** Yêu cầu định dạng thay đổi
theo năm, và mọi thứ dưới đây là mặc định chung của Springer, không phải luật.
Nếu tạp chí nói khác thì nghe tạp chí.

Cần rút ra bốn thông tin:

- [ ] Giới hạn số từ của bài và của tóm tắt
- [ ] Tóm tắt có cấu trúc hay không (bài đang để **có cấu trúc**: Background /
      Methods / Results / Conclusions)
- [ ] Định dạng hình bắt buộc (bài đang có sẵn **cả vector PDF/EPS lẫn TIFF**)
- [ ] Phản biện kín một chiều hay hai chiều — quyết định mục 0.3

### 0.2 Mở kho mã nguồn sang PUBLIC

Bài đã in thẳng câu "code is available at `https://github.com/xiabui/cxr`".
Câu đó **hiện đang sai** nếu kho còn riêng tư, và trong bản thảo không còn ghi
chú nào nhắc bạn nữa.

- [ ] Chuyển kho sang public
- [ ] Mở link ở cửa sổ ẩn danh để chắc chắn người ngoài xem được
- [ ] Kiểm tra `runs/scores_*.json` có trong kho — đó là thứ làm cho câu
      "mọi khoảng tin cậy tính lại được" thành sự thật

### 0.3 Nếu tạp chí phản biện kín hai chiều

Link GitHub mang tên tài khoản `xiabui` sẽ lộ danh tính ngay.

- [ ] Tải bản chụp kho lên **Zenodo** hoặc **Figshare** (miễn phí, có DOI)
- [ ] Thay link trong `main.tex` bằng DOI ẩn danh, dựng lại
- [ ] Chuẩn bị thêm bản thảo đã gỡ tên tác giả và đơn vị công tác
- [ ] Đổi lại link GitHub sau khi bài được nhận

---

## GIAI ĐOẠN 1 — chuẩn bị nội dung

### 1.1 Thông tin tác giả

- [ ] **Địa chỉ đầy đủ** của đơn vị công tác. Bài đang ghi
      `Thu Dau Mot University, Vietnam`. Springer thường đòi cả thành phố và
      tỉnh. Bạn rõ tên đơn vị hành chính hiện hành hơn tôi — bổ sung nếu form
      bắt buộc.
- [ ] **ORCID** cho cả hai tác giả. Miễn phí, đăng ký ở orcid.org mất năm phút,
      và nhiều tạp chí Springer bắt buộc với tác giả liên hệ.
- [ ] **Email**. Đang là Gmail. Nếu có email theo tên miền trường thì dùng nó —
      một số biên tập viên coi đó là tín hiệu xác thực đơn vị công tác.
- [ ] Đồng tác giả đã đọc và **đồng ý** với bản cuối. Mục Author contributions
      đã viết là "cả hai tác giả đã đọc và duyệt bản thảo cuối" — phải đúng.

### 1.2 Thư gửi ban biên tập

- [ ] Sửa `cover_letter.md`: điền tên tạp chí, tên Tổng biên tập, ngày tháng
- [ ] Đọc lại xem có câu nào nói quá so với bài không

### 1.3 Quét trùng lặp

- [ ] Quét `for_plagiarism_scan/CXR_paper_EN.docx`
- [ ] Nếu tỉ lệ cao, xem nó rơi vào đâu trước khi lo. Phần mô tả bộ dữ liệu và
      định nghĩa FROC trùng cao là **bình thường** — mọi bài trong lĩnh vực đều
      viết gần giống nhau. Phần đáng lo là trùng ở Thảo luận hoặc Kết luận.
- [ ] Bật tuỳ chọn loại trừ thư mục tài liệu tham khảo nếu công cụ có

---

## GIAI ĐOẠN 2 — điền form nộp bài

Hệ thống: `https://www.editorialmanager.com/jdim/default2.aspx`

- [ ] **Chọn mô hình subscription, KHÔNG chọn open access.** Đây là chỗ quyết
      định bạn trả 0 đồng hay gần 5.000 USD. Hệ thống thường hỏi ở bước gần
      cuối và chọn sẵn open access. Đọc kỹ.
- [ ] Article type: **Original Research** (hoặc tên tương đương)
- [ ] Tải `manuscript/manuscript.pdf`
- [ ] Tải hình rời nếu tạp chí yêu cầu — dùng `figures_vector/` trước, chỉ dùng
      `figures_tiff/` khi form từ chối vector
- [ ] Dán tóm tắt và từ khoá vào ô riêng (hệ thống không tự rút từ PDF)
- [ ] Đề xuất người phản biện nếu form có mục đó
- [ ] **Đọc bản PDF do hệ thống tự dựng lại** trước khi bấm nộp. Editorial
      Manager dựng lại PDF từ file bạn tải lên, và đó mới là bản người phản
      biện đọc. Kiểm tra hình không bị vỡ và công thức không bị mất.

---

## GIAI ĐOẠN 3 — sau khi nộp

- [ ] Lưu số hiệu bản thảo (manuscript number)
- [ ] Gắn thẻ git cho đúng bản đã nộp:
      `git tag -a submitted-jdim-YYYYMMDD -m "ban nop"` rồi `git push --tags`
- [ ] Đừng nộp song song nơi khác. Nộp trùng là vi phạm đạo đức xuất bản và
      các tạp chí có kiểm tra chéo.

---

## Nếu bị từ chối

Hai kết quả âm và phần hiệu chỉnh đa so sánh trong bài **là điểm mạnh**, đừng gỡ
chúng ra để bài trông đẹp hơn. Nếu người phản biện đòi gỡ, đó là dấu hiệu bài
không hợp tạp chí đó chứ không phải bài có vấn đề.

Thứ tự hạ dần gợi ý: Journal of Digital Imaging → Scientific Reports (có phí) →
Computers in Biology and Medicine → workshop của MICCAI hoặc IEEE EMBC.
