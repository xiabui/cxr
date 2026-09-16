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
  ( cd $PAPER && pandoc cover_letter.md -o cover_letter.pdf \
      -V geometry:margin=2.5cm -V fontsize=11pt --pdf-engine=pdflatex 2>/dev/null )
  grn "  CXR_paper_EN.docx, CXR_paper_VI.docx, cover_letter.pdf"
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
  gate "thư không còn chỗ trống phải điền" \
       "$(pdftotext "$cl" - | grep -cE '\[(NGÀY|TẠP CHÍ|TỔNG BIÊN TẬP|DATE|JOURNAL)\]')" 0
else
  ylw "  CẢNH BÁO: chưa dựng được cover_letter.pdf"
fi

vi_leak=$(ls $OUT/figures_vector $OUT/figures_tiff $OUT/latex_source_flat 2>/dev/null | grep -c '_vi\.' || true)
gate "thư mục tải lên không lẫn hình tiếng Việt" "$vi_leak" 0
if [ $FAIL -ne 0 ]; then red " CÓ HÌNH TIẾNG VIỆT LẪN VÀO GÓI TẢI LÊN — dừng."; exit 1; fi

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
