"""
vindr_strat_ci.py — khoảng tin cậy cho độ nhạy phân tầng trên VinDr.

Tuân thủ đúng ba quy tắc đã dùng suốt dự án (xem bootstrap_ci.py):
  1. lấy mẫu lại theo ẢNH, không theo nốt;
  2. TÍNH LẠI ngưỡng FP trong TỪNG lần lấy mẫu;
  3. mọi tầng dùng CHUNG một ngưỡng của lần lấy mẫu đó.

Khác bootstrap_ci.py ở chỗ tầng không phải subtlety (VinDr không có) mà là
số bác sĩ đã đánh dấu nốt, hoặc tứ phân vị kích thước.
"""
import json, argparse
import numpy as np
import vindr_failures as V


def thr_from(recs_idx, recs, rate):
    fp = np.concatenate([np.asarray(recs[i]["fps"], dtype=float)
                         for i in recs_idx if recs[i]["fps"]]) \
        if any(recs[i]["fps"] for i in recs_idx) else np.array([])
    n_img = len(recs_idx)
    k = int(round(n_img * rate))
    if fp.size == 0 or k >= fp.size:
        return 0.0
    s = np.sort(fp)[::-1]
    return float(s[0]) + 1e-9 if k <= 0 else float(s[k - 1])


def sens_by(recs_idx, recs, thr, keyfn, levels):
    hit = {l: 0 for l in levels}
    tot = {l: 0 for l in levels}
    for i in recs_idx:
        for it in recs[i]["items"]:
            l = keyfn(it)
            if l not in hit:
                continue
            tot[l] += 1
            if it["score"] >= thr and it["score"] > 0:
                hit[l] += 1
    return {l: (hit[l] / tot[l] if tot[l] else np.nan) for l in levels}, tot


def bca(boot, point, jack):
    boot = np.asarray([b for b in boot if np.isfinite(b)])
    if boot.size < 50:
        return (np.nan, np.nan)
    from scipy.stats import norm
    z0 = norm.ppf(np.clip((boot < point).mean(), 1e-6, 1 - 1e-6))
    jack = np.asarray([j for j in jack if np.isfinite(j)])
    jm = jack.mean()
    num = ((jm - jack) ** 3).sum()
    den = 6.0 * (((jm - jack) ** 2).sum() ** 1.5)
    a = num / den if den else 0.0
    out = []
    for q in (0.025, 0.975):
        z = norm.ppf(q)
        adj = z0 + (z0 + z) / max(1e-9, (1 - a * (z0 + z)))
        out.append(float(np.percentile(boot, 100 * norm.cdf(adj))))
    return tuple(out)


def run(recs, rate, keyfn, levels, label, B, seed):
    rng = np.random.default_rng(seed)
    n = len(recs)
    full = list(range(n))
    thr = thr_from(full, recs, rate)
    point, tot = sens_by(full, recs, thr, keyfn, levels)

    boot = {l: [] for l in levels}
    for _ in range(B):
        idx = rng.integers(0, n, n)
        t = thr_from(idx, recs, rate)
        s, _ = sens_by(idx, recs, t, keyfn, levels)
        for l in levels:
            boot[l].append(s[l])

    jack = {l: [] for l in levels}
    for i in range(n):
        if not recs[i]["items"] and not recs[i]["fps"]:
            continue
        idx = full[:i] + full[i + 1:]
        t = thr_from(idx, recs, rate)
        s, _ = sens_by(idx, recs, t, keyfn, levels)
        for l in levels:
            jack[l].append(s[l])

    print("\n" + "=" * 64)
    print("%s — do nhay @ %.3g FP/anh, bootstrap theo ANH (B=%d)"
          % (label, rate, B))
    print("=" * 64)
    print("  %-18s %8s %10s %24s" % ("tang", "n not", "do nhay", "KTC 95% (BCa)"))
    out = {}
    for l in levels:
        lo, hi = bca(boot[l], point[l], jack[l])
        print("  %-18s %8d %9.1f%% %11.1f  %6.1f" %
              (str(l), tot[l], point[l] * 100, lo * 100, hi * 100))
        out[str(l)] = {"n": tot[l], "sens": point[l], "lo": lo, "hi": hi}
    return out


def main(a):
    S, recs = V.load(a.scores, a.gt)
    recs = [r for r in recs if not r["skip"]]

    res = {"scores": a.scores, "rate": a.rate, "B": a.B}
    res["by_nrad"] = run(recs, a.rate, lambda it: it["n_rad"], [1, 2, 3],
                         "Theo SO BAC SI danh dau", a.B, a.seed)

    diam = np.array([it["diam"] for r in recs for it in r["items"]])
    q = np.percentile(diam, [25, 50, 75])
    labels = ["Q1 <%.0fpx" % q[0], "Q2 %.0f-%.0f" % (q[0], q[1]),
              "Q3 %.0f-%.0f" % (q[1], q[2]), "Q4 >%.0fpx" % q[2]]

    def sizekey(it):
        d = it["diam"]
        return labels[0] if d < q[0] else labels[1] if d < q[1] \
            else labels[2] if d < q[2] else labels[3]

    res["by_size"] = run(recs, a.rate, sizekey, labels,
                         "Theo KICH THUOC not (tu phan vi)", a.B, a.seed)
    res["size_quartiles_px"] = [float(x) for x in q]

    json.dump(res, open(a.out, "w"), indent=2)
    print("\nDa luu %s" % a.out)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--scores", default="runs/scores_vindr_m21.json")
    p.add_argument("--gt", default="data/vindr/vindr_gt.json")
    p.add_argument("--rate", type=float, default=1.0)
    p.add_argument("--B", type=int, default=2000)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--out", default="runs/vindr_strat_ci.json")
    main(p.parse_args())
