# Quy trình nộp bài — làm theo đúng thứ tự

> **ĐANG CHUẨN BỊ R2 (01/01/2027).** JDIM-D-26-04244. Kết luận chính đã đổi:
> mức tăng +2,9 của R1 là do dropout chỉ có ở một nhánh; khi hai đầu phát hiện
> đồng nhất, hiệu số là −0,7 [−2,2; +0,8] qua 16 hạt giống. Tiêu đề và abstract
> cũng đổi theo.
>
> Thứ tự bắt buộc cho R2:
> 1. Tác giả gửi `paper/note_to_editor_r2.md` cho ban biên tập, chờ hướng dẫn.
> 2. Đẩy mã và điểm thô lên GitHub, tạo release mới (thư phản hồi nói kho đã có
>    các file này, nên phải làm TRƯỚC khi nộp).
> 3. Chạy lại `./make_submission.sh`, rồi làm theo
>    `submission/upload_to_editorial_manager/0_HUONG_DAN_TAI_LEN.md`. File đó là
>    danh sách đúng cho R2; bảng file ở mục 2.0 dưới đây là của R1.
>
> R1 đã nộp 20/12/2026 (commit `d00f428`, là `BASE` của bản tracked-changes).
> Khi bài được chấp nhận phải dựng lại `ESM_1` và `ESM_2` CÓ tên tác giả.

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

### 0.2 Kho mã nguồn — ĐÃ ĐẨY, ĐÃ LƯU TRỮ, ĐÃ CẮM DOI

Kho `https://github.com/xiabui/cxr` public từ 16/09, và từ **19/12 đã có đủ**
(kiểm từ ngoài qua API, không phải từ máy này):

| Đo | Trước 19/12 | Nay |
|---|---|---|
| `pushed_at` | 2026-09-16 | 2026-12-19 |
| commit chưa đẩy | 86 | **0** |
| file điểm trên kho | 0 | **61** + chỉ mục |
| `license` | None | **MIT** |

- [x] Đẩy toàn bộ commit của bản sửa.
- [x] `runs/` bỏ khỏi `.gitignore` (nay là `runs/*` + `!runs/*.json`), 61 file
      điểm đã commit. Quét trước khi đẩy: 0 mật khẩu, 0 IP, 0 đường dẫn tuyệt
      đối trong trường `config`.
- [x] `runs/README.md` ánh xạ từng họ file sang từng bảng, số bảng lấy từ
      `main.aux`.
- [x] `LICENSE` MIT + `CITATION.cff` (GitHub đã phân tích được: hiện nút *Cite
      this repository*, dựng ra `Bui Van, X., & Tran Thi Quynh, N.`).
- [x] Ba câu quá lời đã sửa — bài **không còn** hứa "every/all intervals", mà
      nêu đúng phần nào tái tạo được.
- [x] **Release Zenodo v1.0.0 + concept DOI đã cắm vào bài** (19/12/2026).

      | | |
      |---|---|
      | concept DOI (**dùng cái này**) | `10.5281/zenodo.25409806` |
      | DOI của phiên bản v1.0.0 | `10.5281/zenodo.25409807` |
      | commit được lưu trữ | `e3d8a46` = HEAD = origin/main |
      | nội dung ảnh chụp | 61 file điểm + `runs/README.md` + `LICENSE` + `CITATION.cff` |

      **Bẫy đã mắc và đã bắt:** mã in to ở đầu trang bản ghi Zenodo là DOI của
      MỘT phiên bản. Concept DOI nằm ở cột phải, khung **Versions**, trong câu
      *"You can cite all versions by using the DOI…"*. Hai mã chỉ chênh nhau 1,
      nên nhìn lướt rất dễ lấy nhầm. Xác minh bằng API chứ đừng đoán:
      `curl -s https://zenodo.org/api/records/<id>` trả về cả `doi` lẫn
      `conceptdoi`.

      Bản ghi đã kiểm: tiêu đề lấy đúng từ `CITATION.cff` (không phải
      `xiabui/cxr`), `license: mit-license`, `type: software`, ORCID
      `0009-0008-0566-6131` gắn đúng tên.

      Đã cắm vào `declarations.tex`, mục Reproducibility của `main.tex` và
      `main_vi.tex`. Mã DOI nay nằm trong **cả năm** danh sách token chống lộ
      danh tính của `make_submission.sh` — nó phân giải tới một bản ghi mang
      tên tác giả, nên nó là thông tin định danh y như link GitHub. Kiểm sau
      khi dựng: xuất hiện ở `1_title_page.pdf` (ban biên tập đọc), **0 lần** ở
      cả bốn file người phản biện đọc và 0 lần trong PDF mà EM dựng từ
      `source/`.
