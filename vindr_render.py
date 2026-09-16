"""
vindr_render.py — vẽ lưới ca thất bại trên VinDr từ danh sách vindr_failures.py chọn.

Cần GPU, nhưng chỉ chạy suy luận trên đúng những ảnh đã chọn (mặc định 16),
mất chưa tới một phút.

    python vindr_render.py --cases runs/vindr_cases.json --out paper/fig --lang en

QUAN TRỌNG: mọi bước tiền xử lý phải GIỐNG HỆT external_vindr.py, nếu không hình
sẽ không minh hoạ cho con số trong bảng. Vì vậy file này IMPORT thẳng
preprocess / gen_bone_suppressed / peak_xy_score của external_vindr chứ không
viết lại — ba lỗi thầm lặng của đợt VinDr trước đều sinh ra từ việc viết lại.

Quy ước sáng/tối đã được xử lý từ vindr_prepare.py (lung_is_bright theo TỪNG
ảnh), nên PNG trên đĩa đã đúng chiều; ở đây không đảo gì thêm.
"""
import os, sys, json, argparse
import numpy as np
import cv2
import torch
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import external_vindr as EV
from src.froc import extract_peaks

# Okabe–Ito, cùng bảng màu với plot_figures.py
C_GT      = "#0072B2"   # xanh dương  — hộp thật
C_HIT     = "#009E73"   # xanh lục    — đỉnh trúng
C_FP      = "#D55E00"   # cam đỏ      — dương tính giả trên ngưỡng
C_OTHER   = "#767676"   # xám         — đỉnh khớp một nhãn KHÁC trong ảnh

T = {
 "en": {"miss_3rad": "Missed, all 3 readers marked it",
        "miss_1rad": "Missed, only 1 of 3 readers marked it",
        "hit": "Detected",
        "fp_on_normal": "False positive, no annotated lesion",
        "cap_n": "nodule score {:.2f} / threshold {:.2f}",
        "cap_f": "top false positive {:.2f} / threshold {:.2f}",
        "gt": "annotation", "hit_l": "peak on this lesion",
        "other_l": "peak on another lesion", "fp_l": "false positive"},
 "vi": {"miss_3rad": "Bỏ sót, cả 3 bác sĩ đều đánh dấu",
        "miss_1rad": "Bỏ sót, chỉ 1 trên 3 bác sĩ đánh dấu",
        "hit": "Phát hiện được",
        "fp_on_normal": "Dương tính giả, ảnh không có tổn thương",
        "cap_n": "điểm tại nốt {:.2f} / ngưỡng {:.2f}",
        "cap_f": "dương tính giả cao nhất {:.2f} / ngưỡng {:.2f}",
        "gt": "nhãn thật", "hit_l": "đỉnh trúng nốt này",
        "other_l": "đỉnh trúng nốt khác", "fp_l": "dương tính giả"},
}
ORDER = ["miss_3rad", "miss_1rad", "hit", "fp_on_normal"]


def build_predictor(a, device):
    """Dựng đúng bộ predict của external_vindr.py, không viết lại."""
    from transformers import AutoModel, AutoImageProcessor
    from raddino_train3 import HeatmapHead
    from PIL import Image
    proc = AutoImageProcessor.from_pretrained(EV.MODEL_ID)
    enc = AutoModel.from_pretrained(EV.MODEL_ID).to(device).eval()
    for p in enc.parameters():
        p.requires_grad_(False)
    ck = torch.load(a.head, map_location=device, weights_only=False)
    head = HeatmapHead(ck["in_ch"], ck["out_size"]).to(device)
    head.load_state_dict(ck["state"]); head.eval()

    @torch.no_grad()
    def predict(rgb_u8):
        inp = proc(images=Image.fromarray(rgb_u8), return_tensors="pt").to(device)
        h = enc(**inp).last_hidden_state[:, 1:, :]
        g = int(round(h.shape[1] ** 0.5))
        f = h[0].transpose(0, 1).reshape(-1, g, g)[None]
        return head(f)[0, 0].cpu().numpy()

    return predict, ck["stride"]


