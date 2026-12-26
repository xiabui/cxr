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
