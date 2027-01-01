"""
plot_figures.py — Sinh hình cho bài báo từ runs/scores_*.json.

Không cần GPU, không cần huấn luyện lại. Mọi khoảng tin cậy được tính lại từ
điểm thô bằng đúng quy trình của bootstrap_ci.py (lấy mẫu lại THEO ẢNH, ngưỡng
tính lại trong từng lần lấy mẫu).

    python plot_figures.py --out paper/fig

Sinh ba hình:
  fig_froc.pdf    đường cong FROC ba cấu hình, có dải tin cậy
  fig_strat.pdf   độ nhạy theo mức subtlety, có thanh sai số
  fig_forest.pdf  hiệu số do khử xương theo từng mức (biểu đồ rừng)

BẢNG MÀU: Okabe–Ito, chuẩn an toàn cho người mù màu. Đã chạy qua validator:
mọi cặp kề nhau đều đạt ngưỡng phân biệt. Mỗi cấu hình còn được gán THÊM một
dạng nét và một dấu riêng, để hình vẫn đọc được khi in đen trắng — bài báo in
ra giấy thì màu là thứ mất trước tiên.
"""
import os
import argparse
from collections import defaultdict

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


# Okabe–Ito: xanh dương / cam đỏ / xanh lục
COLORS = {"plain": "#0072B2", "unet": "#D55E00", "aug": "#009E73"}
MARKS = {"plain": "o", "unet": "s", "aug": "^"}
LINES = {"plain": "-", "unet": "--", "aug": ":"}
SUB_EN = {1: "1\nextremely\nsubtle", 2: "2\nvery\nsubtle", 3: "3\nmoderate",
          4: "4\nfairly\nobvious", 5: "5\nobvious"}
SUB_VI = {1: "1\ncực khó\nthấy", 2: "2\nrất khó\nthấy", 3: "3\ntrung bình",
          4: "4\ntương đối\nrõ", 5: "5\nrõ ràng"}

# Nhãn theo ngôn ngữ. Bản tiếng Việt cần font có dấu — matplotlib mặc định
# (DejaVu Sans) có đủ ký tự tiếng Việt nên không phải cài thêm.
T = {
 "en": {"fp": "False positives per image", "sens": "Sensitivity (%)",
        "sens1": "Sensitivity at 1.0 FP/image (%)", "lev": "Subtlety level",
        "delta": "Change from bone suppression (points)",
        "plain": "RAD-DINO, 3-channel", "unet": "+ bone suppression",
        "aug": "+ augmentation", "sub": SUB_EN, "cpm": "CPM (aggregate)",
        "subt": "Subtlety {}", "ini": "initial, heads unmatched", "mat": "matched heads"},
 "vi": {"fp": "Dương tính giả mỗi ảnh", "sens": "Độ nhạy (%)",
        "sens1": "Độ nhạy tại 1,0 FP/ảnh (%)", "lev": "Mức độ khó thấy",
        "delta": "Mức thay đổi do khử bóng xương (điểm)",
        "plain": "RAD-DINO, 3 kênh lặp", "unet": "+ khử bóng xương",
        "aug": "+ tăng cường dữ liệu", "sub": SUB_VI, "cpm": "CPM (tổng thể)",
        "subt": "Mức {}", "ini": "ban đầu, đầu khác nhau", "mat": "đầu đã đồng nhất"},
}


def style():
    plt.rcParams.update({
        "font.family": "serif", "font.size": 8,
        "axes.linewidth": 0.6, "axes.edgecolor": "#444444",
        "axes.grid": True, "grid.color": "#DDDDDD", "grid.linewidth": 0.4,
        "axes.axisbelow": True,                 # lưới nằm DƯỚI dữ liệu
        "xtick.major.width": 0.6, "ytick.major.width": 0.6,
        "legend.frameon": False, "figure.dpi": 200,
    })


