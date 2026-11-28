"""
protocol_heterogeneity.py — hai giao thức có THẬT SỰ bất đồng không?

Reviewer #3 (mục 6): khoảng tin cậy theo từng nhóm của hai giao thức chồng lấn
nhiều (mức 2: [−5,8; +8,5] so với [+3,8; +31,0]), nên bất đồng mà bài mô tả
hoàn toàn tương thích với nhiễu — mà bài lại chưa hề kiểm định điều đó.

Phép kiểm đúng ở đây là bootstrap bắt cặp trên HIỆU CỦA HIỆU:

    Δ10   = trung bình qua 5 hạt giống của (khử xương − 3 kênh), giao thức 10-fold
    ΔLOO  = (khử xương − 3 kênh), giao thức bỏ-một
    thống kê = Δ10 − ΔLOO

Hai giao thức chạy trên CÙNG 247 ảnh nên không độc lập; phải dùng cùng một tập
chỉ số ảnh cho cả 12 lần chạy trong mỗi lần lấy mẫu, đúng như quy tắc bắt cặp
của dự án. Ngưỡng vẫn tính lại bên trong từng lần lấy mẫu.

CẢNH BÁO DIỄN GIẢI: nhánh 10-fold đã trung bình qua 5 hạt giống còn nhánh bỏ-một
chỉ có 1, nên phép so này lẫn GIAO THỨC với SỐ HẠT GIỐNG — chính điều Reviewer #3
chỉ ra. Khoảng chứa 0 chỉ cho phép nói "bất đồng tương thích với nhiễu", không
cho phép nói hai giao thức tương đương.
"""
import glob, json, argparse
import numpy as np
from bootstrap_ci import load_scores, evaluate


def main(a):
    pa, pb = sorted(glob.glob(a.a)), sorted(glob.glob(a.b))
    DA = [load_scores(p) for p in pa]
    DB = [load_scores(p) for p in pb]
    LA, LB = load_scores(a.loo_a), load_scores(a.loo_b)

    ids = DA[0]["ids"]
    for d in DA + DB + [LA, LB]:
        if set(d["ids"]) != set(ids):
            ids = [i for i in ids if i in set(d["ids"])]
    n, S = len(ids), len(pa)
    rates = DA[0]["fp_rates"]
    subs = sorted({int(s) for _, sb, _ in DA[0]["packed"] for s in sb if s > 0})
    rp = lambda d: [dict(zip(d["ids"], d["packed"]))[i] for i in ids]
    PA, PB = [rp(d) for d in DA], [rp(d) for d in DB]
    QA, QB = rp(LA), rp(LB)
    keys = ["cpm"] + ["sub%d@1.0" % s for s in subs]
    print("%d anh chung, %d hat giong 10-fold, 1 hat giong bo-mot\n" % (n, S))

    def deltas(idx):
        d10 = {}
        ea = [evaluate(p, idx, rates, subs) for p in PA]
        eb = [evaluate(p, idx, rates, subs) for p in PB]
        for k in keys:
            d10[k] = float(np.nanmean([100 * (y.get(k, np.nan) - x.get(k, np.nan))
                                       for x, y in zip(ea, eb)]))
        qa, qb = evaluate(QA, idx, rates, subs), evaluate(QB, idx, rates, subs)
        dlo = {k: 100 * (qb.get(k, np.nan) - qa.get(k, np.nan)) for k in keys}
        return d10, dlo

    full = np.arange(n)
    o10, oloo = deltas(full)

    rng = np.random.RandomState(a.seed)
    boot = {k: np.empty(a.B) for k in keys}
    for b in range(a.B):
        idx = rng.randint(0, n, n)
        x, y = deltas(idx)
        for k in keys:
            boot[k][b] = x[k] - y[k]

    print("=" * 78)
    print("HIEU CUA HIEU: (10-fold gop 5 hat) tru (bo-mot 1 hat),  B=%d" % a.B)
    print("=" * 78)
    print("  %-14s%10s%10s%12s%22s%9s" % ("chi so", "10-fold", "bo-mot", "chenh", "KTC 95% cua chenh", "p"))
    out = {}
    for k in keys:
        v = boot[k][np.isfinite(boot[k])]
        lo, hi = np.percentile(v, [2.5, 97.5])
        d = o10[k] - oloo[k]
        p = 2 * min((v <= 0).mean(), (v >= 0).mean())
        star = "*" if lo > 0 or hi < 0 else " "
        print("  %-14s%+10.1f%+10.1f%+12.1f   [%+6.1f, %+6.1f]%s%8.3f"
              % (k, o10[k], oloo[k], d, lo, hi, star, p))
        out[k] = {"ten_fold": o10[k], "loo": oloo[k], "gap": d,
                  "ci": [lo, hi], "p": p}
    print("\n  * = khoang tin cay cua CHENH khong chua 0, tuc hai giao thuc")
    print("      bat dong nhieu hon muc nhieu giai thich duoc")
    json.dump(out, open(a.out, "w"), indent=2)
    print("\nDa luu %s" % a.out)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--a", default="runs/scores_plain_s*.json")
    p.add_argument("--b", default="runs/scores_unet_s*.json")
    p.add_argument("--loo-a", default="runs/scores_loocv_plain.json")
    p.add_argument("--loo-b", default="runs/scores_loocv_unet.json")
    p.add_argument("--B", type=int, default=2000)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--out", default="runs/protocol_heterogeneity.json")
    main(p.parse_args())
