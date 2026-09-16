"""
vindr_failures.py — phân tích ca thất bại trên VinDr-CXR.

Hai giai đoạn tách rời để giai đoạn 1 KHÔNG cần GPU:

  --stage analyze : chỉ đọc runs/scores_*.json + data/vindr/vindr_gt.json,
                    ghép nốt với hộp theo CHỈ SỐ (external_vindr.py duyệt
                    sorted(GT.items()) và giữ nguyên thứ tự hộp trong "best",
                    nên nodules[i] tương ứng boxes[i]). Xuất:
                      - độ nhạy @1.0 FP theo KÍCH THƯỚC nốt
                      - độ nhạy @1.0 FP theo SỐ BÁC SĨ đánh dấu (n_rad)
                      - danh sách ca đại diện để vẽ hình
  --stage render  : nạp mô hình, chạy suy luận trên ĐÚNG những ảnh đã chọn
                    rồi vẽ lưới hình. Cần GPU nhưng chỉ chục ảnh.

n_rad là thứ gần nhất với subtlety mà VinDr có: nốt chỉ 1/3 bác sĩ đánh dấu
là nốt hai người kia không thấy. Nếu độ nhạy tụt theo n_rad giảm thì phát hiện
phân tầng trên JSRT được tái lập trên tập ngoài, với nhóm gán nhãn độc lập.
"""
import os, sys, json, argparse
import numpy as np


def load(scores_path, gt_path):
    S = json.load(open(scores_path))
    G = json.load(open(gt_path))
    gt = G["gt"]
    recs = []
    for r in S["images"]:
        boxes = gt.get(r["image"], [])
        nods = r["nodules"]
        if len(nods) != len(boxes):
            # không ghép được thì bỏ qua ảnh đó, và báo ra
            recs.append({"image": r["image"], "skip": True,
                         "fps": r["fps"], "items": []})
            continue
        items = []
        for nd, bx in zip(nods, boxes):
            x1, y1, x2, y2 = bx["box"]
            w, h = x2 - x1, y2 - y1
            items.append({"score": nd["score"], "box": bx["box"],
                          "n_rad": bx.get("n_rad", 0),
                          "area": float(w * h),
                          "diam": float(np.sqrt(w * h))})
        recs.append({"image": r["image"], "skip": False,
                     "fps": r["fps"], "items": items})
    return S, recs


def threshold_at(recs, rate, n_img):
    """Cùng định nghĩa ngưỡng như external_vindr.py và bootstrap_ci.py."""
    fps = np.sort(np.concatenate([np.array(r["fps"]) for r in recs
                                  if r["fps"]] or [np.array([])]))[::-1]
    k = int(round(n_img * rate))
    if fps.size == 0 or k >= fps.size:
        return 0.0
    if k <= 0:
        return float(fps[0]) + 1e-9
    return float(fps[k - 1])


def sens(items, thr):
    if not items:
        return (0, 0, float("nan"))
    hit = sum(1 for it in items if it["score"] >= thr and it["score"] > 0)
    return (hit, len(items), hit / len(items))


def strat(all_items, thr, key, bins, labels):
    out = []
    for lo, hi, lab in zip(bins[:-1], bins[1:], labels):
        sel = [it for it in all_items if lo <= it[key] < hi]
        out.append((lab, *sens(sel, thr)))
    return out


def main(a):
    S, recs = load(a.scores, a.gt)
    n_skip = sum(1 for r in recs if r["skip"])
    recs_ok = [r for r in recs if not r["skip"]]
    n_img = len(recs)
    thr = threshold_at(recs, a.rate, n_img)
    all_items = [it for r in recs_ok for it in r["items"]]

    print("=" * 62)
    print(f"PHÂN TÍCH THẤT BẠI — {S.get('tag')} (biên {S.get('margin')} px)")
    print("=" * 62)
    print(f"  {n_img} ảnh, {len(all_items)} nốt ghép được"
          f"{f', {n_skip} ảnh lệch số hộp (bỏ qua)' if n_skip else ''}")
    print(f"  Ngưỡng tại {a.rate} FP/ảnh: {thr:.4f}")
    h, t, s = sens(all_items, thr)
    print(f"  Độ nhạy tổng thể @{a.rate} FP: {h}/{t} = {s*100:.1f}%\n")

    # --- theo số bác sĩ đánh dấu ---
    print("  Theo SỐ BÁC SĨ đánh dấu (đại diện cho độ khó thấy):")
    print(f"    {'n_rad':<8}{'trúng':>8}{'tổng':>8}{'độ nhạy':>10}")
    for nr in sorted({it["n_rad"] for it in all_items}):
        sel = [it for it in all_items if it["n_rad"] == nr]
        h, t, s = sens(sel, thr)
        print(f"    {nr:<8}{h:>8}{t:>8}{s*100:>9.1f}%")

    # --- theo kích thước ---
    qs = np.percentile([it["diam"] for it in all_items], [25, 50, 75])
    bins = [0, qs[0], qs[1], qs[2], 1e9]
    labels = [f"<{qs[0]:.0f}px", f"{qs[0]:.0f}-{qs[1]:.0f}",
              f"{qs[1]:.0f}-{qs[2]:.0f}", f">{qs[2]:.0f}px"]
    print("\n  Theo KÍCH THƯỚC nốt (cạnh tương đương, tứ phân vị):")
    print(f"    {'nhóm':<12}{'trúng':>8}{'tổng':>8}{'độ nhạy':>10}")
    for lab, h, t, s in strat(all_items, thr, "diam", bins, labels):
        print(f"    {lab:<12}{h:>8}{t:>8}{s*100:>9.1f}%")

    # --- chọn ca đại diện ---
    cases = {}
    miss = sorted([(r["image"], i, it) for r in recs_ok
                   for i, it in enumerate(r["items"])
                   if not (it["score"] >= thr and it["score"] > 0)],
                  key=lambda z: -z[2]["n_rad"])
    cases["miss_3rad"] = [(im, i) for im, i, it in miss if it["n_rad"] >= 3][:a.n]
    cases["miss_1rad"] = [(im, i) for im, i, it in miss if it["n_rad"] == 1][:a.n]
    hits = sorted([(r["image"], i, it) for r in recs_ok
                   for i, it in enumerate(r["items"])
                   if it["score"] >= thr and it["score"] > 0],
                  key=lambda z: -z[2]["score"])
    cases["hit"] = [(im, i) for im, i, it in hits][:a.n]
    fp_img = sorted([(r["image"], max(r["fps"])) for r in recs_ok
                     if r["fps"] and not r["items"]], key=lambda z: -z[1])
    cases["fp_on_normal"] = [(im, -1) for im, _ in fp_img][:a.n]

    print("\n  Ca đại diện đã chọn:")
    for k, v in cases.items():
        print(f"    {k:<16}{len(v)} ca")

    out = {"scores": a.scores, "rate": a.rate, "threshold": thr,
           "n_images": n_img, "n_nodules": len(all_items),
           "cases": {k: [{"image": im, "idx": i} for im, i in v]
                     for k, v in cases.items()}}
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    json.dump(out, open(a.out, "w"), indent=2)
    print(f"\nĐã lưu {a.out}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--scores", default="runs/scores_vindr_m21.json")
    p.add_argument("--gt", default="data/vindr/vindr_gt.json")
    p.add_argument("--rate", type=float, default=1.0)
    p.add_argument("--n", type=int, default=4)
    p.add_argument("--out", default="runs/vindr_cases.json")
    p.add_argument("--stage", default="analyze", choices=["analyze"])
    main(p.parse_args())
