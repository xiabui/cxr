"""
twolevel_ci.py — bootstrap HAI TẦNG: lấy mẫu lại CẢ hạt giống LẪN ảnh.

Vì sao cần: Reviewer #3 (mục 1) chỉ ra rằng ước lượng hiện tại của bài —
bootstrap theo ảnh quanh trung bình 5 hạt giống — **bỏ sót bất định của chính
việc ước lượng trung bình đó từ 5 lần chạy**. Khoảng tin cậy vì thế hẹp hơn
thực tế. Họ đề nghị bootstrap hai tầng và báo cáo khoảng rộng thêm bao nhiêu.

Ba biến thể, cùng một máy tính, để so sánh trực tiếp:

  anh      : cố định tập hạt giống, chỉ lấy mẫu lại ẢNH   (đúng cách bài đang làm)
  hat       : cố định tập ảnh, chỉ lấy mẫu lại HẠT GIỐNG
  hai-tang  : lấy mẫu lại CẢ HAI                           (cách Reviewer đề nghị)

Cả ba dùng khoảng phân vị để so được với nhau; con số BCa trong bài tính theo
cách khác nên không đem so trực tiếp ở đây.

Ba quy tắc của dự án vẫn giữ nguyên: lấy mẫu theo ẢNH, tính lại ngưỡng trong
từng lần lấy mẫu (do `evaluate` lo), và cùng một tập chỉ số ảnh áp cho MỌI lần
chạy trong một lần lấy mẫu để giữ bắt cặp.

    python twolevel_ci.py --a "runs/scores_plain_s*.json" \
                          --b "runs/scores_unet_s*.json" --B 2000
"""
import glob, json, argparse
import numpy as np
from bootstrap_ci import load_scores, evaluate


def main(a):
    pa, pb = sorted(glob.glob(a.a)), sorted(glob.glob(a.b))
    if len(pa) != len(pb) or not pa:
        raise SystemExit("So file khong khop: A=%d B=%d" % (len(pa), len(pb)))
    DA = [load_scores(p) for p in pa]
    DB = [load_scores(p) for p in pb]
    ids = DA[0]["ids"]
    for d in DA + DB:
        if set(d["ids"]) != set(ids):
            ids = [i for i in ids if i in set(d["ids"])]
    n, S = len(ids), len(pa)
    rates = DA[0]["fp_rates"]
    subs = sorted({int(s) for _, sb, _ in DA[0]["packed"] for s in sb if s > 0})

    def repack(d):
        m = {i: p for i, p in zip(d["ids"], d["packed"])}
        return [m[i] for i in ids]

    PA, PB = [repack(d) for d in DA], [repack(d) for d in DB]
    keys = ["cpm"] + ["sub%d@1.0" % s for s in subs]
    print("%d hat giong, %d anh\n" % (S, n))

    full = np.arange(n)
    per_seed_full = [{k: 100 * (evaluate(PB[s], full, rates, subs).get(k, np.nan)
                                - evaluate(PA[s], full, rates, subs).get(k, np.nan))
                      for k in keys} for s in range(S)]
    point = {k: float(np.nanmean([ps[k] for ps in per_seed_full])) for k in keys}

    def run(mode, seed):
        rng = np.random.RandomState(seed)
        out = {k: np.empty(a.B) for k in keys}
        for b in range(a.B):
            idx = rng.randint(0, n, n) if mode in ("anh", "hai-tang") else full
            sidx = rng.randint(0, S, S) if mode in ("hat", "hai-tang") else range(S)
            # cung mot tap chi so anh cho MOI lan chay -> giu bat cap
            ea = {s: evaluate(PA[s], idx, rates, subs) for s in set(sidx)}
            eb = {s: evaluate(PB[s], idx, rates, subs) for s in set(sidx)}
            for k in keys:
                out[k][b] = np.nanmean([100 * (eb[s].get(k, np.nan)
                                               - ea[s].get(k, np.nan)) for s in sidx])
        return out

    res = {}
    for mode in ("anh", "hat", "hai-tang"):
        res[mode] = run(mode, a.seed)

    print("=" * 78)
    print("KHOANG TIN CAY 95%% (phan vi, B=%d) CHO HIEU SO TRUNG BINH QUA HAT GIONG" % a.B)
    print("=" * 78)
    print("  %-18s%10s%22s%22s" % ("chi so", "uoc luong", "chi lay mau ANH", "HAI TANG"))
    summary = {}
    for k in keys:
        lo1, hi1 = np.nanpercentile(res["anh"][k], [2.5, 97.5])
        lo2, hi2 = np.nanpercentile(res["hai-tang"][k], [2.5, 97.5])
        w1, w2 = hi1 - lo1, hi2 - lo2
        mark = "" if lo2 > 0 or hi2 < 0 else "  (chua 0)"
        print("  %-18s%+10.1f   [%+6.1f, %+6.1f]      [%+6.1f, %+6.1f]  x%.2f%s"
              % (k, point[k], lo1, hi1, lo2, hi2, w2 / w1 if w1 else float("nan"), mark))
        summary[k] = {"point": point[k], "image_only": [lo1, hi1],
                      "two_level": [lo2, hi2], "widening": w2 / w1 if w1 else None}

    k = "cpm"
    loh, hih = np.nanpercentile(res["hat"][k], [2.5, 97.5])
    print("\n  Chi lay mau HAT GIONG (co dinh anh), CPM: [%+.1f, %+.1f]" % (loh, hih))
    print("\n  Ket qua BCa trong bai (chi lay mau anh): [+0.7, +5.1]")
    json.dump(summary, open(a.out, "w"), indent=2)
    print("\nDa luu %s" % a.out)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--a", default="runs/scores_plain_s*.json")
    p.add_argument("--b", default="runs/scores_unet_s*.json")
    p.add_argument("--B", type=int, default=2000)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--out", default="runs/twolevel_ci.json")
    main(p.parse_args())
