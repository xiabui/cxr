"""
test_pairing_fix.py — chứng minh hai lỗi ở src/model.py đã được sửa.

Chạy được trên CPU, không cần dữ liệu, không cần GPU. Dùng làm bằng chứng kèm
thư phản hồi cho Reviewer #3 (mục 3).

Lỗi 1 — bắt cặp theo hạt giống bị hỏng: với cùng một hạt giống, mô hình 1 kênh
        và 2 kênh phải có decoder và head KHỞI TẠO GIỐNG HỆT NHAU. Trước khi
        sửa thì chúng khác nhau, vì nn.Conv2d rút số ngẫu nhiên theo kích thước
        nhân nên dòng RNG lệch.

Lỗi 2 — nhánh 2 kênh bị bỏ trọng số conv1 của checkpoint NIH. Sau khi sửa,
        nhân 1 kênh phải được trải ra đủ số kênh.
"""
import sys
import torch

sys.path.insert(0, ".")
from src.model import HeatmapDetector, adapt_conv1
from src.utils import set_seed


def build(in_ch, seed, attention=False):
    set_seed(seed)
    cfg = {"model": {"backbone": "resnet34", "pretrained": False,
                     "in_channels": in_ch, "use_attention": attention,
                     "heatmap_stride": 4}}
    return HeatmapDetector(cfg)


def main():
    ok = True

    print("=" * 70)
    print("LỖI 1 — decoder/head có được khởi tạo giống nhau giữa hai nhánh?")
    print("=" * 70)
    for seed in (0, 1, 2):
        m1, m2 = build(1, seed), build(2, seed)
        d1 = dict(m1.named_parameters()); d2 = dict(m2.named_parameters())
        diffs = []
        for k in d1:
            if k.startswith("backbone.0."):      # conv1 — CỐ Ý khác nhau
                continue
            if k in d2 and d1[k].shape == d2[k].shape:
                if not torch.equal(d1[k], d2[k]):
                    diffs.append(k)
        status = "ĐẠT" if not diffs else "HỎNG"
        if diffs:
            ok = False
        print("  hạt giống %d: %s  (%d tham số lệch%s)"
              % (seed, status, len(diffs),
                 "" if not diffs else ", ví dụ " + diffs[0]))

    print("\n" + "=" * 70)
    print("LỖI 2 — nhân conv1 1 kênh có được trải ra 2 kênh không?")
    print("=" * 70)
    w1 = torch.randn(64, 1, 7, 7)
    w2 = adapt_conv1(w1, 2)
    print("  hình dạng: %s -> %s" % (tuple(w1.shape), tuple(w2.shape)))
    same = torch.allclose(w2[:, 0], w2[:, 1])
    scale = torch.allclose(w2.sum(dim=1), w1[:, 0])
    print("  hai kênh giống nhau:            %s" % ("ĐẠT" if same else "HỎNG"))
    print("  tổng theo kênh giữ nguyên nhân: %s" % ("ĐẠT" if scale else "HỎNG"))
    if not (same and scale):
        ok = False

    print("\n" + "=" * 70)
    print("ĐỐI CHỨNG — tái hiện lại chính cơ chế gây lỗi 1")
    print("=" * 70)
    # Khong luu/khoi phuc trang thai RNG: dung y nhu ma nguon truoc khi sua.
    def draw_after_conv1(in_ch, seed):
        set_seed(seed)
        torch.nn.Conv2d(in_ch, 64, 7, 2, 3, bias=False)   # rut RNG theo kich thuoc nhan
        return torch.randn(3)                              # thu ma head se nhan duoc
    a, b = draw_after_conv1(1, 0), draw_after_conv1(2, 0)
    print("  số ngẫu nhiên kế tiếp, nhánh 1 kênh: %s" % [round(float(x), 4) for x in a])
    print("  số ngẫu nhiên kế tiếp, nhánh 2 kênh: %s" % [round(float(x), 4) for x in b])
    print("  -> %s" % ("KHÁC NHAU: đây chính là lỗi, và nó đã được sửa ở trên"
                       if not torch.equal(a, b) else "giống nhau"))

    print("\n" + "=" * 70)
    print("KẾT QUẢ: %s" % ("TẤT CẢ ĐẠT" if ok else "CÓ MỤC HỎNG"))
    print("=" * 70)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
