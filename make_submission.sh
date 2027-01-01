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
echo " 2-3. Dựng mọi tài liệu (song song)"
echo "=============================================="
# main_vi va esm2_vi BAT BUOC xelatex: pdflatex am tham nuot mat ầ, ị.
bld() { # bld engine jobname bibtex(0/1) dau_vao
  ( cd $PAPER
    $1 -interaction=nonstopmode -jobname=$2 "$4" >/dev/null 2>&1
    [ "$3" = 1 ] && bibtex $2 >/dev/null 2>&1
    $1 -interaction=nonstopmode -jobname=$2 "$4" >/dev/null 2>&1
    $1 -interaction=nonstopmode -jobname=$2 "$4" >/dev/null 2>&1 )
}
( cd $PAPER && rm -f main.pdf main_vi.pdf main_blinded.pdf title_page.pdf esm2.pdf esm2_vi.pdf claim_checklist.pdf )
bld pdflatex main 1 main.tex &
bld xelatex  main_vi 1 main_vi.tex &
bld pdflatex main_blinded 1 "\\def\\blind{}\\input{main.tex}" &
wait
# Trang bìa tách riêng để bản gửi phản biện không mang danh tính.
bld pdflatex title_page 0 title_page.tex &
bld pdflatex esm2 0 esm2.tex &
bld xelatex  esm2_vi 0 esm2_vi.tex &
bld pdflatex claim_checklist 0 claim_checklist.tex &
wait
for f in main main_vi main_blinded title_page esm2 esm2_vi claim_checklist; do
  [ -f $PAPER/$f.pdf ] || { red "  KHÔNG dựng được $f.pdf"; exit 1; }
  grn "  $f.pdf: $(pdfinfo $PAPER/$f.pdf | awk '/^Pages/{print $2}') trang"
done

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

# (7c) phu luc 2 + con tro giua cac tai lieu bien dich rieng (LaTeX khong bao duoc)
for f in esm2 esm2_vi; do
  gate "$f dựng sạch" "$(grep -cE '^! |undefined' $PAPER/$f.log)" 0
