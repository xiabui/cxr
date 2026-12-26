"""r1_errata_checks.py — mọi con số dùng trong thư đính chính R1. Chỉ CPU.

    # trên máy có ảnh: đếm ảnh mà mặt nạ phổi của R1 bỏ sót phổi
    python r1_errata_checks.py coverage --ann data/vindr_raw/train.csv
    # ở đâu cũng được: hệ quả lên các hiệu số đã báo cáo
    python r1_errata_checks.py effect

Độ phủ = phần của từng nửa phổi (theo lungs_only) nằm trong estimate_lung_mask.
"Mất một phổi" = độ phủ dưới 0,5. "Đủ hai phổi" = cả hai từ 0,8 trở lên.
Các phép tính ở `effect` là THĂM DÒ: nghĩ ra sau khi thấy lỗi, không định trước.
"""
import argparse
import glob
import json
import os
from collections import Counter

import numpy as np

COV = "runs/r1_errata_coverage.json"
OUT = "runs/r1_errata_effect.json"
LOST, FULL = 0.5, 0.8


def halves(mask, lung):
    m = lung.shape[1] // 2
    return [float((mask & lung)[:, s].sum() / max(1, lung[:, s].sum()))
            for s in (slice(0, m), slice(m, None))]


def coverage(a):
    import cv2
    import pandas as pd
    from external_vindr import preprocess
    from jsrt_bone_index import lungs_only
    from src.bone_suppression import estimate_lung_mask

    res = {}
    for name, pat, prep in (("jsrt", a.jsrt, lambda x: x),
                            ("vindr", a.vindr, lambda x: preprocess(x, 512))):
        res[name] = {}
        for f in sorted(glob.glob(pat)):
            im = prep(cv2.imread(f, cv2.IMREAD_GRAYSCALE))
            lung = lungs_only(im)
            res[name][os.path.basename(f)[:-4]] = None if lung is None else [
                round(c, 4) for c in halves(estimate_lung_mask(im / 255.) > .5, lung)]

    df = pd.read_csv(a.ann)
    df["class_name"] = df["class_name"].astype(str).str.strip()
    gt = json.load(open("data/vindr/vindr_gt.json"))["gt"]
    neg = [i for i, v in gt.items() if not v]
    nod = set(df.loc[df.class_name == "Nodule/Mass", "image_id"])
    cls = df.groupby("image_id")["class_name"].agg(set)
    free = [i for i in df["image_id"].unique() if i not in nod]
    clean = [i for i in neg if cls[i] == {"No finding"}]
    seen = Counter(c for i in neg for c in cls[i] if c != "No finding")
    res["negatives"] = {
        "no_finding_ids": sorted(clean), "n": len(neg), "n_no_finding": len(clean),
        "is_first_600_in_csv": set(neg) == set(free[:len(neg)]),
        "release_nodule_free": len(free),
        "release_no_finding": sum(cls[i] == {"No finding"} for i in free),
        "other_findings_images": dict(seen.most_common())}
    json.dump(res, open(COV, "w"))
    print({k: v for k, v in res["negatives"].items() if k != "no_finding_ids"})


def summary(cov):
    ok = [v for v in cov.values() if v]
    return {"n": len(cov), "unmeasurable": len(cov) - len(ok),
            "lost_ge1": sum(min(v) < LOST for v in ok),
            "lost_both": sum(max(v) < LOST for v in ok),
            "full": sum(min(v) >= FULL for v in ok)}


def effect(a):
    from bootstrap_ci import evaluate, load_scores
    C = json.load(open(COV))
    rates = [0.125, 0.25, 0.5, 1.0, 2.0, 4.0]
    cpm = lambda p, ix: 100 * evaluate(p, ix, rates, [])["cpm"]

    def boot(fn, draw):
        rng = np.random.default_rng(0)
        v = np.array([fn(draw(rng)) for _ in range(a.B)])
        return [float(x) for x in np.percentile(v, [2.5, 97.5], axis=0).T.ravel()]

    res = {"B": a.B, "mask": {k: summary(C[k]) for k in ("jsrt", "vindr")}}

    # --- VinDr
    P, U = (load_scores(f"runs/scores_{t}_m21.json") for t in ("plain", "vindr"))
    assert P["ids"] == U["ids"]
    ids, p, u = P["ids"], P["packed"], U["packed"]
    both = lambda ix: (cpm(p, ix), cpm(u, ix), cpm(u, ix) - cpm(p, ix))
    cv = C["vindr"]
    groups = {"all": ids, "both_lungs": [i for i in ids if cv[i] and min(cv[i]) >= FULL],
              "lost_ge1": [i for i in ids if cv[i] and min(cv[i]) < LOST],
              "unmeasurable": [i for i in ids if not cv[i]]}
    where = {i: k for k, i in enumerate(ids)}
    res["vindr"] = {}
    for g, m in groups.items():
        ix = np.array([where[i] for i in m])
        ci = boot(lambda j: both(j)[2], lambda r: r.choice(ix, len(ix)))
        o = both(ix)
        res["vindr"][g] = {"n": len(ix), "plain": o[0], "bs": o[1], "delta": o[2], "ci95": ci}

    # --- 600 ảnh âm tính lấy lại từ đúng nhóm No finding, ảnh có nốt giữ nguyên
    pos = np.array([k for k, x in enumerate(p) if len(x[0])])
    nf = np.array([where[i] for i in C["negatives"]["no_finding_ids"]])
    n_neg = len(ids) - len(pos)
    rng = np.random.default_rng(0)
    pt = np.mean([both(np.r_[pos, rng.choice(nf, n_neg)]) for _ in range(a.B)], axis=0)
    ci = boot(both, lambda r: np.r_[r.choice(pos, len(pos)), r.choice(nf, n_neg)])
    res["negatives_no_finding_only"] = {
        "n_pool": len(nf), "plain": pt[0], "bs": pt[1], "delta": pt[2],
        "ci95_plain": ci[:2], "ci95_bs": ci[2:4], "ci95_delta": ci[4:]}

    # --- JSRT: bỏ ảnh mất phổi khỏi phép ĐÁNH GIÁ (huấn luyện vẫn như cũ)
    A, B = ([load_scores(f"runs/scores_{t}_s{s}.json") for s in range(5)]
            for t in ("plain", "unet"))
    stem = lambda s: os.path.splitext(os.path.basename(str(s)))[0]
    pk = lambda d: {stem(i): x for i, x in zip(d["ids"], d["packed"])}
    A, B = [pk(d) for d in A], [pk(d) for d in B]
    res["jsrt_gain"] = {}
    for g, keep in (("all", sorted(A[0])),
                    ("without_lost", [i for i in sorted(A[0]) if min(C["jsrt"][i]) >= LOST])):
        PA, PB = ([[d[i] for i in keep] for d in X] for X in (A, B))
        f = lambda ix: float(np.mean([cpm(y, ix) - cpm(x, ix) for x, y in zip(PA, PB)]))
        n = len(keep)
        res["jsrt_gain"][g] = {"n": n, "delta": f(np.arange(n)),
                               "ci95": boot(f, lambda r: r.integers(0, n, n))}
    json.dump(res, open(OUT, "w"), indent=2)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    c = sp.add_parser("coverage")
    c.add_argument("--ann", required=True)
    c.add_argument("--jsrt", default="data/jsrt/processed/images/*.png")
    c.add_argument("--vindr", default="data/vindr/images/*.png")
    e = sp.add_parser("effect")
    e.add_argument("--B", type=int, default=2000)
    a = ap.parse_args()
    {"coverage": coverage, "effect": effect}[a.cmd](a)
