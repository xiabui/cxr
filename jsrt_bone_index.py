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
  bone_disc_excl : như bone_disc, nhưng tham chiếu bỏ vùng cách nốt 2r;
              chỉ dùng để kiểm độ nhạy, không phải chỉ số chính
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


def rank_at(bone, lung, x, y, k, exclude=0.0):
    """Hạng của đĩa tại (x, y) trong tham chiếu = các điểm phổi.
    exclude > 0: bỏ khỏi tham chiếu mọi điểm cách (x, y) không quá exclude px,
    để xương nằm ngay trên nốt không tự làm tham chiếu của chính nó.
    Tham chiếu rỗng thì trả về nan."""
    # làm tròn: filter2D qua FFT để lại nhiễu ~1e-14, phá các giá trị bằng nhau
    m = np.round(cv2.filter2D(bone, cv2.CV_32F, k, borderType=cv2.BORDER_REFLECT), 3)
    v = m[int(np.clip(round(y), 0, SIZE - 1)), int(np.clip(round(x), 0, SIZE - 1))]
    keep = lung
    if exclude > 0:
        yy, xx = np.mgrid[0:SIZE, 0:SIZE]
        keep = lung & (np.hypot(xx - x, yy - y) > exclude)
    ref = m[keep]
    if ref.size == 0:
        return float("nan")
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
                     "bone_disc_excl": rank_at(bone, lung, x, y, kernel(0, rad),
                                               exclude=2 * rad),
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