done
if python3 $PAPER/check_xref.py >/dev/null; then grn "  ĐẠT   số mục/bảng gõ cứng giữa các tài liệu"
else red "  HỎNG  số mục/bảng gõ cứng bị lệch:"; python3 $PAPER/check_xref.py | grep HONG; FAIL=1; fi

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
         "Thu Dau Mot" "0009-0008-0566-6131" "zenodo.25409806" "buivanxia10" \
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
  ( cd $PAPER && pandoc cover_letter_r2.md -o cover_letter.pdf \
      -V geometry:margin=2.5cm -V fontsize=11pt --pdf-engine=xelatex 2>/dev/null )
  if [ ! -s $PAPER/cover_letter.pdf ]; then
    red "  HỎNG: không dựng được cover_letter.pdf từ cover_letter_r2.md"
    FAIL=$((FAIL+1))
  fi
  # THU PHAN HOI NGUOI PHAN BIEN. Voi mot vong Major Revisions day la tai lieu
  # trung tam — nguoi phan bien doc no truoc ca ban thao. Script tung KHONG dung
  # no bao gio, nen goi tai len thieu han file quan trong nhat ma 44 cong van dat.
  # xelatex, y nhu thu kia: file co 204 ky tu ngoai ASCII.
  rm -f $PAPER/response_to_reviewers.pdf
  ( cd $PAPER && pandoc response_to_reviewers_r2.md -o response_to_reviewers.pdf \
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
cp $PAPER/main_blinded.pdf      $OUT/upload_to_editorial_manager/2_manuscript_clean_blinded.pdf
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
    ylw "  VIỆC TAY: điền [DATE] vào paper/cover_letter_r2.md trước khi nộp"
  fi
  # Ngay trong thu phai la ngay BAM NOP, khong phai ngay dung goi. Day la CANH
  # BAO chu khong phai HONG: goi thuong duoc dung lai nhieu lan truoc ngay nop,
  # va mot cong hong vinh vien thi lan sau se bi bo qua that.
  today=$(date "+%-d %B %Y")
  stale=0
  for lt in "$cl" $OUT/upload_to_editorial_manager/4_response_to_reviewers.pdf; do
    [ -f "$lt" ] || continue
    d=$( { pdftotext "$lt" - | grep -oE '[0-9]{1,2} (January|February|March|April|May|June|July|August|September|October|November|December) 20[0-9]{2}' | head -1; } || true )
    if [ -n "$d" ] && [ "$d" != "$today" ]; then
      ylw "  CHÚ Ý: $(basename $lt) đề ngày \"$d\", hôm nay là \"$today\""
      stale=1
    fi
  done
  [ "$stale" = "0" ] && grn "  ĐẠT   hai lá thư đề đúng ngày hôm nay ($today)"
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
       "$( printf '%s' "$clt" | grep -c 'A Reproducible Gain Explained by an Unmatched' || true )" 1
  gate "thư không dùng tiêu đề CŨ làm tiêu đề bài" \
       "$( printf '%s' "$clt" | grep -c 'No Stable Stratified Attribution' || true )" 0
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
       "$( grep -c '^\*\*Title:\*\* .*Unmatched Detection Head' \
            $PAPER/response_to_reviewers_r2.md || true )" 1
  gate "thư phản hồi không còn hai bảng đối chiếu" \
       "$( grep -c '^| R1 | This revision |' $PAPER/response_to_reviewers_r2.md || true )" 1
  # Nguoi PHAN BIEN doc file nay, nen no phai an danh y nhu ban thao.
  rrleak=0
  for t in "Xia Bui Van" "Nga Tran Thi Quynh" "Bui Van Xia" "Tran Thi Quynh Nga" \
           "Thu Dau Mot" "0009-0008-0566-6131" "zenodo.25409806" "buivanxia10" "github.com/xiabui" "Binh Duong" "Phu Hoa"; do
    n=$(printf '%s' "$rrt" | grep -ic "$t" || true)
    if [ "$n" -gt 0 ]; then red "    LỘ: \"$t\" xuất hiện $n lần"; rrleak=$((rrleak+1)); fi
  done
  gate "thư phản hồi không lộ danh tính" "$rrleak" 0
  # Cho trong [PENDING...] nghia la mot cau tra loi CHUA CO ket qua that.
  if grep -q '\[PENDING' $PAPER/response_to_reviewers_r2.md; then
    ylw "  CHƯA NỘP ĐƯỢC: thư phản hồi còn mục [PENDING]:"
    grep -n '\[PENDING' $PAPER/response_to_reviewers_r2.md
  fi
  if printf '%s' "$rrt" | grep -q '\[DATE\]'; then
    ylw "  VIỆC TAY: điền [DATE] vào paper/response_to_reviewers_r2.md trước khi nộp"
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
BASE=d00f428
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

# Bang va muc DA CHUYEN sang phu luc chi con duoc \ref tu phan GACH BO, nen
# chung treo. Gan lai dung so chung mang o ban DA NOP (R1), de nguoi phan bien
# doi chieu duoc voi ban ho da doc.
# So cu doc tu .aux cua chinh ban R1, KHONG go tay.
( cd $D/old && cp -r ../fig ../refs.bib . 2>/dev/null
  git -C "$OLDPWD" show $BASE:paper/refs.bib > refs.bib
  pdflatex -interaction=nonstopmode main.tex >/dev/null 2>&1; bibtex main >/dev/null 2>&1
  pdflatex -interaction=nonstopmode main.tex >/dev/null 2>&1 )
python3 - "$D/tracked_changes.tex" "$D/old/main.aux" "$D/refs.bib" <<'PYFIX'
import sys, io, re
p = sys.argv[1]
s = io.open(p, encoding="utf-8").read()
old = dict(re.findall(r"\\newlabel\{([^}]+)\}\{\{([^}]+)\}",
                      io.open(sys.argv[2], encoding="utf-8", errors="replace").read()))
# Nhan con SONG la nhan khong nam trong khoi bi bo. latexdiff comment hoa bang cu
# (%DIFDELCMD) nen \label o do khong duoc dinh nghia.
live = "\n".join(l for l in s.split("\n") if not l.lstrip().startswith("%"))
have = set(re.findall(r"\\label\{([^}]+)\}", live))
need = sorted(set(re.findall(r"\\(?:eq)?ref\{([^}]+)\}", live)) - have)
miss = [r for r in need if r not in old]
if miss: print("    KHONG CO SO CU:", miss)
# \newlabel chi dung duoc TRONG PREAMBLE.
inject = "\\makeatletter\n" + "".join(
    "\\newlabel{%s}{{%s}{1}{}{}{}}\n" % (r, old[r]) for r in need if r in old) + "\\makeatother\n"
# Trich dan chi con o phan GACH BO: in so cu cua R1, khong keo muc do tro lai
# danh muc tai lieu (se lam lech so giua ban nay va ban sach).
bib = set(re.findall(r"@\w+\{([^,]+),", io.open(sys.argv[3], encoding="utf-8").read()))
num = dict(re.findall(r"\\bibcite\{([^}]+)\}\{([^}]+)\}",
                      io.open(sys.argv[2], encoding="utf-8", errors="replace").read()))
for key in sorted({x.strip() for m in re.findall(r"\\cite\{([^}]+)\}", live) for x in m.split(",")} - bib):
    print("    trich dan chi con o R1:", key, "->", num.get(key, "KHONG CO SO CU"))
    if key in num: s = s.replace("\\cite{%s}" % key, "[R1:~%s]" % num[key])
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
         "Thu Dau Mot" "0009-0008-0566-6131" "zenodo.25409806" "buivanxia10" "github.com/xiabui" "Declarations" \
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
         "Thu Dau Mot" "0009-0008-0566-6131" "zenodo.25409806" "Binh Duong"; do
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

# Online Resource 2: nguoi phan bien doc, nen phai khong mang danh tinh.
e2leak=0
for t in "Xia Bui Van" "Nga Tran Thi Quynh" "buivanxia10" "Thu Dau Mot" \
         "0009-0008-0566-6131" "zenodo.25409806" "github.com/xiabui"; do
  n=$(pdftotext $PAPER/esm2.pdf - | grep -ic "$t" || true)
  [ "$n" -gt 0 ] && { red "    LỘ: \"$t\" x$n"; e2leak=$((e2leak+1)); }
done
gate "Online Resource 2 không lộ danh tính" "$e2leak" 0
cp $PAPER/esm2.pdf $OUT/upload_to_editorial_manager/ESM_2_augmentation_audit.pdf
python3 -c "
import io
from flatten_source import strip_comments
io.open('$OUT/latex_source_flat/esm2.tex','w',encoding='utf-8').write(strip_comments(io.open('$PAPER/esm2.tex',encoding='utf-8').read()))"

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
abs_ok = int(all(k.lower() in ea.lower() for k in ('RAD-DINO', 'ResNet-34', 'convolutional'))
             and all(k in va for k in ('RAD-DINO', 'ResNet-34', 'tích chập')))

print(nfig, capg, para, abs_ok)
PYEOF
)
EOF
gate "hai bản cùng số hình"                 "$pf_nfig" 1
gate "không chú thích hình nào nhắc tăng cường" "$pf_cap"  1
# Cong "doan bang-giu-hinh-bo" da bo o R2: doan do la lich su sua bai, reviewer
# yeu cau dua ra khoi than bai.
gate "cả hai abstract nêu đích danh công nghệ" "$pf_abs"  1

