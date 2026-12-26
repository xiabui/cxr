"""jsrt_bone_analysis.py — phần X1: xương che có liên quan tới bỏ sót không? (CPU)

Hai câu hỏi, cùng một hồi quy tuyến tính có hiệu chỉnh độ khó và log đường kính:
  detect : xác suất phát hiện của mô hình KHÔNG khử xương thay đổi thế nào theo
           mức xương che? Hệ số ÂM nghĩa là phát hiện kém hơn ở nốt bị che nhiều.
  gain   : mức tăng nhờ khử xương có dồn vào nốt bị che nhiều? (tương tác)
           Hệ số DƯƠNG nghĩa là mức tăng dồn vào nốt bị che nhiều.
Hệ số là số điểm phần trăm khi chỉ số tăng 1 độ lệch chuẩn. Bootstrap hai tầng
(ảnh và hạt giống, bắt cặp), ngưỡng 1 FP/ảnh tính lại trong mỗi lần.
Cách đọc `detect`: hệ số DƯƠNG không có nghĩa xương giúp phát hiện. Phần mềm BSE
có thể xoá một phần nốt rõ, nên nốt dễ tự làm tăng chỉ số xương của chính nó;
`disc_excl` không giải quyết điều này vì chỉ đổi tham chiếu, không đổi đĩa đo.
Kết quả mang tính THĂM DÒ: chỉ có tối đa 154 nốt.
"""
import argparse
import csv
import glob
import json

import numpy as np


def load_arm(pattern):
    """-> (tên ảnh, danh sách theo hạt: (điểm nốt [n_ảnh], danh sách FP),
           danh sách hạt giống đọc từ file, None nếu file không ghi)."""
    files = sorted(glob.glob(pattern))
    if not files:
        raise SystemExit(f"khong co file {pattern}")
    ids, runs, seeds = None, [], []
    for f in files:
        d = json.load(open(f))
        im = {r["image"]: r for r in d["images"]}
        if ids is None:
            ids = sorted(im)
        if sorted(im) != ids:
            raise SystemExit(f"{f}: tap anh khac cac file con lai")
        sc = np.full(len(ids), np.nan)
        for k, i in enumerate(ids):
            if len(im[i]["nodules"]) > 1:
                raise SystemExit("JSRT phai co toi da mot not moi anh")
            if im[i]["nodules"]:
                sc[k] = im[i]["nodules"][0]["score"]
        runs.append((sc, [np.asarray(im[i]["fps"], float) for i in ids]))
        seeds.append(d.get("seed"))
    return ids, runs, seeds


def detected(run, idx, rate=1.0):
    sc, fps = run
    f = np.sort(np.concatenate([fps[i] for i in idx]))[::-1]
    k = int(round(len(idx) * rate))
    t = f[k - 1] if 0 < k < f.size else 0.0
    s = sc[idx]
    return ((s >= t) & (s > 0)).astype(float)


def fit(X, y):
    return np.linalg.lstsq(X, y, rcond=None)[0]


def slopes(plain, unet, cov, idx, seeds):
    p = np.mean([detected(plain[s], idx) for s in seeds], axis=0)
    u = np.mean([detected(unet[s], idx) for s in seeds], axis=0)
    c = cov[idx]
    ok = np.isfinite(c).all(axis=1)
    X = np.column_stack([np.ones(ok.sum()), c[ok]])
    return 100 * fit(X, p[ok])[1], 100 * fit(X, (u - p)[ok])[1]


def analyse(plain, unet, cov, B, seed):
    n, S = len(cov), len(plain)
    est = slopes(plain, unet, cov, np.arange(n), np.arange(S))
    rng = np.random.default_rng(seed)
    bt = np.array([slopes(plain, unet, cov, rng.integers(0, n, n), rng.integers(0, S, S))
                   for _ in range(B)])
    return {nm: {"slope": float(est[j]), "se": float(bt[:, j].std(ddof=1)),
                 "ci95": [float(v) for v in np.percentile(bt[:, j], [2.5, 97.5])]}
            for j, nm in enumerate(("detect", "gain"))}


def covariates(ids, rows, name, lung_only=False):
    by = {r["image"]: r for r in rows if not (lung_only and r["in_lung"] == "0")
          and np.isfinite(float(r[name]))}      # hàng nan bỏ trước khi tính mean/std
    v = np.array([float(r[name]) for r in by.values()])
    out = np.full((len(ids), 3), np.nan)
    for k, i in enumerate(ids):
        if i in by:
            r = by[i]
            out[k] = ((float(r[name]) - v.mean()) / v.std(), float(r["subtlety"]),
                      np.log(float(r["diameter_mm"])))
    return out


def main(a):
    ids, plain, seeds_p = load_arm(a.plain)
    ids_u, unet, seeds_u = load_arm(a.unet)
    if ids != ids_u or len(plain) != len(unet):
        raise SystemExit("hai nhanh khong bat cap")
    if seeds_p != seeds_u:
        raise SystemExit(f"hai nhanh khac hat giong: {seeds_p} so voi {seeds_u}")
    rows = list(csv.DictReader(open(a.index)))
    res = {"n_index_rows": len(rows), "n_seeds": len(plain), "B": a.B}
    for nm, col, lung in (("disc", "bone_disc", False), ("ring", "bone_ring", False),
                          ("disc_in_lung", "bone_disc", True),
                          ("disc_excl", "bone_disc_excl", False)):
        cov = covariates(ids, rows, col, lung)
        res[nm] = analyse(plain, unet, cov, a.B, a.seed)
        res[nm]["n"] = int(np.isfinite(cov[:, 0]).sum())
        for q in ("detect", "gain"):
            r = res[nm][q]
            print(f"{nm:13s} {q}: {r['slope']:+5.1f} [{r['ci95'][0]:+.1f}; {r['ci95'][1]:+.1f}]")
    json.dump(res, open(a.out, "w"), indent=2)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--index", default="runs/jsrt_bone_index.csv")
    p.add_argument("--plain", default="runs/scores_plain_s[0-4].json")
    p.add_argument("--unet", default="runs/scores_unet_s[0-4].json")
    p.add_argument("--B", type=int, default=2000)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--out", default="runs/jsrt_bone_analysis.json")
    main(p.parse_args())
