# Kiểm toán nhãn VinDr và đo xương che trên JSRT: kế hoạch thực hiện

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Trả lời hai câu hỏi chỉ bằng CPU: nhãn "1/3 bác sĩ" của VinDr đáng tin tới đâu, và xương che có liên quan tới việc bỏ sót nốt trên JSRT không.

**Architecture:** Một thư viện nhỏ gộp hộp theo `rad_id` (`vindr_labels.py`) được ba lệnh VinDr dùng chung: kiểm toán, khớp lại đỉnh, so bác sĩ với mô hình. Phần JSRT tách hẳn: một lệnh đo chỉ số xương từ cặp ảnh BSE, một lệnh hồi quy trên điểm thô đã có. Mọi bootstrap lấy mẫu theo ảnh và tính lại ngưỡng.

**Tech Stack:** Python 3, numpy, pandas, opencv, pytest; torch chỉ để suy luận bằng CPU và lấy mặt nạ phổi.

**Spec:** [thiết kế VinDr](../specs/2026-12-26-vindr-nguyen-nhan-not-kho-design.md) mục 5 (A1–A3) và [lộ trình y tế](../specs/2026-12-26-lo-trinh-y-te-vindr-xuong.md) mục 4 (X1 trên JSRT)

## Global Constraints

- **Không dùng GPU.** Lệnh nào nạp mô hình phải có `CUDA_VISIBLE_DEVICES=""`. Không huấn luyện gì.
- Không ghi đè file kết quả của bài R1: `data/vindr/vindr_gt.json`, `runs/scores_vindr_m21.json`, `runs/scores_plain_s*.json`, `runs/scores_unet_s*.json`.
- Khoá quy tắc gộp (Task 1) bằng commit **trước** khi khớp lại điểm mô hình (Task 2).
- Biên khớp chính trên VinDr: 14 px. Mức vận hành chính: 1 FP/ảnh.
- Bootstrap theo ảnh, tính lại ngưỡng trong mỗi lần, bắt cặp khi so sánh.
- Không đòi trùng từng bit với sản phẩm sinh ra trước ngày dựng lại máy; so ở mức chỉ số.
- Không đưa `| grep` hay `| tail` vào đường ống chính của lệnh chạy dài; ghi log ra file.
- Chỉ nói "đồng thuận giữa bác sĩ", không nói nốt "thật" hay "giả": VinDr không có CT đối chiếu.
- Không `git push` nếu tác giả chưa bảo.

## Nơi chạy

| Ký hiệu | Nơi | Ghi chú |
|---|---|---|
| **[Mac]** | `/Users/bvxia/Papers/CXR` | Viết mã, chạy test, commit |
| **[Máy chủ]** | `~/workspace/cancer-detection/cxr_nodule`, conda env `ai` | Có ảnh, checkpoint, nhãn gốc |

Lúc viết kế hoạch (26/12/2026), máy chủ **không có trên mạng**. Task 0 chờ tới khi máy bật. Mã và test của Task 1–5 viết trên Mac được ngay; các bước chạy trên dữ liệu thật thì phải chờ.

## File Structure

| File | Trách nhiệm |
|---|---|
| Create `vindr_labels.py` | Quy tắc cùng nốt, tách hộp vùng, gộp cụm, khớp điểm với hộp. Không đọc file |
| Create `vindr_label_audit.py` | A1 và A3: CSV gốc → `data/vindr/vindr_gt_v2.json` + `runs/vindr_label_audit.json` |
| Modify `external_vindr.py` | Thêm `--dump-peaks` và `--limit`; mặc định giữ nguyên hành vi cũ |
| Create `vindr_rescore.py` | Khớp đỉnh đã lưu với bộ nhãn bất kỳ, ra `runs/scores_<tag>.json` |
| Create `vindr_reader_model.py` | A2: giấu một bác sĩ, so với mô hình |
| Create `jsrt_bone_index.py` | X1: chỉ số xương che từng nốt |
| Create `jsrt_bone_analysis.py` | X1: hồi quy bỏ sót và mức tăng theo chỉ số xương |
| Create `tests/test_*.py` | Test trên dữ liệu giả, không cần ảnh thật |

**Đã kiểm trước:** mã dưới đây đã chạy qua 18 test và chạy thông các lệnh trên dữ liệu giả, trong thư mục tạm. Riêng `external_vindr.py` mới kiểm cú pháp, vì chưa có ảnh và checkpoint. Chưa lệnh nào chạy trên dữ liệu thật.

---

### Task 0: Kiểm dữ liệu trên máy chủ

**Files:** không tạo file nào.

**Interfaces:**
- Produces: bốn đường dẫn dùng ở các task sau: `ANN` (CSV hộp gốc có `rad_id`), `META` (`train_meta.csv`), `JSRT_DIR`, `BSE_DIR`.

- [ ] **Step 1: [Mac] Dò máy chủ, không đăng nhập**

```bash
route -n get 192.168.1.74 | grep interface; timeout 8 nc -z -w 5 192.168.1.74 2222; echo rc=$?
```

Expected: `rc=0`. Nếu `Host is down`: máy tắt, đổi IP, hoặc máy Mac đổi mạng. Nhờ tác giả bật máy rồi dò lại.

- [ ] **Step 2: [Máy chủ] Tìm dữ liệu**

```bash
cd ~/workspace/cancer-detection/cxr_nodule
ls -la checkpoints/raddino_head.pt checkpoints/bone_suppression_unet.pt
ls data/vindr/images | wc -l
find data ~/workspace /mnt/d/homeserver-20261017 -name 'train*.csv' -size +1M 2>/dev/null
find data -name 'train_meta.csv' 2>/dev/null
find data/bone_shadow -maxdepth 4 -type d
find data -name labels_processed.csv
```

Expected: hai checkpoint có mặt; 1426 ảnh; ít nhất một CSV hộp gốc; hai thư mục `JSRT` và `BSE_JSRT`.

- [ ] **Step 3: [Máy chủ] Kiểm nội dung CSV gốc**

```bash
export ANN=<đường dẫn CSV vừa tìm được>
python -c "
import os, pandas as pd
d = pd.read_csv(os.environ['ANN']); print(d.shape, list(d.columns))
print(d.image_id.nunique(), 'anh;', d.rad_id.nunique(), 'bac si')
print((d.class_name == 'Nodule/Mass').sum(), 'hop Nodule/Mass')" 
```