- [x] Các file điểm và script còn thiếu ở R1 đã lấy từ máy chủ về `runs/`.
- [x] Mở link ở cửa sổ ẩn danh — đã kiểm qua API không đăng nhập.

### 0.3 Phản biện kín hai chiều — ĐÃ XỬ LÝ, không còn việc

Link GitHub và concept DOI đều mang thông tin định danh. Cả hai nằm trong
nhánh `\else` của `\ifdefined\blind`, nên:

- [x] Bản ẩn danh nói rõ URL được giữ lại ở trang bìa, không in link.
- [x] Nguồn `.tex` nộp lên EM mang `\def\blind{}` **ngay trong file** (không
      phải truyền ở dòng lệnh), nên EM tự biên dịch cũng ra bản ẩn danh. Đã
      kiểm độc lập: biên dịch trơn `source/main.tex` và
      `source/tracked_changes.tex` cho 0 DOI, 0 tên tác giả, 0 email.
- [ ] **Sau khi bài được nhận:** bỏ `\def\blind{}` khỏi nguồn và dựng lại
      `ESM_1` có tên tác giả.

---

## GIAI ĐOẠN 1 — chuẩn bị nội dung

### 1.1 Thông tin tác giả

- [ ] **Địa chỉ đầy đủ** của đơn vị công tác. Bài đang ghi
      `Thu Dau Mot University, Vietnam`. Springer thường đòi cả thành phố và
      tỉnh. Bạn rõ tên đơn vị hành chính hiện hành hơn tôi — bổ sung nếu form
      bắt buộc.
- [x] **ORCID tác giả liên hệ đã điền**: `0009-0008-0566-6131`, trên trang bìa
      (`paper/title_page.tex`). Chữ số kiểm tra MOD 11-2 hợp lệ. Tôi KHÔNG tra
      orcid.org để xác nhận tên — làm vậy là gửi định danh cá nhân của bạn ra
      dịch vụ ngoài; bạn tự mở `orcid.org/0009-0008-0566-6131` liếc tên một
      lần là đủ. Đã thêm mã này vào cả NĂM cổng chống lộ danh tính, vì người
      phản biện đọc bản ẩn danh.
- [ ] **ORCID cho Nga Tran Thi Quynh** — chưa có. Miễn phí, năm phút ở orcid.org.
      Không bắt buộc với đồng tác giả, nhưng Editorial Manager có ô riêng.
- [ ] **Email**. Đang là Gmail. Nếu có email theo tên miền trường thì dùng nó —
      một số biên tập viên coi đó là tín hiệu xác thực đơn vị công tác.
- [ ] Đồng tác giả đã đọc và **đồng ý** với bản cuối. Mục Author contributions
      đã viết là "cả hai tác giả đã đọc và duyệt bản thảo cuối" — phải đúng.

### 1.2 Khai báo sử dụng AI — đọc kỹ trước khi nộp

Bản thảo **đã có** mục "Use of generative artificial intelligence" trong
Declarations, nằm trên trang bìa. Nó mô tả đúng bốn việc: viết mã thống kê và mã
vẽ hình, chạy thí nghiệm dưới điều hành của tác giả, chuẩn bị hình, và soạn thảo
một phần văn bản.

- [ ] **Đọc lại mục đó và xác nhận nó đúng sự thật.** Bạn là người biết rõ, tôi
      thì không thể tự xác nhận thay. Nếu có phần nào mô tả thừa hoặc thiếu,
      sửa `paper/declarations.tex` — nó dùng chung cho cả bản thảo lẫn trang bìa.
- [ ] Đối chiếu với Instructions for Authors: tạp chí có thể yêu cầu tiêu đề
      mục khác, hoặc đặt ở chỗ khác.
- [ ] **Đừng rút gọn thành "dùng để chỉnh sửa ngôn ngữ".** Mức độ tham gia trong
      dự án này lớn hơn thế, và kho mã công khai có 47 commit mang dòng
      `Co-Authored-By: Claude` — một bản khai nhẹ hơn thực tế là thứ đối chiếu
      được và sẽ thành vấn đề nếu bị phát hiện sau.
- [ ] **Không xoá các dòng `Co-Authored-By` trong lịch sử git.** Viết lại lịch
      sử để giấu là che giấu, và tệ hơn nhiều so với việc khai báo rõ ràng.

### 1.3 Thư gửi ban biên tập

- [ ] Sửa `cover_letter.md`: điền tên tạp chí, tên Tổng biên tập, ngày tháng
- [ ] Đọc lại xem có câu nào nói quá so với bài không

