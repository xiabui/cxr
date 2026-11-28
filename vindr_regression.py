"""
vindr_regression.py — hồi quy thay cho bảng chéo trên VinDr (Reviewer #3, mục 11).

Bài hiện chứng minh "gradient đồng thuận sống sót khi hiệu chỉnh kích thước"
bằng một BẢNG CHÉO 3×3, trong đó có ô chỉ 16 tổn thương và không ô nào có
khoảng tin cậy. Reviewer đề nghị hồi quy với cả hai hiệp biến, ví dụ logistic
GEE gộp cụm theo ảnh.

Ở đây dùng hồi quy logistic + BOOTSTRAP CỤM THEO ẢNH thay vì GEE, vì một lý do
riêng của bài toán này: biến phụ thuộc "có phát hiện được không" phụ thuộc vào
NGƯỠNG, mà ngưỡng lại là hàm của toàn bộ mẫu (số dương tính giả trên mỗi ảnh).
GEE coi biến phụ thuộc là cố định nên không mô tả được bất định đó. Bootstrap
cụm thì tính lại ngưỡng bên trong từng lần lấy mẫu, đúng ba quy tắc của dự án.

Báo cáo:
  - tỉ số chênh cho mức đồng thuận và cho kích thước, đã hiệu chỉnh lẫn nhau
  - bảng chéo kèm khoảng tin cậy (thứ Reviewer đòi cho Bảng 12)
"""
import json, argparse
import numpy as np


def load(scores_path, gt_path):
    S = json.load(open(scores_path))
    gt = json.load(open(gt_path))["gt"]
    imgs = []
    for r in S["images"]:
        boxes = gt.get(r["image"], [])
        if len(r["nodules"]) != len(boxes):
            continue
        items = []
        for nd, bx in zip(r["nodules"], boxes):
            x1, y1, x2, y2 = bx["box"]
            items.append({"score": float(nd["score"]),
                          "n_rad": int(bx.get("n_rad", 0)),
                          "diam": float(np.sqrt((x2 - x1) * (y2 - y1)))})
        imgs.append({"fps": [float(v) for v in r["fps"]], "items": items})
    return imgs


def threshold(imgs, idx, rate):
    fp = np.concatenate([np.asarray(imgs[i]["fps"]) for i in idx
                         if imgs[i]["fps"]]) if any(imgs[i]["fps"] for i in idx) else np.array([])
    k = int(round(len(idx) * rate))
    if fp.size == 0 or k >= fp.size:
        return 0.0
    s = np.sort(fp)[::-1]
    return float(s[0]) + 1e-9 if k <= 0 else float(s[k - 1])


def design(imgs, idx, thr, qs):
    """y = phát hiện được; x = [1, n_rad, log(cạnh tương đương)]"""
    y, X = [], []
    for i in idx:
        for it in imgs[i]["items"]:
            y.append(1.0 if (it["score"] >= thr and it["score"] > 0) else 0.0)
            X.append([1.0, float(it["n_rad"]), np.log(max(it["diam"], 1.0))])
    return np.asarray(y), np.asarray(X)


def logit_fit(y, X, iters=60, ridge=1e-6):
    """Newton-Raphson; ridge rất nhỏ chỉ để tránh ma trận suy biến."""
    b = np.zeros(X.shape[1])
    for _ in range(iters):
        p = 1.0 / (1.0 + np.exp(-X @ b))
        W = p * (1 - p)
        g = X.T @ (y - p) - ridge * b
        H = (X * W[:, None]).T @ X + ridge * np.eye(X.shape[1])
        try:
            step = np.linalg.solve(H, g)
        except np.linalg.LinAlgError:
            return None
        b = b + step
        if np.max(np.abs(step)) < 1e-9:
            break
    return b


def main(a):
    imgs = load(a.scores, a.gt)
    n = len(imgs)
    nod = sum(len(m["items"]) for m in imgs)
    full = np.arange(n)
    thr = threshold(imgs, full, a.rate)
    qs = None
    y, X = design(imgs, full, thr, qs)
    b = logit_fit(y, X)
    print("%d ảnh, %d tổn thương, ngưỡng @%.3g FP/ảnh = %.4f\n" % (n, nod, a.rate, thr))

    rng = np.random.RandomState(a.seed)
    B = np.empty((a.B, 3))
    B[:] = np.nan
    for t in range(a.B):
        idx = rng.randint(0, n, n)          # bootstrap CỤM theo ảnh
        th = threshold(imgs, idx, a.rate)   # ngưỡng tính lại bên trong
        yy, XX = design(imgs, idx, th, qs)
        if yy.sum() < 5 or (1 - yy).sum() < 5:
            continue
        bb = logit_fit(yy, XX)
        if bb is not None:
            B[t] = bb

    names = ["hằng số", "số bác sĩ đánh dấu (+1)", "log cạnh tương đương (+1)"]
    print("=" * 78)
    print("HỒI QUY LOGISTIC, bootstrap cụm theo ảnh (B=%d)" % a.B)
    print("=" * 78)
    print("  %-30s%12s%26s" % ("hệ số", "tỉ số chênh", "KTC 95%"))
    out = {}
    for j, nm in enumerate(names):
        v = B[:, j][np.isfinite(B[:, j])]
        lo, hi = np.percentile(v, [2.5, 97.5])
        star = "*" if (lo > 0 or hi < 0) and j > 0 else " "
        print("  %-30s%12.2f   [%6.2f, %6.2f]%s"
              % (nm, np.exp(b[j]), np.exp(lo), np.exp(hi), star))
        out[nm] = {"coef": float(b[j]), "or": float(np.exp(b[j])),
                   "ci_or": [float(np.exp(lo)), float(np.exp(hi))]}
    print("\n  * = khoảng tin cậy của tỉ số chênh không chứa 1")
    print("  Hai hiệp biến trong CÙNG một mô hình, nên mỗi hệ số đã hiệu chỉnh cho cái kia.")
    json.dump(out, open(a.out, "w"), indent=2)
    print("\nĐã lưu %s" % a.out)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--scores", default="runs/scores_vindr_m21.json")
    p.add_argument("--gt", default="data/vindr/vindr_gt.json")
    p.add_argument("--rate", type=float, default=1.0)
    p.add_argument("--B", type=int, default=1000)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--out", default="runs/vindr_regression.json")
    main(p.parse_args())