Expected: 15.000 ảnh, có cột `rad_id`, **2.580** hộp `Nodule/Mass`. Khác 2.580 thì không phải file đã dùng cho bài R1.

**Điểm dừng:** không tìm thấy CSV gốc hoặc `train_meta.csv` thì nhờ tác giả tải lại từ Kaggle (`vinbigdata-chest-xray-abnormalities-detection` và `xhlulu/vinbigdata`; phải tự chấp nhận điều khoản). Task 1, 3 không chạy được khi thiếu. Task 4 và 5 không phụ thuộc hai file này.

---

### Task 1: Gộp hộp theo bác sĩ và kiểm toán nhãn (A1, A3)

**Files:**
- Create: `vindr_labels.py`, `vindr_label_audit.py`
- Test: `tests/test_vindr_labels.py`

**Interfaces:**
- Consumes: `vindr_prepare.merge_boxes(boxes, iou_thr, min_agree)`, `vindr_prepare.NODULE_CLASS`.
- Produces:
  - `vindr_labels.split_regions(marks) -> (nodules, regions)`, với mark là `{"rad": str, "box": (x1, y1, x2, y2)}`
  - `vindr_labels.cluster(marks) -> [{"box", "n_rad", "rads", "n_box"}]`
  - `vindr_labels.match_points(points, boxes, margin, regions=()) -> (best, fps)`
  - `vindr_labels.center(box)`, `vindr_labels.side(box)`
  - `vindr_label_audit.read_marks(df) -> dict[image_id, marks]`, `vindr_label_audit.scale(box, sx, sy)`
  - `data/vindr/vindr_gt_v2.json`: như `vindr_gt.json`, thêm khoá `regions`

**Lưu ý:** hộp vùng bị loại khỏi danh sách nốt nhưng không biến mất: đỉnh rơi vào đó không tính trúng cũng không tính FP.

- [ ] **Step 1: Viết test**

`tests/test_vindr_labels.py`:

```python
import itertools

import vindr_label_audit as A
import vindr_labels as L


def mk(rad, *box):
    return {"rad": rad, "box": box}


def test_n_rad_counts_readers_not_boxes():
    c = L.cluster([mk("R1", 0, 0, 10, 10), mk("R1", 1, 1, 11, 11), mk("R2", 0, 1, 10, 11)])
    assert len(c) == 1 and c[0]["n_rad"] == 2 and c[0]["n_box"] == 3


def test_concentric_low_iou_merges_only_within_size_ratio():
    a, b = (0, 0, 20, 20), (4.6, 4.6, 15.4, 15.4)       # IoU 0,29; tỉ lệ 1,85
    assert L.iou(a, b) < 0.3 and L.same_lesion(a, b)
    assert not L.same_lesion(a, (6, 6, 14, 14))         # tỉ lệ 2,5


def test_cluster_does_not_chain_and_ignores_order():
    ms = [mk("R1", 0, 0, 10, 10), mk("R2", 5, 0, 15, 10), mk("R3", 10, 0, 20, 10)]
    res = [L.cluster(list(p)) for p in itertools.permutations(ms)]
    assert all(r == res[0] for r in res) and sorted(c["n_rad"] for c in res[0]) == [1, 2]


def test_region_box_is_split_out():
    nod, reg = L.split_regions([mk("R1", 0, 0, 100, 100), mk("R2", 10, 10, 20, 20),
                                mk("R2", 60, 60, 70, 70)])
    assert len(reg) == 1 and reg[0]["rad"] == "R1" and len(nod) == 2


def test_two_readers_on_one_small_nodule_do_not_make_a_region():
    nod, reg = L.split_regions([mk("R1", 0, 0, 40, 40), mk("R2", 15, 15, 25, 25),
                                mk("R3", 15, 15, 26, 26)])
    assert not reg and len(nod) == 3


def test_match_points_nearest_region_and_fp():
    best, fps = L.match_points([(9, 5, .9), (50, 50, .8), (200, 200, .7)],
                               [(0, 0, 10, 10), (7, 0, 13, 10)], 0, [(40, 40, 60, 60)])
    assert best == [0.0, .9] and fps == [.7]


def test_old_rule_gate_detects_change():
    marks = {"a": [mk("R1", 0, 0, 100, 100), mk("R2", 0, 0, 90, 100)]}
    gt = {"a": [{"box": [0, 0, 47.5, 50], "n_rad": 2}]}
    assert A.old_rule_matches(marks, gt, {"a": (200, 200)}, 100) == []
    gt["a"][0]["n_rad"] = 1
    assert A.old_rule_matches(marks, gt, {"a": (200, 200)}, 100) == ["a"]
```

- [ ] **Step 2: Chạy test, phải hỏng**

Run: `python3 -m pytest -q tests/test_vindr_labels.py`
Expected: FAIL, `ModuleNotFoundError: No module named 'vindr_label_audit'`

- [ ] **Step 3: Viết `vindr_labels.py`**

