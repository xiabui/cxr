#!/usr/bin/env bash
# make_submission.sh — dựng và KIỂM TRA gói nộp bài.
#
# Chạy:  ./make_submission.sh
# Kết quả: thư mục submission/ chứa mọi thứ cần tải lên.
#
# Điểm chính của script này KHÔNG phải là dựng PDF — việc đó chạy tay cũng được.
# Điểm chính là BẢY CỔNG KIỂM TRA ở mục 4. Mỗi cổng tương ứng một lỗi đã thực sự
# xảy ra trong dự án này và đã lọt qua nhiều vòng rà soát bằng mắt:
#   - ghi chú nhắc việc lọt vào bản in
#   - ghi chú tiếng Việt lọt vào thư mục tài liệu của bản tiếng Anh
#   - bảng và hình không câu nào trong bài dẫn tới
#   - URL tràn ra ngoài lề
#   - tham chiếu treo sau khi thêm mục mới
# Script dừng ngay khi một cổng không đạt. Đừng nới lỏng cổng để cho nó chạy qua.

set -u
export LC_ALL=${LC_ALL:-en_US.UTF-8}
export LANG=${LANG:-en_US.UTF-8}
cd "$(dirname "$0")"
PAPER=paper
OUT=submission
FAIL=0

red()  { printf '\033[31m%s\033[0m\n' "$*"; }
grn()  { printf '\033[32m%s\033[0m\n' "$*"; }
ylw()  { printf '\033[33m%s\033[0m\n' "$*"; }
gate() { # gate "tên" giá_trị_thực giá_trị_mong_đợi
  if [ "$2" = "$3" ]; then grn "  ĐẠT   $1"; else red "  HỎNG  $1  (là $2, cần $3)"; FAIL=1; fi
}

echo "=============================================="
echo " 1. Dọn file tạm"
echo "=============================================="
rm -rf "$OUT"
( cd $PAPER && rm -f *.aux *.log *.out *.toc *.blg *.bbl *.fdb_latexmk *.fls )

echo
echo "=============================================="
echo " 2. Dựng bản tiếng Anh (pdflatex + bibtex)"
echo "=============================================="
( cd $PAPER
  pdflatex -interaction=nonstopmode main.tex >/dev/null 2>&1
  bibtex main >/dev/null 2>&1
  pdflatex -interaction=nonstopmode main.tex >/dev/null 2>&1
  pdflatex -interaction=nonstopmode main.tex >/dev/null 2>&1 )
[ -f $PAPER/main.pdf ] || { red "  KHÔNG dựng được main.pdf"; exit 1; }
grn "  main.pdf: $(pdfinfo $PAPER/main.pdf | awk '/Pages/{print $2}') trang"

echo
echo "=============================================="
echo " 3. Dựng bản tiếng Việt (xelatex — BẮT BUỘC)"
echo "=============================================="
# pdflatex ÂM THẦM nuốt mất các ký tự như ầ và ị. Phải dùng xelatex.
( cd $PAPER
  xelatex -interaction=nonstopmode main_vi.tex >/dev/null 2>&1
  bibtex main_vi >/dev/null 2>&1
  xelatex -interaction=nonstopmode main_vi.tex >/dev/null 2>&1
  xelatex -interaction=nonstopmode main_vi.tex >/dev/null 2>&1 )
[ -f $PAPER/main_vi.pdf ] || { red "  KHÔNG dựng được main_vi.pdf"; exit 1; }
grn "  main_vi.pdf: $(pdfinfo $PAPER/main_vi.pdf | awk '/Pages/{print $2}') trang"

echo
echo "=============================================="
echo " 3b. Trang bìa rời + bản thảo ẩn danh"
echo "=============================================="
# Springer tách trang bìa ra file riêng để bản gửi phản biện không mang danh
# tính. Cả hai lấy phần Declarations từ CÙNG declarations.tex.
( cd $PAPER
  pdflatex -interaction=nonstopmode title_page.tex >/dev/null 2>&1
  pdflatex -interaction=nonstopmode title_page.tex >/dev/null 2>&1
  for k in 1 2; do
    pdflatex -interaction=nonstopmode -jobname=main_blinded "\\def\\blind{}\\input{main.tex}" >/dev/null 2>&1
    [ $k -eq 1 ] && bibtex main_blinded >/dev/null 2>&1
  done
  pdflatex -interaction=nonstopmode -jobname=main_blinded "\\def\\blind{}\\input{main.tex}" >/dev/null 2>&1 )
grn "  title_page.pdf: $(pdfinfo $PAPER/title_page.pdf 2>/dev/null | awk '/Pages/{print $2}') trang"
grn "  main_blinded.pdf: $(pdfinfo $PAPER/main_blinded.pdf 2>/dev/null | awk '/Pages/{print $2}') trang"

