"""vindr_reader_model.py — phần A2: giấu một bác sĩ, so người đó với mô hình.

Với mỗi ảnh và mỗi bác sĩ bị giấu, tham chiếu là hộp của HAI NGƯỜI CÒN LẠI
(tầng 1/2 hoặc 2/2). Người và mô hình được chấm bằng CÙNG quy tắc: một điểm
(tâm hộp của người, đỉnh của mô hình) nằm trong hộp tham chiếu nới margin.
Ngưỡng mô hình đặt ở đúng mức FP/ảnh của người đó.

TRỌNG SỐ. Nhóm ảnh lấy MỌI ảnh có nốt nhưng chỉ 600 trong 14.174 ảnh không
nốt. Người đọc không có FP nào ở ảnh không nốt (theo định nghĩa), còn mô hình
thì có, nên không trọng số thì FP/ảnh của người bị thổi phồng. 600 ảnh đó lại
KHÔNG đại diện: 47,5% có tổn thương khác, so với 25,2% trong toàn tập. Vì vậy
trọng số tính riêng cho từng (bác sĩ, loại ảnh), với loại là "nf" (cả ba người
ghi No finding) hoặc "other" (có tổn thương khác nhưng không có nốt). Trọng số
cố định qua các lần bootstrap.
"""
import argparse
import json
from collections import Counter

import numpy as np
import pandas as pd

import vindr_labels as L
from vindr_label_audit import read_marks, scale
from vindr_prepare import NODULE_CLASS


def image_kinds(df):
    """image_id -> "pos" (có nốt) | "nf" (toàn No finding) | "other"."""
    cls = df.groupby("image_id")["class_name"].agg(lambda s: set(s.astype(str).str.strip()))
    return {i: "pos" if NODULE_CLASS in c else "nf" if c == {"No finding"} else "other"
            for i, c in cls.items()}


def reader_weights(kinds, rads_of, sample, min_neg):
    """Trọng số ảnh không nốt theo (bác sĩ, loại). Chỉ giữ bác sĩ có đọc ảnh có
    nốt và có ít nhất min_neg ảnh trong nhóm cho MỖI loại mà họ từng đọc."""
    full = Counter((r, kinds[i]) for i, rs in rads_of.items() for r in rs)
    samp = Counter((r, kinds[i]) for i in sample for r in rads_of[i])
    readers = sorted({r for r, _ in full})
    keep = [r for r in readers if samp[r, "pos"] and
            all(samp[r, k] >= min_neg for k in ("nf", "other") if full[r, k])]
    weight = {(r, k): full[r, k] / samp[r, k] if samp[r, k] else 0.0
              for r in keep for k in ("nf", "other")}
    weight.update({(r, "pos"): 1.0 for r in keep})
    return weight, keep, [r for r in readers if r not in keep]


def build_cases(peaks, marks, rads_of, kinds, dims, size, margin):
    """Một ca = (ảnh, bác sĩ bị giấu)."""
    cases = []
    for iid, pk in peaks.items():
        h, w = dims[iid]
        ms = [{"rad": m["rad"], "box": scale(m["box"], size / w, size / h)}
              for m in marks.get(iid, [])]
        for r in rads_of[iid]:
            nod, reg = L.split_regions([m for m in ms if m["rad"] != r])
            ref = L.cluster(nod)
            boxes, regs = [c["box"] for c in ref], [m["box"] for m in reg]
            pts = [(*L.center(m["box"]), 1.0) for m in ms if m["rad"] == r]
            hb, hf = L.match_points(pts, boxes, margin, regs)
            mb, mf = L.match_points(pk, boxes, margin, regs)
            cases.append({"image": iid, "rad": r, "kind": kinds[iid],
                          "agree": [c["n_rad"] for c in ref],
                          "human": hb, "human_fp": len(hf),
                          "model": mb, "model_fp": mf})
    return cases


def check_nodule_images(df, peak_ids):
    """Cổng: mọi ảnh có Nodule/Mass trong --ann phải có trong file đỉnh."""
    nod = set(df.loc[df["class_name"].astype(str).str.strip() == NODULE_CLASS, "image_id"])
    miss = nod - set(peak_ids)
    if miss:
        raise SystemExit(f"CONG HONG: {len(miss)} anh co not thieu trong file dinh, vd {sorted(miss)[:3]}")


def check_required(keep, require):
    need = [r for r in str(require).split(",") if r]
    gone = [r for r in need if r not in keep]
    if gone:
        raise SystemExit(f"CONG HONG: bac si bat buoc bi bo: {gone}")


def ref_counts(cases):
    """(số nốt tham chiếu theo tầng, số ảnh khác nhau có ít nhất một nốt tham chiếu)."""
    n = {f"{l}/2": sum(a == l for c in cases for a in c["agree"]) for l in (1, 2)}
    return n, len({c["image"] for c in cases if c["agree"]})


def threshold(fps, wts, target):
    """Điểm nhỏ nhất sao cho tổng trọng số FP có điểm >= ngưỡng không vượt target."""
    if len(fps) == 0:
        return 0.0
    o = np.argsort(-fps, kind="stable")
    f, c = fps[o], np.cumsum(wts[o])
    k = int(np.searchsorted(c, target + 1e-9, side="right"))
    if k == 0:
        return float(np.nextafter(f[0], np.inf))
    if k == len(f):
        return 0.0
    # điểm bằng nhau phải cùng phía
    return float(f[k - 1]) if f[k - 1] > f[k] else float(np.nextafter(f[k], np.inf))