```python
"""vindr_labels.py — gộp hộp VinDr theo BÁC SĨ (rad_id), không theo số hộp.

Hộp: dict {"rad": str, "box": (x1, y1, x2, y2)}. Mọi hàm đều tất định.
Quy tắc (mục 5, A1 của bản thiết kế):
  - cùng nốt khi IoU >= 0,3, hoặc tâm mỗi hộp nằm trong hộp kia và cạnh
    tương đương chênh không quá 2 lần;
  - n_rad đếm rad_id KHÁC NHAU;
  - hộp VÙNG (chứa tâm của từ 2 hộp nhỏ hơn hẳn) được tách riêng.
"""
import math

IOU_THR = 0.3
SIZE_RATIO = 2.0


def side(b):
    return math.sqrt(max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1]))


def center(b):
    return (b[0] + b[2]) / 2.0, (b[1] + b[3]) / 2.0


def contains(b, pt, margin=0.0):
    return (b[0] - margin <= pt[0] <= b[2] + margin
            and b[1] - margin <= pt[1] <= b[3] + margin)


def iou(a, b):
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = w * h
    union = side(a) ** 2 + side(b) ** 2 - inter
    return inter / union if union > 0 else 0.0


def size_ratio(a, b):
    lo, hi = sorted((side(a), side(b)))
    return hi / lo if lo > 0 else math.inf


def same_lesion(a, b):
    if iou(a, b) >= IOU_THR:
        return True
    return (contains(a, center(b)) and contains(b, center(a))
            and size_ratio(a, b) <= SIZE_RATIO)


def split_regions(marks):
    """Tách hộp vùng: chứa tâm của >= 2 hộp nhỏ hơn quá SIZE_RATIO lần, và hai
    hộp nhỏ đó không phải cùng một nốt."""
    nod, reg = [], []
    for i, m in enumerate(marks):
        inner = [o["box"] for j, o in enumerate(marks) if j != i
                 and side(o["box"]) * SIZE_RATIO < side(m["box"])
                 and contains(m["box"], center(o["box"]))]
        multi = any(not same_lesion(p, q)
                    for k, p in enumerate(inner) for q in inner[k + 1:])
        (reg if multi else nod).append(m)
    return nod, reg


def cluster(marks):
    """Gộp liên kết đầy đủ: hai cụm chỉ nhập khi MỌI cặp hộp là cùng nốt.
    Trả về list {"box", "n_rad", "rads", "n_box"}, không phụ thuộc thứ tự vào."""
    marks = sorted(marks, key=lambda m: (tuple(m["box"]), str(m["rad"])))
    groups = [[i] for i in range(len(marks))]
    pairs = sorted(((-iou(marks[i]["box"], marks[j]["box"]), i, j)
                    for i in range(len(marks)) for j in range(i + 1, len(marks))
                    if same_lesion(marks[i]["box"], marks[j]["box"])))
    for _, i, j in pairs:
        gi = next(g for g in groups if i in g)
        gj = next(g for g in groups if j in g)
        if gi is gj:
            continue
        if all(same_lesion(marks[p]["box"], marks[q]["box"])
               for p in gi for q in gj):
            gi.extend(gj)
            groups.remove(gj)
    out = []
    for g in groups:
        # trung bình trong từng bác sĩ trước, để người vẽ hai hộp không nặng gấp đôi
        by = {}
        for k in g:
            by.setdefault(str(marks[k]["rad"]), []).append(marks[k]["box"])
        per = [[sum(v) / len(v) for v in zip(*bs)] for bs in by.values()]
        out.append({"box": [sum(v) / len(v) for v in zip(*per)],
                    "n_rad": len(by), "rads": sorted(by), "n_box": len(g)})
    return sorted(out, key=lambda c: c["box"])


def match_points(points, boxes, margin, regions=()):
    """points: [(x, y, score)]. Mỗi điểm thuộc hộp có TÂM GẦN NHẤT trong số hộp
    chứa nó. Trả về (điểm cao nhất của từng hộp, danh sách FP). Điểm chỉ rơi
    vào hộp vùng thì bỏ qua: không tính trúng, không tính FP."""
    best = [0.0] * len(boxes)
    fps = []
    for x, y, s in points:
        cand = [(math.dist((x, y), center(b)), k) for k, b in enumerate(boxes)
                if contains(b, (x, y), margin)]
        if cand:
            k = min(cand)[1]
            best[k] = max(best[k], s)
        elif not any(contains(r, (x, y), margin) for r in regions):
            fps.append(s)
    return best, fps
```

- [ ] **Step 4: Viết `vindr_label_audit.py`**

```python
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
    if any(int(k) > 3 for k in rep["new"]["n_rad"]):
        raise SystemExit("CONG HONG: con not co n_rad > 3")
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
```

- [ ] **Step 5: Chạy test, phải đạt**

Run: `python3 -m pytest -q tests/test_vindr_labels.py`
Expected: 7 passed

- [ ] **Step 6: Commit để KHOÁ quy tắc gộp**

```bash
git add vindr_labels.py vindr_label_audit.py tests/test_vindr_labels.py
git commit -m "Gop hop VinDr theo rad_id, khoa quy tac truoc khi cham lai mo hinh

Co-Authored-By: Claude Code <noreply@anthropic.com>"
```

- [ ] **Step 7: [Máy chủ] Chép mã sang rồi chạy kiểm toán**

```bash
python vindr_label_audit.py --ann $ANN --meta-csv $META > audit.log 2>&1; echo rc=$?; cat audit.log
```

Expected: `rc=0` và dòng `cong: quy tac cu tai lap dung vindr_gt.json`. Cổng này chứng minh CSV đúng là nguồn của bài R1 trước khi tin quy tắc mới.

- [ ] **Step 8: Đọc kết quả theo bảng này**

| Trường | Cách đọc |
|---|---|
| `readers_per_image` | Phải là 3 ở mọi ảnh. Khác thì báo lại, vì "1/3" không còn đúng nghĩa |
| `new.n_rad` so với `old.n_rad` | Bao nhiêu nốt "1/3" chỉ là do gộp hộp sai |
| `small.n` | Dưới 400: **dừng**, tính lại lực thống kê cho phần B |
| `per_reader.solo_share_of_own` | Một hai người chiếm phần lớn nốt đơn độc thì tầng "1/3" phản ánh ngưỡng của họ |
| `negatives.with_other_finding` | Lớn hơn 0: câu mô tả 600 ảnh là `No finding` trong bài R1 **sai**, phải báo tác giả |

---

### Task 2: Lưu đỉnh dự đoán và chấm lại theo nhãn mới

**Files:**
- Modify: `external_vindr.py` (vòng lặp ảnh, khối `recs.append`, khối tham số)
- Create: `vindr_rescore.py`
- Test: `tests/test_vindr_rescore.py`

**Interfaces:**
- Consumes: `vindr_labels.match_points`; `data/vindr/vindr_gt_v2.json`.
- Produces: `runs/scores_vindr_cpu_m21.json`, mỗi ảnh có thêm `peaks: [[x, y, score]]` trên hệ toạ độ 512; `vindr_rescore.rescore(images, gt, regions, margin) -> list`.

**Vì sao cần:** `runs/scores_vindr_m21.json` không lưu toạ độ đỉnh, nên đổi nhãn là không chấm lại được. Phải suy luận lại một lần. Đầu phát hiện đã lưu sẵn nên không huấn luyện gì.

- [ ] **Step 1: Viết test**

`tests/test_vindr_rescore.py`:

```python
import vindr_rescore as R


def test_rescore_format():
    r = R.rescore([{"image": "a", "peaks": [[5, 5, .4], [90, 90, .3]]}],
                  {"a": [{"box": [0, 0, 10, 10]}]}, {}, 0)
    assert r == [{"image": "a", "nodules": [{"score": .4, "subtlety": 0}], "fps": [.3]}]
```

- [ ] **Step 2: Chạy test, phải hỏng**

Run: `python3 -m pytest -q tests/test_vindr_rescore.py`
Expected: FAIL, `ModuleNotFoundError: No module named 'vindr_rescore'`

