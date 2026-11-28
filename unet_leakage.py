"""
unet_leakage.py — loại trừ rò rỉ qua U-Net khử xương (Reviewer #3, mục 7).

VẤN ĐỀ. U-Net được huấn luyện trên 241 cặp BSE-JSRT, tức CHÍNH những ảnh JSRT
sau đó đem ra đánh giá phát hiện. Nó không thấy nhãn nốt, nhưng nó học tái tạo
ảnh đã khử xương *của đúng các bệnh nhân đó* — ảnh có nguồn gốc từ chụp hai mức
năng lượng. Một U-Net ghi nhớ sẽ tái tạo chi tiết giải phẫu trung thực hơn mức
nó làm được với ảnh mới, nên thông tin từ một phương thức chụp chất lượng cao
hơn rò vào kênh thứ hai, đúng cho các ảnh dùng để đánh giá.

THIẾT KẾ. Chia 241 cặp thành HAI NỬA rời nhau, huấn luyện U-Net A trên nửa A và
U-Net B trên nửa B, rồi sinh HAI bộ kênh khử xương cho toàn bộ ảnh JSRT:

    "thay"    — mỗi ảnh dùng U-Net ĐÃ huấn luyện trên nó      (có rò rỉ)
    "chua-thay" — mỗi ảnh dùng U-Net CHƯA huấn luyện trên nó  (không rò rỉ)

Điểm mấu chốt: hai bộ kênh đến từ U-Net huấn luyện trên CÙNG MỘT LƯỢNG dữ liệu
(~120 cặp). Nếu chỉ huấn luyện một U-Net theo từng fold rồi so với U-Net gốc
241 cặp thì chênh lệch sẽ lẫn giữa "hết rò rỉ" và "U-Net yếu đi vì ít dữ liệu".
Cách chia đôi này tách được hai thứ đó.

SÁU ẢNH KHÔNG CÓ CẶP BSE. Chúng không nằm trong nửa nào, nên CHƯA THẤY ở cả hai
bộ. Vẫn sinh kênh cho chúng (detector cần đủ 247 ảnh) nhưng loại khỏi phép so
sánh rò rỉ, và ghi rõ điều đó.

    python unet_leakage.py --stage train     # huấn luyện hai U-Net
    python unet_leakage.py --stage channels  # sinh hai bộ kênh
"""
import os, sys, json, glob, argparse
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

JSRT_PAIR_DIR = "data/bone_shadow/JSRT/JSRT"
BSE_PAIR_DIR = "data/bone_shadow/BSE_JSRT/BSE_JSRT"
SPLIT_JSON = "runs/unet_halves.json"


def stem_key(p):
    s = os.path.splitext(os.path.basename(p))[0]
    return s.replace("BSE_", "").replace("bse_", "").lower()


def make_split(seed=42):
    from src.bone_suppression import _match_pairs
    pairs = _match_pairs(JSRT_PAIR_DIR, BSE_PAIR_DIR)
    keys = [stem_key(a) for a, _ in pairs]
    rng = np.random.default_rng(seed)
    idx = rng.permutation(len(pairs))
    half = len(pairs) // 2
    A, B = sorted(idx[:half].tolist()), sorted(idx[half:].tolist())
    split = {"n_pairs": len(pairs),
             "A": [keys[i] for i in A], "B": [keys[i] for i in B]}
    os.makedirs("runs", exist_ok=True)
    json.dump(split, open(SPLIT_JSON, "w"), indent=2)
    print("Chia %d cap: nua A = %d, nua B = %d" % (len(pairs), len(A), len(B)))
    return pairs, keys, A, B


def stage_train(a):
    import torch
    from src.bone_suppression import train_bone_suppression
    pairs, keys, A, B = make_split(a.split_seed)
    os.makedirs("checkpoints/leakage", exist_ok=True)
    # Huan luyen bang cach tro vao thu muc tam chi chua nua tuong ung.
    for name, sel in (("A", A), ("B", B)):
        jd = "/tmp/unet_half_%s/jsrt" % name
        bd = "/tmp/unet_half_%s/bse" % name
        os.makedirs(jd, exist_ok=True); os.makedirs(bd, exist_ok=True)
        for i in sel:
            jp, bp = pairs[i]
            for src_p, dst_d in ((jp, jd), (bp, bd)):
                dst = os.path.join(dst_d, os.path.basename(src_p))
                if not os.path.exists(dst):
                    os.symlink(os.path.abspath(src_p), dst)
        out = "checkpoints/leakage/unet_half_%s.pt" % name
        print("\n=== huan luyen U-Net nua %s (%d cap) ===" % (name, len(sel)))
        train_bone_suppression(jd, bd, out, size=a.size, epochs=a.epochs,
                               batch_size=a.batch, seed=a.seed, verbose=True)


def stage_channels(a):
    import cv2, torch, yaml
    from src.bone_suppression import load_bs_model, suppress_image_masked
    split = json.load(open(SPLIT_JSON))
    inA, inB = set(split["A"]), set(split["B"])
    cfg = yaml.safe_load(open(a.config))
    proc = cfg["data"]["processed_dir"]
    img_dir = os.path.join(proc, "images")
    device = "cuda" if torch.cuda.is_available() else "cpu"
    mA, szA = load_bs_model("checkpoints/leakage/unet_half_A.pt", device)
    mB, szB = load_bs_model("checkpoints/leakage/unet_half_B.pt", device)

    outs = {k: os.path.join(proc, "images_bs_" + k) for k in ("thay", "chuathay")}
    for d in outs.values():
        os.makedirs(d, exist_ok=True)

    files = sorted(glob.glob(os.path.join(img_dir, "*.png")))
    n_orphan = 0
    for i, f in enumerate(files):
        k = stem_key(f)
        if k in inA:
            seen, unseen = (mA, szA), (mB, szB)
        elif k in inB:
            seen, unseen = (mB, szB), (mA, szA)
        else:
            # khong co cap BSE: chua thay o CA HAI, loai khoi phep so sanh
            n_orphan += 1
            seen, unseen = (mA, szA), (mB, szB)
        img = cv2.imread(f, cv2.IMREAD_GRAYSCALE).astype(np.float32) / 255.0
        for tag, (mdl, sz) in (("thay", seen), ("chuathay", unseen)):
            bs = suppress_image_masked(mdl, img, device, sz, blend=a.blend)
            cv2.imwrite(os.path.join(outs[tag], os.path.basename(f)),
                        (bs * 255).astype(np.uint8))
        if (i + 1) % 50 == 0:
            print("  %d/%d" % (i + 1, len(files)))
    print("Xong. %d anh khong co cap BSE (chua thay o ca hai bo)." % n_orphan)
    for tag, d in outs.items():
        print("  %-10s -> %s" % (tag, d))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--stage", required=True, choices=["train", "channels"])
    p.add_argument("--config", default="configs/jsrt_10fold.yaml")
    p.add_argument("--epochs", type=int, default=80)
    p.add_argument("--batch", type=int, default=4)
    p.add_argument("--size", type=int, default=512)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--split-seed", type=int, default=42)
    p.add_argument("--blend", type=float, default=0.7)
    a = p.parse_args()
    (stage_train if a.stage == "train" else stage_channels)(a)