### 1.4 Quét trùng lặp

- [ ] Quét `for_plagiarism_scan/CXR_paper_EN.docx`
- [ ] Nếu tỉ lệ cao, xem nó rơi vào đâu trước khi lo. Phần mô tả bộ dữ liệu và
      định nghĩa FROC trùng cao là **bình thường** — mọi bài trong lĩnh vực đều
      viết gần giống nhau. Phần đáng lo là trùng ở Thảo luận hoặc Kết luận.
- [ ] Bật tuỳ chọn loại trừ thư mục tài liệu tham khảo nếu công cụ có

---

## GIAI ĐOẠN 2 — điền form nộp bài

Tạp chí: **Journal of Imaging Informatics in Medicine** (Springer) — tên cũ là
Journal of Digital Imaging, đã đổi tên.

Hệ thống: `https://www.editorialmanager.com/jdim/default2.aspx`
Mã ngắn `jdim` thường được giữ sau khi tạp chí đổi tên, nhưng nếu link hỏng thì
vào trang tạp chí trên link.springer.com rồi bấm "Submit manuscript".

### 2.-1 VÒNG SỬA: vào đúng luồng, đừng nộp mới

**Lần này là bản sửa của JDIM-D-26-04244, không phải bài mới.** Đăng nhập với vai
**Author**, vào mục **Submissions Needing Revision**, bấm **Revise Submission**
trên đúng dòng đó.

- [ ] **KHÔNG** dùng "Submit New Manuscript". Nó tạo hồ sơ thứ hai, ban biên tập
      thấy hai bản trùng, và vòng phản biện cũ không nối vào được.
- [ ] Hệ thống mang sẵn danh sách file của lần nộp đầu sang. Việc của bạn là
      **thay thế từng mục**, không điền lại từ đầu. Nhớ **xoá** mục nào không còn
      dùng — bản sạch của lần nộp đầu là một ví dụ.
- [ ] Các bước dưới đây của mục 2.0 nói "Article type", "đề xuất người phản biện",
      "chọn subscription" thường **không hỏi lại** ở vòng sửa. Nếu có hỏi thì trả
      lời y như lần đầu — nhất là **subscription, không phải open access**.
- [ ] Thư quyết định ghi bản sửa phải nộp bằng **mã nguồn .tex, không nhận PDF**.
      Nguồn phẳng ở `latex_source_flat/`. Tạp chí nói chỉ nộp **bản
      tracked-changes**, nên file nguồn tương ứng là `tracked_changes.tex` (kèm
      `refs.bib`, `main.bbl` và bốn file hình trong cùng thư mục). Mở form rồi xem
      nó đòi gì — chỗ này tôi không chắc thay bạn được.
- [ ] **Nguồn đã BAKED ẩn danh.** `\def\blind{}` nay nằm TRONG file, không phải
      trên dòng lệnh. Lý do: Editorial Manager tự biên dịch nguồn rồi đưa PDF cho
      người phản biện, nên nguồn để `%% \def\blind{}` dạng chú thích sẽ dựng ra
      bản CÓ tên tác giả, đơn vị công tác và email. Đã kiểm bằng cách biên dịch
      `source/tracked_changes.tex` bằng pdflatex trơn: 44 trang, 0 lỗi, 0 hình
      thiếu, không lộ gì. Tên tác giả nằm ở `1_title_page.pdf`, đúng chỗ của nó.

### 2.0 Bộ file tải lên

`make_submission.sh` đã gom sẵn ở `submission/upload_to_editorial_manager/`:

| File | Nội dung |
|---|---|
| `1_manuscript_tracked_changes_blinded.pdf` | **Bản nộp của vòng sửa.** Tạp chí nói rõ chỉ tải lên bản này, không cần bản sạch. Đã dựng ở chế độ ẩn danh vì người phản biện đọc chính nó. |
| `1_title_page.pdf` | Tiêu đề, tác giả, đơn vị công tác, email, **và toàn bộ Declarations** |
| `2_manuscript_blinded.pdf` | Bản thảo sạch đã gỡ tên tác giả, đơn vị, email, link GitHub và Declarations. Vòng sửa **không bắt buộc** file này; giữ để đối chiếu. |
| `3_cover_letter.pdf` | Thư gửi ban biên tập. **KHÔNG tải lên dưới dạng Supplementary Material** — cuối thư có tên, địa chỉ, số điện thoại. Dùng ô nhập thư riêng trong luồng nộp bài. |
| `4_response_to_reviewers.pdf` | **Trả lời từng điểm của người phản biện.** Tài liệu trung tâm của vòng sửa. Vào mục **Response to Reviewers** trong luồng Revise Submission (ô nhập hoặc file đính kèm, tuỳ form). Dựng ẩn danh vì người phản biện đọc chính nó. |
| `ESM_1_CLAIM_checklist.pdf` | Online Resource 1 — bảng kiểm CLAIM 2024 đã điền, 44 mục. Tải lên dưới dạng **Supplementary Information**, đặt tên đúng `ESM_1`. Cũng dựng ẩn danh. |

