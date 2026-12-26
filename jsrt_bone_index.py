"""jsrt_bone_index.py — phần X1: mức xương che tại từng nốt JSRT (CPU).

    python jsrt_bone_index.py --config configs/jsrt_10fold.yaml \
        --jsrt <bone_shadow/JSRT> --bse <bone_shadow/BSE_JSRT>

Bản đồ xương = ảnh gốc trừ ảnh khử xương BSE (KHÔNG dùng U-Net của dự án).
Chỉ số = HẠNG PHẦN TRĂM của trung bình bản đồ xương trong đĩa phủ nốt, so với
mọi đĩa cùng cỡ đặt trong HAI LÁ PHỔI của chính ảnh đó (`lungs_only`, không
phải mặt nạ của src: mặt nạ đó có thể gồm cả không khí ngoài cơ thể). Hạng không phụ thuộc độ sáng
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


EXCLUDE = {"JPCLN034", "JPCLN036"}   # viền phim đen, mặt nạ dính không khí; chốt TRƯỚC khi xem kết quả


def ellipse(r):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def lungs_only(img8):
    """Mặt nạ bool của ĐÚNG hai lá phổi (ảnh phổi sáng), hoặc None nếu không tách được.

    Vùng sáng nối với mép ảnh là không khí ngoài cơ thể nên bị loại. Tăng dần độ
    co và ngưỡng cho tới khi mỗi nửa ảnh có một lá phổi cỡ hợp lý."""
    H, W = img8.shape
    g = cv2.GaussianBlur(img8, (5, 5), 0)
    t0, _ = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    for dt, r in [(d, q) for d in (0, 15, 30, 45) for q in (2, 4, 6, 8, 11, 14, 18)]:
        th = (g > t0 + dt).astype(np.uint8) * 255
        th[:2] = th[-2:] = 255
        th[:, :2] = th[:, -2:] = 255
        e = cv2.erode(th, ellipse(r))
        e[:r + 3] = e[-r - 3:] = 255
        e[:, :r + 3] = e[:, -r - 3:] = 255
        n, lab, st, c = cv2.connectedComponentsWithStats(e)
        edge = set(np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
        got = []
        for lo, hi in ((0, W / 2), (W / 2, W)):
            cand = [i for i in range(1, n) if i not in edge and lo <= c[i][0] < hi
                    and .15 * H < c[i][1] < .75 * H]
            if cand:
                got.append(max(cand, key=lambda i: st[i, 4]))
        if len(got) < 2:
            continue
        out = np.zeros_like(th)
        for i in got:
            m = cv2.bitwise_and(cv2.dilate((lab == i).astype(np.uint8) * 255, ellipse(r + 1)), th)
            out |= cv2.morphologyEx(m, cv2.MORPH_CLOSE, ellipse(7))
        area = [(out[:, :W // 2] > 0).mean() / 2, (out[:, W // 2:] > 0).mean() / 2]
        if min(area) >= .04 and max(area) <= .25:
            return out > 0
    return None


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
    proc = yaml.safe_load(open(a.config))["data"]["processed_dir"]
    src = {key(p): p for p in glob.glob(os.path.join(a.jsrt, "*.png"))}
    bse = {key(p): p for p in glob.glob(os.path.join(a.bse, "*.png"))}
    rows, shifts, missing, tiles, no_mask, flipped = [], {}, [], [], [], 0
    for r in csv.DictReader(open(os.path.join(proc, "labels_processed.csv"))):
        stem = os.path.splitext(r["filename"])[0]
        k = stem.lower()
        if stem in EXCLUDE:
            print(f"bo {stem}: nam trong EXCLUDE")
            continue
        if k not in src or k not in bse:
            missing.append(stem)
            continue
        s, b = read(src[k]), read(bse[k])
        pimg = read(os.path.join(proc, "images", stem + ".png"))
        lung = lungs_only(pimg)
        if lung is None:
            no_mask.append(stem)
            print(f"bo {stem}: khong tach duoc hai la phoi")
            continue
        shifts[stem] = shift_between(pimg, s)
        bone = bone_map(s, b)
        v = bone[lung]
        if np.percentile(v, 95) - np.median(v) <= np.median(v) - np.percentile(v, 5):
            flipped += 1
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
            vis = cv2.normalize(bone, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
            t = cv2.cvtColor(np.hstack([pimg, vis]), cv2.COLOR_GRAY2BGR)
            cs, _ = cv2.findContours(lung.astype(np.uint8), cv2.RETR_EXTERNAL,
                                     cv2.CHAIN_APPROX_SIMPLE)
            for ox in (0, SIZE):
                cv2.drawContours(t, cs, -1, (0, 255, 0), 1, offset=(ox, 0))
                cv2.circle(t, (int(x) + ox, int(y)), int(rad), (0, 0, 255), 2)
            tiles.append(t)
    # montage ghi TRƯỚC các cổng, để người xem còn thấy khi cổng hỏng
    if len(tiles) >= 2:
        cv2.imwrite(a.montage, np.vstack([np.hstack(tiles[i:i + 2])
                                          for i in range(0, len(tiles) - 1, 2)]))
    far = [k for k, v in shifts.items() if v > 3]
    n_img = len(shifts) + len(no_mask)
    print(f"{len(rows)} not co chi so; thieu cap: {missing}")
    print(f"khong co mat na phoi: {no_mask}")
    print(f"lech > 3 px: {far}")
    print(f"nghi dao dau xuong (p95-trung vi <= trung vi-p5): {flipped}/{len(rows)}")
    if rows:
        print("tuong quan dia/vanh:",
              np.corrcoef([r["bone_disc"] for r in rows], [r["bone_ring"] for r in rows])[0, 1])
        print(f"trong mat na phoi: {sum(r['in_lung'] for r in rows)}/{len(rows)}")
    if not rows:
        raise SystemExit("CONG HONG: khong ghep duoc cap nao")
    if len(far) > 0.05 * len(rows):
        raise SystemExit("CONG HONG: hai bo anh khong trung hinh hoc, khong dung chi so nay")
    if len(no_mask) > 0.05 * n_img:
        raise SystemExit(f"CONG HONG: {len(no_mask)}/{n_img} anh khong co mat na phoi (> 5%)")
    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, rows[0].keys())
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--config", default="configs/jsrt_10fold.yaml")
    p.add_argument("--jsrt", required=True)
    p.add_argument("--bse", required=True)
    p.add_argument("--out", default="runs/jsrt_bone_index.csv")
    p.add_argument("--montage", default="runs/jsrt_bone_montage.png")
    main(p.parse_args())