- [ ] **Step 3: Viết `vindr_rescore.py`**

```python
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


def main(a):
    S = json.load(open(a.peaks))
    if "peaks" not in S["images"][0]:
        raise SystemExit("File diem khong co toa do dinh; chay external_vindr.py --dump-peaks")
    G = json.load(open(a.gt))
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
```

- [ ] **Step 4: Sửa `external_vindr.py`**

```diff
--- a/external_vindr.py
+++ b/external_vindr.py
@@ -123,7 +123,7 @@
     # ---- chạy trên toàn bộ ảnh ----
     nod_scores, fp_scores, n_img, n_nod = [], [], 0, 0
     recs = []          # điểm thô theo từng ảnh, đầu vào cho bootstrap_ci.py
-    for k, (iid, boxes) in enumerate(sorted(GT.items()), 1):
+    for k, (iid, boxes) in enumerate(sorted(GT.items())[:a.limit], 1):
         p = os.path.join(img_dir, iid + ".png")
         gray = cv2.imread(p, cv2.IMREAD_GRAYSCALE)
         if gray is None:
@@ -155,6 +155,10 @@
         recs.append({"image": iid,
                      "nodules": [{"score": float(v), "subtlety": 0} for v in best],
                      "fps": [float(v) for v in fps_img]})
+        if a.dump_peaks:
+            # toạ độ trên ảnh size x size, chưa khớp với hộp nào
+            recs[-1]["peaks"] = [[px * stride, py * stride, sc]
+                                 for px, py, sc in peaks]
         n_nod += len(boxes); n_img += 1
         if k % 200 == 0:
             print(f"  {k}/{len(GT)}")
@@ -211,6 +215,10 @@
     p.add_argument("--bs-ckpt", default="checkpoints/bone_suppression_unet.pt")
     p.add_argument("--blend", type=float, default=0.7)
     p.add_argument("--peak-dist", type=int, default=10)
+    p.add_argument("--dump-peaks", action="store_true",
+                   help="lưu toạ độ đỉnh để khớp lại với bộ nhãn khác")
+    p.add_argument("--limit", type=int, default=None,
+                   help="chỉ chạy N ảnh đầu, để đo thời gian")
     p.add_argument("--tag", default=None, help="hậu tố tên file kết quả")
     p.add_argument("--margin", type=float, default=0.0,
                    help="nới biên hộp khi đối sánh, đơn vị điểm ảnh")
```

- [ ] **Step 5: Chạy test và kiểm cú pháp**

Run: `python3 -m pytest -q tests && python3 -m py_compile external_vindr.py`
Expected: 8 passed, không lỗi cú pháp

- [ ] **Step 6: Commit**

```bash
git add external_vindr.py vindr_rescore.py tests/test_vindr_rescore.py
git commit -m "Luu toa do dinh tren VinDr va cham lai theo bo nhan khac

Co-Authored-By: Claude Code <noreply@anthropic.com>"
```

- [ ] **Step 7: [Máy chủ] Đo thời gian trên 20 ảnh, CPU**

```bash
time CUDA_VISIBLE_DEVICES="" python external_vindr.py --margin 21 --dump-peaks --limit 20 --tag cpu_probe > probe.log 2>&1; echo rc=$?
```

Expected: `rc=0`. Nhân thời gian với 1426/20 để ra ước lượng cả lượt. Trên 12 giờ thì báo tác giả trước khi chạy.

- [ ] **Step 8: [Máy chủ] Chạy đủ 1.426 ảnh**

```bash
CUDA_VISIBLE_DEVICES="" nohup python external_vindr.py --margin 21 --dump-peaks --tag vindr_cpu_m21 > vindr_cpu.log 2>&1 &
```

Expected khi xong: có `runs/scores_vindr_cpu_m21.json`, 1426 ảnh, 1795 nốt.

**Cổng:** CPM lệch không quá 0,5 điểm so với 16,5% của bài R1 (tính lại được từ `runs/scores_vindr_m21.json`). Lệch hơn: dừng, kiểm checkpoint và ảnh trước.

- [ ] **Step 9: [Máy chủ] Chấm lại theo nhãn cũ và mới**

```bash
python vindr_rescore.py --peaks runs/scores_vindr_cpu_m21.json --gt data/vindr/vindr_gt.json --margin 14 --tag vindr_old_m14
python vindr_rescore.py --peaks runs/scores_vindr_cpu_m21.json --gt data/vindr/vindr_gt_v2.json --margin 14 --tag vindr_v2_m14
python vindr_strat_ci.py --scores runs/scores_vindr_old_m14.json --gt data/vindr/vindr_gt.json --out runs/vindr_strat_old_m14.json
python vindr_strat_ci.py --scores runs/scores_vindr_v2_m14.json --gt data/vindr/vindr_gt_v2.json --out runs/vindr_strat_v2_m14.json
```

**Cổng:** chấm lại nhãn cũ ở biên 21 px phải cho CPM lệch không quá 0,3 điểm so với chính lần chạy ở Step 8. Hai bên khác quy tắc gán khi hộp chồng nhau (hộp đầu tiên so với tâm gần nhất) nên không đòi trùng tuyệt đối.

**Cách đọc:** thứ tự độ nhạy 1/3 < 2/3 < 3/3 phải so giữa hai bộ nhãn. Còn giữ: gradient của bài R1 không phải do lỗi gộp hộp. Mất: phải báo tác giả vì nó chạm tới bài đang phản biện.

---

### Task 3: So bác sĩ với mô hình (A2)

**Files:**
- Create: `vindr_reader_model.py`
- Test: `tests/test_vindr_reader_model.py`

**Interfaces:**
- Consumes: `vindr_labels.*`; `vindr_label_audit.read_marks`, `vindr_label_audit.scale`; trường `peaks` từ Task 2.
- Produces: `runs/vindr_reader_model.json` với `estimate` và `ci95`; khoá chính `diff_1/2` và `diff_2/2` (mô hình trừ bác sĩ).

**Bẫy phải tránh:** nhóm 1.426 ảnh lấy mọi ảnh có nốt nhưng chỉ 600 trong khoảng 14.000 ảnh không nốt. Bác sĩ không có FP ở ảnh không nốt (theo định nghĩa), còn mô hình thì có. Vì vậy ảnh không nốt phải mang trọng số. Kiểm toán ngày 26/12 cho thấy thêm: 285/600 ảnh đó có tổn thương khác (47,5%, so với 25,2% trong toàn tập), và mô hình báo nhầm nhiều hơn ở nhóm này. Trọng số vì vậy tính theo từng **(bác sĩ, loại ảnh)**.