def boot_curves(ds, B, rng):
    """Trung binh qua cac hat giong; cung chi so anh cho moi lan chay."""
    from matched_analysis import RATES, Run
    runs = [Run(p) for p in ds]
    n, rates = runs[0].n, RATES
    subs = [1, 2, 3, 4, 5]
    def ev(W):
        acc = []
        for r in runs:
            sens = r.metrics(W, full=True)
            acc.append(sens)
        m = np.mean(acc, axis=0) / 100
        return {**{f"sens@{f}": m[:, k] for k, f in enumerate(rates)},
                **{f"sub{s}@1.0": m[:, len(rates) + s - 1] for s in subs}}
    W = np.stack([np.bincount(rng.randint(0, n, n), minlength=n) for _ in range(B)])
    obs = {k: float(v[0]) for k, v in ev(np.ones((1, n), int)).items()}
    return obs, ev(W), rates, subs


def band(arr):
    a = arr[np.isfinite(arr)]
    return (np.percentile(a, 2.5), np.percentile(a, 97.5)) if a.size > 20 else (np.nan, np.nan)


# ------------------------------------------------------------------ hình 1
def fig_froc(runs, out, B, seed, L):
    fig, ax = plt.subplots(figsize=(3.4, 2.7))
    rng = np.random.RandomState(seed)
    for key, (label, d) in runs.items():
        obs, bt, rates, _ = boot_curves(d, B, rng)
        y = [100 * obs[f"sens@{f}"] for f in rates]
        lo, hi = zip(*[band(bt[f"sens@{f}"]) for f in rates])
        ax.fill_between(rates, [100*v for v in lo], [100*v for v in hi],
                        color=COLORS[key], alpha=0.13, linewidth=0)
        ax.plot(rates, y, LINES[key], color=COLORS[key], linewidth=1.3,
                marker=MARKS[key], markersize=3.4, label=label, zorder=3)
    ax.set_xscale("log")
    # Trên trục log matplotlib tự thêm nhãn tick PHỤ (2×10⁻¹, 4×10⁻¹ ...) và
    # chúng đè lên nhãn mình đặt. Phải tắt cả locator lẫn formatter phụ.
    from matplotlib.ticker import NullFormatter, NullLocator, FixedLocator
    ax.xaxis.set_minor_locator(NullLocator())
    ax.xaxis.set_minor_formatter(NullFormatter())
    ax.xaxis.set_major_locator(FixedLocator([0.125, 0.25, 0.5, 1, 2, 4]))
    ax.set_xticklabels(["0.125", "0.25", "0.5", "1", "2", "4"])
    ax.set_xlabel(L["fp"])
    ax.set_ylabel(L["sens"])
    ax.set_ylim(0, 80)
    ax.legend(loc="upper left", fontsize=7)
    fig.tight_layout(pad=0.3)
    _save(fig, out, "fig_froc", L)


# Định dạng hình khi xuất. PDF là vector nên luôn sắc nét ở mọi mức phóng, và
# Springer/Elsevier đều nhận vector — nó TỐT HƠN raster 300 DPI, không phải kém
# hơn. TIFF/EPS chỉ thêm vào khi guideline cụ thể của tạp chí bắt buộc raster.
FORMATS = ["pdf"]
DPI = 600


def _save(fig, out, name, L):
    import matplotlib.pyplot as plt
    suf = "_vi" if L["fp"].startswith("D") else ""
    for ext in FORMATS:
        p = os.path.join(out, f"{name}{suf}.{ext}")
        kw = {"dpi": DPI} if ext in ("tif", "tiff", "png") else {}
        if ext in ("tif", "tiff"):
            kw["pil_kwargs"] = {"compression": "tiff_lzw"}
        fig.savefig(p, **kw)
        print("  ", p)
    plt.close(fig)