def main(a):
    L = T[a.lang]
    device = "cuda" if torch.cuda.is_available() else "cpu"
    cases = json.load(open(a.cases))
    thr = cases["threshold"]
    # điểm thô theo từng ảnh: cần để ghi ĐÚNG điểm của nốt mục tiêu vào chú
    # thích. Lấy max điểm đỉnh toàn ảnh là sai — một ảnh bỏ sót nốt khó vẫn có
    # thể có đỉnh 0,78 ở chỗ khác, và chú thích sẽ tự mâu thuẫn với nhãn hàng.
    SC = {r["image"]: r for r in json.load(open(cases["scores"]))["images"]}
    gt = json.load(open(os.path.join(a.vindr_dir, "vindr_gt.json")))
    size, GT = gt["size"], gt["gt"]
    img_dir = os.path.join(a.vindr_dir, "images")

    bs_model = None
    if a.bs_ckpt and os.path.exists(a.bs_ckpt):
        from src.bone_suppression import load_bs_model
        net, bs_size = load_bs_model(a.bs_ckpt, device)
        for p in net.parameters():
            p.requires_grad_(False)
        bs_model = {"net": net, "in_size": bs_size}
    predict, stride = build_predictor(a, device)

    rows = [k for k in ORDER if cases["cases"].get(k)]
    ncol = min(a.ncol, max(len(cases["cases"][k]) for k in rows))
    fig, axes = plt.subplots(len(rows), ncol,
                             figsize=(2.6 * ncol, 2.95 * len(rows)))
    axes = np.atleast_2d(axes)

    for r, key in enumerate(rows):
        sel = cases["cases"][key][:ncol]
        for c in range(ncol):
            ax = axes[r, c]
            ax.set_xticks([]); ax.set_yticks([])
            for sp in ax.spines.values():
                sp.set_visible(False)
            if c >= len(sel):
                ax.axis("off"); continue

            iid, idx = sel[c]["image"], sel[c]["idx"]
            gray = cv2.imread(os.path.join(img_dir, iid + ".png"),
                              cv2.IMREAD_GRAYSCALE)
            if gray is None:
                ax.axis("off"); continue
            u8 = EV.preprocess(gray, size)
            bs = EV.gen_bone_suppressed(u8, bs_model, device, size, a.blend)
            pred = predict(np.stack([u8, bs, u8], axis=-1))
            peaks = [EV.peak_xy_score(x)
                     for x in extract_peaks(pred, a.peak_dist)]

            ax.imshow(u8, cmap="gray", vmin=0, vmax=255)
            boxes = GT.get(iid, [])
            for bi, nd in enumerate(boxes):
                x1, y1, x2, y2 = nd["box"]
                lw = 2.0 if bi == idx else 1.0
                ax.add_patch(Rectangle((x1, y1), x2 - x1, y2 - y1, fill=False,
                                       edgecolor=C_GT, linewidth=lw,
                                       linestyle="-" if bi == idx else ":"))

            # external_vindr.py gán mỗi đỉnh cho hộp ĐẦU TIÊN nó rơi vào rồi
            # dừng. Phải lặp lại y hệt: nếu đánh dấu "trúng" cho mọi hộp chứa
            # đỉnh thì một ảnh có hộp chồng nhau sẽ hiện dấu cộng nằm trong ô
            # đang được dán nhãn "bỏ sót" — hình tự mâu thuẫn với chính nó.
            top_fp = 0.0
            for px, py, sc in peaks:
                if sc < thr:
                    continue
                ax_, ay_ = px * stride, py * stride
                owner = -1
                for gi, nd in enumerate(boxes):
                    x1, y1, x2, y2 = nd["box"]
                    m = a.margin
                    if (x1 - m) <= ax_ <= (x2 + m) and (y1 - m) <= ay_ <= (y2 + m):
                        owner = gi
                        break
                if owner < 0:
                    ax.plot(ax_, ay_, marker="x", markersize=8,
                            markeredgewidth=1.8, color=C_FP)
                    top_fp = max(top_fp, sc)
                elif owner == idx:
                    ax.plot(ax_, ay_, marker="+", markersize=9,
                            markeredgewidth=2.0, color=C_HIT)
                else:
                    # Đỉnh này khớp một nhãn KHÁC của cùng ảnh. Vẽ nó cùng màu
                    # với đỉnh trúng sẽ làm hàng "bỏ sót" trông như có dấu cộng
                    # nằm trong ô — hình tự phản bác chú thích của nó.
                    ax.plot(ax_, ay_, marker="1", markersize=9,
                            markeredgewidth=1.6, color=C_OTHER)

            rec = SC.get(iid)
            if idx >= 0 and rec and idx < len(rec["nodules"]):
                cap = L["cap_n"].format(rec["nodules"][idx]["score"], thr)
            else:
                cap = L["cap_f"].format(top_fp, thr)
            ax.set_xlabel(cap, fontsize=7.5)
            if c == 0:
                ax.set_ylabel(L[key], fontsize=8.5, wrap=True)

    handles = [plt.Line2D([], [], color=C_GT, lw=2, label=L["gt"]),
               plt.Line2D([], [], color=C_HIT, marker="+", lw=0,
                          markeredgewidth=2.0, markersize=9, label=L["hit_l"]),
               plt.Line2D([], [], color=C_OTHER, marker="1", lw=0,
                          markeredgewidth=1.6, markersize=9, label=L["other_l"]),
               plt.Line2D([], [], color=C_FP, marker="x", lw=0,
                          markeredgewidth=1.8, markersize=8, label=L["fp_l"])]
    fig.legend(handles=handles, loc="lower center", ncol=4, frameon=False,
               fontsize=9, bbox_to_anchor=(0.5, -0.005))
    fig.tight_layout(rect=(0, 0.035, 1, 1))

    os.makedirs(a.out, exist_ok=True)
    suf = "" if a.lang == "en" else "_vi"
    for ext in [x.strip().lower() for x in a.formats.split(",") if x.strip()]:
        p = os.path.join(a.out, f"fig_vindr_cases{suf}.{ext}")
        kw = {"bbox_inches": "tight"}
        # Hình này CÓ ảnh X-quang bên trong nên là raster thật; DPI có ý nghĩa
        # ở đây, khác ba hình còn lại vốn thuần vector.
        kw["dpi"] = a.dpi
        if ext in ("tif", "tiff"):
            kw["pil_kwargs"] = {"compression": "tiff_lzw"}
        fig.savefig(p, **kw)
        print("Đã lưu", p)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--cases", default="runs/vindr_cases.json")
    p.add_argument("--vindr-dir", default="data/vindr")
    p.add_argument("--head", default="checkpoints/raddino_head.pt")
    p.add_argument("--bs-ckpt", default="checkpoints/bone_suppression_unet.pt")
    p.add_argument("--blend", type=float, default=0.7)
    p.add_argument("--peak-dist", type=int, default=10)
    p.add_argument("--margin", type=float, default=21.0)
    p.add_argument("--ncol", type=int, default=4)
    p.add_argument("--lang", default="en", choices=["en", "vi"])
    p.add_argument("--out", default="paper/fig")
    p.add_argument("--formats", default="pdf,png")
    p.add_argument("--dpi", type=int, default=400)
    main(p.parse_args())
