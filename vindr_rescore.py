"""vindr_rescore.py — khớp lại đỉnh đã lưu với một bộ nhãn khác (CPU).

    python vindr_rescore.py --peaks runs/scores_vindr_cpu_m21.json \
        --gt data/vindr/vindr_gt_v2.json --margin 14 --tag vindr_v2_m14

File ra cùng định dạng scores_*.json, nên bootstrap_ci.py và vindr_strat_ci.py
đọc thẳng được.
"""
import argparse
import json

import vindr_labels as L


def rescore(images, gt, regions, margin):
    recs = []
    for r in images:
        boxes = [b["box"] for b in gt[r["image"]]]
        best, fps = L.match_points(r["peaks"], boxes, margin,
                                   regions.get(r["image"], ()))
        recs.append({"image": r["image"],
                     "nodules": [{"score": s, "subtlety": 0} for s in best],
                     "fps": fps})
    return recs


def check_same_images(peak_ids, gt_ids):
    """Cổng: tập ảnh trong file đỉnh phải bằng tập khoá của "gt"."""
    peak_ids, gt_ids = set(peak_ids), set(gt_ids)
    if peak_ids != gt_ids:
        raise SystemExit(f"CONG HONG: file dinh va gt khac tap anh "
                         f"(chi co o dinh: {len(peak_ids - gt_ids)}, chi co o gt: {len(gt_ids - peak_ids)})")


def main(a):
    S = json.load(open(a.peaks))
    if "peaks" not in S["images"][0]:
        raise SystemExit("File diem khong co toa do dinh; chay external_vindr.py --dump-peaks")
    G = json.load(open(a.gt))
    check_same_images([r["image"] for r in S["images"]], G["gt"])
    recs = rescore(S["images"], G["gt"], G.get("regions", {}), a.margin)
    out = {k: v for k, v in S.items() if k not in ("images", "tag")}
    out.update(tag=a.tag, margin=a.margin, gt=a.gt, n_images=len(recs),
               n_nodules=sum(len(r["nodules"]) for r in recs), images=recs)
    json.dump(out, open(f"runs/scores_{a.tag}.json", "w"))
    print(f"runs/scores_{a.tag}.json: {len(recs)} anh, {out['n_nodules']} not")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--peaks", required=True)
    p.add_argument("--gt", required=True)
    p.add_argument("--margin", type=float, default=14.0)
    p.add_argument("--tag", required=True)
    main(p.parse_args())