if [ $FAIL -ne 0 ]; then red " CÓ CỔNG HỎNG Ở TRÊN — dừng. Đọc dòng HỎNG gần nhất."; exit 1; fi

# ---------------------------------------------------------------------------
echo
echo "=============================================="
echo " 7f. Thư mục nộp — đúng bộ tải lên, không gì khác"
echo "=============================================="
# Thu quyet dinh doi ban sua nop bang MA NGUON .tex, nen bo tai len khong chi la
# PDF. Truoc day nguon nam o latex_source_flat/ con PDF nam o thu muc khac, phai
# nhat tu hai cho. Nay gom vao MOT thu muc, va co cong chong lech giua hai ban.
UP=$OUT/upload_to_editorial_manager

# AN DANH PHAI NAM TRONG FILE, KHONG PHAI TREN DONG LENH.
# Ca du an an danh bang cach truyen \def\blind{} cho pdflatex, con ban than
# file chi CHU THICH dong ay kem loi dan "uncomment before submitting" — mot
# chi dan cho nguoi doc ma khong co gi cuong che. Vong sua nay nop MA NGUON, va
# Editorial Manager tu bien dich nguon roi dua PDF cho nguoi phan bien. Da do:
# bien dich source/tracked_changes.tex bang pdflatex tron ra ban 45 trang CO
# ten tac gia, don vi cong tac va email. Moi cong an danh cua script van dat
# trong khi thu that su duoc nop thi lo. Nen bo chu thich ngay trong file.
python3 - "$OUT/latex_source_flat" <<'PYBLIND'
import io, os, re, sys
sys.path.insert(0, os.getcwd())
from flatten_source import strip_comments
d = sys.argv[1]
for name in ("main.tex", "tracked_changes.tex"):
    f = os.path.join(d, name)
    if not os.path.isfile(f):
        continue
    t = io.open(f, encoding="utf-8").read()
    # tracked_changes.tex duoc chep vao SAU khi flatten_source.py chay, nen no
    # chua he bi boc chu thich: preamble con mang ghi chep lam viec bang tieng
    # Viet (ke ca dong "tat ca trich dan dang la CHO TRONG" tu ban nhap dau
    # tien, nay sai) va ca duong dan thu muc tam tren may nay.
    if name == "tracked_changes.tex":
        t = strip_comments(t)
        t = re.sub(r"\{fig/([^}]*)\}", r"{\1}", t)
    # Bo chu thich cho cong tac an danh neu no o dang %%, con khong thi CHEN
    # thang sau \documentclass. Dung chen theo vi tri \documentclass chu dung
    # dua vao su ton tai cua dong chu thich: latexdiff khong giu khoi %% do.
    if re.search(r"^\\def\\blind\{\}$", t, re.M) is None:
        t2 = re.sub(r"^(%%\s*)(\\def\\blind\{\})$", r"\2", t, count=1, flags=re.M)
        if t2 == t:
            t2 = re.sub(r"^(\\documentclass[^\n]*)$",
                        r"\1\n\\def\\blind{}", t, count=1, flags=re.M)
        t = t2
    io.open(f, "w", encoding="utf-8").write(t)
    print("   an danh baked:", name)