echo
echo "=============================================="
echo " 4. CÁC CỔNG KIỂM TRA"
echo "=============================================="
for f in main main_vi; do
  echo "--- $f ---"
  L=$PAPER/$f.log
  P=$PAPER/$f.pdf

  # (1) lỗi biên dịch
  gate "không lỗi biên dịch" "$(grep -cE '^! ' "$L")" 0

  # (2) tham chiếu treo — xuất hiện mỗi lần thêm mục/bảng mới
  gate "không tham chiếu treo" "$(grep -c 'undefined' "$L")" 0

  # (3) ghi chú nhắc việc lọt vào BẢN IN, không phải trong file nguồn
  gate "không ghi chú nhắc việc" \
       "$(pdftotext "$P" - | grep -icE 'TODO|BEFORE SUBMISSION|TRƯỚC KHI NỘP|FIXME')" 0

  # (4) float không được dẫn: tạp chí yêu cầu mọi bảng/hình phải có câu dẫn
  orphan=0
  while read -r l; do
    [ -z "$l" ] && continue
    [ "$(grep -c "ref{$l}" $PAPER/$f.tex)" -eq 0 ] && orphan=$((orphan+1))
  done < <(grep -o '\\label{\(tab\|fig\|eq\):[^}]*}' $PAPER/$f.tex | sed 's/\\label{\(.*\)}/\1/')
  gate "không float mồ côi" "$orphan" 0

  # (5) tràn lề nghiêm trọng
  gate "không tràn lề >15pt" \
       "$(grep -oE 'Overfull \\hbox \([0-9.]+pt' "$L" | grep -oE '[0-9.]+' | awk '$1>15' | wc -l | tr -d ' ')" 0

  # (6) khoảng tin cậy thiếu khoảng cách sau dấu phân cách
  #     dấu phẩy math của Computer Modern bị đọc nhầm thành dấu thập phân
  gate "khoảng tin cậy đủ khoảng cách" \
       "$(grep -cE '\$\[[^]]*[0-9][,;] ?[+-]' $PAPER/$f.tex)" 0

  # (7b) dau hoi trich dan chua giai
  gate "không có [?] trong bản in" "$(pdftotext "$P" - | grep -c '\[?\]')" 0

  # (7) mọi file hình được gọi đều tồn tại
  miss=0
  for g in $(grep -o '{fig/[^}]*}' $PAPER/$f.tex | tr -d '{}'); do
    [ -f "$PAPER/$g" ] || { red "    thiếu hình: $g"; miss=$((miss+1)); }
  done
  gate "đủ file hình" "$miss" 0
done