- [ ] **Step 1: Viết test**

`tests/test_vindr_reader_model.py`:

```python
import numpy as np
import pandas as pd

import vindr_reader_model as M


def mk(rad, *box):
    return {"rad": rad, "box": box}


def test_threshold_respects_weight_and_ties():
    f, w = np.array([.9, .8, .8, .1]), np.array([1., 1., 1., 5.])
    assert M.threshold(f, w, 0) > .9
    assert M.threshold(f, w, 1) == .9
    assert .8 < M.threshold(f, w, 2) <= .9          # không tách hai điểm bằng nhau
    assert M.threshold(f, w, 3) == .8
    assert M.threshold(f, w, 8) == 0.0


def test_reader_model_recovers_equal_performer():
    """Mô hình chép lại đúng hộp của bác sĩ bị giấu thì hiệu phải bằng 0."""
    rng = np.random.default_rng(0)
    marks, peaks, rads, dims = {}, {}, {}, {}
    for i in range(300):
        iid = str(i)
        rads[iid], dims[iid] = ["R1", "R2", "R3"], (512, 512)
        peaks[iid] = []
        if i < 200:
            x, y = rng.uniform(50, 450, 2)
            who = [r for r in rads[iid] if rng.random() < .6] or ["R1"]
            marks[iid] = [mk(r, x, y, x + 20, y + 20) for r in who]
    kinds = {i: "pos" if i in marks else "nf" for i in peaks}
    cases = M.build_cases(peaks, marks, rads, kinds, dims, 512, 14)
    for c in cases:
        c["model"] = list(c["human"])
        c["model_fp"] = [1.0] * c["human_fp"]
    pk = M.pack(cases, {(r, k): v for r in rads["0"]
                        for k, v in (("pos", 1.0), ("nf", 20.0))})
    e = M.evaluate(pk, {i: 1 for i in peaks})
    assert e["diff_1/2"] == 0 and e["diff_2/2"] == 0
    assert abs(e["fp_human"] - e["fp_model"]) < 1e-12
    ids = list(peaks)
    ci = M.bootstrap(pk, [ids[:200], [], ids[200:]], 50, 0)
    assert ci["diff_1/2"] == [0, 0]


def test_negative_weight_lowers_reader_fp_rate():
    case = [{"image": "p", "rad": "R1", "kind": "pos", "agree": [1], "human": [1.0],
             "human_fp": 1, "model": [.5], "model_fp": [.9]},
            {"image": "n", "rad": "R1", "kind": "nf", "agree": [], "human": [],
             "human_fp": 0, "model": [], "model_fp": [.6]}]
    e = M.evaluate(M.pack(case, {("R1", "pos"): 1.0, ("R1", "nf"): 9.0}), {"p": 1, "n": 1})
    assert e["fp_human"] == .1 and e["model_1/2"] == 0.0


def test_image_kinds():
    df = pd.DataFrame({"image_id": list("aabbcc"),
                       "class_name": ["Nodule/Mass", "No finding", "No finding", "No finding",
                                      "Cardiomegaly", "No finding"]})
    assert M.image_kinds(df) == {"a": "pos", "b": "nf", "c": "other"}


def test_reader_weights_by_kind_and_dropping():
    kinds, rads = {}, {}
    for k, n in (("pos", 5), ("other", 30), ("nf", 40)):
        for j in range(n):
            kinds[f"{k}{j}"], rads[f"{k}{j}"] = k, ["R8"]
    kinds["x"], rads["x"] = "nf", ["R1"]              # R1 chưa từng đọc ảnh có nốt
    sample = [i for i in kinds if i == "x" or int(i.lstrip("posthernf")) < 10]
    w, keep, dropped = M.reader_weights(kinds, rads, sample, 10)
    assert keep == ["R8"] and dropped == ["R1"]
    assert w == {("R8", "nf"): 4.0, ("R8", "other"): 3.0, ("R8", "pos"): 1.0}
    assert M.reader_weights(kinds, rads, sample, 11)[1] == []
```

- [ ] **Step 2: Chạy test, phải hỏng**

Run: `python3 -m pytest -q tests/test_vindr_reader_model.py`
Expected: FAIL, `ModuleNotFoundError: No module named 'vindr_reader_model'`

- [ ] **Step 3: Viết `vindr_reader_model.py`**

```python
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
ghi No finding) hoặc "other" (có tổn thương khác nhưng không có nốt).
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

    kinds = image_kinds(df)
    weight, keep, dropped = reader_weights(kinds, rads_of, peaks, a.min_neg)
    if not keep:
        raise SystemExit("CONG HONG: khong bac si nao du anh khong not trong nhom")
    cases = [c for c in build_cases(peaks, marks, rads_of, kinds, dims, size, a.margin)
             if c["rad"] in keep]
    packed = pack(cases, weight)
    ids = sorted({c["image"] for c in cases})
    strata = [[i for i in ids if kinds[i] == k] for k in ("pos", "other", "nf")]
    est = evaluate(packed, {i: 1 for i in ids})
    ci = bootstrap(packed, strata, a.B, a.seed)
    rep = {"margin": a.margin, "B": a.B, "n_cases": len(cases),
           "n_ref": {f"{l}/2": int(sum((d["lev"] == l).sum() for d in packed.values()))
                     for l in (1, 2)},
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
    p.add_argument("--min-neg", type=int, default=20)
    p.add_argument("--B", type=int, default=2000)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--out", default="runs/vindr_reader_model.json")
    main(p.parse_args())
```

- [ ] **Step 4: Chạy test, phải đạt**

Run: `python3 -m pytest -q tests/test_vindr_reader_model.py`
Expected: 5 passed

- [ ] **Step 5: Commit**

```bash
git add vindr_reader_model.py tests/test_vindr_reader_model.py
git commit -m "So bac si bi giau voi mo hinh tren cung tham chieu, co trong so anh khong not

Co-Authored-By: Claude Code <noreply@anthropic.com>"
```

- [ ] **Step 6: [Máy chủ] Chạy**

```bash
python vindr_reader_model.py --peaks runs/scores_vindr_cpu_m21.json --ann $ANN --meta-csv $META > reader.log 2>&1; echo rc=$?; cat reader.log
```