# ------------------------------------------------------------------ hình 2
def fig_strat(runs, out, B, seed, L):
    fig, ax = plt.subplots(figsize=(3.4, 2.7))
    rng = np.random.RandomState(seed)
    # Giãn cách phụ thuộc SỐ nhánh: hai nhánh thì đặt đối xứng quanh mức,
    # ba nhánh thì giữ đúng vị trí của bản nộp lần đầu.
    offs = ({"plain": -0.18, "unet": 0.0, "aug": 0.18} if len(runs) == 3
            else {"plain": -0.12, "unet": 0.12})
    for key, (label, d) in runs.items():
        obs, bt, rates, subs = boot_curves(d, B, rng)
        xs = np.array(subs, float) + offs[key]
        y = np.array([100 * obs[f"sub{s}@1.0"] for s in subs])
        lo, hi = zip(*[band(bt[f"sub{s}@1.0"]) for s in subs])
        err = np.vstack([y - 100*np.array(lo), 100*np.array(hi) - y])
        err = np.clip(err, 0, None)
        ax.errorbar(xs, y, yerr=err, fmt=MARKS[key], color=COLORS[key],
                    markersize=3.6, linewidth=0, elinewidth=0.9,
                    capsize=1.8, capthick=0.9, label=label, zorder=3)
    ax.set_xticks(list(L["sub"]))
    ax.set_xticklabels([L["sub"][s] for s in L["sub"]], fontsize=6)
    ax.set_xlabel(L["lev"])
    ax.set_ylabel(L["sens1"])
    ax.set_ylim(-5, 105)
    ax.legend(loc="upper left", fontsize=7)
    fig.tight_layout(pad=0.3)
    _save(fig, out, "fig_strat", L)


# ------------------------------------------------------------------ hình 3
def fig_forest(out, R, L):
    """Hieu so do khu xuong: lan so sanh ban dau (dau khac nhau) va lan da dong nhat.
    So lay thang tu runs/matched_analysis.json, khong tinh lai o day."""
    keys = [f"sub{s}@1.0" for s in range(1, 6)] + ["cpm"]
    labels = [L["subt"].format(s) for s in range(1, 6)] + [L["cpm"]]
    ys = np.arange(len(keys))[::-1]
    fig, ax = plt.subplots(figsize=(3.6, 3.0))
    ax.axvline(0, color="#888888", linewidth=0.8, zorder=1)
    for name, dy, c, face, lab in (("initial", 0.16, "#777777", "white", L["ini"]),
                                   ("matched", -0.16, "#0072B2", "#0072B2", L["mat"])):
        for y, k in zip(ys, keys):
            (lo, hi), d = R[name][k]["image"], R[name][k]["d"]
            ax.plot([lo, hi], [y + dy] * 2, color=c, linewidth=1.1, zorder=2)
            ax.plot([lo, hi], [y + dy] * 2, "|", color=c, markersize=3.5, zorder=2)
            ax.plot(d, y + dy, "D" if k == "cpm" else "o", color=c, markersize=4,
                    markerfacecolor=face, markeredgewidth=0.9, zorder=3,
                    label=lab if k == "cpm" else None)
    ax.set_yticks(ys); ax.set_yticklabels(labels, fontsize=7)
    ax.set_xlabel(L["delta"]); ax.grid(axis="y", visible=False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.45, 1.13), ncol=2, fontsize=7,
              handletextpad=0.3, columnspacing=1.2)
    fig.tight_layout(pad=0.3)
    fig.subplots_adjust(left=0.27)
    _save(fig, out, "fig_forest", L)


def main(a):
    """Hai nhanh RAD-DINO da dong nhat dau phat hien, trung binh qua moi hat giong.
    Ban nop truoc ve hai nhanh co dau phat hien KHAC nhau: xem sec:initial."""
    import json
    os.makedirs(a.out, exist_ok=True)
    style()
    L = T[a.lang]
    runs = {k: (L[k], [f"runs/scores_ctl_{t}_d10_s{i}.json" for i in range(a.seeds)])
            for k, t in (("plain", "plain"), ("unet", "bone"))}
    fig_froc(runs, a.out, a.B, a.seed, L)
    fig_strat(runs, a.out, a.B, a.seed, L)
    fig_forest(a.out, json.load(open(a.analysis)), L)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", default="paper/fig")
    p.add_argument("--B", type=int, default=1000)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--lang", choices=["en", "vi"], default="en")
    p.add_argument("--formats", default="pdf",
                   help="danh sách ngăn cách bằng dấu phẩy: pdf,eps,tiff,png. PDF vector là mặc định và là lựa chọn tốt nhất; chỉ thêm tiff/eps khi tạp chí bắt buộc.")
    p.add_argument("--dpi", type=int, default=600)
    p.add_argument("--seeds", type=int, default=16)
    p.add_argument("--analysis", default="runs/matched_analysis.json")
    a = p.parse_args()
    globals()["FORMATS"] = [x.strip().lower()
                            for x in a.formats.split(",") if x.strip()]
    globals()["DPI"] = a.dpi
    main(a)