# (8) riêng bản tiếng Anh: ghi chú tiếng Việt lọt vào thư mục tài liệu
#     Đây là lỗi vòng phản biện ngoài đã bắt, mà ba vòng tự rà soát bỏ sót,
#     vì lúc đó chỉ grep file .tex chứ không đọc bản in.
echo "--- riêng bản tiếng Anh ---"
vn=$(pdftotext $PAPER/main.pdf - | python3 -c "
import sys, unicodedata
t = sys.stdin.read()
i = t.find('References')
t = t[i:] if i >= 0 else ''
# Chi lay ky tu RIENG cua tieng Viet. a-sac va e-sac cung co trong tieng
# Hungary va Tay Ban Nha, dung chung se bao dong gia o Juhasz va Perez-Garcia.
VN = set('ăâđêôơưĂÂĐÊÔƠƯ') | set(
    'ảãạẳẵặẩẫậẻẽẹểễệỉĩịỏõọổỗộởỡợủũụửữựỳỷỹỵằắầấềếồốờớừứ')
print(sum(1 for line in t.splitlines() if VN & set(line)))
")
gate "thư mục tài liệu không lẫn tiếng Việt" "$vn" 0

# (8b) SO TU ABSTRACT. Huong dan tac gia cua JIIM: "Please provide an abstract
#      of 150 to 250 words." Ban NOP LAN DAU dai 474 tu — vi pham nay co tu
#      dau va khong ai bat, nen phai co cong kiem chu khong tin vao mat.
#      Dem tren NGUON (bo lenh latex, coi moi cong thuc $...$ la mot tu),
#      KHONG dem tren PDF: pdftotext tach cong thuc thanh nhieu manh.
absw=$(python3 - <<'PYABS'
import re, io
s = io.open("paper/main.tex", encoding="utf-8").read()
i = s.index(r"\begin{abstract}") + len(r"\begin{abstract}")
j = s.index(r"\noindent\textbf{Keywords:}", i)   # tu khoa KHONG tinh vao gioi han
t = s[i:j]
t = re.sub(r"\$[^$]*\$", " X ", t)
t = re.sub(r"\\[a-zA-Z]+\s*", "", t)
t = re.sub(r"[{}~\\]", " ", t)
t = t.replace("---", " ")
print(len([w for w in t.split() if re.search(r"[A-Za-z0-9]", w)]))
PYABS
)
if [ "$absw" -ge 150 ] && [ "$absw" -le 250 ]; then
  grn "  ĐẠT   abstract trong 150-250 tu (dang co $absw)"
else
  red "  HỎNG  abstract $absw tu, tap chi yeu cau 150-250"; FAIL=1
fi

# (9) BẢN ẨN DANH KHÔNG ĐƯỢC LỘ GÌ. Cổng này quan trọng nhất trong cả script:
#     lộ danh tính ở bản gửi phản biện là lỗi KHÔNG rút lại được — người phản
#     biện đã đọc rồi. Kiểm trên BẢN IN, không phải file nguồn.
# Trang bìa dựng bằng file .tex RIÊNG nên có log riêng. Bỏ quên nó là cách
# tôi để lọt ba dấu [?] vào bản đã gửi cho tác giả.
echo "--- trang bìa ---"
gate "trang bìa không lỗi biên dịch" "$(grep -cE '^! ' $PAPER/title_page.log)" 0
gate "trang bìa không ref treo"      "$(grep -c undefined $PAPER/title_page.log)" 0
gate "trang bìa không có [?]"        "$(pdftotext $PAPER/title_page.pdf - | grep -c '\[?\]')" 0

echo "--- bản thảo ẩn danh ---"
leak=0
for t in "Xia Bui Van" "Nga Tran Thi Quynh" "Bui Van Xia" "Tran Thi Quynh Nga" \
         "Thu Dau Mot" "buivanxia10" \
         "github.com/xiabui" "X.B.V." "N.T.T.Q." "Declarations" \
         "Tran Van On" "Phu Hoa" "Binh Duong" "989" "+84"; do
  n=$(pdftotext $PAPER/main_blinded.pdf - 2>/dev/null | grep -ic "$t")
  if [ "$n" -gt 0 ]; then red "    LỘ: \"$t\" xuất hiện $n lần"; leak=$((leak+1)); fi
done
gate "bản ẩn danh không lộ danh tính" "$leak" 0

# (10) trang bìa phải mang ĐỦ phần Declarations, vì bản thảo đã bỏ nó đi
miss=0
for t in "Funding" "Conflicts of interest" "Ethics approval" "Data availability" \
         "Code availability" "Author contributions" "generative artificial intelligence"; do
  n=$(pdftotext $PAPER/title_page.pdf - 2>/dev/null | grep -ic "$t")
  if [ "$n" -eq 0 ]; then red "    THIẾU trên trang bìa: $t"; miss=$((miss+1)); fi
done
gate "trang bìa đủ mục khai báo" "$miss" 0

if [ $FAIL -ne 0 ]; then
  echo; red "=============================================="
  red " CÓ CỔNG KHÔNG ĐẠT — DỪNG. Sửa rồi chạy lại."
  red "=============================================="
  exit 1
fi

echo
echo "=============================================="
echo " 5. Xuất hình (vector + raster)"
echo "=============================================="
# PDF vector là định dạng TỐT NHẤT và Springer/Elsevier đều nhận.
# TIFF/EPS chỉ để dự phòng khi guideline của tạp chí bắt buộc raster.
( cd $PAPER
  for g in fig_froc fig_strat fig_forest fig_froc_vi fig_strat_vi fig_forest_vi; do
    pdftoppm -png  -r 300 -singlefile fig/$g.pdf fig/$g
    pdftoppm -tiff -tiffcompression lzw -r 600 -singlefile fig/$g.pdf fig/$g 2>/dev/null
  done
  # hình lưới ca VinDr CÓ ảnh X-quang bên trong nên raster là thật;
  # 600 dpi cho file ~58MB, vượt giới hạn tải lên của nhiều hệ thống.
  pdftoppm -tiff -tiffcompression lzw -r 400 -singlefile fig/fig_vindr_cases.pdf    fig/fig_vindr_cases
  pdftoppm -tiff -tiffcompression lzw -r 400 -singlefile fig/fig_vindr_cases_vi.pdf fig/fig_vindr_cases_vi )
grn "  xong"

echo
echo "=============================================="
echo " 6. Xuất .docx (để quét trùng lặp)"
echo "=============================================="
if command -v pandoc >/dev/null 2>&1; then
  ( cd $PAPER
    for s in main main_vi; do sed 's|\(fig/[a-z_]*\)\.pdf}|\1.png}|g' $s.tex > ${s}_docx.tex; done
    pandoc main_docx.tex    -o CXR_paper_EN.docx --citeproc --bibliography=refs.bib \
           --resource-path=.:fig --metadata reference-section-title="References" 2>/dev/null
    pandoc main_vi_docx.tex -o CXR_paper_VI.docx --citeproc --bibliography=refs.bib \
           --resource-path=.:fig --metadata reference-section-title="Tài liệu tham khảo" 2>/dev/null
    rm -f main_docx.tex main_vi_docx.tex )
  # Editorial Manager khong nhan .md — thu phai la PDF hoac Word.
  # THU CUA BAN SUA, khong phai cover_letter.md (thu nop lan dau 16/09).
  # xelatex chu KHONG pdflatex: thu co U+2212 MINUS SIGN, pdflatex nem loi
  # Unicode roi KHONG sinh file — va vi stderr bi nuot, ban cu con lai nguyen
  # cho nen script tung bao "xong" trong khi khong doi duoc gi.
  rm -f $PAPER/cover_letter.pdf
  ( cd $PAPER && pandoc cover_letter_revision.md -o cover_letter.pdf \
      -V geometry:margin=2.5cm -V fontsize=11pt --pdf-engine=xelatex 2>/dev/null )
  if [ ! -s $PAPER/cover_letter.pdf ]; then
    red "  HỎNG: không dựng được cover_letter.pdf từ cover_letter_revision.md"
    FAIL=$((FAIL+1))
  fi
  # THU PHAN HOI NGUOI PHAN BIEN. Voi mot vong Major Revisions day la tai lieu
  # trung tam — nguoi phan bien doc no truoc ca ban thao. Script tung KHONG dung
  # no bao gio, nen goi tai len thieu han file quan trong nhat ma 44 cong van dat.
  # xelatex, y nhu thu kia: file co 204 ky tu ngoai ASCII.
  rm -f $PAPER/response_to_reviewers.pdf
  ( cd $PAPER && pandoc response_to_reviewers.md -o response_to_reviewers.pdf \
      -V geometry:margin=2.2cm -V fontsize=10pt --pdf-engine=xelatex 2>/dev/null )
  if [ ! -s $PAPER/response_to_reviewers.pdf ]; then
    red "  HỎNG: không dựng được response_to_reviewers.pdf"
    FAIL=$((FAIL+1))
  fi
  grn "  CXR_paper_EN.docx, CXR_paper_VI.docx, cover_letter.pdf, response_to_reviewers.pdf"
else
  ylw "  BỎ QUA: chưa cài pandoc  (brew install pandoc)"
fi

echo
echo "=============================================="
echo " 7. Gom gói nộp"
echo "=============================================="
mkdir -p $OUT/manuscript $OUT/figures_vector $OUT/figures_tiff $OUT/for_plagiarism_scan
cp $PAPER/main.pdf              $OUT/manuscript/manuscript_full.pdf
cp $PAPER/main_vi.pdf           $OUT/manuscript/manuscript_vietnamese.pdf
# Ba file dưới đây là BỘ TẢI LÊN theo cấu trúc Springer yêu cầu.
mkdir -p $OUT/upload_to_editorial_manager
cp $PAPER/title_page.pdf        $OUT/upload_to_editorial_manager/1_title_page.pdf
cp $PAPER/main_blinded.pdf      $OUT/upload_to_editorial_manager/2_manuscript_blinded.pdf
cp $PAPER/cover_letter.pdf      $OUT/upload_to_editorial_manager/3_cover_letter.pdf 2>/dev/null
cp $PAPER/response_to_reviewers.pdf $OUT/upload_to_editorial_manager/4_response_to_reviewers.pdf 2>/dev/null
# CHI hinh ban tieng Anh moi duoc vao thu muc tai len. Hinh _vi co nhan truc
# bang tieng Viet — tai nham len Springer la nguoi phan bien nhan duoc hinh ho
# khong doc duoc, va loi do khong nhin ra khi luot danh sach file.
for g in fig_froc fig_strat fig_forest fig_vindr_cases; do
  cp $PAPER/fig/$g.pdf $OUT/figures_vector/ 2>/dev/null
  cp $PAPER/fig/$g.tif $OUT/figures_tiff/   2>/dev/null
done
# Ban tieng Viet di kem ban thao tieng Viet, de rieng cho khoi lan.
mkdir -p $OUT/vietnamese_version/figures
cp $PAPER/fig/*_vi.pdf $OUT/vietnamese_version/figures/ 2>/dev/null
mv $OUT/manuscript/manuscript_vietnamese.pdf $OUT/vietnamese_version/ 2>/dev/null
# Editorial Manager doi MOI FILE CUNG MOT CAP THU MUC va khong co ky tu ngoai
# ASCII. Goi phang nay cung boc sach chu thich — chu thich trong ma nguon cua ta
# la ghi chep lam viec bang tieng Viet, khong phai thu de gui cho nha xuat ban.
python3 flatten_source.py
cp $PAPER/CXR_paper_*.docx      $OUT/for_plagiarism_scan/ 2>/dev/null
cp $PAPER/SUBMISSION_CHECKLIST.md $OUT/ 2>/dev/null
cp $PAPER/cover_letter.pdf        $OUT/ 2>/dev/null

echo
echo "=============================================="
echo " 7b. Kiểm gói mã nguồn phẳng"
echo "=============================================="
( cd $OUT/latex_source_flat
  pdflatex -interaction=nonstopmode main.tex >/dev/null 2>&1
  bibtex main >/dev/null 2>&1
  pdflatex -interaction=nonstopmode main.tex >/dev/null 2>&1
  pdflatex -interaction=nonstopmode main.tex >/dev/null 2>&1 )
FL=$OUT/latex_source_flat
gate "gói phẳng dựng sạch"       "$(grep -cE '^! ' $FL/main.log 2>/dev/null)" 0
gate "gói phẳng không ref treo"  "$(grep -c undefined $FL/main.log 2>/dev/null)" 0
gate "gói phẳng không thư mục con" "$(find $FL -mindepth 1 -type d | wc -l | tr -d ' ')" 0
rm -f $FL/*.aux $FL/*.log $FL/*.out $FL/*.blg $FL/main.pdf
if [ $FAIL -ne 0 ]; then red " GÓI PHẲNG HỎNG — dừng."; exit 1; fi

cl=$OUT/upload_to_editorial_manager/3_cover_letter.pdf
if [ -f "$cl" ]; then
  # Chi [DATE] la viec tay con lai (tac gia chon ngay bam nop). Moi cho trong
  # KHAC deu la loi, nen cong do rieng chung — neu do ca [DATE] thi cong nay
  # hong vinh vien va lan sau se bi bo qua that.
  gate "thư không còn chỗ trống nào ngoài [DATE]" \
       "$( { pdftotext "$cl" - | grep -oE '\[(NGÀY|TẠP CHÍ|TỔNG BIÊN TẬP|JOURNAL|AUTHORS|TÁC GIẢ)\]' | wc -l | tr -d ' '; } | head -1 )" 0
  if pdftotext "$cl" - | grep -q '\[DATE\]'; then
    ylw "  VIỆC TAY: điền [DATE] vào paper/cover_letter_revision.md trước khi nộp"
  fi
  # Bay da mac mot lan: goi tung chua THU NOP LAN DAU duoi ten 3_cover_letter.pdf.
  # Cong chi do cho trong thi KHONG bat duoc, vi thu cu khong co cho trong nao.
  # Phai do NOI DUNG: thu cua ban sua PHAI co ma ban sua, va KHONG duoc mang
  # tieu de cu.
  gate "thư là thư BẢN SỬA (có mã JDIM-D-26-04244)" \
       "$( { pdftotext "$cl" - | grep -c 'JDIM-D-26-04244'; } | head -1 )" 1
  # LAN DAU TOI DAT CONG NAY SAI: do chuoi 'Aggregate Gains Replicate'. Thu ban
  # sua TRICH DAN tieu de cu de giai thich viec doi, nen cong bao dong gia.
  # Phep do dung la THU CO MO TA BAI HIEN TAI KHONG — do tieu de MOI phai co
  # mat, va phan dau dac trung cua tieu de CU phai vang.
  clt=$(pdftotext "$cl" - | tr '\n' ' ' | tr -s ' ')
  gate "thư nêu tiêu đề MỚI" \
       "$( printf '%s' "$clt" | grep -c 'A Reproducible Aggregate Gain with No Stable' || true )" 1
  gate "thư không dùng tiêu đề CŨ làm tiêu đề bài" \
       "$( printf '%s' "$clt" | grep -c 'Subtlety-Stratified Evaluation of Nodule Detection' || true )" 0
else
  ylw "  CẢNH BÁO: chưa dựng được cover_letter.pdf"
fi

rr=$OUT/upload_to_editorial_manager/4_response_to_reviewers.pdf
if [ -f "$rr" ]; then
  rrt=$(pdftotext "$rr" - | tr '\n' ' ' | tr -s ' ')
  # Cung phep do nhu thu kia: thu co mo ta ban thao HIEN TAI khong.
  gate "thư phản hồi có mã bản sửa" \
       "$( printf '%s' "$rrt" | grep -c 'JDIM-D-26-04244' || true )" 1
  # KHAC thu gui ban bien tap o mot diem: o day tieu de CU duoc phep xuat hien,
  # vi thu NEN noi cho nguoi phan bien biet tieu de da doi. Nen cong do VAI TRO
  # (dong "Title:" mang tieu de nao) chu khong do SU CO MAT cua chuoi — dung cai
  # bay da mac voi cover letter hom qua.
  gate "dòng Title: của thư mang tiêu đề MỚI" \
       "$( grep -c '^\*\*Title:\*\* Bone Suppression for Nodule Detection' \
            $PAPER/response_to_reviewers.md || true )" 1
  gate "thư phản hồi không còn hai bảng đối chiếu" \
       "$( grep -c '^| Submitted | Revised' $PAPER/response_to_reviewers.md || true )" 1
  # Nguoi PHAN BIEN doc file nay, nen no phai an danh y nhu ban thao.
  rrleak=0
  for t in "Xia Bui Van" "Nga Tran Thi Quynh" "Bui Van Xia" "Tran Thi Quynh Nga" \
           "Thu Dau Mot" "buivanxia10" "github.com/xiabui" "Binh Duong" "Phu Hoa"; do
    n=$(printf '%s' "$rrt" | grep -ic "$t" || true)
    if [ "$n" -gt 0 ]; then red "    LỘ: \"$t\" xuất hiện $n lần"; rrleak=$((rrleak+1)); fi
  done
  gate "thư phản hồi không lộ danh tính" "$rrleak" 0
  if printf '%s' "$rrt" | grep -q '\[DATE\]'; then
    ylw "  VIỆC TAY: điền [DATE] vào paper/response_to_reviewers.md trước khi nộp"
  fi
else
  ylw "  CẢNH BÁO: chưa dựng được response_to_reviewers.pdf"
fi

vi_leak=$(ls $OUT/figures_vector $OUT/figures_tiff $OUT/latex_source_flat 2>/dev/null | grep -c '_vi\.' || true)
gate "thư mục tải lên không lẫn hình tiếng Việt" "$vi_leak" 0
# FAIL la BIEN DEM TICH LUY, nen thong bao nay tung quy moi that bai truoc do
# cho "hinh tieng Viet lan vao goi" — mot loi quy ket sai lam nguoi doc di tim
# nham cho. Chi dung khi vi_leak that su khac 0; con lai bao chung chung.
if [ "$vi_leak" -ne 0 ]; then
  red " CÓ HÌNH TIẾNG VIỆT LẪN VÀO GÓI TẢI LÊN — dừng."; exit 1
elif [ $FAIL -ne 0 ]; then
  red " CÓ CỔNG HỎNG Ở TRÊN — dừng. Đọc dòng HỎNG gần nhất."; exit 1
fi

echo
echo "=============================================="
echo " 7c. Bản tracked-changes (JIIM BẮT BUỘC cho bản sửa)"
echo "=============================================="
# Huong dan tac gia cua JIIM, muc General Information:
#   "Revised manuscripts should be prepared with tracked-changes to clearly
#    indicate all revisions made. Please upload only the tracked-changes
#    version of the manuscript (a clean manuscript version is not required)."
# Nen BAN NAY moi la ban nop, khong phai main.pdf.
#
# BASE = commit da nop lan dau. Doi khi nop lai lan nua thi phai doi.
BASE=13ddaef
D=$(mktemp -d)
mkdir -p $D/old $D/new
git show $BASE:paper/main.tex         > $D/old/main.tex
git show $BASE:paper/declarations.tex > $D/old/declarations.tex 2>/dev/null || true
cp $PAPER/main.tex $PAPER/declarations.tex $D/new/
cp $PAPER/refs.bib $D/
cp -r $PAPER/fig $D/ 2>/dev/null || true

# --config PICTUREENV: coi ca moi table/tabular la mot KHOI khong danh dau ben
# trong. Khong co no, latexdiff chen \DIFadd vao giua & va \\ cua bang
# booktabs -> 200 loi "Misplaced \omit" va PDF hong. Da thu ca
# --append-safecmd, con te hon (khong ra PDF).
latexdiff --flatten --encoding=utf8 --math-markup=whole --graphics-markup=none \
  --config 'PICTUREENV=picture|DIFnomarkup|table|table\*|tabular|tabular\*' \
  $D/old/main.tex $D/new/main.tex > $D/tracked_changes.tex 2>/dev/null

# Hai bang DA XOA trong lan sua nay (tab:unstable, tab:multi) chi con duoc \ref
# tu phan GACH BO, nen chung treo. Gan lai dung so chung mang o ban DA NOP,
# de nguoi phan bien doi chieu duoc voi ban ho da doc.
python3 - "$D/tracked_changes.tex" <<'PYFIX'
import sys, io
p = sys.argv[1]
s = io.open(p, encoding="utf-8").read()
# \newlabel la lenh CHI DUNG DUOC TRONG PREAMBLE (LaTeX dua no vao
# @onlypreamble sau khi doc .aux o \begin{document}). Chen sau
# \begin{document} thi ra "Can be used only in preamble".
inject = ("\\makeatletter\n"
          "\\newlabel{tab:unstable}{{6}{1}{}{}{}}\n"
          "\\newlabel{tab:multi}{{7}{1}{}{}{}}\n"
          "\\makeatother\n")
k = s.index("\\begin{document}")
io.open(p, "w", encoding="utf-8").write(s[:k] + inject + s[k:])
PYFIX

# DUNG O CHE DO AN DANH. Tap chi noi chi tai len BAN NAY, nghia la NGUOI
# PHAN BIEN se doc chinh no. Dung tu main.tex thuong thi no mang ten tac gia,
# email va muc Declarations -> lo danh tinh, va lo o ban da gui di la loi
# KHONG RUT LAI DUOC. Da kiem: ban khong \blind lo 5 chuoi nhan dang.
( cd $D
  for k in 1 2 3; do
    pdflatex -interaction=nonstopmode -jobname=tracked_changes \
      "\\def\\blind{}\\input{tracked_changes.tex}" > tc$k.log 2>&1
    [ $k -eq 1 ] && bibtex tracked_changes > /dev/null 2>&1
  done )

tcerr=$( { grep -cE '^! ' $D/tracked_changes.log 2>/dev/null || true; } | head -1 )
[ -f $D/tracked_changes.log ] || tcerr=99
gate "bản tracked-changes dựng sạch" "$tcerr" 0
tcundef=$( { grep -c 'Reference.*undefined' $D/tracked_changes.log 2>/dev/null || true; } | head -1 )
[ -f $D/tracked_changes.log ] || tcundef=99
gate "bản tracked-changes không ref treo" "$tcundef" 0
tcleak=0
for t in "Xia Bui Van" "Nga Tran Thi Quynh" "Bui Van Xia" "Tran Thi Quynh Nga" \
         "Thu Dau Mot" "buivanxia10" "github.com/xiabui" "Declarations" \
         "Tran Van On" "Phu Hoa" "Binh Duong"; do
  n=$(pdftotext $D/tracked_changes.pdf - 2>/dev/null | grep -ic "$t" || true)
  if [ "$n" -gt 0 ]; then red "    LỘ: \"$t\" xuất hiện $n lần"; tcleak=$((tcleak+1)); fi
done
gate "bản tracked-changes không lộ danh tính" "$tcleak" 0

tcadd=$(grep -c 'DIFadd' $D/tracked_changes.tex)
if [ "$tcadd" -lt 50 ]; then
  red "  HỎNG  chỉ $tcadd chỗ đánh dấu thêm — latexdiff gần như không thấy thay đổi"; FAIL=1
else
  grn "  ĐẠT   $tcadd chỗ thêm, $(grep -c 'DIFdel' $D/tracked_changes.tex) chỗ bỏ"
fi

if [ -f $D/tracked_changes.pdf ]; then
  cp $D/tracked_changes.pdf $OUT/upload_to_editorial_manager/1_manuscript_tracked_changes_blinded.pdf
  cp $D/tracked_changes.tex $OUT/latex_source_flat/
  grn "  xong: $(pdfinfo $D/tracked_changes.pdf | awk '/^Pages/{print $2}') trang"
else
  red "  HỎNG  khong dung duoc tracked_changes.pdf"; FAIL=1
fi
rm -rf $D

if [ $FAIL -ne 0 ]; then red " BẢN TRACKED-CHANGES HỎNG — dừng."; exit 1; fi

echo
echo "=============================================="
echo " 7d. Online Resource 1 — bảng kiểm CLAIM 2024"
echo "=============================================="
# Huong dan tac gia JIIM, muc "Standards of reporting": "Authors are
# recommended to adhere to the minimum reporting guidelines hosted by the
# EQUATOR Network... The above should be summarized in a statement and placed
# in a 'Declarations' section". CLAIM khong nam trong danh sach tren trang do,
# nhung no la bang kiem rieng cho AI trong chan doan hinh anh.
#
# DUNG O CHE DO AN DANH, cung ly do voi ban tracked-changes: nguoi phan bien
# doc file nay.
C=$(mktemp -d)
cp $PAPER/claim_checklist.tex $C/
( cd $C
  for k in 1 2; do
    pdflatex -interaction=nonstopmode -jobname=claim_checklist \
      "\\def\\blind{}\\input{claim_checklist.tex}" > cl$k.log 2>&1
  done )

clerr=$( { grep -cE '^! ' $C/claim_checklist.log 2>/dev/null || true; } | head -1 )
[ -f $C/claim_checklist.log ] || clerr=99
gate "bảng kiểm CLAIM dựng sạch" "$clerr" 0

clleak=0
for t in "Xia Bui Van" "Nga Tran Thi Quynh" "Bui Van Xia" "buivanxia10" \
         "Thu Dau Mot" "Binh Duong"; do
  n=$(pdftotext $C/claim_checklist.pdf - 2>/dev/null | grep -ic "$t" || true)
  if [ "$n" -gt 0 ]; then red "    LỘ: \"$t\" xuất hiện $n lần"; clleak=$((clleak+1)); fi
done
gate "bảng kiểm CLAIM không lộ danh tính" "$clleak" 0

# Moi muc 1..44 phai co mot dong. Dem dong bang bat dau bang so.
clitems=$(grep -cE '^[0-9]+ & ' $PAPER/claim_checklist.tex)
gate "bảng kiểm đủ 44 mục" "$clitems" 44

# Moi muc phai co mot trong ba cau tra loi CLAIM 2024 cho phep.
clresp=$(grep -E '^[0-9]+ & ' $PAPER/claim_checklist.tex | grep -cE '& \\(Y|N|NA)\{?\} &|& \\(Y|N|NA) &')
gate "mỗi mục có đúng một đáp án Yes/No/N-A" "$clresp" 44

# Moi muc tra loi No phai co phan giai thich o cuoi. Neu khong thi no la mot
# muc bi bo lung, dung cai ma bang kiem sinh ra de bat.
clno=$(grep -cE '^[0-9]+ & .* & \\N & ' $PAPER/claim_checklist.tex)
clnote=$(grep -cE '^\\textbf\{\(.\) Item ' $PAPER/claim_checklist.tex)
gate "mỗi mục trả lời No có đoạn giải thích riêng" "$clnote" "$clno"

# Ban thao phai THUC SU tro toi file nay, o ca hai ban.
cles=$(grep -c 'Online Resource 1' $PAPER/declarations.tex)
gate "bản Anh có trỏ tới Online Resource 1" "$cles" 1
clesvi=$(grep -c 'Online Resource 1' $PAPER/main_vi.tex)
gate "bản Việt có trỏ tới Online Resource 1" "$clesvi" 1

if [ -f $C/claim_checklist.pdf ]; then
  cp $C/claim_checklist.pdf $OUT/upload_to_editorial_manager/ESM_1_CLAIM_checklist.pdf
  cp $PAPER/claim_checklist.tex $OUT/latex_source_flat/
  grn "  xong: $(pdfinfo $C/claim_checklist.pdf | awk '/^Pages/{print $2}') trang, $clitems mục, $clno mục trả lời No"
else
  red "  HỎNG  khong dung duoc claim_checklist.pdf"; FAIL=1
fi
rm -rf $C

# ---------------------------------------------------------------------------
echo
echo " 7e. Hai ban noi cung mot dieu ve HINH"
# Ban tieng Viet da troi khoi ban tieng Anh BA lan (28/11, 05/12, 14/12), lan
# nao cung bat bang tay va lan nao cung sot them mot vong. Luot dong bo quet
# cac muc MOI; no khong quet cac muc CU chua cum da bi thay the.
#
# Cong nay hoi dung cau hoi "hong thi dieu gi SAI ve mat khoa hoc": hai ban se
# KHANG DINH KHAC NHAU ve viec hinh ve nhung cau hinh nao. Mot duong da ve
# khong mang theo duoc loi canh bao, nen mot chu thich sai o mot ban la mot
# quy kết sai, khong phai mot loi trinh bay.
#
# Do tren NGUON chu khong tren PDF: pdftotext tai chu thich thanh nhieu dong
# ngan, va cong doi ngu canh co dinh quanh mot chuoi trong van ban da tai
# chinh la hinh dang thu nam cua loi dat cong sai da ghi trong CLAUDE.md.
read -r pf_nfig pf_cap pf_para pf_abs <<EOF
$(python3 - "$PAPER" <<'PYEOF'
import re, sys, os
d = sys.argv[1]
en = open(os.path.join(d, 'main.tex'), encoding='utf-8').read()
vi = open(os.path.join(d, 'main_vi.tex'), encoding='utf-8').read()

def cap(src, lab):
    i = src.index(lab)
    j = src.rindex(r'\begin{figure}', 0, i)
    k = src.index(r'\end{figure}', i)
    return src[j:k]

nfig = int(len(re.findall(r'\\label\{fig:[^}]+\}', en))
           == len(re.findall(r'\\label\{fig:[^}]+\}', vi)))

# Khong chu thich nao cua hai hinh chinh duoc nhac toi tang cuong du lieu:
# nhanh do chay tren cache lech cap va da bi rut lai.
bad = 0
for lab, src, words in [('{fig:froc}', en, ['augmentation']),
                        ('{fig:strat}', en, ['augmentation']),
                        ('{fig:froc-vi}', vi, ['tăng cường']),
                        ('{fig:strat-vi}', vi, ['tăng cường'])]:
    if any(w in cap(src, lab) for w in words):
        bad += 1
capg = int(bad == 0)

# Doan giai thich vi sao BANG giu dong cu con HINH thi bo dau.
para = int('without reading its caption' in en and 'không đọc chú thích' in vi)

# CLAIM muc 1: the loai cong nghe AI phai co trong tieu de va/hoac tom tat.
def abstract(s):
    return s[s.index(r'\begin{abstract}'):s.index(r'\end{abstract}')]
ea, va = abstract(en), abstract(vi)
abs_ok = int(all(k in ea for k in ('RAD-DINO', 'ResNet-34', 'convolutional'))
             and all(k in va for k in ('RAD-DINO', 'ResNet-34', 'tích chập')))

print(nfig, capg, para, abs_ok)
PYEOF
)
EOF
gate "hai bản cùng số hình"                 "$pf_nfig" 1
gate "không chú thích hình nào nhắc tăng cường" "$pf_cap"  1
gate "cả hai có đoạn bảng-giữ-hình-bỏ"      "$pf_para" 1
gate "cả hai abstract nêu đích danh công nghệ" "$pf_abs"  1

if [ $FAIL -ne 0 ]; then red " BẢNG KIỂM CLAIM HỎNG — dừng."; exit 1; fi

big=$(find $OUT -type f -size +25M | wc -l | tr -d ' ')
if [ "$big" -gt 0 ]; then
  ylw "  CẢNH BÁO: $big file vượt 25 MB, nhiều hệ thống nộp bài sẽ chặn:"
  find $OUT -type f -size +25M -exec ls -lh {} \; | awk '{print "    "$9"  "$5}'
  ylw "  Nộp bản PDF vector thay thế, hoặc hạ --r khi xuất."
fi

echo
echo "=============================================="
grn " MỌI CỔNG ĐẠT. Gói nộp ở: $OUT/"
echo "=============================================="
du -sh $OUT/* 2>/dev/null
echo
ylw "CÒN LẠI LÀ VIỆC LÀM TAY — đọc $OUT/SUBMISSION_CHECKLIST.md"
ylw "Quan trọng nhất: kho GitHub phải PUBLIC trước khi bấm nộp."