**Cổng:** `fp_model` không lớn hơn `fp_human`. Dự kiến chỉ R8, R9, R10 được giữ: họ luôn đọc cùng nhau trên 773/826 ảnh có nốt. R1–R7 chưa từng đánh dấu nốt nào; R11–R17 chỉ có 1–7 ảnh loại "other" trong nhóm. Nếu một trong ba người R8–R10 bị bỏ thì **không báo cáo kết quả**. Kết luận chỉ nói được về ba người này.

**Cách đọc:** `human_1/2` thấp nghĩa là chính bác sĩ cũng hay không đồng ý ở tầng khó. `diff_1/2` cho biết mô hình còn kém bác sĩ bao nhiêu trên **cùng** tập nốt. Hạn chế phải ghi: bác sĩ chỉ được chấm bằng tâm hộp, và tham chiếu hai người không phải sự thật.

---

### Task 4: Đo chỉ số xương che trên JSRT (X1)

**Files:**
- Create: `jsrt_bone_index.py`
- Test: `tests/test_jsrt_bone.py`

**Interfaces:**
- Consumes: `vindr_prepare.lung_is_bright`, `src.bone_suppression.estimate_lung_mask`; `labels_processed.csv` trong `processed_dir`.
- Produces: `runs/jsrt_bone_index.csv` với cột `image, subtlety, diameter_mm, bone_disc, bone_ring, in_lung, lung_frac, shift_px`; hàm `bone_map`, `kernel`, `rank_at`, `shift_between`.

- [ ] **Step 1: Viết test**

`tests/test_jsrt_bone.py` (chứa luôn test của Task 5, nên chỉ chạy được trọn vẹn sau Task 5):

```python
import cv2
import numpy as np
import jsrt_bone_analysis as J
import jsrt_bone_index as I


def chest(lung_bright):
    im = np.full((512, 512), 180, np.uint8)
    im[100:420, 80:210] = im[100:420, 300:430] = 60
    bone = np.zeros_like(im)
    for y in range(120, 420, 60):
        bone[y:y + 14, 60:450] = 40
    s, b = im + bone, im
    return (255 - s, 255 - b) if lung_bright else (s, b)


def test_bone_is_positive_under_both_conventions():
    for lb in (False, True):
        m = I.bone_map(*chest(lb))
        assert m[126, 120] == 40 and m[155, 120] == 0


def test_rank_high_on_rib_low_between_ribs():
    m = I.bone_map(*chest(True))
    lung = np.zeros((512, 512), bool)
    lung[100:420, 80:210] = lung[100:420, 300:430] = True
    k = I.kernel(0, 7)
    assert I.rank_at(m, lung, 120, 127, k) > .9
    assert I.rank_at(m, lung, 120, 157, k) < .5


def test_ring_excludes_nodule():
    m = np.zeros((512, 512), np.float32)
    cv2.circle(m, (150, 200), 6, 100, -1)
    assert abs(cv2.filter2D(m, cv2.CV_32F, I.kernel(8, 16))[200, 150]) < 1e-3


def test_shift_detects_translation_not_polarity():
    rng = np.random.default_rng(0)
    a = cv2.GaussianBlur(rng.uniform(0, 255, (512, 512)).astype(np.float32), (0, 0), 4)
    a = cv2.normalize(a, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
    assert I.shift_between(a, 255 - a) < .5
    assert abs(I.shift_between(a, np.roll(a, 8, 1)) - 8) < 1


def test_analysis_recovers_planted_interaction():
    """Khử xương chỉ cứu nốt bị che: gain dương, miss âm."""
    rng = np.random.default_rng(1)
    n = 247
    z = np.full(n, np.nan)
    z[:154] = rng.normal(size=154)
    cov = np.column_stack([z, rng.integers(1, 6, n), rng.normal(size=n)]).astype(float)
    cov[154:] = np.nan
    fps = [np.array([.5, .2]) for _ in range(n)]
    def arm(p):
        s = np.full(n, np.nan)
        s[:154] = np.where(rng.random(154) < p, .9, .1)
        return s, fps
    plain = [arm(np.where(z[:154] > 0, .2, .7)) for _ in range(5)]
    unet = [arm(np.full(154, .7)) for _ in range(5)]
    r = J.analyse(plain, unet, cov, 200, 0)
    assert r["miss"]["ci95"][1] < 0 < r["gain"]["ci95"][0]
```

- [ ] **Step 2: Chạy test, phải hỏng**

Run: `python3 -m pytest -q tests/test_jsrt_bone.py`
Expected: FAIL, `ModuleNotFoundError: No module named 'jsrt_bone_analysis'`

- [ ] **Step 3: Viết `jsrt_bone_index.py`**

