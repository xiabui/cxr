"""
perseed_strat.py — hiệu số khử xương theo TỪNG nhóm độ khó, tách RIÊNG từng hạt giống.

Phép kiểm này do Reviewer #3 (mục 5) đề xuất, và nó là phép kiểm đúng chỗ:
bài hiện đối chiếu 10-fold (gộp 5 hạt giống) với bỏ-một (1 hạt giống) rồi gọi
bất đồng giữa chúng là hiện tượng của GIAO THỨC. Nhưng hai nhánh đó khác nhau
cả về giao thức LẪN số hạt giống, nên cách quy kết đó bị lẫn.

Nếu từng hạt giống 10-fold riêng lẻ cũng làm "nhóm thắng" nhảy lung tung thì
bất ổn định là do CỠ MẪU chứ không do giao thức — và luận điểm của bài mạnh
lên, vì khi đó chính bài cũng đã rơi vào cái bẫy mà nó cảnh báo.

Không cần GPU: đọc thẳng các file so sánh bắt cặp đã lưu.
"""
import json, glob, re

SEEDS = [0, 1, 2, 3, 4]
LEVELS = [1, 2, 3, 4, 5]
NAMES = {1: "1 cực khó", 2: "2 rất khó", 3: "3 trung bình",
         4: "4 tương đối rõ", 5: "5 rõ ràng"}

rows = {}
for s in SEEDS:
    f = "runs/ci_compare_plain_s%d_vs_unet_s%d.json" % (s, s)
    m = json.load(open(f))["metrics"]
    rows[s] = {L: m["sub%d@1.0" % L] for L in LEVELS}

print("=" * 74)
print("HIỆU SỐ KHỬ XƯƠNG @1,0 FP/ảnh THEO TỪNG HẠT GIỐNG (điểm phần trăm)")
print("=" * 74)
hdr = "  %-16s" % "nhóm" + "".join("%14s" % ("hạt %d" % s) for s in SEEDS)
print(hdr)
for L in LEVELS:
    line = "  %-16s" % NAMES[L]
    for s in SEEDS:
        d = rows[s][L]
        star = "*" if (d["lo"] > 0 or d["hi"] < 0) else " "
        line += "%13.1f%s" % (d["delta"] * 100, star)
    print(line)
print("\n  * = khoảng tin cậy 95% của hiệu số không chứa 0")

print("\n" + "=" * 74)
print("NHÓM NÀO 'THẮNG' Ở MỖI HẠT GIỐNG")
print("=" * 74)
for s in SEEDS:
    best = max(LEVELS, key=lambda L: rows[s][L]["delta"])
    sig = [L for L in LEVELS if rows[s][L]["lo"] > 0 or rows[s][L]["hi"] < 0]
    print("  hạt %d: tăng nhiều nhất = mức %d (%+.1f)   |   vượt 0: %s"
          % (s, best, rows[s][best]["delta"] * 100,
             ", ".join("mức %d" % L for L in sig) if sig else "không mức nào"))

winners = [max(LEVELS, key=lambda L: rows[s][L]["delta"]) for s in SEEDS]
print("\n  Tập hợp nhóm thắng qua 5 hạt giống: %s  (%d nhóm khác nhau)"
      % (sorted(set(winners)), len(set(winners))))
print("  Gộp 5 hạt giống thì bài báo quy cho: mức 4")
print("  Bỏ-một (1 hạt giống) thì bài báo quy cho: mức 2")