def pack(cases, weight):
    """Gom theo bác sĩ thành mảng, để bootstrap chỉ phải đổi trọng số ảnh."""
    out = {}
    for r in sorted({c["rad"] for c in cases}):
        cs = [c for c in cases if c["rad"] == r]
        out[r] = {
            "w": np.array([weight[r, c["kind"]] for c in cs]),
            "hfp": np.array([c["human_fp"] for c in cs], float),
            "img": [c["image"] for c in cs],
            "fp": np.array([s for c in cs for s in c["model_fp"]], float),
            "fp_c": np.array([k for k, c in enumerate(cs) for _ in c["model_fp"]], int),
            "nod": np.array([s for c in cs for s in c["model"]], float),
            "hum": np.array([s for c in cs for s in c["human"]], float),
            "lev": np.array([a for c in cs for a in c["agree"]], int),
            "nod_c": np.array([k for k, c in enumerate(cs) for _ in c["agree"]], int)}
    return out


def evaluate(packed, mult):
    """mult: số lần mỗi ảnh được chọn (dict ảnh -> số). Trả về độ nhạy theo tầng."""
    hit = {(l, who): 0.0 for l in (1, 2) for who in ("human", "model")}
    tot = {1: 0.0, 2: 0.0}
    fph = fpm = nimg = 0.0
    for d in packed.values():
        m = np.array([mult[i] for i in d["img"]], float)
        w = m * d["w"]
        t = threshold(d["fp"], w[d["fp_c"]], float((w * d["hfp"]).sum()))
        det = (d["nod"] >= t) & (d["nod"] > 0)
        fph += (w * d["hfp"]).sum()
        fpm += w[d["fp_c"]][d["fp"] >= t].sum()
        nimg += w.sum()
        nm = m[d["nod_c"]]
        for l in (1, 2):
            s = d["lev"] == l
            tot[l] += nm[s].sum()
            hit[l, "human"] += (nm[s] * (d["hum"][s] > 0)).sum()
            hit[l, "model"] += (nm[s] * det[s]).sum()
    out = {"fp_human": fph / nimg, "fp_model": fpm / nimg}
    for l in (1, 2):
        for who in ("human", "model"):
            out[f"{who}_{l}/2"] = hit[l, who] / tot[l] if tot[l] else np.nan
        out[f"diff_{l}/2"] = out[f"model_{l}/2"] - out[f"human_{l}/2"]
    return out


def bootstrap(packed, strata, B, seed):
    """Lấy mẫu lại theo ẢNH trong từng loại ảnh; ngưỡng tính lại."""
    rng = np.random.default_rng(seed)
    rows = []
    for _ in range(B):
        m = {}
        for ids in strata:
            if ids:
                m.update(zip(ids, np.bincount(rng.integers(0, len(ids), len(ids)),
                                              minlength=len(ids))))
        rows.append(evaluate(packed, m))
    return {k: [float(v) for v in np.nanpercentile([r[k] for r in rows], [2.5, 97.5])]
            for k in rows[0]}


def main(a):
    S = json.load(open(a.peaks))
    peaks = {r["image"]: r["peaks"] for r in S["images"]}
    size = json.load(open(a.gt))["size"]
    df = pd.read_csv(a.ann)
    df["image_id"], df["rad_id"] = df["image_id"].astype(str), df["rad_id"].astype(str)
    dims = {str(r.image_id): (float(r.dim0), float(r.dim1))
            for r in pd.read_csv(a.meta_csv).itertuples()}
    marks = read_marks(df)
    rads_of = df.groupby("image_id")["rad_id"].agg(lambda s: sorted(set(s))).to_dict()

    check_nodule_images(df, peaks)
    kinds = image_kinds(df)
    weight, keep, dropped = reader_weights(kinds, rads_of, peaks, a.min_neg)
    if not keep:
        raise SystemExit("CONG HONG: khong bac si nao du anh khong not trong nhom")
    check_required(keep, a.require)
    cases = [c for c in build_cases(peaks, marks, rads_of, kinds, dims, size, a.margin)
             if c["rad"] in keep]
    packed = pack(cases, weight)
    ids = sorted({c["image"] for c in cases})
    strata = [[i for i in ids if kinds[i] == k] for k in ("pos", "other", "nf")]
    est = evaluate(packed, {i: 1 for i in ids})
    ci = bootstrap(packed, strata, a.B, a.seed)
    n_ref_cases, n_ref_images = ref_counts(cases)
    rep = {"margin": a.margin, "B": a.B, "n_cases": len(cases),
           "n_ref_cases": n_ref_cases, "n_ref_images": n_ref_images,
           "n_pos_images": len(strata[0]), "readers": keep, "dropped_readers": dropped,
           "weight": {f"{r}/{k}": v for (r, k), v in weight.items()},
           "estimate": est, "ci95": ci}
    json.dump(rep, open(a.out, "w"), indent=2)
    for k in est:
        print(f"{k:12s} {est[k]:7.3f}  [{ci[k][0]:.3f}; {ci[k][1]:.3f}]")
    print("bac si duoc giu:", keep, "| bi bo:", dropped)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--peaks", required=True)
    p.add_argument("--ann", required=True)
    p.add_argument("--meta-csv", required=True)
    p.add_argument("--gt", default="data/vindr/vindr_gt.json")
    p.add_argument("--margin", type=float, default=14.0)
    p.add_argument("--require", default="R8,R9,R10")
    p.add_argument("--min-neg", type=int, default=20)
    p.add_argument("--B", type=int, default=2000)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--out", default="runs/vindr_reader_model.json")
    main(p.parse_args())