```python
"""jsrt_bone_index.py — phần X1: mức xương che tại từng nốt JSRT (CPU).

    python jsrt_bone_index.py --config configs/jsrt_10fold.yaml \
        --jsrt <bone_shadow/JSRT> --bse <bone_shadow/BSE_JSRT>

Bản đồ xương = ảnh gốc trừ ảnh khử xương BSE (KHÔNG dùng U-Net của dự án).
Chỉ số = HẠNG PHẦN TRĂM của trung bình bản đồ xương trong đĩa phủ nốt, so với
mọi đĩa cùng cỡ đặt trong phổi của chính ảnh đó. Hạng không phụ thuộc độ sáng
hay tỉ lệ cường độ giữa hai ảnh.
  bone_disc : trong đĩa bán kính r = max(đường kính/2, 5 mm)
  bone_ring : vành từ r tới 2r, không chứa nốt; dùng để kiểm trường hợp phần
              mềm khử xương xoá luôn một phần nốt
"""
import argparse
import csv
import glob
import os

import cv2
import numpy as np

from vindr_prepare import lung_is_bright

SIZE = 512
MM_PER_PX = 0.175 * 2048 / SIZE
MIN_R_MM = 5.0


def bone_map(src, bse):
    """Dương ở chỗ có xương, bất kể ảnh theo quy ước phổi sáng hay phổi tối."""
    d = src.astype(np.float32) - bse.astype(np.float32)
    return -d if lung_is_bright(src) else d


def kernel(r_in, r_out):
    n = int(np.ceil(r_out))
    y, x = np.mgrid[-n:n + 1, -n:n + 1]
    d = np.hypot(x, y)
    k = ((d <= r_out) & (d >= r_in)).astype(np.float32)
    return k / k.sum()


def rank_at(bone, lung, x, y, k):
    # làm tròn: filter2D qua FFT để lại nhiễu ~1e-14, phá các giá trị bằng nhau
    m = np.round(cv2.filter2D(bone, cv2.CV_32F, k, borderType=cv2.BORDER_REFLECT), 3)
    v = m[int(np.clip(round(y), 0, SIZE - 1)), int(np.clip(round(x), 0, SIZE - 1))]
    ref = m[lung]
    return float(((ref < v).sum() + 0.5 * (ref == v).sum()) / ref.size)


def shift_between(a, b):
    """Độ lệch (px) giữa hai ảnh, đo trên độ lớn gradient nên không phụ thuộc
    quy ước sáng/tối hay CLAHE."""
    def g(z):
        z = cv2.GaussianBlur(z.astype(np.float32), (0, 0), 2)
        return cv2.magnitude(cv2.Sobel(z, cv2.CV_32F, 1, 0), cv2.Sobel(z, cv2.CV_32F, 0, 1))
    w = cv2.createHanningWindow(a.shape[::-1], cv2.CV_32F)
    (dx, dy), _ = cv2.phaseCorrelate(g(a), g(b), w)
    return float(np.hypot(dx, dy))


def key(p):
    return os.path.splitext(os.path.basename(p))[0].replace("BSE_", "").lower()


def read(p):
    im = cv2.imread(p, cv2.IMREAD_GRAYSCALE)
    if im is None:
        raise SystemExit(f"khong doc duoc {p}")
    return cv2.resize(im, (SIZE, SIZE), interpolation=cv2.INTER_AREA)


def main(a):
    import yaml
    from src.bone_suppression import estimate_lung_mask
    proc = yaml.safe_load(open(a.config))["data"]["processed_dir"]
    src = {key(p): p for p in glob.glob(os.path.join(a.jsrt, "*.png"))}
    bse = {key(p): p for p in glob.glob(os.path.join(a.bse, "*.png"))}
    rows, shifts, missing, tiles = [], {}, [], []
    for r in csv.DictReader(open(os.path.join(proc, "labels_processed.csv"))):
        stem = os.path.splitext(r["filename"])[0]
        k = stem.lower()
        if k not in src or k not in bse:
            missing.append(stem)
            continue
        s, b = read(src[k]), read(bse[k])
        pimg = read(os.path.join(proc, "images", stem + ".png"))
        shifts[stem] = shift_between(pimg, s)
        lung = estimate_lung_mask(pimg / 255.0) > 0.5
        bone = bone_map(s, b)
        x, y = float(r["x"]), float(r["y"])
        diam = float(r["diameter_mm"])
        rad = max(diam / 2, MIN_R_MM) / MM_PER_PX
        rows.append({"image": stem, "subtlety": int(r["subtlety"]), "diameter_mm": diam,
                     "bone_disc": rank_at(bone, lung, x, y, kernel(0, rad)),
                     "bone_ring": rank_at(bone, lung, x, y, kernel(rad, 2 * rad)),
                     "in_lung": int(lung[int(np.clip(y, 0, 511)), int(np.clip(x, 0, 511))]),
                     "lung_frac": float(lung.mean()), "shift_px": shifts[stem]})
        if len(tiles) < 12:
            v = cv2.normalize(bone, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
            t = cv2.cvtColor(np.hstack([pimg, v]), cv2.COLOR_GRAY2BGR)
            for ox in (0, SIZE):
                cv2.circle(t, (int(x) + ox, int(y)), int(rad), (0, 0, 255), 2)
            tiles.append(t)
    if not rows:
        raise SystemExit("CONG HONG: khong ghep duoc cap nao")
    cv2.imwrite(a.montage, np.vstack([np.hstack(tiles[i:i + 2])
                                      for i in range(0, len(tiles) - 1, 2)]))
    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    far = [k for k, v in shifts.items() if v > 3]
    print(f"{len(rows)} not co chi so; thieu cap: {missing}")
    print(f"lech > 3 px: {far}")
    print("tuong quan dia/vanh:",
          np.corrcoef([r["bone_disc"] for r in rows], [r["bone_ring"] for r in rows])[0, 1])
    print(f"trong mat na phoi: {sum(r['in_lung'] for r in rows)}/{len(rows)}")
    if len(far) > 0.05 * len(rows):
        raise SystemExit("CONG HONG: hai bo anh khong trung hinh hoc, khong dung chi so nay")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--config", default="configs/jsrt_10fold.yaml")
    p.add_argument("--jsrt", required=True)
    p.add_argument("--bse", required=True)
    p.add_argument("--out", default="runs/jsrt_bone_index.csv")
    p.add_argument("--montage", default="runs/jsrt_bone_montage.png")
    main(p.parse_args())
```

- [ ] **Step 4: Sang Task 5 Step 1 để viết `jsrt_bone_analysis.py`, rồi chạy test chung và commit ở đó**

- [ ] **Step 5: [Máy chủ] Chạy trên ảnh thật**

```bash
CUDA_VISIBLE_DEVICES="" python jsrt_bone_index.py --jsrt $JSRT_DIR --bse $BSE_DIR > bone.log 2>&1; echo rc=$?; cat bone.log
```

Expected: `rc=0`; tối đa 6 ảnh thiếu cặp (247 ảnh so với 241 cặp).

- [ ] **Step 6: NGƯỜI xem `runs/jsrt_bone_montage.png`**

Mỗi cặp ô là ảnh gốc và bản đồ xương; vòng đỏ là nốt. Phải thấy xương sườn **sáng** trong bản đồ và vòng đỏ nằm cùng chỗ ở hai ô. Không đạt một trong hai thì dừng. Đây là cổng quan trọng nhất của task: đảo dấu hoặc lệch hình học không làm chương trình báo lỗi.

---

### Task 5: Xương che có liên quan tới bỏ sót không? (X1)

**Files:**
- Create: `jsrt_bone_analysis.py`
- Test: `tests/test_jsrt_bone.py` (đã viết ở Task 4)

**Interfaces:**
- Consumes: `runs/jsrt_bone_index.csv`; `runs/scores_plain_s[0-4].json` và `runs/scores_unet_s[0-4].json` (có sẵn trong kho).
- Produces: `runs/jsrt_bone_analysis.json`, mỗi chỉ số (`disc`, `ring`, `disc_in_lung`) có `detect` và `gain` kèm `slope`, `se`, `ci95`.

- [ ] **Step 1: Viết `jsrt_bone_analysis.py`**