**Hai lá thư đi hai đường, đừng đổi chỗ.** Thư gửi ban biên tập là thư riêng
cho ban biên tập và có thông tin liên hệ ở cuối — bài học 16/09 là không tải
nó lên như Supplementary Material. Thư phản hồi thì ngược lại: người phản biện
**phải** đọc được nó, nên nó đi vào mục Response to Reviewers và được dựng ẩn
danh.

`1_title_page.pdf` và `2_manuscript_blinded.pdf` lấy phần Declarations từ
**cùng một** `declarations.tex`, nên không có nguy cơ hai bản lệch nhau.

- [ ] Khi nộp `ESM_1`, hướng dẫn của Springer đòi mỗi file phụ lục ghi tiêu đề
      bài, tên tạp chí và tên tác giả. Ta **cố ý bỏ tên tác giả** ở vòng phản
      biện vì file này người phản biện đọc được. Bổ sung tên khi bài được chấp
      nhận — xây lại bằng `pdflatex paper/claim_checklist.tex` (không `\def\blind{}`).

- [ ] Nếu tạp chí **không** phản biện kín hai chiều, có thể nộp
      `manuscript/manuscript_full.pdf` thay cho bản ẩn danh. Kiểm
      Instructions for Authors ở bước 0.1 để biết.
- [ ] Hình đang **nhúng sẵn trong bản thảo** — Springer cho phép ở vòng nộp đầu
      và người phản biện dễ đọc hơn. Chỉ tải hình rời khi form bắt buộc.

- [ ] **Chọn mô hình subscription, KHÔNG chọn open access.** Đây là chỗ quyết
      định bạn trả 0 đồng hay gần 5.000 USD. Hệ thống thường hỏi ở bước gần
      cuối và chọn sẵn open access. Đọc kỹ.
- [ ] Article type: **Original Research** (hoặc tên tương đương)
- [ ] Tải bản thảo. Vòng nộp đầu: `manuscript/manuscript_full.pdf`. Vòng sửa:
      `upload_to_editorial_manager/1_manuscript_tracked_changes_blinded.pdf`,
      hoặc nguồn `.tex` nếu form đòi — xem mục 2.-1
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

## Nếu bị trả lại hoặc từ chối — ba tình huống khác hẳn nhau

**Trả lại ở vòng sàng lọc kỹ thuật** (*Sent back to Author*). Thư ký toà soạn
kiểm hồ sơ trước khi bài tới Tổng biên tập: thiếu file, sai định dạng, thiếu
Declarations, hình không đủ độ phân giải. **Sửa rồi nộp tiếp ngay được.** Đây là
tình huống mà mười cổng trong `make_submission.sh` sinh ra để phòng.

**Từ chối ngay ở vòng biên tập** (*Desk Reject*). Tổng biên tập đánh giá bài
không hợp phạm vi tạp chí hoặc sai phương pháp nghiêm trọng, loại mà không gửi
phản biện. **Không nộp lại được**, trừ khi thư từ chối ghi rõ *"Reject with
option to resubmit"*. Phải tìm tạp chí khác.

**Từ chối sau phản biện** (*Rejected after Peer-Review*). **Không nộp lại được**
trừ khi có lời mời đích danh. Hệ thống thường khoá bản thảo đối với tạp chí đó.

Trong hai trường hợp sau, đừng nộp lại cùng tạp chí bằng tiêu đề khác — các toà
soạn có kiểm tra chéo, và việc đó bị coi là vi phạm đạo đức xuất bản.

## Nếu bị từ chối

Hai kết quả âm và phần hiệu chỉnh đa so sánh trong bài **là điểm mạnh**, đừng gỡ
chúng ra để bài trông đẹp hơn. Nếu người phản biện đòi gỡ, đó là dấu hiệu bài
không hợp tạp chí đó chứ không phải bài có vấn đề.

Thứ tự hạ dần gợi ý: Journal of Imaging Informatics in Medicine → Scientific Reports (có phí) →
Computers in Biology and Medicine → workshop của MICCAI hoặc IEEE EMBC.