PYBLIND
# Editorial Manager co the chi chay pdflatex, KHONG chay bibtex. Da do: bien
# dich tron khong bibtex thi bai mat SACH danh muc tai lieu — 26 cho [?], khong
# co muc References, 43 trang. \bibliography{refs} doi dung <jobname>.bbl, nen
# main.bbl KHONG cuu duoc tracked_changes.tex. Sinh san .bbl cho tung jobname.
BB=$(mktemp -d); cp $OUT/latex_source_flat/* $BB/
( cd $BB
  for j in tracked_changes main; do
    [ -f $j.tex ] || continue
    pdflatex -interaction=nonstopmode $j.tex >/dev/null 2>&1
    bibtex $j >/dev/null 2>&1
  done )
for j in tracked_changes main; do
  [ -s $BB/$j.bbl ] && cp $BB/$j.bbl $OUT/latex_source_flat/$j.bbl
done
rm -rf $BB

rm -rf $UP/source && mkdir -p $UP/source
cp $OUT/latex_source_flat/* $UP/source/

cat > $UP/0_HUONG_DAN_TAI_LEN.md <<'IDX'
# Bộ tải lên — Editorial Manager, vòng sửa THỨ HAI (R2)

Vào **Submissions Needing Revision → Revise Submission** trên dòng
JDIM-D-26-04244. **Không** dùng "Submit New Manuscript". Hệ thống mang sẵn file
của R1 sang: phải xoá từng file cũ rồi mới tải file mới.

| File | Item type trong form | Ai đọc được |
|---|---|---|
| `source/tracked_changes.tex` | Blinded Manuscript | Người phản biện |
| `source/tracked_changes.bbl`, `source/refs.bib` | LaTeX Supporting File(s) | — |
| `source/fig_*.pdf` (4 file) | Figure | Người phản biện |
| `1_title_page.docx` | Title Page | Chỉ ban biên tập |
| `4_response_to_reviewers.docx` | Author's Response to Reviewers' Comments | **Người phản biện** |
| `2_manuscript_clean_blinded.pdf` | Supplementary Material (reviewer đòi bản sạch) | Người phản biện |
| `ESM_1_CLAIM_checklist.pdf` | Supplementary Material | Người phản biện |
| `ESM_2_augmentation_audit.pdf` | Supplementary Material | Người phản biện |
| `3_cover_letter.pdf` | **không tải lên** — dán nội dung vào ô Comments | Chỉ ban biên tập |

Ô Comments và trang Manuscript Data mang sẵn nội dung cũ: xoá hết rồi dán mới.
**Cả tiêu đề lẫn abstract đã đổi**, nên phải dán lại cả hai vào Manuscript Data.

Không tải: `main.tex`, `main.bbl`, `declarations.tex`, `claim_checklist.tex`,
`esm2.tex` (nhiều `\documentclass` cùng lúc thì hệ thống có thể dựng nhầm file),
và `5_latex_source.zip` nếu đã tải từng file.

**Đọc bản PDF do hệ thống tự dựng lại trước khi bấm nộp.**
IDX

# Cong: thu muc chua DUNG bo file mong doi. Hong thi hoac thieu file phai nop,
# hoac lan file khong duoc nop — ca hai deu la loi that, nen cong nay do dung
# thu ket luan phu thuoc vao.
# Mot so cau hinh Editorial Manager chi nhan MOT file nguon. Nen kem ban nen,
# dung bang chinh script nay chu khong nen tay: nen tay thi no se lech khoi
# source/ ngay lan dung lai sau. Entry PHANG (nen tu BEN TRONG source/), khong
# muc thu muc, khong thuoc tinh rieng cua macOS.
# Form cua Editorial Manager o vong sua ghi ro: "please make sure only to submit
# your editable source files (i.e. Word, Tex). PDF is not allowed at this stage."
# Ba muc BAT BUOC la Blinded Manuscript, Author's Response va Title Page. Ban
# thao da co nguon .tex; hai muc kia moi chi co PDF, nen dung them ban .docx.
# Giu ca PDF de doi chieu — form se noi ro nhan dinh dang nao.
python3 - "$PAPER" "$UP" <<'PYDOCX'
import io, os, subprocess, sys
paper, up = sys.argv[1], sys.argv[2]
# Trang bia \input{declarations.tex}; pandoc KHONG tu doc \input nen phai gop truoc.
t = io.open(os.path.join(paper, "title_page.tex"), encoding="utf-8").read()
d = io.open(os.path.join(paper, "declarations.tex"), encoding="utf-8").read()
flat = os.path.join(up, ".title_page_flat.tex")
io.open(flat, "w", encoding="utf-8").write(t.replace(r"\input{declarations.tex}", d))
subprocess.run(["pandoc", flat, "-o", os.path.join(up, "1_title_page.docx")], check=True)
os.remove(flat)
subprocess.run(["pandoc", os.path.join(paper, "response_to_reviewers_r2.md"),
                "-o", os.path.join(up, "4_response_to_reviewers.docx")], check=True)
print("   docx dung xong: trang bia + thu phan hoi")
PYDOCX

rm -f $UP/5_latex_source.zip
( cd $UP/source && zip -q -X -D ../5_latex_source.zip * )

exp="0_HUONG_DAN_TAI_LEN.md 1_manuscript_tracked_changes_blinded.pdf 1_title_page.docx 1_title_page.pdf 2_manuscript_clean_blinded.pdf 3_cover_letter.pdf 4_response_to_reviewers.docx 4_response_to_reviewers.pdf 5_latex_source.zip ESM_1_CLAIM_checklist.pdf ESM_2_augmentation_audit.pdf source"
# Finder tao .DS_Store khi nguoi dung mo thu muc. Cong cu dung `ls` nen khong
# thay file an — tuc no kiem mot thu muc khac voi thu muc that su ton tai.
find $UP -name .DS_Store -delete
got=$( cd $UP && ls -A | sort | tr '\n' ' ' | sed 's/ $//' )
wan=$( printf '%s' "$exp" | tr ' ' '\n' | sort | tr '\n' ' ' | sed 's/ $//' )
if [ "$got" = "$wan" ]; then
  grn "  ĐẠT   thư mục nộp đúng $(printf '%s' "$wan" | wc -w | tr -d ' ') mục, không thừa không thiếu"
else
  red "  HỎNG  thư mục nộp sai bộ file"
  echo "    có  : $got"
  echo "    cần : $wan"
  FAIL=$((FAIL+1))
fi

# Cong cho hai ban .docx. Trang bia PHAI mang danh tinh (ban bien tap doc no);
# thu phan hoi PHAI KHONG mang danh tinh (nguoi phan bien doc no). Hai chieu
# nguoc nhau, nen do rieng tung ban.
# Danh sach muc khai bao SUY RA TU declarations.tex, khong go tay: lan dau toi
# go mot danh sach 7 muc tu tri nho trong khi file co 10, va cong bao hong trong
# khi .docx hoan toan dung. Cong phai doc cung mot nguon voi thu no kiem.
gate "trang bìa .docx đủ mọi mục khai báo của declarations.tex" \
     "$( python3 - "$PAPER/declarations.tex" "$UP/1_title_page.docx" <<'PYDECL'
import io, re, subprocess, sys
src, docx = sys.argv[1], sys.argv[2]
want = re.findall(r"\\paragraph\{([^}]*)\}", io.open(src, encoding="utf-8").read())
txt = subprocess.run(["pandoc", docx, "-t", "plain"], capture_output=True, text=True).stdout
print(sum(1 for w in want if w not in txt))
PYDECL
)" 0
gate "trang bia .docx có ORCID và tên tác giả" \
     "$( { pandoc $UP/1_title_page.docx -t plain 2>/dev/null | grep -c '0009-0008-0566-6131' || true; } | head -1 )" 1
dleak=0
for t in "Xia Bui Van" "Nga Tran Thi Quynh" "Thu Dau Mot" "0009-0008-0566-6131" \
         "zenodo.25409806" "buivanxia10" "github.com/xiabui" "Binh Duong" "Phu Hoa"; do
  n=$( { pandoc $UP/4_response_to_reviewers.docx -t plain 2>/dev/null | grep -ic "$t" || true; } | head -1 )
  [ "$n" -gt 0 ] && { red "    LỘ trong thư phản hồi .docx: \"$t\" x$n"; dleak=$((dleak+1)); }
done
gate "thư phản hồi .docx KHÔNG lộ danh tính" "$dleak" 0

# Cong: zip phai chua DUNG nhung file source/ co, phang, khong thieu khong thua.
# Do thu ket luan phu thuoc vao (EM giai nen ra co dung bo nguon khong), khong
# do thu de dem (kich thuoc, so byte).
gate "zip nguồn khớp source/ và phẳng" \
     "$( python3 - "$UP" <<'PYZIP'
import os, sys, zipfile
up = sys.argv[1]
want = sorted(os.listdir(os.path.join(up, "source")))
with zipfile.ZipFile(os.path.join(up, "5_latex_source.zip")) as z:
    got = sorted(z.namelist())
flat = all("/" not in n for n in got)
print(0 if (got == want and flat and got) else 1)
PYZIP
)" 0

# Cong: ban nguon trong thu muc nop PHAI trung khit latex_source_flat/. Hai ban
# cua cung mot thu la cho de troi nhat, va troi roi thi khong biet ban nao se
# duoc tai len.
gate "nguồn trong thư mục nộp khớp bản đã dựng thử" \
     "$( diff -rq $OUT/latex_source_flat $UP/source 2>&1 | wc -l | tr -d ' ' )" 0
# Cong mo phong DUNG viec Editorial Manager lam: bien dich nguon da tai len,
# khong truyen them gi. Day la phep do thu ket luan phu thuoc vao (nguoi phan
# bien co nhin thay ten tac gia khong), chu khong phai thu script cua ta lam.
# Chay pdflatex TRON, khong bibtex — truong hop XAU NHAT ma EM co the lam.
# Neu ban .bbl di kem dung thi trich dan van phan giai.
EM=$(mktemp -d); cp $UP/source/* $EM/
( cd $EM
  for i in 1 2 3; do
    pdflatex -interaction=nonstopmode tracked_changes.tex >/dev/null 2>&1
  done )
emleak=0
for t in "Xia Bui Van" "Nga Tran Thi Quynh" "Bui Van Xia" "Tran Thi Quynh Nga" \
         "Thu Dau Mot" "0009-0008-0566-6131" "zenodo.25409806" "buivanxia10" "github.com/xiabui" "Binh Duong" "Phu Hoa"; do
  n=$(pdftotext $EM/tracked_changes.pdf - 2>/dev/null | grep -ic "$t" || true)
  if [ "$n" -gt 0 ]; then red "    LỘ: \"$t\" x$n"; emleak=$((emleak+1)); fi
done
[ -s $EM/tracked_changes.pdf ] || { red "    nguồn không tự dựng được"; emleak=99; }
gate "nguồn tự dựng (như EM làm) KHÔNG lộ danh tính" "$emleak" 0
gate "nguồn tự dựng không lỗi biên dịch" \
     "$( { grep -cE '^! ' $EM/tracked_changes.log 2>/dev/null || true; } | head -1 )" 0
gate "nguồn tự dựng không thiếu hình" \
     "$( { grep -c 'not found: using draft' $EM/tracked_changes.log 2>/dev/null || true; } | head -1 )" 0
# Day moi la cong co y nghia khoa hoc: khong co bibtex thi bai mat sach danh
# muc tai lieu va moi trich dan thanh [?]. Do thu nguoi phan bien se doc.
gate "nguồn tự dựng (KHÔNG bibtex) giữ được trích dẫn" \
     "$( { pdftotext $EM/tracked_changes.pdf - 2>/dev/null | grep -c '\[?\]' || true; } | head -1 )" 0
gate "nguồn tự dựng ra đúng số trang bản tracked-changes" \
     "$( pdfinfo $EM/tracked_changes.pdf 2>/dev/null | awk '/^Pages/{print $2}' )" \
     "$( pdfinfo $UP/1_manuscript_tracked_changes_blinded.pdf 2>/dev/null | awk '/^Pages/{print $2}' )"
rm -rf $EM

gate "thư mục nộp không lẫn hình tiếng Việt" \
     "$( ls -R $UP | grep -c '_vi\.' || true )" 0
gate "không file nào còn ô số chưa điền (??)" \
     "$( for f in $UP/*.pdf; do pdftotext "$f" - ; done | grep -cE '\?\?|<<' || true )" 0
gate "thư mục nộp không còn chỗ trống ngày" \
     "$( for f in $UP/3_cover_letter.pdf $UP/4_response_to_reviewers.pdf; do pdftotext "$f" - ; done | grep -c '\[DATE\]' || true )" 0

if [ $FAIL -ne 0 ]; then red " THƯ MỤC NỘP HỎNG — dừng."; exit 1; fi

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

# Declarations in ra mot khang dinh kiem duoc trong mot cu bam: diem tho
# duoc phat hanh kem ma nguon. Cong nay do dung thu do — file diem CO duoc
# git theo doi khong — chu khong do thu de do (kho co public khong).
echo
echo "=============================================="
echo " 8. Điểm thô có thật sự được phát hành không"
echo "=============================================="
tracked=$( { git ls-files 'runs/*.json' | wc -l || true; } | tr -d ' ' )
if [ "$tracked" -gt 0 ]; then grn "  ĐẠT   điểm thô được git theo dõi ($tracked file)"
else red "  HỎNG  KHÔNG file điểm nào được git theo dõi — Declarations hứa có"; FAIL=1; fi

unpushed=$( { git rev-list --count @{u}..HEAD 2>/dev/null || echo 0; } | tr -d ' ' )
if [ "$unpushed" != "0" ]; then
  ylw "  CHÚ Ý: $unpushed commit chưa đẩy. Người phản biện thấy bản trên GitHub,"
  ylw "         không phải bản ở đây. Chạy: git push origin main"
fi