```python
"""jsrt_bone_analysis.py — phần X1: xương che có liên quan tới bỏ sót không? (CPU)

Hai câu hỏi, cùng một hồi quy tuyến tính có hiệu chỉnh độ khó và log đường kính:
  miss : mô hình KHÔNG khử xương có phát hiện kém hơn ở nốt bị che nhiều?
  gain : mức tăng nhờ khử xương có dồn vào nốt bị che nhiều? (tương tác)
Hệ số là số điểm phần trăm khi chỉ số tăng 1 độ lệch chuẩn. Bootstrap hai tầng
(ảnh và hạt giống, bắt cặp), ngưỡng 1 FP/ảnh tính lại trong mỗi lần.
Kết quả mang tính THĂM DÒ: chỉ có tối đa 154 nốt.
"""
import argparse
import csv
import glob
import json

import numpy as np


def load_arm(pattern):
    """-> (tên ảnh, danh sách theo hạt: (điểm nốt [n_ảnh], danh sách FP))."""
    files = sorted(glob.glob(pattern))
    if not files:
        raise SystemExit(f"khong co file {pattern}")
    ids, runs = None, []
    for f in files:
        im = {r["image"]: r for r in json.load(open(f))["images"]}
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
    return ids, runs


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
            for j, nm in enumerate(("miss", "gain"))}


def covariates(ids, rows, name, lung_only=False):
    by = {r["image"]: r for r in rows if not (lung_only and r["in_lung"] == "0")}
    v = np.array([float(r[name]) for r in by.values()])
    out = np.full((len(ids), 3), np.nan)
    for k, i in enumerate(ids):
        if i in by:
            r = by[i]
            out[k] = ((float(r[name]) - v.mean()) / v.std(), float(r["subtlety"]),
                      np.log(float(r["diameter_mm"])))
    return out


def main(a):
    ids, plain = load_arm(a.plain)
    ids_u, unet = load_arm(a.unet)
    if ids != ids_u or len(plain) != len(unet):
        raise SystemExit("hai nhanh khong bat cap")
    rows = list(csv.DictReader(open(a.index)))
    res = {"n_nodules": len(rows), "n_seeds": len(plain), "B": a.B}
    for nm, col, lung in (("disc", "bone_disc", False), ("ring", "bone_ring", False),
                          ("disc_in_lung", "bone_disc", True)):
        cov = covariates(ids, rows, col, lung)
        res[nm] = analyse(plain, unet, cov, a.B, a.seed)
        res[nm]["n"] = int(np.isfinite(cov[:, 0]).sum())
        for q in ("miss", "gain"):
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
```

- [ ] **Step 2: Chạy toàn bộ test**

Run: `python3 -m pytest -q tests`
Expected: 18 passed

- [ ] **Step 3: Commit**

```bash
git add jsrt_bone_index.py jsrt_bone_analysis.py tests/test_jsrt_bone.py
git commit -m "Do muc xuong che not JSRT va hoi quy voi bo sot

Co-Authored-By: Claude Code <noreply@anthropic.com>"
```

- [ ] **Step 4: Chạy (sau Task 4 Step 6)**

```bash
python3 jsrt_bone_analysis.py > bone_analysis.log 2>&1; echo rc=$?; cat bone_analysis.log
```

- [ ] **Step 5: Đọc kết quả theo quy tắc đã định trước**

Chỉ số chính: `disc` / `gain`. Mọi thứ khác là phụ.

| Kết quả | Kết luận được phép viết |
|---|---|
| KTC của `gain` trên 0, và `ring` cùng dấu | Phù hợp với việc khử xương giúp nốt bị che; vẫn là thăm dò, cần X1 trên VinDr |
| KTC của `gain` trên 0, nhưng `ring` trái dấu | Không kết luận: phần mềm BSE có thể đã xoá một phần nốt |
| KTC chứa 0 | **Chưa kết luận được.** Không viết "xương che không liên quan" |

**Lực thống kê, tính trước từ 10 file điểm thật với chỉ số xương ngẫu nhiên:** sai số chuẩn khoảng 3,5 điểm cho `detect` và 2,4 điểm cho `gain`. Để có lực 80%, hiệu ứng phải cỡ **9,9** và **6,8 điểm** cho mỗi độ lệch chuẩn của chỉ số xương. Mức tăng trung bình của khử xương chỉ là 2,9 điểm, nên phần này **nhiều khả năng ra "chưa kết luận được"**. Nó đáng làm vì rẻ và vì thử được công cụ đo, không phải vì chắc có câu trả lời.

---

### Task 6: Tổng kết và quyết định bước sau

**Files:**
- Create: `docs/superpowers/specs/<ngày chạy>-ket-qua-hai-buoc-cpu.md`
- Modify: hai bản thiết kế nếu số liệu đổi

- [ ] **Step 1: [Mac] Kéo các file JSON/CSV kết quả từ máy chủ về `runs/`, không kéo `data/`**

- [ ] **Step 2: Viết báo cáo một trang theo đúng năm câu hỏi**

1. Bao nhiêu nốt "1/3" còn lại sau khi đếm theo bác sĩ? Bao nhiêu nốt nhỏ hơn 1 patch?
2. Thứ tự 1/3 < 2/3 < 3/3 còn giữ ở bộ nhãn mới không?
3. Ở cùng mức FP, bác sĩ và mô hình đạt bao nhiêu ở tầng 1/2 và 2/2?
4. Nhóm 600 ảnh có đúng là `No finding` không? Bài R1 có phải sửa không?
5. `gain` theo chỉ số xương là bao nhiêu, kèm khoảng tin cậy?

- [ ] **Step 3: Đề xuất một trong ba hướng, chờ tác giả chọn**

| Tình huống | Đề xuất |
|---|---|
| Từ 400 nốt nhỏ trở lên và gradient còn giữ | Sang phần B: thí nghiệm độ phân giải (GPU) |
| Gradient mất hoặc bác sĩ cũng rất kém ở tầng 1/2 | Dồn trọng tâm vào nhãn; cần bác sĩ đọc lại (A5) |
| Câu mô tả 600 ảnh sai | Chuẩn bị câu đính chính cho bài R1 trước mọi việc khác |

- [ ] **Step 4: Commit báo cáo và các file `runs/*.json` mới**

## Ngoài phạm vi kế hoạch này

Phần B (độ phân giải), phần C (biểu diễn), A4 (tập test PhysioNet), A5 (bác sĩ đọc lại), X1 trên VinDr bằng CXAS, X2 (sai số biên). Mỗi phần có kế hoạch riêng sau khi có báo cáo ở Task 6.
