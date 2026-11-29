"""
vindr_crosstab_ci.py — Khoảng tin cậy cho TỪNG Ô của bảng chéo
(kích thước × số bác sĩ đánh dấu) trên VinDr.

VÌ SAO CẦN

Reviewer #3 (mục 11) chỉ ra rằng bảng chéo 3×3 có ô chỉ 16 nốt mà vẫn được đọc
như một bằng chứng. Một tỷ lệ trên 16 nốt không nói được gì, nhưng nếu không in
khoảng tin cậy thì người đọc không thấy điều đó.

Dùng CÙNG ba quy tắc như mọi phân tích khác trong dự án:
  1. lấy mẫu lại theo ẢNH (cụm), không theo nốt
  2. tính lại ngưỡng FROC trong TỪNG lần lấy mẫu
  3. ranh giới tertile kích thước cũng tính lại trong từng lần, vì chúng là
     hàm của mẫu — giữ cố định sẽ cho khoảng hẹp giả tạo

    python vindr_crosstab_ci.py
"""
import json
import argparse

import numpy as np

from vindr_regression import load, threshold

NRAD = [1, 2, 3]


def cells(imgs, idx, thr, edges):
    """Trả về dict (dải kích thước, n_rad) -> [số phát hiện, tổng]."""
    out = {(s, r): [0, 0] for s in range(3) for r in NRAD}
    for i in idx:
        for it in imgs[i]["items"]:
            r = it["n_rad"]
            if r not in out and (0, r) not in out:
                continue
            if r < 1 or r > 3:
                continue                      # n_rad>=4 la tao tac, bo
            s = int(np.searchsorted(edges, it["diam"], side="right"))
            s = min(max(s, 0), 2)
            det = 1 if (it["score"] >= thr and it["score"] > 0) else 0
            out[(s, r)][0] += det
            out[(s, r)][1] += 1
    return out


def main(a):
    imgs = load(a.scores, a.gt)
    n = len(imgs)
    full = np.arange(n)

    diam_all = np.array([it["diam"] for i in full for it in imgs[i]["items"]
                         if 1 <= it["n_rad"] <= 3])
    edges0 = np.percentile(diam_all, [100 / 3, 200 / 3])
    thr0 = threshold(imgs, full, a.rate)
    obs = cells(imgs, full, thr0, edges0)

    rng = np.random.RandomState(a.seed)
    boot = {k: [] for k in obs}
    for _ in range(a.B):
        idx = rng.randint(0, n, n)
        d = np.array([it["diam"] for i in idx for it in imgs[i]["items"]
                      if 1 <= it["n_rad"] <= 3])
        if d.size < 50:
            continue
        e = np.percentile(d, [100 / 3, 200 / 3])
        t = threshold(imgs, idx, a.rate)
        for k, (det, tot) in cells(imgs, idx, t, e).items():
            if tot > 0:
                boot[k].append(100.0 * det / tot)

    print(f"{n} ảnh, ngưỡng gốc {thr0:.4f}, biên tertile "
          f"{edges0[0]:.1f} / {edges0[1]:.1f} px, B={a.B}\n")
    names = {0: f"<{edges0[0]:.0f} px", 1: f"{edges0[0]:.0f}-{edges0[1]:.0f} px",
             2: f">{edges0[1]:.0f} px"}
    print(f"  {'dải':<14}{'1/3':>22}{'2/3':>22}{'3/3':>22}")
    out = {}
    for s in range(3):
        row = f"  {names[s]:<14}"
        for r in NRAD:
            det, tot = obs[(s, r)]
            v = np.array(boot[(s, r)])
            if tot == 0 or v.size < 20:
                row += f"{'—':>22}"
                continue
            lo, hi = np.percentile(v, [2.5, 97.5])
            row += f"{f'{100*det/tot:.1f} [{lo:.1f},{hi:.1f}] n={tot}':>22}"
            out[f"s{s}_r{r}"] = {"sens": 100.0 * det / tot, "n": tot,
                                 "lo": float(lo), "hi": float(hi)}
        print(row)

    print("\nÔ nhỏ nhất và khoảng của nó:")
    k = min(out, key=lambda k: out[k]["n"])
    print(f"  {k}: n={out[k]['n']}, {out[k]['sens']:.1f}% "
          f"[{out[k]['lo']:.1f}, {out[k]['hi']:.1f}]")
    print("  -> không được dựa vào ô này, đúng như Reviewer #3 cảnh báo.")

    json.dump({"B": a.B, "rate": a.rate, "edges": edges0.tolist(),
               "cells": out}, open(a.out, "w"), indent=2)
    print(f"\nĐã lưu {a.out}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--scores", default="runs/scores_vindr_m21.json")
    p.add_argument("--gt", default="data/vindr/vindr_gt.json")
    p.add_argument("--rate", type=float, default=1.0)
    p.add_argument("--B", type=int, default=2000)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--out", default="runs/vindr_crosstab_ci.json")
    main(p.parse_args())
