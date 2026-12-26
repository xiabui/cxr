"""vindr_label_audit.py — phần A1 và A3: gộp lại hộp, đếm theo bác sĩ (CPU).

    python vindr_label_audit.py --ann <train.csv> --meta-csv <train_meta.csv>

Ghi data/vindr/vindr_gt_v2.json (cùng định dạng vindr_gt.json, thêm "regions")
và runs/vindr_label_audit.json. Không đọc điểm của mô hình.
"""
import argparse
import json
from collections import Counter, defaultdict

import numpy as np
import pandas as pd

import vindr_labels as L
import vindr_prepare as P

PATCH_PX = 512 * 14 / 518      # một patch RAD-DINO ở 518, quy về ảnh 512


def read_marks(df):
    nod = df[df["class_name"].astype(str).str.strip() == P.NODULE_CLASS]
    nod = nod.dropna(subset=["x_min", "y_min", "x_max", "y_max"])
    out = defaultdict(list)
    for r in nod.itertuples():
        out[str(r.image_id)].append(
            {"rad": str(r.rad_id),
             "box": (float(r.x_min), float(r.y_min), float(r.x_max), float(r.y_max))})
    return out


def scale(b, sx, sy):
    return [b[0] * sx, b[1] * sy, b[2] * sx, b[3] * sy]


def entry(c, sx, sy):
    b = scale(c["box"], sx, sy)
    cx, cy = L.center(b)
    return {"box": b, "cx": cx, "cy": cy, "n_rad": c["n_rad"], "rads": c["rads"]}


def old_rule_matches(marks, gt_old, dims, size):
    """Cổng: quy tắc CŨ chạy trên CSV gốc phải ra đúng vindr_gt.json."""
    bad = []
    for iid, old in gt_old.items():
        h, w = dims[iid]
        new = [scale(b, size / w, size / h) + [n] for b, n in
               P.merge_boxes([m["box"] for m in marks.get(iid, [])], 0.3, 1)]
        ref = [list(o["box"]) + [o["n_rad"]] for o in old]
        if len(new) != len(ref) or (ref and not np.allclose(new, ref, atol=0.05)):
            bad.append(iid)
    return bad


def main(a):
    df = pd.read_csv(a.ann)
    df["image_id"] = df["image_id"].astype(str)
    df["rad_id"] = df["rad_id"].astype(str)
    md = pd.read_csv(a.meta_csv)
    dims = {str(r.image_id): (float(r.dim0), float(r.dim1)) for r in md.itertuples()}
    old = json.load(open(a.gt))
    size, gt_old = old["size"], old["gt"]
    marks = read_marks(df)

    bad = old_rule_matches(marks, gt_old, dims, size)
    if bad:
        raise SystemExit(f"CONG HONG: quy tac cu khong tai lap {len(bad)} anh, vd {bad[:3]}")
    if set(marks) - set(gt_old):
        raise SystemExit("CONG HONG: co anh mang not trong CSV nhung thieu trong vindr_gt.json")
    print("cong: quy tac cu tai lap dung vindr_gt.json")

    rads_of = df.groupby("image_id")["rad_id"].agg(lambda s: sorted(set(s)))
    gt, regions = {}, {}
    for iid in gt_old:
        h, w = dims[iid]
        nod, reg = L.split_regions(marks.get(iid, []))
        gt[iid] = [entry(c, size / w, size / h) for c in L.cluster(nod)]
        regions[iid] = [scale(m["box"], size / w, size / h) for m in reg]
    if any(c["n_rad"] > 3 for v in gt.values() for c in v):   # cổng TRƯỚC khi ghi file nào
        raise SystemExit("CONG HONG: con not co n_rad > 3")
    json.dump({"size": size, "source": old.get("source"), "merged": "rad_id_v2",
               "gt": gt, "regions": regions}, open(a.out_gt, "w"))

    allc = [c for v in gt.values() for c in v]
    small = [c for c in allc if L.side(c["box"]) < PATCH_PX]
    # A3: ai tạo ra nốt chỉ một người đánh dấu
    n_read = Counter(r for iid in gt_old for r in rads_of[iid])
    n_mark = Counter(r for c in allc for r in c["rads"])
    n_solo = Counter(c["rads"][0] for c in allc if c["n_rad"] == 1)
    per = {r: {"images": n_read[r], "nodules": n_mark[r], "solo": n_solo[r],
               "solo_share_of_own": n_solo[r] / n_mark[r] if n_mark[r] else None}
           for r in sorted(n_read)}
    # nhóm 600: có thật là "No finding" không?
    neg = [i for i, v in gt_old.items() if not v]
    cls = df[df["image_id"].isin(neg)].groupby("image_id")["class_name"].agg(
        lambda s: set(s.astype(str).str.strip()))
    rep = {
        "n_images": len(gt),
        "readers_per_image": dict(Counter(len(rads_of[i]) for i in gt_old)),
        "old": {"n": sum(map(len, gt_old.values())),
                "n_rad": dict(Counter(b["n_rad"] for v in gt_old.values() for b in v))},
        "new": {"n": len(allc), "n_rad": dict(Counter(c["n_rad"] for c in allc)),
                "n_region_boxes": sum(map(len, regions.values())),
                "n_images_with_region": sum(1 for v in regions.values() if v)},
        "small": {"patch_px": PATCH_PX, "n": len(small),
                  "n_rad": dict(Counter(c["n_rad"] for c in small))},
        "per_reader": per,
        "negatives": {"n": len(neg),
                      "all_no_finding": int(sum(s == {"No finding"} for s in cls)),
                      "with_other_finding": int(sum(s != {"No finding"} for s in cls))}}
    json.dump(rep, open(a.out, "w"), indent=2, ensure_ascii=False)
    print(json.dumps(rep, indent=2, ensure_ascii=False))
    if len(small) < 400:
        print("DIEM DUNG: duoi 400 not nho, tinh lai luc thong ke truoc phan B")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--ann", required=True)
    p.add_argument("--meta-csv", required=True)
    p.add_argument("--gt", default="data/vindr/vindr_gt.json")
    p.add_argument("--out-gt", default="data/vindr/vindr_gt_v2.json")
    p.add_argument("--out", default="runs/vindr_label_audit.json")
    main(p.parse_args())
